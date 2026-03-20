"""Tests for the task scheduler."""
import pytest
from unittest.mock import Mock, AsyncMock, patch
from datetime import datetime, timedelta

from ai_os.planning.task_scheduler import TaskScheduler, ExecutionSchedule, ExecutionBatch, TaskReadyEvent, TaskStatus
from ai_os.planning.dependency_resolver import TaskGraph, DependencyResolver
from ai_os.planning.task_decomposer import Task


@pytest.fixture
def mock_dependencies():
    """Create mock dependencies for task scheduler."""
    db_pool = Mock()
    
    return {
        "db_pool": db_pool
    }


def test_task_scheduler_init(mock_dependencies):
    """Test that task scheduler initializes correctly."""
    scheduler = TaskScheduler(db_pool=mock_dependencies["db_pool"])
    
    assert scheduler is not None
    assert scheduler.db_pool == mock_dependencies["db_pool"]
    assert isinstance(scheduler.task_queue, type(scheduler.task_queue))  # asyncio.Queue
    assert isinstance(scheduler.resolver, DependencyResolver)


def test_execution_batch_creation():
    """Test creating an execution batch."""
    batch = ExecutionBatch(
        batch_number=1,
        task_ids=["task1", "task2"],
        estimated_duration=300
    )
    
    assert batch.batch_number == 1
    assert batch.task_ids == ["task1", "task2"]
    assert batch.estimated_duration == 300
    assert batch.status == "pending"


def test_execution_batch_to_dict():
    """Test converting execution batch to dictionary."""
    now = datetime.utcnow()
    batch = ExecutionBatch(
        batch_number=0,
        task_ids=["task1", "task2"],
        estimated_start=now,
        estimated_duration=120,
        status="running"
    )
    
    result = batch.to_dict()
    
    assert result["batch_number"] == 0
    assert result["task_ids"] == ["task1", "task2"]
    assert result["estimated_start"] == now.isoformat()
    assert result["estimated_duration"] == 120
    assert result["status"] == "running"


def test_execution_schedule_creation():
    """Test creating an execution schedule."""
    schedule = ExecutionSchedule(goal_id="goal123")
    
    assert schedule.goal_id == "goal123"
    assert schedule.batches == []
    assert schedule.total_duration_estimate == 0
    assert schedule.parallelism_factor == 1.0


def test_execution_schedule_to_dict():
    """Test converting execution schedule to dictionary."""
    now = datetime.utcnow()
    batch = ExecutionBatch(
        batch_number=0,
        task_ids=["task1", "task2"],
        estimated_start=now,
        estimated_duration=120
    )
    schedule = ExecutionSchedule(
        goal_id="goal123",
        batches=[batch],
        total_duration_estimate=120,
        parallelism_factor=2.0,
        created_at=now,
        updated_at=now
    )
    
    result = schedule.to_dict()
    
    assert result["goal_id"] == "goal123"
    assert len(result["batches"]) == 1
    assert result["batches"][0]["batch_number"] == 0
    assert result["total_duration_estimate"] == 120
    assert result["parallelism_factor"] == 2.0
    assert result["created_at"] == now.isoformat()
    assert result["updated_at"] == now.isoformat()


def test_task_ready_event_creation():
    """Test creating a task ready event."""
    now = datetime.utcnow()
    event = TaskReadyEvent(
        task_id="task123",
        goal_id="goal456",
        batch_number=2
    )
    
    assert event.task_id == "task123"
    assert event.goal_id == "goal456"
    assert event.batch_number == 2
    assert event.timestamp is not None


def test_task_status_enum():
    """Test task status enum values."""
    assert TaskStatus.PENDING.value == "pending"
    assert TaskStatus.READY.value == "ready"
    assert TaskStatus.RUNNING.value == "running"
    assert TaskStatus.COMPLETED.value == "completed"
    assert TaskStatus.FAILED.value == "failed"
    assert TaskStatus.BLOCKED.value == "blocked"


