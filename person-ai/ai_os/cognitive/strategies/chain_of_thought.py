"""Chain of Thought (CoT) reasoning strategy.

Implements linear step-by-step reasoning where the model breaks down
a problem into sequential steps, each building on the previous.
"""

import re
from typing import AsyncIterator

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


class ChainOfThoughtStrategy(ReasoningStrategy):
    """Chain of Thought reasoning strategy.

    Generates a linear sequence of reasoning steps, where each step
    builds upon the previous one to reach a conclusion.

    Example:
        Step 1: Understand the problem...
        Step 2: Identify key components...
        Step 3: Analyze relationships...
        Step 4: Formulate solution...
        Conclusion: The answer is...
    """

    def __init__(self, model_router: ModelRouter):
        """Initialize CoT strategy.

        Args:
            model_router: Model router for LLM calls
        """
        super().__init__(model_router)
        self.logger = logger.bind(strategy="chain_of_thought")

    @property
    def strategy_type(self) -> str:
        """Return the strategy type."""
        return "chain_of_thought"

    async def execute(self, request: ReasoningRequest) -> ReasoningTrace:
        """Execute Chain of Thought reasoning.

        Args:
            request: Reasoning request with query and parameters

        Returns:
            Complete reasoning trace with all steps
        """
        trace = self._create_trace(request)
        self.logger.info(
            "Starting CoT reasoning",
            query=request.query[:100],
            max_steps=request.max_steps
        )

        # Build the CoT prompt
        system_prompt = self._get_system_prompt()
        prompt = self._build_prompt(request)

        try:
            # Generate the reasoning chain
            response = await self._call_llm(
                prompt=prompt,
                system_prompt=system_prompt,
                max_tokens=min(2048, request.max_steps * 200),
                temperature=0.3  # Lower temperature for more focused reasoning
            )

            # Parse the response into steps
            steps = self._parse_steps(response, request.max_steps)

            # Add steps to trace
            for i, step_content in enumerate(steps, 1):
                # Determine thought type based on content
                thought_type = self._classify_thought(step_content, i, len(steps))

                # Extract confidence if present
                confidence = self._extract_confidence(step_content)

                step = ThoughtStep(
                    step_number=i,
                    thought_type=thought_type,
                    content=step_content,
                    confidence=confidence,
                    metadata={"raw": step_content}
                )
                trace.add_step(step)

            # Extract final answer
            final_answer = self._extract_final_answer(response, steps)
            final_confidence = self._calculate_final_confidence(trace.steps)

            trace.complete(final_answer, final_confidence)

            self.logger.info(
                "CoT reasoning complete",
                steps=len(trace.steps),
                final_confidence=final_confidence
            )

        except Exception as e:
            self.logger.error("CoT reasoning failed", error=str(e))
            # Add error as final step
            trace.add_step(ThoughtStep(
                step_number=len(trace.steps) + 1,
                thought_type=ThoughtType.CONCLUSION,
                content=f"Error during reasoning: {str(e)}",
                confidence=0.0,
                metadata={"error": str(e)}
            ))
            trace.complete("Error: Reasoning failed", 0.0)

        return trace

    async def execute_stream(
        self,
        request: ReasoningRequest
    ) -> AsyncIterator[ThoughtStep]:
        """Execute CoT with streaming of steps.

        Args:
            request: Reasoning request

        Yields:
            ThoughtStep as they are generated
        """
        trace = await self.execute(request)
        for step in trace.steps:
            yield step

    def _get_system_prompt(self) -> str:
        """Get the system prompt for CoT reasoning."""
        return """You are a careful reasoning assistant. Break down problems into clear, logical steps.

Follow these guidelines:
1. Think step by step, explaining your reasoning clearly
2. Number your steps (Step 1, Step 2, etc.)
3. Each step should build on previous steps
4. Include your confidence level [0.0-1.0] after key steps
5. End with a clear conclusion labeled "Conclusion:"

Be thorough but concise."""

    def _build_prompt(self, request: ReasoningRequest) -> str:
        """Build the CoT prompt from the request."""
        context_str = ""
        if request.context:
            context_str = "\nContext:\n" + "\n".join(
                f"- {k}: {v}" for k, v in request.context.items()
            )

        prompt = f"""Please solve the following problem using step-by-step reasoning:

Problem: {request.query}{context_str}

Provide your reasoning in numbered steps, then give your final answer.

Step 1:"""

        return prompt

    def _parse_steps(self, response: str, max_steps: int) -> list[str]:
        """Parse the response into individual steps.

        Args:
            response: Raw LLM response
            max_steps: Maximum number of steps to extract

        Returns:
            List of step content strings
        """
        steps = []

        # Try to match numbered steps
        step_pattern = r'(?:Step\s+)?(\d+)[:.)\s]+(.+?)(?=(?:Step\s+)?\d+[:.)\s]+|Conclusion:|$)'
        matches = re.findall(step_pattern, response, re.DOTALL | re.IGNORECASE)

        if matches:
            for _, content in matches[:max_steps]:
                # Clean up the content
                content = content.strip()
                if content:
                    steps.append(content)
        else:
            # Fallback: split by newlines or sentences
            lines = [l.strip() for l in response.split('\n') if l.strip()]

            # Group lines into steps
            current_step = []
            for line in lines:
                if line.lower().startswith('conclusion:'):
                    break
                if len(current_step) >= 2 and (line[0].isdigit() or line.lower().startswith('step')):
                    steps.append(' '.join(current_step))
                    current_step = []
                current_step.append(line)

            if current_step and len(steps) < max_steps:
                steps.append(' '.join(current_step))

        # Ensure at least one step
        if not steps and response.strip():
            steps = [response.strip()[:500]]

        return steps[:max_steps]

    def _classify_thought(self, content: str, step_num: int, total_steps: int) -> ThoughtType:
        """Classify the type of thought based on content.

        Args:
            content: Step content
            step_num: Current step number
            total_steps: Total number of steps

        Returns:
            ThoughtType classification
        """
        content_lower = content.lower()

        # Check for action indicators
        if any(word in content_lower for word in ['execute', 'run', 'call', 'use tool', 'action:']):
            return ThoughtType.ACTION

        # Check for observation indicators
        if any(word in content_lower for word in ['observe', 'result', 'output', 'returned']):
            return ThoughtType.OBSERVATION

        # Last step is usually conclusion
        if step_num >= total_steps:
            return ThoughtType.CONCLUSION

        # Default to reasoning
        return ThoughtType.REASONING

    def _extract_final_answer(self, response: str, steps: list[str]) -> str:
        """Extract the final answer from the response.

        Args:
            response: Raw LLM response
            steps: Parsed steps

        Returns:
            Final answer string
        """
        # Look for explicit conclusion
        conclusion_match = re.search(
            r'Conclusion[:\s]+(.+?)(?:\n\n|$)',
            response,
            re.DOTALL | re.IGNORECASE
        )
        if conclusion_match:
            return conclusion_match.group(1).strip()

        # Look for "Final Answer" or similar
        final_match = re.search(
            r'(?:Final Answer|Answer|Therefore)[:\s]+(.+?)(?:\n\n|$)',
            response,
            re.DOTALL | re.IGNORECASE
        )
        if final_match:
            return final_match.group(1).strip()

        # Fallback: use last step or last part of response
        if steps:
            return steps[-1][:500]

        return response.strip()[:500]

    def _calculate_final_confidence(self, steps: list[ThoughtStep]) -> float:
        """Calculate overall confidence from steps.

        Args:
            steps: List of thought steps

        Returns:
            Average confidence score
        """
        if not steps:
            return 0.5

        confidences = [s.confidence for s in steps if s.confidence > 0]
        if not confidences:
            return 0.5

        # Weight later steps more heavily
        weights = [i + 1 for i in range(len(confidences))]
        weighted_sum = sum(c * w for c, w in zip(confidences, weights))
        total_weight = sum(weights)

        return min(max(weighted_sum / total_weight, 0.0), 1.0)
