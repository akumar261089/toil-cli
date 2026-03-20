"""Dependency Resolver for AI OS Phase 2.

Manages task dependency graphs with NetworkX integration,
cycle detection, and critical path computation.
"""

import json
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Optional

import networkx as nx
import structlog

from ai_os.planning.task_decomposer import Task, Dependency, DependencyType

logger = structlog.get_logger()


@dataclass
class TaskGraph:
    """Complete task graph for a goal.

    Attributes:
        goal_id: Parent goal ID
        nodes: List of tasks
        edges: List of dependencies
        critical_path: Task IDs on critical path
        estimated_total_duration: Estimated duration in seconds
        created_at: Creation timestamp
    """
    goal_id: str
    nodes: list[Task] = field(default_factory=list)
    edges: list[Dependency] = field(default_factory=list)
    critical_path: list[str] = field(default_factory=list)
    estimated_total_duration: int = 0
    created_at: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "goal_id": self.goal_id,
            "nodes": [n.to_dict() for n in self.nodes],
            "edges": [
                {
                    "from_task_id": e.from_task_id,
                    "to_task_id": e.to_task_id,
                    "dependency_type": e.dependency_type.value
                }
                for e in self.edges
            ],
            "critical_path": self.critical_path,
            "estimated_total_duration": self.estimated_total_duration,
            "created_at": self.created_at.isoformat()
        }


