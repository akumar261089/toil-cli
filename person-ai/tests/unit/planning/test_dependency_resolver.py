"""Unit tests for Dependency Resolver."""

import pytest
from unittest.mock import Mock, AsyncMock

from ai_os.planning.dependency_resolver import (
    DependencyResolver,
    TaskGraph
)
from ai_os.planning.task_decomposer import Task, Dependency, DependencyType


class TestTaskGraph:
    """Tests for TaskGraph dataclass."""

    def test_graph_creation(self):
        """Test creating a task graph."""
        graph = TaskGraph(
            goal_id="goal1",
            nodes=[],
            edges=[]
        )

        assert graph.goal_id == "goal1"
        assert graph.nodes == []
        assert graph.edges == []

    def test_graph_to_dict(self):
        """Test graph serialization."""
        task = Task(goal_id="g1", description="Test")
        graph = TaskGraph(
            goal_id="goal1",
            nodes=[task],
            edges=[],
            critical_path=[task.id]
        )

        data = graph.to_dict()
        assert data["goal_id"] == "goal1"
        assert len(data["nodes"]) == 1


class TestDependencyResolver:
    """Tests for DependencyResolver."""

    @pytest.fixture
    def resolver(self):
        """Create a dependency resolver."""
        return DependencyResolver(db_pool=None)

    def test_build_graph(self, resolver):
        """Test building a task graph."""
        tasks = [
            Task(goal_id="g1", description="Task 1"),
            Task(goal_id="g1", description="Task 2"),
        ]
        deps = [
            Dependency(tasks[1].id, tasks[0].id)
        ]

        graph = resolver.build_graph("goal1", tasks, deps)

        assert graph.goal_id == "goal1"
        assert len(graph.nodes) == 2
        assert len(graph.edges) == 1

    def test_detect_cycles_no_cycle(self, resolver):
        """Test cycle detection with no cycle."""
        t1 = Task(goal_id="g1", description="T1")
        t2 = Task(goal_id="g1", description="T2")
        t3 = Task(goal_id="g1", description="T3")

        graph = resolver.build_graph("g1", [t1, t2, t3], [
            Dependency(t2.id, t1.id),
            Dependency(t3.id, t2.id)
        ])

        cycle = resolver.detect_cycles(graph)
        assert cycle is None

    def test_detect_cycles_with_cycle(self, resolver):
        """Test cycle detection with cycle."""
        t1 = Task(goal_id="g1", description="T1")
        t2 = Task(goal_id="g1", description="T2")
        t3 = Task(goal_id="g1", description="T3")

        graph = resolver.build_graph("g1", [t1, t2, t3], [
            Dependency(t2.id, t1.id),
            Dependency(t3.id, t2.id),
            Dependency(t1.id, t3.id)  # Creates cycle
        ])

        cycle = resolver.detect_cycles(graph)
        assert cycle is not None
        assert len(cycle) >= 3

    def test_validate_graph_valid(self, resolver):
        """Test validating a valid graph."""
        t1 = Task(goal_id="g1", description="T1")
        t2 = Task(goal_id="g1", description="T2")

        graph = resolver.build_graph("g1", [t1, t2], [
            Dependency(t2.id, t1.id)
        ])

        is_valid, errors = resolver.validate_graph(graph)

        assert is_valid is True
        assert len(errors) == 0

    def test_validate_graph_with_cycle(self, resolver):
        """Test validating a graph with cycle."""
        t1 = Task(goal_id="g1", description="T1")
        t2 = Task(goal_id="g1", description="T2")

        graph = resolver.build_graph("g1", [t1, t2], [
            Dependency(t2.id, t1.id),
            Dependency(t1.id, t2.id)
        ])

        is_valid, errors = resolver.validate_graph(graph)

        assert is_valid is False
        assert len(errors) > 0

    def test_get_execution_order(self, resolver):
        """Test getting execution order."""
        t1 = Task(goal_id="g1", description="T1")
        t2 = Task(goal_id="g1", description="T2")
        t3 = Task(goal_id="g1", description="T3")

        # t1 -> t2 -> t3
        graph = resolver.build_graph("g1", [t1, t2, t3], [
            Dependency(t2.id, t1.id),
            Dependency(t3.id, t2.id)
        ])

        order = resolver.get_execution_order(graph)

        # Should have 3 levels
        assert len(order) == 3
        # t1 should be first
        assert t1.id in order[0]
        # t3 should be last
        assert t3.id in order[-1]

    def test_get_dependents(self, resolver):
        """Test getting dependents."""
        t1 = Task(goal_id="g1", description="T1")
        t2 = Task(goal_id="g1", description="T2")
        t3 = Task(goal_id="g1", description="T3")

        graph = resolver.build_graph("g1", [t1, t2, t3], [
            Dependency(t2.id, t1.id),
            Dependency(t3.id, t1.id)
        ])

        dependents = resolver.get_dependents(graph, t1.id)

        assert len(dependents) == 2
        assert t2.id in dependents
        assert t3.id in dependents

    def test_get_dependencies(self, resolver):
        """Test getting dependencies."""
        t1 = Task(goal_id="g1", description="T1")
        t2 = Task(goal_id="g1", description="T2")
        t3 = Task(goal_id="g1", description="T3")

        graph = resolver.build_graph("g1", [t1, t2, t3], [
            Dependency(t2.id, t1.id),
            Dependency(t2.id, t3.id)
        ])

        deps = resolver.get_dependencies(graph, t2.id)

        assert len(deps) == 2
        assert t1.id in deps
        assert t3.id in deps

    def test_to_mermaid(self, resolver):
        """Test Mermaid diagram generation."""
        t1 = Task(goal_id="g1", description="Task 1")
        t2 = Task(goal_id="g1", description="Task 2")

        graph = resolver.build_graph("g1", [t1, t2], [
            Dependency(t2.id, t1.id)
        ])

        mermaid = resolver.to_mermaid(graph)

        assert "graph TD" in mermaid
        assert t1.id in mermaid
        assert t2.id in mermaid
        assert "-->" in mermaid


