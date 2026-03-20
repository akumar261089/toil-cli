"""PlanningAgent implementation for task decomposition and execution planning.

This agent specializes in:
- Goal decomposition into subtasks
- Dependency analysis
- Resource estimation
- Schedule optimization
- Plan adaptation
"""

from __future__ import annotations

import json
from typing import Any, Optional
from datetime import datetime, timedelta
from enum import Enum, auto

import structlog

from ai_os.agents.base import Agent, AgentConfig, AgentContext, AgentState
from ai_os.skills.registry import SkillInvoker

logger = structlog.get_logger()


class PlanningStrategy(Enum):
    """Planning strategies available."""
    SEQUENTIAL = auto()
    PARALLEL = auto()
    HYBRID = auto()


class PlanningAgent(Agent):
    """Agent for planning tasks and goal decomposition.

    Capabilities:
    - Goal decomposition into subtasks
    - Dependency analysis
    - Resource estimation
    - Schedule optimization
    - Plan adaptation

    State Machine:
    IDLE → RECEIVE_GOAL → DECOMPOSE → ANALYZE_DEPS → ESTIMATE → SCHEDULE → EXECUTE → IDLE
    """

    def __init__(
        self,
        config: AgentConfig,
        context: Optional[AgentContext] = None,
    ):
        """Initialize PlanningAgent.

        Args:
            config: Agent configuration
            context: Optional runtime context
        """
        super().__init__(config, context)
        self._skill_invoker = SkillInvoker()
        self._planning_state: dict[str, Any] = {
            "goal": None,
            "strategy": None,
            "subtasks": [],
            "dependencies": {},
            "estimates": {},
            "schedule": None,
            "plan": None,
        }
        self._log = logger.bind(
            component="planning_agent",
            agent_id=self.agent_id,
            agent_type="planning"
        )

    async def initialize(self) -> None:
        """Initialize the planning agent."""
        self._log.info("planning_agent_initializing")
        await self._skill_invoker.initialize()
        self._log.info("planning_agent_initialized")

    async def execute(self, task: dict[str, Any]) -> dict[str, Any]:
        """Execute a planning task.

        Args:
            task: Task specification containing:
                - goal: The goal to plan for
                - strategy: Planning strategy (sequential, parallel, hybrid)
                - constraints: Planning constraints (time, resources)
                - context: Additional context

        Returns:
            Planning result with decomposed tasks and schedule
        """
        goal = task.get("goal", "")
        strategy_str = task.get("strategy", "hybrid")
        constraints = task.get("constraints", {})
        context = task.get("context", {})

        self._log.info(
            "planning_task_started",
            goal=goal,
            strategy=strategy_str
        )

        try:
            # Parse strategy
            strategy = self._parse_strategy(strategy_str)
            self._planning_state["goal"] = goal
            self._planning_state["strategy"] = strategy.name

            # Step 1: Decompose goal into subtasks
            subtasks = await self._decompose_goal(goal, context)
            self._planning_state["subtasks"] = subtasks

            # Step 2: Analyze dependencies
            dependencies = await self._analyze_dependencies(subtasks)
            self._planning_state["dependencies"] = dependencies

            # Step 3: Estimate resources
            estimates = await self._estimate_resources(subtasks, constraints)
            self._planning_state["estimates"] = estimates

            # Step 4: Create schedule
            schedule = await self._create_schedule(
                subtasks, dependencies, estimates, strategy, constraints
            )
            self._planning_state["schedule"] = schedule

            # Step 5: Generate final plan
            plan = await self._generate_plan(goal, subtasks, schedule, dependencies)
            self._planning_state["plan"] = plan

            self._log.info(
                "planning_task_completed",
                subtasks_count=len(subtasks),
                total_duration=schedule.get("total_duration_minutes", 0)
            )

            return {
                "status": "success",
                "goal": goal,
                "strategy": strategy.name.lower(),
                "plan": plan,
                "subtasks": subtasks,
                "dependencies": dependencies,
                "schedule": schedule,
                "estimates": estimates,
                "metadata": {
                    "subtasks_count": len(subtasks),
                    "critical_path_length": schedule.get("critical_path_length", 0),
                    "parallelizable_tasks": schedule.get("parallel_groups", []),
                    "completed_at": datetime.utcnow().isoformat(),
                }
            }

        except Exception as e:
            self._log.error("planning_task_failed", error=str(e))
            return {
                "status": "error",
                "goal": goal,
                "error": str(e),
                "partial_results": self._planning_state
            }

    def _parse_strategy(self, strategy_str: str) -> PlanningStrategy:
        """Parse strategy string to enum."""
        mapping = {
            "sequential": PlanningStrategy.SEQUENTIAL,
            "parallel": PlanningStrategy.PARALLEL,
            "hybrid": PlanningStrategy.HYBRID,
        }
        return mapping.get(strategy_str.lower(), PlanningStrategy.HYBRID)

    async def _decompose_goal(
        self,
        goal: str,
        context: dict[str, Any]
    ) -> list[dict[str, Any]]:
        """Decompose goal into subtasks.

        Args:
            goal: The goal to decompose
            context: Additional context

        Returns:
            List of subtasks
        """
        self._log.debug("decomposing_goal", goal=goal)

        # Use web search to understand the goal better if needed
        if context.get("research_required", False):
            research_result = await self._skill_invoker.invoke(
                skill_id="web_search",
                parameters={"query": goal, "max_results": 3},
                agent_id=self.agent_id
            )
            context["research"] = research_result.get("results", [])

        # Decompose based on goal type
        subtasks = []

        # Simple heuristic decomposition
        # In production, this would use an LLM for intelligent decomposition
        if "implement" in goal.lower() or "build" in goal.lower():
            subtasks = [
                {"id": "task_1", "name": "Requirements Analysis", "type": "analysis"},
                {"id": "task_2", "name": "Design Architecture", "type": "design"},
                {"id": "task_3", "name": "Implement Core Features", "type": "implementation"},
                {"id": "task_4", "name": "Write Tests", "type": "testing"},
                {"id": "task_5", "name": "Documentation", "type": "documentation"},
            ]
        elif "research" in goal.lower() or "analyze" in goal.lower():
            subtasks = [
                {"id": "task_1", "name": "Literature Review", "type": "research"},
                {"id": "task_2", "name": "Data Collection", "type": "data"},
                {"id": "task_3", "name": "Analysis", "type": "analysis"},
                {"id": "task_4", "name": "Report Writing", "type": "documentation"},
            ]
        else:
            # Generic decomposition
            subtasks = [
                {"id": "task_1", "name": "Understand Requirements", "type": "analysis"},
                {"id": "task_2", "name": "Plan Approach", "type": "planning"},
                {"id": "task_3", "name": "Execute Plan", "type": "execution"},
                {"id": "task_4", "name": "Review Results", "type": "review"},
            ]

        # Add metadata to subtasks
        for i, subtask in enumerate(subtasks):
            subtask["order"] = str(i)
            subtask["status"] = "pending"
            subtask["estimated_duration"] = "30"  # Default 30 minutes

        self._log.debug("goal_decomposed", subtasks_count=len(subtasks))
        return subtasks

    async def _analyze_dependencies(
        self,
        subtasks: list[dict[str, Any]]
    ) -> dict[str, list[str]]:
        """Analyze dependencies between subtasks.

        Args:
            subtasks: List of subtasks

        Returns:
            Dependency mapping (task_id -> list of dependency task_ids)
        """
        self._log.debug("analyzing_dependencies", subtasks_count=len(subtasks))

        dependencies = {}

        # Simple dependency rules based on task types
        task_types = {t["id"]: t["type"] for t in subtasks}

        for task in subtasks:
            task_id = task["id"]
            task_type = task["type"]
            task_deps = []

            # Design depends on Analysis
            if task_type == "design":
                task_deps.extend([t["id"] for t in subtasks if t["type"] == "analysis"])

            # Implementation depends on Design
            if task_type == "implementation":
                task_deps.extend([t["id"] for t in subtasks if t["type"] == "design"])

            # Testing depends on Implementation
            if task_type == "testing":
                task_deps.extend([t["id"] for t in subtasks if t["type"] == "implementation"])

            # Documentation depends on Implementation
            if task_type == "documentation":
                task_deps.extend([t["id"] for t in subtasks if t["type"] == "implementation"])

            # Analysis depends on Data Collection
            if task_type == "analysis":
                task_deps.extend([t["id"] for t in subtasks if t["type"] == "data"])

            # Remove duplicates and self-references
            task_deps = list(set(d for d in task_deps if d != task_id))
            dependencies[task_id] = task_deps

        self._log.debug("dependencies_analyzed", dependencies_count=len(dependencies))
        return dependencies

    async def _estimate_resources(
        self,
        subtasks: list[dict[str, Any]],
        constraints: dict[str, Any]
    ) -> dict[str, dict[str, Any]]:
        """Estimate resources for each subtask.

        Args:
            subtasks: List of subtasks
            constraints: Resource constraints

        Returns:
            Resource estimates per task
        """
        self._log.debug("estimating_resources", subtasks_count=len(subtasks))

        estimates = {}

        # Base estimates by task type (in minutes)
        base_estimates = {
            "analysis": 60,
            "design": 90,
            "implementation": 180,
            "testing": 120,
            "documentation": 60,
            "research": 120,
            "data": 90,
            "execution": 120,
            "review": 45,
            "planning": 30,
        }

        for task in subtasks:
            task_id = task["id"]
            task_type = task["type"]

            base_duration = base_estimates.get(task_type, 60)

            # Apply complexity multiplier
            complexity = constraints.get("complexity", "medium")
            complexity_multipliers = {"low": 0.7, "medium": 1.0, "high": 1.5}
            multiplier = complexity_multipliers.get(complexity, 1.0)

            estimated_duration = int(base_duration * multiplier)

            estimates[task_id] = {
                "duration_minutes": estimated_duration,
                "cpu_percent": 50 if task_type in ["implementation", "data"] else 20,
                "memory_mb": 512 if task_type in ["implementation", "analysis"] else 256,
                "complexity": complexity,
            }

        self._log.debug("resources_estimated", estimates_count=len(estimates))
        return estimates

    async def _create_schedule(
        self,
        subtasks: list[dict[str, Any]],
        dependencies: dict[str, list[str]],
        estimates: dict[str, dict[str, Any]],
        strategy: PlanningStrategy,
        constraints: dict[str, Any]
    ) -> dict[str, Any]:
        """Create execution schedule.

        Args:
            subtasks: List of subtasks
            dependencies: Dependency mapping
            estimates: Resource estimates
            strategy: Planning strategy
            constraints: Scheduling constraints

        Returns:
            Schedule definition
        """
        self._log.debug("creating_schedule", strategy=strategy.name)

        # Build task graph
        task_map = {t["id"]: t for t in subtasks}

        # Calculate earliest start times
        start_times = {}
        end_times = {}

        # Topological sort for scheduling
        scheduled = set()
        schedule_order = []

        while len(scheduled) < len(subtasks):
            # Find tasks with all dependencies satisfied
            ready = []
            for task in subtasks:
                task_id = task["id"]
                if task_id in scheduled:
                    continue
                deps = dependencies.get(task_id, [])
                if all(d in scheduled for d in deps):
                    ready.append(task)

            if not ready:
                # Circular dependency detected
                self._log.error("circular_dependency_detected")
                break

            # Schedule ready tasks
            if strategy == PlanningStrategy.SEQUENTIAL:
                # Schedule one at a time
                ready = [ready[0]]

            current_time = max(end_times.values()) if end_times else 0

            for task in ready:
                task_id = task["id"]
                task_deps = dependencies.get(task_id, [])

                # Calculate start time based on dependencies
                if task_deps:
                    dep_end_times = [end_times.get(d, 0) for d in task_deps]
                    start_times[task_id] = max(dep_end_times)
                else:
                    start_times[task_id] = 0

                # Calculate end time
                duration = estimates.get(task_id, {}).get("duration_minutes", 30)
                end_times[task_id] = start_times[task_id] + duration

                scheduled.add(task_id)
                schedule_order.append(task_id)

        # Calculate critical path
        critical_path = self._calculate_critical_path(subtasks, dependencies, estimates)

        # Create parallel groups for visualization
        parallel_groups = []
        current_group = []
        current_end = 0

        for task_id in schedule_order:
            start = start_times.get(task_id, 0)
            if start >= current_end and current_group:
                parallel_groups.append(current_group)
                current_group = []
            current_group.append(task_id)
            current_end = max(current_end, end_times.get(task_id, 0))

        if current_group:
            parallel_groups.append(current_group)

        schedule = {
            "strategy": strategy.name.lower(),
            "start_times": start_times,
            "end_times": end_times,
            "total_duration_minutes": max(end_times.values()) if end_times else 0,
            "critical_path": critical_path,
            "critical_path_length": sum(
                estimates.get(t, {}).get("duration_minutes", 0) for t in critical_path
            ),
            "parallel_groups": parallel_groups,
            "schedule_order": schedule_order,
        }

        self._log.debug("schedule_created", total_duration=schedule["total_duration_minutes"])
        return schedule

    def _calculate_critical_path(
        self,
        subtasks: list[dict[str, Any]],
        dependencies: dict[str, list[str]],
        estimates: dict[str, dict[str, Any]]
    ) -> list[str]:
        """Calculate critical path through tasks.

        Args:
            subtasks: List of subtasks
            dependencies: Dependency mapping
            estimates: Resource estimates

        Returns:
            Critical path (list of task IDs)
        """
        # Simple critical path calculation
        # Find longest path through dependency graph

        def path_duration(path: list[str]) -> int:
            return sum(estimates.get(t, {}).get("duration_minutes", 0) for t in path)

        def find_paths(task_id: str, visited: set) -> list[list[str]]:
            if task_id in visited:
                return [[]]

            deps = dependencies.get(task_id, [])
            if not deps:
                return [[task_id]]

            paths = []
            new_visited = visited | {task_id}
            for dep in deps:
                for path in find_paths(dep, new_visited):
                    paths.append(path + [task_id])
            return paths

        # Find all paths to final tasks
        all_paths = []
        for task in subtasks:
            task_id = task["id"]
            # Check if this task is a final task (no dependents)
            is_final = not any(task_id in deps for deps in dependencies.values())
            if is_final:
                for path in find_paths(task_id, set()):
                    if path:
                        all_paths.append(path)

        if not all_paths:
            return []

        # Return longest path
        return max(all_paths, key=path_duration)

    async def _generate_plan(
        self,
        goal: str,
        subtasks: list[dict[str, Any]],
        schedule: dict[str, Any],
        dependencies: dict[str, list[str]]
    ) -> dict[str, Any]:
        """Generate final plan document.

        Args:
            goal: The goal
            subtasks: List of subtasks
            schedule: Schedule definition
            dependencies: Dependency mapping

        Returns:
            Plan document
        """
        self._log.debug("generating_plan")

        plan = {
            "title": f"Execution Plan: {goal}",
            "goal": goal,
            "summary": {
                "total_tasks": len(subtasks),
                "total_duration_minutes": schedule["total_duration_minutes"],
                "estimated_completion": self._format_duration(schedule["total_duration_minutes"]),
            },
            "phases": self._group_into_phases(subtasks, schedule),
            "milestones": self._identify_milestones(subtasks, dependencies),
            "risks": self._identify_risks(subtasks, schedule),
            "recommendations": [
                "Monitor critical path tasks closely",
                "Consider parallel execution where possible",
                "Build in buffer time for high-complexity tasks",
            ],
            "created_at": datetime.utcnow().isoformat(),
        }

        return plan

    def _group_into_phases(
        self,
        subtasks: list[dict[str, Any]],
        schedule: dict[str, Any]
    ) -> list[dict[str, Any]]:
        """Group tasks into phases."""
        phases = []

        # Group by parallel execution groups
        for i, group in enumerate(schedule.get("parallel_groups", [])):
            group_tasks = [t for t in subtasks if t["id"] in group]
            phase_duration = sum(
                schedule["end_times"].get(t["id"], 0) - schedule["start_times"].get(t["id"], 0)
                for t in group_tasks
            )

            phases.append({
                "phase_number": i + 1,
                "name": f"Phase {i + 1}: {self._get_phase_name(group_tasks)}",
                "tasks": [t["name"] for t in group_tasks],
                "duration_minutes": phase_duration,
            })

        return phases

    def _get_phase_name(self, tasks: list[dict[str, Any]]) -> str:
        """Generate phase name from tasks."""
        if not tasks:
            return "Execution"

        types = [t.get("type", "task") for t in tasks]

        if "analysis" in types:
            return "Analysis & Planning"
        elif "implementation" in types:
            return "Implementation"
        elif "testing" in types:
            return "Testing & Validation"
        elif "documentation" in types:
            return "Documentation"
        else:
            return "Execution"

    def _identify_milestones(
        self,
        subtasks: list[dict[str, Any]],
        dependencies: dict[str, list[str]]
    ) -> list[dict[str, Any]]:
        """Identify key milestones."""
        milestones = []

        # Find tasks with many dependents (key milestones)
        dependent_counts = {}
        for task_id, deps in dependencies.items():
            for dep in deps:
                dependent_counts[dep] = dependent_counts.get(dep, 0) + 1

        # Tasks with 2+ dependents are milestones
        for task_id, count in dependent_counts.items():
            if count >= 2:
                task = next((t for t in subtasks if t["id"] == task_id), None)
                if task:
                    milestones.append({
                        "name": task["name"],
                        "description": f"Key milestone with {count} dependent tasks",
                        "type": "dependency_milestone",
                    })

        return milestones

    def _identify_risks(
        self,
        subtasks: list[dict[str, Any]],
        schedule: dict[str, Any]
    ) -> list[dict[str, Any]]:
        """Identify potential risks."""
        risks = []

        # Long tasks are risks
        for task_id, end_time in schedule.get("end_times", {}).items():
            start_time = schedule.get("start_times", {}).get(task_id, 0)
            duration = end_time - start_time

            if duration > 120:  # > 2 hours
                task = next((t for t in subtasks if t["id"] == task_id), None)
                if task:
                    risks.append({
                        "type": "duration",
                        "description": f"Long task: {task['name']} ({duration} min)",
                        "mitigation": "Consider breaking into smaller tasks",
                        "severity": "medium",
                    })

        # Critical path risks
        critical_path = schedule.get("critical_path", [])
        if len(critical_path) > 5:
            risks.append({
                "type": "critical_path",
                "description": f"Long critical path ({len(critical_path)} tasks)",
                "mitigation": "Look for opportunities to parallelize",
                "severity": "high",
            })

        return risks

    def _format_duration(self, minutes: int) -> str:
        """Format duration in human-readable form."""
        hours = minutes // 60
        mins = minutes % 60

        if hours > 0:
            return f"{hours}h {mins}m"
        return f"{mins}m"

    async def cleanup(self) -> None:
        """Clean up agent resources."""
        self._log.info("planning_agent_cleaning_up")
        await self._skill_invoker.cleanup()
        self._planning_state.clear()
        self._log.info("planning_agent_cleaned_up")

    def to_dict(self) -> dict[str, Any]:
        """Convert agent to dictionary representation."""
        base_dict = super().to_dict()
        base_dict["planning_state"] = self._planning_state
        return base_dict