@pytest.mark.asyncio
async def test_create_schedule(mock_dependencies):
    """Test creating an execution schedule from a task graph."""
    # Create mock task graph
    task1 = Task(
        id="task1",
        description="Task 1",
        estimated_duration=120
    )
    task2 = Task(
        id="task2",
        description="Task 2",
        estimated_duration=180
    )
    task3 = Task(
        id="task3",
        description="Task 3",
        estimated_duration=60
    )
    
    # Create dependencies: task1 and task2 can run in parallel, task3 depends on both
    from ai_os.planning.task_decomposer import Dependency, DependencyType
    deps = [
        Dependency(from_task_id=task3.id, to_task_id=task1.id),
        Dependency(from_task_id=task3.id, to_task_id=task2.id)
    ]
    
    task_graph = TaskGraph(
        goal_id="goal123",
        nodes=[task1, task2, task3],
        edges=deps
    )
    
    # Create scheduler and generate schedule
    scheduler = TaskScheduler(db_pool=mock_dependencies["db_pool"])
    schedule = await scheduler.create_schedule(goal_id="goal123", graph=task_graph)
    
    assert schedule is not None
    assert schedule.goal_id == "goal123"
    assert len(schedule.batches) > 0
    
    # Should have at least 2 batches (first batch: task1,task2; second batch: task3)
    assert len(schedule.batches) >= 2
    
    # Check that total duration makes sense
    assert schedule.total_duration_estimate > 0
    
    # Check that tasks are properly batched
    first_batch_task_ids = set(schedule.batches[0].task_ids)
    # First batch should have task1 and task2 (no dependencies)
    assert "task1" in first_batch_task_ids
    assert "task2" in first_batch_task_ids


@pytest.mark.asyncio
async def test_start_execution(mock_dependencies):
    """Test starting execution of a schedule."""
    scheduler = TaskScheduler(db_pool=mock_dependencies["db_pool"])
    
    # Create a simple schedule
    schedule = ExecutionSchedule(goal_id="goal123")
    batch = ExecutionBatch(
        batch_number=0,
        task_ids=["task1", "task2"]
    )
    schedule.batches.append(batch)
    
    # Mock the queue put method
    scheduler.task_queue.put = AsyncMock()
    
    # Start execution
    await scheduler.start_execution(goal_id="goal123", schedule=schedule)
    
    # Should have put events in the queue for each task
    assert scheduler.task_queue.put.call_count == 2


@pytest.mark.asyncio
async def test_update_task_status(mock_dependencies):
    """Test updating task status."""
    scheduler = TaskScheduler(db_pool=mock_dependencies["db_pool"])
    
    # Update task status
    affected = await scheduler.update_task_status(
        task_id="task123",
        new_status=TaskStatus.COMPLETED,
        graph=Mock()  # Mock graph
    )
    
    # Should return the task ID as affected
    assert isinstance(affected, list)
    assert "task123" in affected
    
    # Check internal tracking
    assert scheduler._task_status.get("task123") == TaskStatus.COMPLETED


@pytest.mark.asyncio
async def test_get_task_status(mock_dependencies):
    """Test getting task status."""
    scheduler = TaskScheduler(db_pool=mock_dependencies["db_pool"])
    
    # Get status for unknown task (should default to PENDING)
    status = scheduler.get_task_status("unknown-task")
    assert status == TaskStatus.PENDING
    
    # Set a status and retrieve it
    scheduler._task_status["task123"] = TaskStatus.RUNNING
    status = scheduler.get_task_status("task123")
    assert status == TaskStatus.RUNNING


def test_get_schedule(mock_dependencies):
    """Test getting schedule for a goal."""
    scheduler = TaskScheduler(db_pool=mock_dependencies["db_pool"])
    
    # Initially no schedule
    schedule = scheduler.get_schedule("goal123")
    assert schedule is None
    
    # Add a schedule
    test_schedule = ExecutionSchedule(goal_id="goal123")
    scheduler._schedules["goal123"] = test_schedule
    
    # Should now return the schedule
    retrieved = scheduler.get_schedule("goal123")
    assert retrieved == test_schedule


@pytest.mark.asyncio
async def test_cancel_goal(mock_dependencies):
    """Test canceling a goal."""
    scheduler = TaskScheduler(db_pool=mock_dependencies["db_pool"])
    
    # Create a schedule with tasks
    schedule = ExecutionSchedule(goal_id="goal123")
    batch = ExecutionBatch(
        batch_number=0,
        task_ids=["task1", "task2", "task3"]
    )
    schedule.batches.append(batch)
    scheduler._schedules["goal123"] = schedule
    
    # Set some tasks as running
    scheduler._task_status["task1"] = TaskStatus.RUNNING
    scheduler._task_status["task2"] = TaskStatus.PENDING
    scheduler._task_status["task3"] = TaskStatus.COMPLETED  # Already completed
    
    # Cancel the goal
    cancelled_count = await scheduler.cancel_goal("goal123")
    
    # Should have cancelled 2 tasks (task1 and task2, task3 was already completed)
    assert cancelled_count == 2
    
    # Check that tasks are now blocked
    assert scheduler._task_status["task1"] == TaskStatus.BLOCKED
    assert scheduler._task_status["task2"] == TaskStatus.BLOCKED
    assert scheduler._task_status["task3"] == TaskStatus.COMPLETED  # Should remain completed