class TestDependencyResolverAcceptanceCriteria:
    """Tests for Phase 2 acceptance criteria."""

    def test_ac10_circular_dependency_detection(self):
        """AC10: Circular dependencies detected and rejected."""
        resolver = DependencyResolver(db_pool=None)

        # Create tasks with circular dependency
        tasks = []
        for i in range(3):
            tasks.append(Task(goal_id="g1", description=f"Task {i}"))

        # Create cycle: 0 -> 1 -> 2 -> 0
        deps = [
            Dependency(tasks[1].id, tasks[0].id),
            Dependency(tasks[2].id, tasks[1].id),
            Dependency(tasks[0].id, tasks[2].id),
        ]

        graph = resolver.build_graph("g1", tasks, deps)
        is_valid, errors = resolver.validate_graph(graph)

        # Should detect and reject
        assert is_valid is False
        assert any("cycle" in e.lower() for e in errors)

    def test_ac11_critical_path_calculation(self):
        """AC11: Critical path matches manual calculation on 10-node graph."""
        resolver = DependencyResolver(db_pool=None)

        # Create a 10-node graph with known critical path
        tasks = []
        for i in range(10):
            # Vary durations to create a clear critical path
            duration = 60 if i % 2 == 0 else 30
            tasks.append(Task(
                goal_id="g1",
                description=f"Task {i}",
                estimated_duration=duration
            ))

        # Create dependencies: linear chain for critical path
        # 0 -> 1 -> 2 -> ... -> 9
        deps = []
        for i in range(1, 10):
            deps.append(Dependency(tasks[i].id, tasks[i-1].id))

        graph = resolver.build_graph("g1", tasks, deps)

        # Critical path should include all tasks in order
        assert len(graph.critical_path) == 10

        # Verify path duration calculation
        expected_duration = sum(t.estimated_duration for t in tasks)
        assert graph.estimated_total_duration == expected_duration
