"""Unit tests for Task Scheduler."""

import pytest
import asyncio
from datetime import datetime
from unittest.mock import Mock, AsyncMock

from ai_os.planning.task_scheduler import (
    TaskScheduler,
    ExecutionBatch,
    ExecutionSchedule,
    TaskReadyEvent
)
from ai_os.planning.dependency_resolver import TaskGraph
from ai_os.planning.task_decomposer import Task, TaskStatus, Dependency


class TestExecutionBatch:
    """Tests for ExecutionBatch."""

    def test_batch_creation(self):
        """Test creating an execution batch."""
        batch = ExecutionBatch(
            batch_number=1,
            task_ids=["task1", "task2"],
            estimated_duration=120
        )

        assert batch.batch_number == 1
        assert batch.task_ids == ["task1", "task2"]
        assert batch.estimated_duration == 120

    def test_batch_to_dict(self):
        """Test batch serialization."""
        batch = ExecutionBatch(
            batch_number=1,
            task_ids=["task1"],
            estimated_duration=60
        )

        data = batch.to_dict()
        assert data["batch_number"] == 1
        assert data["task_ids"] == ["task1"]


class TestExecutionSchedule:
    """Tests for ExecutionSchedule."""

    def test_schedule_creation(self):
        """Test creating an execution schedule."""
        schedule = ExecutionSchedule(
            goal_id="goal1",
            batches=[
                ExecutionBatch(1, ["task1"], 60),
                ExecutionBatch(2, ["task2"], 120)
            ]
        )

        assert schedule.goal_id == "goal1"
        assert len(schedule.batches) == 2

    def test_schedule_to_dict(self):
        """Test schedule serialization."""
        schedule = ExecutionSchedule(goal_id="g1")
        data = schedule.to_dict()
        assert data["goal_id"] == "g1"


class TestTaskScheduler:
    """Tests for TaskScheduler."""

    @pytest.fixture
    def scheduler(self):
        """Create a task scheduler."""
        return TaskScheduler(db_pool=None, max_retries=2)

    @pytest.fixture
    def sample_graph(self):
        """Create a sample task graph."""
        tasks = [
            Task(goal_id="g1", description="Task 1", estimated_duration=60),
            Task(goal_id="g1", description="Task 2", estimated_duration=60),
            Task(goal_id="g1", description="Task 3", estimated_duration=60),
        ]
        deps = [
            Dependency(tasks[1].id, tasks[0].id),
            Dependency(tasks[2].id, tasks[1].id),
        ]

        from ai_os.planning.dependency_resolver import DependencyResolver
        resolver = DependencyResolver(db_pool=None)
        return resolver.build_graph("g1", tasks, deps)

    @pytest.mark.asyncio
    async def test_create_schedule(self, scheduler, sample_graph):
        """Test creating an execution schedule."""
        schedule = await scheduler.create_schedule("g1", sample_graph)

        assert schedule.goal_id == "g1"
        assert len(schedule.batches) > 0

    @pytest.mark.asyncio
    async def test_schedule_parallel_batches(self, scheduler):
        """Test that independent tasks are in same batch."""
        # Create tasks with no dependencies between some
        tasks = [
            Task(goal_id="g1", description="Task 1"),
            Task(goal_id="g1", description="Task 2"),
            Task(goal_id="g1", description="Task 3"),
        ]
        # Only task 3 depends on task 2
        deps = [Dependency(tasks[2].id, tasks[1].id)]

        from ai_os.planning.dependency_resolver import DependencyResolver
        resolver = DependencyResolver(db_pool=None)
        graph = resolver.build_graph("g1", tasks, deps)

        schedule = await scheduler.create_schedule("g1", graph)

        # Task 1 and Task 2 should be in the same batch (independent)
        first_batch = schedule.batches[0]
        assert tasks[0].id in first_batch.task_ids
        assert tasks[1].id in first_batch.task_ids

    def test_get_task_status(self, scheduler):
        """Test getting task status."""
        status = scheduler.get_task_status("task1")
        assert status == TaskStatus.PENDING

    @pytest.mark.asyncio
    async def test_update_task_status(self, scheduler, sample_graph):
        """Test updating task status."""
        task_id = sample_graph.nodes[0].id

        affected = await scheduler.update_task_status(
            task_id=task_id,
            new_status=TaskStatus.COMPLETED,
            graph=sample_graph
        )

        assert scheduler.get_task_status(task_id) == TaskStatus.COMPLETED

    @pytest.mark.asyncio
    async def test_recompute_schedule(self, scheduler, sample_graph):
        """Test recomputing schedule."""
        await scheduler.create_schedule("g1", sample_graph)

        # Mark first batch as complete
        for task in sample_graph.nodes[:1]:
            scheduler._task_status[task.id] = TaskStatus.COMPLETED

        updated = await scheduler.recompute_schedule("g1")

        assert updated is not None
        assert updated.goal_id == "g1"

    @pytest.mark.asyncio
    async def test_cancel_goal(self, scheduler, sample_graph):
        """Test cancelling a goal."""
        await scheduler.create_schedule("g1", sample_graph)

        cancelled = await scheduler.cancel_goal("g1")

        assert cancelled > 0