class DependencyResolver:
    """Resolver for task dependencies.

    Manages task graphs using NetworkX, providing cycle detection,
    topological sorting, and critical path computation.

    Attributes:
        db_pool: PostgreSQL connection pool
    """

    def __init__(self, db_pool: Optional[Any] = None):
        """Initialize dependency resolver.

        Args:
            db_pool: PostgreSQL asyncpg pool
        """
        self.db_pool = db_pool
        self.logger = logger.bind(component="dependency_resolver")

    def build_graph(
        self,
        goal_id: str,
        tasks: list[Task],
        dependencies: list[Dependency]
    ) -> TaskGraph:
        """Build a task graph.

        Args:
            goal_id: Goal identifier
            tasks: List of tasks
            dependencies: List of dependencies

        Returns:
            TaskGraph instance
        """
        graph = TaskGraph(
            goal_id=goal_id,
            nodes=tasks.copy(),
            edges=dependencies.copy()
        )

        # Compute critical path
        graph.critical_path = self._compute_critical_path(graph)

        # Compute total duration
        graph.estimated_total_duration = self._compute_total_duration(graph)

        self.logger.info(
            "Task graph built",
            goal_id=goal_id,
            nodes=len(tasks),
            edges=len(dependencies),
            critical_path_length=len(graph.critical_path)
        )

        return graph

    def detect_cycles(self, graph: TaskGraph) -> Optional[list[str]]:
        """Detect cycles in the task graph.

        Uses NetworkX find_cycle() for efficient cycle detection.

        Args:
            graph: Task graph to check

        Returns:
            List of task IDs forming a cycle, or None if acyclic
        """
        nx_graph = self._to_networkx(graph)

        try:
            cycle = nx.find_cycle(nx_graph)
            cycle_nodes = [edge[0] for edge in cycle] + [cycle[-1][1]]
            self.logger.warning(
                "Cycle detected in task graph",
                goal_id=graph.goal_id,
                cycle=cycle_nodes
            )
            return cycle_nodes
        except nx.NetworkXNoCycle:
            return None

    def validate_graph(self, graph: TaskGraph) -> tuple[bool, list[str]]:
        """Validate task graph.

        Checks for:
        - Cycles
        - Orphaned tasks
        - Invalid dependencies

        Args:
            graph: Task graph to validate

        Returns:
            Tuple of (is_valid, list of error messages)
        """
        errors = []

        # Check for cycles
        cycle = self.detect_cycles(graph)
        if cycle:
            errors.append(f"Cycle detected: {' -> '.join(cycle)}")

        # Check all dependencies reference valid tasks
        task_ids = {t.id for t in graph.nodes}
        for dep in graph.edges:
            if dep.from_task_id not in task_ids:
                errors.append(f"Dependency from non-existent task: {dep.from_task_id}")
            if dep.to_task_id not in task_ids:
                errors.append(f"Dependency to non-existent task: {dep.to_task_id}")

        # Check for orphaned tasks (no deps and no dependents)
        has_deps = set()
        has_dependents = set()
        for dep in graph.edges:
            has_deps.add(dep.from_task_id)
            has_dependents.add(dep.to_task_id)

        for task in graph.nodes:
            if task.id not in has_deps and task.id not in has_dependents:
                if len(graph.nodes) > 1:
                    self.logger.debug(f"Task {task.id} is orphaned (no dependencies)")

        return len(errors) == 0, errors

    def get_execution_order(self, graph: TaskGraph) -> list[list[str]]:
        """Get tasks in execution order (level-order).

        Returns tasks grouped by dependency level, where each level
        can be executed in parallel.

        Args:
            graph: Task graph

        Returns:
            List of task ID batches
        """
        nx_graph = self._to_networkx(graph)

        if not nx_graph.nodes():
            return []

        # Use topological generations (level-order)
        try:
            generations = list(nx.topological_generations(nx_graph))
            return [list(gen) for gen in generations]
        except nx.NetworkXError as e:
            self.logger.error(f"Failed to get execution order: {e}")
            return []

    def get_ready_tasks(self, graph: TaskGraph) -> list[str]:
        """Get tasks that are ready to execute.

        Tasks with no incomplete dependencies.

        Args:
            graph: Task graph

        Returns:
            List of ready task IDs
        """
        nx_graph = self._to_networkx(graph)
        ready = []

        for task in graph.nodes:
            # Check if all dependencies are satisfied
            deps_satisfied = True
            for dep in graph.edges:
                if dep.from_task_id == task.id:
                    # This task depends on dep.to_task_id
                    # In a real implementation, check task status
                    pass

            # For now, tasks with no incoming edges are ready
            if nx_graph.in_degree(task.id) == 0:
                ready.append(task.id)

        return ready

    def get_dependents(self, graph: TaskGraph, task_id: str) -> list[str]:
        """Get tasks that depend on a given task.

        Args:
            graph: Task graph
            task_id: Task identifier

        Returns:
            List of dependent task IDs
        """
        dependents = []
        for dep in graph.edges:
            if dep.to_task_id == task_id:
                dependents.append(dep.from_task_id)
        return dependents

    def get_dependencies(self, graph: TaskGraph, task_id: str) -> list[str]:
        """Get tasks that a given task depends on.

        Args:
            graph: Task graph
            task_id: Task identifier

        Returns:
            List of dependency task IDs
        """
        deps = []
        for dep in graph.edges:
            if dep.from_task_id == task_id:
                deps.append(dep.to_task_id)
        return deps

    def _compute_critical_path(self, graph: TaskGraph) -> list[str]:
        """Compute the critical path through the graph.

        The critical path is the longest path in terms of estimated duration.

        Args:
            graph: Task graph

        Returns:
            List of task IDs on critical path
        """
        if not graph.nodes:
            return []

        nx_graph = self._to_networkx(graph, weighted=True)

        try:
            # Find longest path (critical path)
            # NetworkX doesn't have built-in longest path for DAGs,
            # so we negate weights and find shortest

            # First, find all source nodes
            sources = [n for n in nx_graph.nodes() if nx_graph.in_degree(n) == 0]

            # Find all sink nodes
            sinks = [n for n in nx_graph.nodes() if nx_graph.out_degree(n) == 0]

            if not sources or not sinks:
                return []

            # Find longest path from any source to any sink
            longest_path = []
            longest_duration = 0

            for source in sources:
                for sink in sinks:
                    try:
                        path = nx.shortest_path(
                            nx_graph, source, sink, weight="weight"
                        )
                        duration = self._path_duration(graph, path)
                        if duration > longest_duration:
                            longest_duration = duration
                            longest_path = path
                    except nx.NetworkXNoPath:
                        continue

            return longest_path

        except Exception as e:
            self.logger.error(f"Failed to compute critical path: {e}")
            return []

    def _compute_total_duration(self, graph: TaskGraph) -> int:
        """Compute total estimated duration.

        This is the sum of durations on the critical path.

        Args:
            graph: Task graph

        Returns:
            Total duration in seconds
        """
        if not graph.critical_path:
            return sum(t.estimated_duration for t in graph.nodes)

        duration = 0
        task_map = {t.id: t for t in graph.nodes}
        for task_id in graph.critical_path:
            if task_id in task_map:
                duration += task_map[task_id].estimated_duration

        return duration

    def _path_duration(self, graph: TaskGraph, path: list[str]) -> int:
        """Calculate duration of a path.

        Args:
            graph: Task graph
            path: List of task IDs

        Returns:
            Total duration
        """
        task_map = {t.id: t for t in graph.nodes}
        return sum(
            task_map[tid].estimated_duration
            for tid in path
            if tid in task_map
        )

    def _to_networkx(
        self,
        graph: TaskGraph,
        weighted: bool = False
    ) -> nx.DiGraph:
        """Convert TaskGraph to NetworkX DiGraph.

        Args:
            graph: Task graph
            weighted: Whether to add edge weights

        Returns:
            NetworkX DiGraph
        """
        nx_graph = nx.DiGraph()

        # Add nodes
        for task in graph.nodes:
            nx_graph.add_node(task.id, task=task)

        # Add edges
        task_map = {t.id: t for t in graph.nodes}
        for dep in graph.edges:
            if weighted:
                # Weight by duration of dependent task
                duration = task_map.get(dep.from_task_id, Task()).estimated_duration
                weight = -duration  # Negative for longest path
                nx_graph.add_edge(
                    dep.to_task_id,
                    dep.from_task_id,
                    weight=weight,
                    dependency=dep
                )
            else:
                nx_graph.add_edge(
                    dep.to_task_id,
                    dep.from_task_id,
                    dependency=dep
                )

        return nx_graph

    async def persist_graph(self, graph: TaskGraph) -> bool:
        """Persist task graph to database.

        Args:
            graph: Task graph to persist

        Returns:
            True if successful
        """
        if not self.db_pool:
            return False

        try:
            async with self.db_pool.acquire() as conn:
                # Serialize NetworkX graph
                nx_graph = self._to_networkx(graph)
                graph_data = nx.node_link_data(nx_graph)

                await conn.execute(
                    """
                    INSERT INTO task_graphs (
                        id, goal_id, graph_data, critical_path,
                        estimated_duration, created_at, updated_at
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7)
                    ON CONFLICT (goal_id) DO UPDATE SET
                        graph_data = EXCLUDED.graph_data,
                        critical_path = EXCLUDED.critical_path,
                        estimated_duration = EXCLUDED.estimated_duration,
                        updated_at = EXCLUDED.updated_at
                    """,
                    str(uuid.uuid4()),
                    graph.goal_id,
                    json.dumps(graph_data),
                    graph.critical_path,
                    graph.estimated_total_duration,
                    graph.created_at,
                    datetime.utcnow()
                )

            self.logger.info(f"Graph persisted for goal {graph.goal_id}")
            return True

        except Exception as e:
            self.logger.error(f"Failed to persist graph: {e}")
            return False

    async def load_graph(self, goal_id: str) -> Optional[TaskGraph]:
        """Load task graph from database.

        Args:
            goal_id: Goal identifier

        Returns:
            TaskGraph if found, None otherwise
        """
        if not self.db_pool:
            return None

        try:
            async with self.db_pool.acquire() as conn:
                row = await conn.fetchrow(
                    "SELECT * FROM task_graphs WHERE goal_id = $1",
                    goal_id
                )

                if not row:
                    return None

                # Deserialize graph data
                graph_data = json.loads(row['graph_data'])

                # Reconstruct tasks and dependencies
                tasks = []
                deps = []

                for node_data in graph_data.get('nodes', []):
                    task_data = node_data.get('task', {})
                    task = Task(
                        id=task_data.get('id', str(uuid.uuid4())),
                        goal_id=goal_id,
                        description=task_data.get('description', ''),
                        input_schema=task_data.get('input_schema', {}),
                        output_schema=task_data.get('output_schema', {}),
                        tool_hints=task_data.get('tool_hints', []),
                        agent_type=task_data.get('agent_type'),
                        estimated_duration=task_data.get('estimated_duration', 60)
                    )
                    tasks.append(task)

                task_map = {t.id: t for t in tasks}

                for edge_data in graph_data.get('links', []):
                    dep = Dependency(
                        from_task_id=edge_data.get('target'),  # Reversed in our graph
                        to_task_id=edge_data.get('source'),
                        dependency_type=DependencyType.HARD
                    )
                    deps.append(dep)

                return TaskGraph(
                    goal_id=goal_id,
                    nodes=tasks,
                    edges=deps,
                    critical_path=row['critical_path'] or [],
                    estimated_total_duration=row['estimated_duration'] or 0,
                    created_at=row['created_at']
                )

        except Exception as e:
            self.logger.error(f"Failed to load graph: {e}")
            return None

    def to_mermaid(self, graph: TaskGraph) -> str:
        """Generate Mermaid diagram syntax for the graph.

        Args:
            graph: Task graph

        Returns:
            Mermaid diagram string
        """
        lines = ["graph TD"]

        # Add nodes
        task_map = {t.id: t for t in graph.nodes}
        for task in graph.nodes:
            # Truncate description for display
            desc = task.description[:30] + "..." if len(task.description) > 30 else task.description
            safe_desc = desc.replace('"', '"')  # Escape quotes
            lines.append(f"    {task.id}[{safe_desc}]")

        # Add edges
        for dep in graph.edges:
            lines.append(f"    {dep.to_task_id} --> {dep.from_task_id}")

        # Style critical path
        for task_id in graph.critical_path:
            lines.append(f"    style {task_id} fill:#ff9999")

        return "\n".join(lines)
