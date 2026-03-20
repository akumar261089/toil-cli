"""Task Decomposer for AI OS Phase 2.

Decomposes goals into executable tasks using LLM-based decomposition
with ReAct refinement loop and Pydantic v2 validation.
"""

import json
import re
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Optional

import structlog
from pydantic import BaseModel, Field, ValidationError

from ai_os.cognitive.reasoning_engine import ReasoningEngine, ReasoningRequest
from ai_os.models.router import ModelRouter, GenerationRequest

logger = structlog.get_logger()


class TaskStatus(Enum):
    """Status of a task."""
    PENDING = "pending"
    READY = "ready"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    BLOCKED = "blocked"


class DependencyType(Enum):
    """Type of task dependency."""
    HARD = "hard"  # Must complete successfully
    SOFT = "soft"  # Completion preferred but not required


@dataclass
class Task:
    """Atomic unit of work.

    Attributes:
        id: Unique task identifier
        goal_id: Parent goal ID
        description: Task description
        input_schema: JSON Schema for inputs
        output_schema: JSON Schema for outputs
        tool_hints: Suggested tools
        agent_type: Agent specialization
        estimated_duration: Estimated duration in seconds
        status: Current status
        retry_count: Number of retries
        dependencies: List of task IDs this task depends on
        created_at: Creation timestamp
    """
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    goal_id: str = ""
    description: str = ""
    input_schema: dict[str, Any] = field(default_factory=dict)
    output_schema: dict[str, Any] = field(default_factory=dict)
    tool_hints: list[str] = field(default_factory=list)
    agent_type: Optional[str] = None
    estimated_duration: int = 60
    status: TaskStatus = TaskStatus.PENDING
    retry_count: int = 0
    dependencies: list[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "goal_id": self.goal_id,
            "description": self.description,
            "input_schema": self.input_schema,
            "output_schema": self.output_schema,
            "tool_hints": self.tool_hints,
            "agent_type": self.agent_type,
            "estimated_duration": self.estimated_duration,
            "status": self.status.value,
            "retry_count": self.retry_count,
            "dependencies": self.dependencies,
            "created_at": self.created_at.isoformat()
        }


@dataclass
class Dependency:
    """Task dependency relationship.

    Attributes:
        from_task_id: Dependent task ID
        to_task_id: Prerequisite task ID
        dependency_type: Type of dependency
    """
    from_task_id: str
    to_task_id: str
    dependency_type: DependencyType = DependencyType.HARD


class TaskDecompositionOutput(BaseModel):
    """Structured output for task decomposition.

    Pydantic v2 model for validating LLM decomposition output.
    """
    tasks: list[dict[str, Any]] = Field(
        ...,
        description="List of tasks to accomplish the goal",
        min_length=1
    )
    reasoning: str = Field(
        ...,
        description="Explanation of the decomposition approach"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "tasks": [
                    {
                        "description": "Research stock data APIs",
                        "tool_hints": ["web_search"],
                        "estimated_duration": 120,
                        "dependencies": []
                    }
                ],
                "reasoning": "Breaking down into research, design, and implementation phases"
            }
        }