class TestTaskSchedulerAcceptanceCriteria:
    """Tests for Phase 2 acceptance criteria."""

    @pytest.mark.asyncio
    async def test_ac12_independent_tasks_batched(self):
        """AC12: Independent tasks batched in parallel."""
        scheduler = TaskScheduler(db_pool=None)

        # Create 5 independent tasks
        tasks = [
            Task(goal_id="g1", description=f"Task {i}", estimated_duration=60)
            for i in range(5)
        ]
        # No dependencies - all independent
        deps = []

        from ai_os.planning.dependency_resolver import DependencyResolver
        resolver = DependencyResolver(db_pool=None)
        graph = resolver.build_graph("g1", tasks, deps)

        schedule = await scheduler.create_schedule("g1", graph)

        # All independent tasks should be in first batch
        assert len(schedule.batches[0].task_ids) == 5
        assert schedule.parallelism_factor == 5.0

    @pytest.mark.asyncio
    async def test_ac13_failed_task_retry_and_cascade(self):
        """AC13: Failed task retries twice then marks successors BLOCKED."""
        scheduler = TaskScheduler(db_pool=None, max_retries=2)

        # Create dependent tasks: t1 -> t2
        t1 = Task(goal_id="g1", description="Task 1")
        t2 = Task(goal_id="g1", description="Task 2")
        deps = [Dependency(t2.id, t1.id)]

        from ai_os.planning.dependency_resolver import DependencyResolver
        resolver = DependencyResolver(db_pool=None)
        graph = resolver.build_graph("g1", [t1, t2], deps)

        await scheduler.create_schedule("g1", graph)

        # Simulate failure of t1
        await scheduler.update_task_status(t1.id, TaskStatus.FAILED, graph)

        # Should have retried count
        assert scheduler._task_retries.get(t1.id, 0) >= 1

        # After max retries, mark as failed and cascade
        scheduler._task_retries[t1.id] = 2  # Simulate max retries reached
        await scheduler.update_task_status(t1.id, TaskStatus.FAILED, graph)

        # t2 should be marked as blocked
        assert scheduler.get_task_status(t2.id) == TaskStatus.BLOCKED

    @pytest.mark.asyncio
    async def test_ac14_schedule_recompute_performance(self):
        """AC14: Schedule recomputes within 200ms of status change."""
        import time

        scheduler = TaskScheduler(db_pool=None)

        # Create a graph
        tasks = [Task(goal_id="g1", description=f"Task {i}") for i in range(10)]
        deps = [Dependency(tasks[i].id, tasks[i-1].id) for i in range(1, 10)]

        from ai_os.planning.dependency_resolver import DependencyResolver
        resolver = DependencyResolver(db_pool=None)
        graph = resolver.build_graph("g1", tasks, deps)

        await scheduler.create_schedule("g1", graph)

        # Change status and measure recompute time
        scheduler._task_status[tasks[0].id] = TaskStatus.COMPLETED

        start = time.time()
        await scheduler.recompute_schedule("g1")
        elapsed = (time.time() - start) * 1000

        # Should complete within 200ms
        assert elapsed < 200
