"""ReAct (Reasoning + Acting) reasoning strategy.

Implements interleaved reasoning and action where the model alternates
between thinking about the problem and taking actions (like using tools).
This is particularly effective for tasks requiring external information.
"""

import re
from dataclasses import dataclass
from typing import Any, Optional

import structlog

from ai_os.cognitive.strategies.base import (
    ReasoningStrategy,
    ReasoningRequest,
    ReasoningTrace,
    ThoughtStep,
    ThoughtType,
)
from ai_os.models.router import ModelRouter

logger = structlog.get_logger()


@dataclass
class Action:
    """An action to be taken.

    Attributes:
        action_type: Type of action (tool name or 'finish')
        action_input: Input parameters for the action
        thought: Reasoning that led to this action
    """
    action_type: str
    action_input: str
    thought: str


@dataclass
class Observation:
    """Result of an action.

    Attributes:
        content: The observation content
        action: The action that produced this observation
    """
    content: str
    action: Action


class ReActStrategy(ReasoningStrategy):
    """ReAct (Reasoning + Acting) strategy.

    Interleaves reasoning steps with actions, allowing the model to:
    1. Think about what it knows
    2. Decide what action to take
    3. Observe the result
    4. Repeat until reaching a conclusion

    Example:
        Thought: I need to find the current stock price of AAPL.
        Action: Search[Apple stock price today]
        Observation: AAPL is trading at $175.50
        Thought: Now I can calculate the value of 100 shares...
        Action: Calculate[100 * 175.50]
        Observation: 17550
        Thought: The answer is $17,550.
        Action: Finish[$17,550]
    """

    def __init__(
        self,
        model_router: ModelRouter,
        max_iterations: int = 10,
        available_tools: Optional[list[str]] = None
    ):
        """Initialize ReAct strategy.

        Args:
            model_router: Model router for LLM calls
            max_iterations: Maximum thought-action cycles
            available_tools: List of available tool names
        """
        super().__init__(model_router)
        self.max_iterations = max_iterations
        self.available_tools = available_tools or [
            "search", "calculate", "lookup", "verify"
        ]
        self.logger = logger.bind(strategy="react")

    @property
    def strategy_type(self) -> str:
        """Return the strategy type."""
        return "react"

    async def execute(self, request: ReasoningRequest) -> ReasoningTrace:
        """Execute ReAct reasoning.

        Args:
            request: Reasoning request

        Returns:
            Complete reasoning trace
        """
        trace = self._create_trace(request)
        self.logger.info(
            "Starting ReAct reasoning",
            query=request.query[:100],
            max_iterations=self.max_iterations
        )

        # Initialize context
        context = {
            "query": request.query,
            "context": request.context,
            "history": [],
            "available_tools": self.available_tools
        }

        try:
            for iteration in range(self.max_iterations):
                self.logger.debug(f"ReAct iteration {iteration + 1}")

                # Generate thought and action
                thought_action = await self._generate_thought_action(context)

                if not thought_action:
                    break

                # Add thought step
                thought_step = ThoughtStep(
                    step_number=len(trace.steps) + 1,
                    thought_type=ThoughtType.REASONING,
                    content=thought_action.thought,
                    confidence=0.7,
                    metadata={"iteration": iteration}
                )
                trace.add_step(thought_step)

                # Check if we're done
                if thought_action.action_type.lower() == "finish":
                    final_answer = thought_action.action_input
                    trace.complete(final_answer, 0.9)
                    self.logger.info(
                        "ReAct complete",
                        iterations=iteration + 1,
                        steps=len(trace.steps)
                    )
                    return trace

                # Add action step
                action_step = ThoughtStep(
                    step_number=len(trace.steps) + 1,
                    thought_type=ThoughtType.ACTION,
                    content=f"Action: {thought_action.action_type}[{thought_action.action_input}]",
                    confidence=0.8,
                    metadata={
                        "action_type": thought_action.action_type,
                        "action_input": thought_action.action_input
                    }
                )
                trace.add_step(action_step)

                # Execute action and get observation
                observation = await self._execute_action(thought_action, context)

                # Add observation step
                obs_step = ThoughtStep(
                    step_number=len(trace.steps) + 1,
                    thought_type=ThoughtType.OBSERVATION,
                    content=f"Observation: {observation.content}",
                    confidence=observation.confidence if hasattr(observation, 'confidence') else 0.7,
                    metadata={"action": thought_action.action_type}
                )
                trace.add_step(obs_step)

                # Update context
                context["history"].append({
                    "thought": thought_action.thought,
                    "action": f"{thought_action.action_type}[{thought_action.action_input}]",
                    "observation": observation.content
                })

            # Max iterations reached without finishing
            self.logger.warning("ReAct reached max iterations without conclusion")

            # Try to extract answer from history
            final_answer = await self._extract_final_answer(context)
            trace.complete(final_answer, 0.6)

        except Exception as e:
            self.logger.error("ReAct reasoning failed", error=str(e))
            trace.add_step(ThoughtStep(
                step_number=len(trace.steps) + 1,
                thought_type=ThoughtType.CONCLUSION,
                content=f"Error: {str(e)}",
                confidence=0.0
            ))
            trace.complete("Error: Reasoning failed", 0.0)

        return trace

    async def _generate_thought_action(
        self,
        context: dict[str, Any]
    ) -> Optional[Action]:
        """Generate the next thought and action.

        Args:
            context: Current reasoning context

        Returns:
            Action to take, or None if failed
        """
        # Build prompt from history
        history_str = ""
        for h in context["history"]:
            history_str += f"Thought: {h['thought']}\n"
            history_str += f"Action: {h['action']}\n"
            history_str += f"Observation: {h['observation']}\n\n"

        tools_str = ", ".join(self.available_tools)

        prompt = f"""You are solving a problem using step-by-step reasoning and actions.

Available actions: {tools_str}, Finish

Problem: {context['query']}

{history_str}Think about what you know and what action to take next.

Format your response as:
Thought: [your reasoning about what to do next]
Action: [action_name][action_input]

If you have the answer, use Action: Finish[your answer]"""

        try:
            response = await self._call_llm(
                prompt=prompt,
                max_tokens=500,
                temperature=0.3
            )

            # Parse thought and action
            thought_match = re.search(
                r'Thought[:\s]+(.+?)(?=Action:|$)',
                response,
                re.DOTALL | re.IGNORECASE
            )
            action_match = re.search(
                r'Action[:\s]+(\w+)\[(.*?)\]',
                response,
                re.DOTALL | re.IGNORECASE
            )

            if thought_match and action_match:
                return Action(
                    thought=thought_match.group(1).strip(),
                    action_type=action_match.group(1).strip(),
                    action_input=action_match.group(2).strip()
                )
            elif thought_match:
                # Only thought, no action - assume finish
                return Action(
                    thought=thought_match.group(1).strip(),
                    action_type="Finish",
                    action_input=thought_match.group(1).strip()
                )
            else:
                # Fallback: treat entire response as finish
                return Action(
                    thought="Based on the information gathered...",
                    action_type="Finish",
                    action_input=response.strip()[:500]
                )

        except Exception as e:
            self.logger.error("Failed to generate thought/action", error=str(e))
            return None

    async def _execute_action(
        self,
        action: Action,
        context: dict[str, Any]
    ) -> Observation:
        """Execute an action and return observation.

        Args:
            action: Action to execute
            context: Current context

        Returns:
            Observation from the action
        """
        action_type = action.action_type.lower()
        action_input = action.action_input

        # Simulate tool execution (in production, these would call actual tools)
        if action_type == "search":
            return await self._simulate_search(action_input, context)
        elif action_type == "calculate":
            return await self._simulate_calculate(action_input, context)
        elif action_type == "lookup":
            return await self._simulate_lookup(action_input, context)
        elif action_type == "verify":
            return await self._simulate_verify(action_input, context)
        else:
            return Observation(
                content=f"Unknown action type: {action_type}",
                action=action
            )

    async def _simulate_search(
        self,
        query: str,
        context: dict[str, Any]
    ) -> Observation:
        """Simulate a search action.

        In production, this would call an actual search tool.
        For now, we use the LLM to generate plausible results.
        """
        prompt = f"""Simulate a search result for: {query}

Provide a brief, factual response (1-2 sentences)."""

        try:
            result = await self._call_llm(
                prompt=prompt,
                max_tokens=200,
                temperature=0.5
            )
            return Observation(
                content=result.strip(),
                action=Action("search", query, "")
            )
        except Exception as e:
            return Observation(
                content=f"Search failed: {str(e)}",
                action=Action("search", query, "")
            )

    async def _simulate_calculate(
        self,
        expression: str,
        context: dict[str, Any]
    ) -> Observation:
        """Simulate a calculation action."""
        try:
            # Simple evaluation (be careful with eval in production)
            # In production, use a safe math parser
            result = eval(expression, {"__builtins__": {}}, {})
            return Observation(
                content=str(result),
                action=Action("calculate", expression, "")
            )
        except Exception as e:
            return Observation(
                content=f"Calculation error: {str(e)}",
                action=Action("calculate", expression, "")
            )

    async def _simulate_lookup(
        self,
        key: str,
        context: dict[str, Any]
    ) -> Observation:
        """Simulate a lookup action."""
        # Check if key exists in context
        if key in context.get("context", {}):
            return Observation(
                content=str(context["context"][key]),
                action=Action("lookup", key, "")
            )

        # Generate plausible lookup result
        prompt = f"""Provide a brief fact about: {key}

Respond with 1-2 sentences."""

        try:
            result = await self._call_llm(prompt=prompt, max_tokens=150)
            return Observation(
                content=result.strip(),
                action=Action("lookup", key, "")
            )
        except Exception as e:
            return Observation(
                content=f"Lookup failed: {str(e)}",
                action=Action("lookup", key, "")
            )

    async def _simulate_verify(
        self,
        statement: str,
        context: dict[str, Any]
    ) -> Observation:
        """Simulate a verification action."""
        prompt = f"""Verify this statement: {statement}

Is this correct? Respond with "True" or "False" and a brief explanation."""

        try:
            result = await self._call_llm(prompt=prompt, max_tokens=150)
            return Observation(
                content=result.strip(),
                action=Action("verify", statement, "")
            )
        except Exception as e:
            return Observation(
                content=f"Verification failed: {str(e)}",
                action=Action("verify", statement, "")
            )

    async def _extract_final_answer(self, context: dict[str, Any]) -> str:
        """Extract final answer from reasoning history.

        Args:
            context: Reasoning context with history

        Returns:
            Final answer string
        """
        history_str = "\n".join(
            f"Thought: {h['thought']}\nAction: {h['action']}\nObservation: {h['observation']}"
            for h in context["history"]
        )

        prompt = f"""Based on this reasoning history:

{history_str}

Provide a clear, concise final answer to the original question:
{context['query']}

Final Answer:"""

        try:
            result = await self._call_llm(
                prompt=prompt,
                max_tokens=500,
                temperature=0.3
            )
            return result.strip()
        except Exception as e:
            self.logger.error("Failed to extract final answer", error=str(e))
            return "Unable to determine final answer"
