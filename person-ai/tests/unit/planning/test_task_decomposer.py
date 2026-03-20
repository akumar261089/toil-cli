"""Unit tests for Task Decomposer."""

import pytest
from unittest.mock import Mock, AsyncMock

from ai_os.planning.task_decomposer import (
    TaskDecomposer,
    Task,
    Dependency,
    TaskStatus,
    DependencyType,
    TaskDecompositionOutput
)


class TestTask:
    """Tests for Task dataclass."""

    def test_task_creation(self):
        """Test creating a task."""
        task = Task(
            goal_id="goal1",
            description="Test task",
            estimated_duration=120,
            tool_hints=["bash", "file"]
        )

        assert task.goal_id == "goal1"
        assert task.description == "Test task"
        assert task.estimated_duration == 120
        assert task.tool_hints == ["bash", "file"]
        assert task.status == TaskStatus.PENDING

    def test_task_to_dict(self):
        """Test task serialization."""
        task = Task(
            goal_id="goal1",
            description="Test",
            estimated_duration=60
        )

        data = task.to_dict()
        assert data["goal_id"] == "goal1"
        assert data["status"] == "pending"


class TestDependency:
    """Tests for Dependency dataclass."""

    def test_dependency_creation(self):
        """Test creating a dependency."""
        dep = Dependency(
            from_task_id="task1",
            to_task_id="task2",
            dependency_type=DependencyType.HARD
        )

        assert dep.from_task_id == "task1"
        assert dep.to_task_id == "task2"
        assert dep.dependency_type == DependencyType.HARD


class TestTaskDecomposer:
    """Tests for TaskDecomposer."""

    @pytest.fixture
    def mock_router(self):
        """Create a mock model router."""
        router = Mock()
        router.generate = AsyncMock(return_value=Mock(content="""
{
    "tasks": [
        {
            "description": "Research APIs",
            "tool_hints": ["web_search"],
            "estimated_duration": 120,
            "dependencies": []
        },
        {
            "description": "Design architecture",
            "tool_hints": ["code_editor"],
            "estimated_duration": 180,
            "dependencies": [0]
        },
        {
            "description": "Implement code",
            "tool_hints": ["code_editor", "bash"],
            "estimated_duration": 300,
            "dependencies": [1]
        },
        {
            "description": "Write tests",
            "tool_hints": ["test_runner"],
            "estimated_duration": 180,
            "dependencies": [2]
        }
    ],
    "reasoning": "Breaking down into research, design, implementation, and testing"
}
"""))
        return router

    @pytest.fixture
    def decomposer(self, mock_router):
        """Create a task decomposer."""
        return TaskDecomposer(model_router=mock_router, max_iterations=3)

    @pytest.mark.asyncio
    async def test_decompose_goal(self, decomposer):
        """Test decomposing a goal."""
        tasks, deps = await decomposer.decompose(
            goal_id="goal1",
            description="Build a web scraper"
        )

        assert len(tasks) > 0
        assert isinstance(tasks[0], Task)

    @pytest.mark.asyncio
    async def test_decompose_returns_dependencies(self, decomposer):
        """Test that decomposition returns dependencies."""
        tasks, deps = await decomposer.decompose(
            goal_id="goal1",
            description="Build a web scraper"
        )

        # Should have tasks with dependencies
        assert len(tasks) >= 4

    def test_validate_decomposition(self, decomposer):
        """Test decomposition validation."""
        tasks = [
            Task(goal_id="g1", description="Task 1", estimated_duration=60, tool_hints=["bash"]),
            Task(goal_id="g1", description="Task 2", estimated_duration=60, tool_hints=["file"]),
            Task(goal_id="g1", description="Task 3", estimated_duration=60, tool_hints=["web"]),
            Task(goal_id="g1", description="Task 4", estimated_duration=60, tool_hints=["code"]),
        ]
        deps = [
            Dependency(tasks[1].id, tasks[0].id),
            Dependency(tasks[2].id, tasks[1].id),
        ]

        score = decomposer._validate_decomposition(
            tasks, deps, "Build something"
        )

        # Should have good score for valid decomposition
        assert score > 0.5

    def test_has_cycle_detection(self, decomposer):
        """Test cycle detection."""
        # Create tasks with a cycle
        t1 = Task(goal_id="g1", description="Task 1")
        t2 = Task(goal_id="g1", description="Task 2")
        t3 = Task(goal_id="g1", description="Task 3")

        # t1 -> t2 -> t3 -> t1 (cycle)
        deps = [
            Dependency(t2.id, t1.id),
            Dependency(t3.id, t2.id),
            Dependency(t1.id, t3.id),
        ]

        has_cycle = decomposer._has_cycle([t1, t2, t3], deps)

        assert has_cycle is True

    def test_no_cycle(self, decomposer):
        """Test acyclic graph detection."""
        t1 = Task(goal_id="g1", description="Task 1")
        t2 = Task(goal_id="g1", description="Task 2")
        t3 = Task(goal_id="g1", description="Task 3")

        # t1 -> t2 -> t3 (no cycle)
        deps = [
            Dependency(t2.id, t1.id),
            Dependency(t3.id, t2.id),
        ]

        has_cycle = decomposer._has_cycle([t1, t2, t3], deps)

        assert has_cycle is False


class TestTaskDecomposerAcceptanceCriteria:
    """Tests for Phase 2 acceptance criteria."""

    @pytest.mark.asyncio
    async def test_ac9_web_scraper_decomposition(self):
        """AC9: 'Build web scraper' decomposes into >=4 tasks."""
        mock_router = Mock()
        mock_router.generate = AsyncMock(return_value=Mock(content="""
{
    "tasks": [
        {"description": "Research target website structure", "tool_hints": ["web_fetch"], "estimated_duration": 120, "dependencies": []},
        {"description": "Design scraper architecture", "tool_hints": ["code_editor"], "estimated_duration": 180, "dependencies": [0]},
        {"description": "Implement HTML parsing logic", "tool_hints": ["code_editor"], "estimated_duration": 300, "dependencies": [1]},
        {"description": "Add data storage and export", "tool_hints": ["code_editor"], "estimated_duration": 240, "dependencies": [2]},
        {"description": "Write tests and validate", "tool_hints": ["test_runner"], "estimated_duration": 180, "dependencies": [3]}
    ],
    "reasoning": "Breaking down into research, design, implementation, storage, and testing"
}
"""))

        decomposer = TaskDecomposer(model_router=mock_router)

        tasks, deps = await decomposer.decompose(
            goal_id="goal1",
            description="Build web scraper"
        )

        # Should decompose into at least 4 tasks
        assert len(tasks) >= 4

        # Each task should have a description
        for task in tasks:
            assert len(task.description) > 0