class TaskDecomposer:
    """Decomposes goals into executable tasks.

    Uses LLM-based decomposition with ReAct refinement loop to break
    down complex goals into atomic, executable tasks with proper
    dependencies and schemas.

    Attributes:
        model_router: Model router for LLM calls
        reasoning_engine: Reasoning engine for analysis
        max_iterations: Maximum refinement iterations
    """

    def __init__(
        self,
        model_router: ModelRouter,
        reasoning_engine: Optional[ReasoningEngine] = None,
        max_iterations: int = 3
    ):
        """Initialize task decomposer.

        Args:
            model_router: Model router for LLM calls
            reasoning_engine: Optional reasoning engine
            max_iterations: Maximum refinement iterations
        """
        self.model_router = model_router
        self.reasoning_engine = reasoning_engine
        self.max_iterations = max_iterations
        self.logger = logger.bind(component="task_decomposer")

    async def decompose(
        self,
        goal_id: str,
        description: str,
        context: Optional[dict[str, Any]] = None
    ) -> tuple[list[Task], list[Dependency]]:
        """Decompose a goal into tasks.

        Uses ReAct refinement loop to iteratively improve decomposition
        until tasks are valid and complete.

        Args:
            goal_id: Goal identifier
            description: Goal description
            context: Additional context

        Returns:
            Tuple of (tasks, dependencies)
        """
        self.logger.info(
            "Starting task decomposition",
            goal_id=goal_id,
            description=description[:100]
        )

        iteration = 0
        best_tasks: list[Task] = []
        best_deps: list[Dependency] = []
        best_score = 0.0

        while iteration < self.max_iterations:
            iteration += 1
            self.logger.debug(f"Decomposition iteration {iteration}")

            # Generate decomposition
            tasks, deps = await self._generate_decomposition(
                goal_id, description, context, iteration
            )

            # Validate decomposition
            score = self._validate_decomposition(tasks, deps, description)

            self.logger.debug(
                f"Iteration {iteration} score: {score}",
                task_count=len(tasks)
            )

            if score > best_score:
                best_tasks = tasks
                best_deps = deps
                best_score = score

            # Check if good enough
            if score >= 0.8 and len(tasks) >= 4:
                self.logger.info(
                    "Decomposition satisfactory",
                    score=score,
                    tasks=len(tasks)
                )
                break

            # Refine if not good enough
            if iteration < self.max_iterations:
                context = context or {}
                context["previous_attempt"] = {
                    "tasks": [t.to_dict() for t in tasks],
                    "score": score,
                    "feedback": self._generate_feedback(tasks, score)
                }

        self.logger.info(
            "Task decomposition complete",
            tasks=len(best_tasks),
            dependencies=len(best_deps),
            final_score=best_score
        )

        return best_tasks, best_deps

    async def _generate_decomposition(
        self,
        goal_id: str,
        description: str,
        context: Optional[dict[str, Any]],
        iteration: int
    ) -> tuple[list[Task], list[Dependency]]:
        """Generate a task decomposition.

        Args:
            goal_id: Goal identifier
            description: Goal description
            context: Additional context
            iteration: Current iteration number

        Returns:
            Tuple of (tasks, dependencies)
        """
        # Build prompt
        prompt = self._build_decomposition_prompt(
            description, context, iteration
        )

        try:
            # Call LLM
            request = GenerationRequest(
                messages=[{"role": "user", "content": prompt}],
                system_prompt=self._get_system_prompt(),
                max_tokens=2000,
                temperature=0.4
            )

            response = await self.model_router.generate(request)
            content = response.content

            # Parse structured output
            tasks, deps = self._parse_decomposition(content, goal_id)

            return tasks, deps

        except Exception as e:
            self.logger.error("Decomposition generation failed", error=str(e))
            return [], []

    def _build_decomposition_prompt(
        self,
        description: str,
        context: Optional[dict[str, Any]],
        iteration: int
    ) -> str:
        """Build the decomposition prompt."""
        prompt = f"""Decompose the following goal into executable tasks:

Goal: {description}

"""

        # Add feedback from previous iteration
        if context and "previous_attempt" in context:
            prev = context["previous_attempt"]
            prompt += f"""
Previous attempt (score: {prev['score']:.2f}):
{json.dumps(prev['tasks'], indent=2)}

Feedback: {prev['feedback']}

Please improve the decomposition."""

        prompt += """

Provide your response as JSON with this structure:
{
    "tasks": [
        {
            "description": "Clear task description",
            "tool_hints": ["suggested_tool"],
            "estimated_duration": 120,
            "dependencies": [],
            "input_schema": {},
            "output_schema": {}
        }
    ],
    "reasoning": "Explanation of decomposition approach"
}

Guidelines:
- Break complex goals into 4-10 atomic tasks
- Each task should be independently executable
- Include estimated duration in seconds
- Specify dependencies as task indices (0-based)
- Suggest appropriate tools for each task"""

        return prompt

    def _get_system_prompt(self) -> str:
        """Get system prompt for decomposition."""
        return """You are a task decomposition expert. Break down complex goals into clear,
executable tasks with proper dependencies. Be thorough but practical."""

    def _parse_decomposition(
        self,
        content: str,
        goal_id: str
    ) -> tuple[list[Task], list[Dependency]]:
        """Parse LLM output into tasks and dependencies.

        Args:
            content: LLM response content
            goal_id: Goal identifier

        Returns:
            Tuple of (tasks, dependencies)
        """
        tasks: list[Task] = []
        deps: list[Dependency] = []

        try:
            # Extract JSON from response
            json_match = re.search(r'\{.*\}', content, re.DOTALL)
            if not json_match:
                self.logger.warning("No JSON found in response")
                return [], []

            data = json.loads(json_match.group())

            # Validate with Pydantic
            try:
                validated = TaskDecompositionOutput(**data)
            except ValidationError as e:
                self.logger.warning(f"Validation error: {e}")
                # Try to use data anyway
                validated = data

            # Create tasks
            task_list = validated.get("tasks", []) if isinstance(validated, dict) else validated.tasks

            for i, task_data in enumerate(task_list):
                task = Task(
                    goal_id=goal_id,
                    description=task_data.get("description", f"Task {i+1}"),
                    input_schema=task_data.get("input_schema", {}),
                    output_schema=task_data.get("output_schema", {}),
                    tool_hints=task_data.get("tool_hints", []),
                    agent_type=task_data.get("agent_type"),
                    estimated_duration=task_data.get("estimated_duration", 60),
                    dependencies=[]
                )
                tasks.append(task)

            # Create dependencies
            for i, task_data in enumerate(task_list):
                dep_indices = task_data.get("dependencies", [])
                for dep_idx in dep_indices:
                    if 0 <= dep_idx < len(tasks):
                        deps.append(Dependency(
                            from_task_id=tasks[i].id,
                            to_task_id=tasks[dep_idx].id,
                            dependency_type=DependencyType.HARD
                        ))
                        tasks[i].dependencies.append(tasks[dep_idx].id)

        except json.JSONDecodeError as e:
            self.logger.error(f"JSON parse error: {e}")
        except Exception as e:
            self.logger.error(f"Parse error: {e}")

        return tasks, deps

    def _validate_decomposition(
        self,
        tasks: list[Task],
        deps: list[Dependency],
        goal_description: str
    ) -> float:
        """Validate decomposition and return quality score.

        Args:
            tasks: List of tasks
            deps: List of dependencies
            goal_description: Original goal description

        Returns:
            Quality score 0.0-1.0
        """
        if not tasks:
            return 0.0

        score = 0.0
        checks = 0

        # Check minimum task count (4+ for complex goals)
        checks += 1
        if len(tasks) >= 4:
            score += 0.2
        elif len(tasks) >= 2:
            score += 0.1

        # Check for reasonable task descriptions
        checks += 1
        good_descriptions = sum(
            1 for t in tasks
            if len(t.description) > 10 and ' ' in t.description
        )
        score += 0.2 * (good_descriptions / len(tasks))

        # Check for tool hints
        checks += 1
        tasks_with_tools = sum(1 for t in tasks if t.tool_hints)
        score += 0.2 * (tasks_with_tools / len(tasks))

        # Check for estimated durations
        checks += 1
        tasks_with_duration = sum(
            1 for t in tasks
            if t.estimated_duration > 0
        )
        score += 0.2 * (tasks_with_duration / len(tasks))

        # Check for dependencies (not all tasks should be independent)
        checks += 1
        if len(deps) > 0:
            score += 0.2

        # Check for cycles (basic)
        checks += 1
        if not self._has_cycle(tasks, deps):
            score += 0.2

        return score / checks if checks > 0 else 0.0

    def _has_cycle(self, tasks: list[Task], deps: list[Dependency]) -> bool:
        """Check if dependency graph has cycles.

        Args:
            tasks: List of tasks
            deps: List of dependencies

        Returns:
            True if cycle detected
        """
        # Build adjacency list
        graph: dict[str, set[str]] = {t.id: set() for t in tasks}
        for dep in deps:
            graph[dep.from_task_id].add(dep.to_task_id)

        # DFS cycle detection
        visited: set[str] = set()
        rec_stack: set[str] = set()

        def has_cycle_util(node: str) -> bool:
            visited.add(node)
            rec_stack.add(node)

            for neighbor in graph.get(node, []):
                if neighbor not in visited:
                    if has_cycle_util(neighbor):
                        return True
                elif neighbor in rec_stack:
                    return True

            rec_stack.remove(node)
            return False

        for task in tasks:
            if task.id not in visited:
                if has_cycle_util(task.id):
                    return True

        return False

    def _generate_feedback(self, tasks: list[Task], score: float) -> str:
        """Generate feedback for refinement.

        Args:
            tasks: Current tasks
            score: Current score

        Returns:
            Feedback string
        """
        feedback = []

        if len(tasks) < 4:
            feedback.append(f"Need more tasks (have {len(tasks)}, need at least 4)")

        tasks_without_tools = sum(1 for t in tasks if not t.tool_hints)
        if tasks_without_tools > len(tasks) / 2:
            feedback.append("More tasks should have tool hints")

        if score < 0.5:
            feedback.append("Overall decomposition needs improvement")

        return "; ".join(feedback) if feedback else "Good, but can be improved"

    async def refine_decomposition(
        self,
        tasks: list[Task],
        feedback: str
    ) -> list[Task]:
        """Refine an existing decomposition based on feedback.

        Args:
            tasks: Current tasks
            feedback: User feedback

        Returns:
            Refined tasks
        """
        # Build context with current tasks and feedback
        context = {
            "previous_attempt": {
                "tasks": [t.to_dict() for t in tasks],
                "feedback": feedback
            }
        }

        # Re-decompose
        if tasks:
            goal_id = tasks[0].goal_id
            # Get goal description from first task
            description = f"Refine: {tasks[0].description}"
            new_tasks, _ = await self.decompose(goal_id, description, context)
            return new_tasks

        return tasks
