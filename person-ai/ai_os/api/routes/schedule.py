"""Schedule Management API Routes.

Provides endpoints for task scheduling and execution management.
"""

from datetime import datetime
from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field

from ai_os.planning.task_scheduler import TaskScheduler, ExecutionSchedule, ExecutionBatch
from ai_os.planning.dependency_resolver import DependencyResolver, TaskGraph
from ai_os.planning.task_decomposer import Task, TaskStatus

router = APIRouter(prefix="/schedule", tags=["schedule"])


# =============================================================================
# Pydantic Models
# =============================================================================

class ExecutionBatchResponse(BaseModel):
    """Execution batch response model."""
    batch_number: int
    task_ids: list[str]
    estimated_start: str
    estimated_duration: int
    status: str


class ExecutionScheduleResponse(BaseModel):
    """Execution schedule response model."""
    goal_id: str
    batches: list[ExecutionBatchResponse]
    total_duration_estimate: int
    parallelism_factor: float
    created_at: str
    updated_at: str


class CreateScheduleRequest(BaseModel):
    """Request to create a schedule."""
    goal_id: str = Field(..., description="Goal identifier")


class TaskStatusUpdateRequest(BaseModel):
    """Request to update task status."""
    task_id: str = Field(..., description="Task identifier")
    new_status: str = Field(..., description="New status")
    reason: str = Field(default="", description="Reason for change")


class TaskStatusUpdateResponse(BaseModel):
    """Task status update response."""
    task_id: str
    old_status: Optional[str]
    new_status: str
    affected_tasks: list[str]


class RecomputeScheduleResponse(BaseModel):
    """Recompute schedule response."""
    goal_id: str
    recomputed: bool
    schedule: Optional[ExecutionScheduleResponse]


class CancelGoalResponse(BaseModel):
    """Cancel goal response."""
    goal_id: str
    cancelled_tasks: int
    status: str


class TaskStatusResponse(BaseModel):
    """Task status response."""
    task_id: str
    status: str
    retry_count: int


# =============================================================================
# Routes
# =============================================================================

@router.get(
    "/{goal_id}",
    response_model=ExecutionScheduleResponse,
    summary="Get execution schedule",
    description="Get the execution schedule for a goal."
)
async def get_schedule(
    goal_id: str,
    scheduler: TaskScheduler = Depends()
) -> ExecutionScheduleResponse:
    """Get execution schedule for a goal.

    Args:
        goal_id: Goal identifier
        scheduler: Task scheduler instance

    Returns:
        Execution schedule
    """
    try:
        schedule = scheduler.get_schedule(goal_id)
        if not schedule:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No schedule found for goal {goal_id}"
            )

        return ExecutionScheduleResponse(
            goal_id=schedule.goal_id,
            batches=[ExecutionBatchResponse(**b.to_dict()) for b in schedule.batches],
            total_duration_estimate=schedule.total_duration_estimate,
            parallelism_factor=schedule.parallelism_factor,
            created_at=schedule.created_at.isoformat(),
            updated_at=schedule.updated_at.isoformat()
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get schedule: {str(e)}"
        )


@router.post(
    "/{goal_id}/create",
    response_model=ExecutionScheduleResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create execution schedule",
    description="Create a new execution schedule from a task graph."
)
async def create_schedule(
    goal_id: str,
    scheduler: TaskScheduler = Depends(),
    resolver: DependencyResolver = Depends()
) -> ExecutionScheduleResponse:
    """Create execution schedule for a goal.

    Args:
        goal_id: Goal identifier
        scheduler: Task scheduler instance
        resolver: Dependency resolver instance

    Returns:
        Created execution schedule
    """
    try:
        # Load task graph
        graph = await resolver.load_graph(goal_id)
        if not graph:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No task graph found for goal {goal_id}"
            )

        # Create schedule
        schedule = await scheduler.create_schedule(goal_id, graph)

        return ExecutionScheduleResponse(
            goal_id=schedule.goal_id,
            batches=[ExecutionBatchResponse(**b.to_dict()) for b in schedule.batches],
            total_duration_estimate=schedule.total_duration_estimate,
            parallelism_factor=schedule.parallelism_factor,
            created_at=schedule.created_at.isoformat(),
            updated_at=schedule.updated_at.isoformat()
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create schedule: {str(e)}"
        )


@router.post(
    "/{goal_id}/recompute",
    response_model=RecomputeScheduleResponse,
    summary="Recompute schedule",
    description="Recompute the schedule after status changes."
)
async def recompute_schedule(
    goal_id: str,
    scheduler: TaskScheduler = Depends()
) -> RecomputeScheduleResponse:
    """Recompute schedule for a goal.

    Args:
        goal_id: Goal identifier
        scheduler: Task scheduler instance

    Returns:
        Recomputed schedule
    """
    try:
        schedule = await scheduler.recompute_schedule(goal_id)

        if not schedule:
            return RecomputeScheduleResponse(
                goal_id=goal_id,
                recomputed=False,
                schedule=None
            )

        return RecomputeScheduleResponse(
            goal_id=goal_id,
            recomputed=True,
            schedule=ExecutionScheduleResponse(
                goal_id=schedule.goal_id,
                batches=[ExecutionBatchResponse(**b.to_dict()) for b in schedule.batches],
                total_duration_estimate=schedule.total_duration_estimate,
                parallelism_factor=schedule.parallelism_factor,
                created_at=schedule.created_at.isoformat(),
                updated_at=schedule.updated_at.isoformat()
            )
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to recompute schedule: {str(e)}"
        )


@router.post(
    "/task-status",
    response_model=TaskStatusUpdateResponse,
    summary="Update task status",
    description="Update the status of a task and handle cascades."
)
async def update_task_status(
    request: TaskStatusUpdateRequest,
    scheduler: TaskScheduler = Depends(),
    resolver: DependencyResolver = Depends()
) -> TaskStatusUpdateResponse:
    """Update task status.

    Args:
        request: Status update request
        scheduler: Task scheduler instance
        resolver: Dependency resolver instance

    Returns:
        Update result with affected tasks
    """
    try:
        # Parse status
        try:
            new_status = TaskStatus(request.new_status.lower())
        except ValueError:
            valid = [s.value for s in TaskStatus]
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid status: {request.new_status}. Valid: {valid}"
            )

        # Get old status
        old_status = scheduler.get_task_status(request.task_id)

        # Load graph (needed for cascade handling)
        # In production, we'd cache this or get it from the request
        graph = None  # Would be loaded from scheduler state

        affected = await scheduler.update_task_status(
            task_id=request.task_id,
            new_status=new_status,
            graph=graph,  # May be None in some implementations
            reason=request.reason
        )

        return TaskStatusUpdateResponse(
            task_id=request.task_id,
            old_status=old_status.value if old_status else None,
            new_status=new_status.value,
            affected_tasks=affected
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update task status: {str(e)}"
        )


@router.get(
    "/task/{task_id}/status",
    response_model=TaskStatusResponse,
    summary="Get task status",
    description="Get the current status of a task."
)
async def get_task_status(
    task_id: str,
    scheduler: TaskScheduler = Depends()
) -> TaskStatusResponse:
    """Get task status.

    Args:
        task_id: Task identifier
        scheduler: Task scheduler instance

    Returns:
        Task status
    """
    try:
        status = scheduler.get_task_status(task_id)

        # Get retry count if available
        retry_count = scheduler._task_retries.get(task_id, 0)

        return TaskStatusResponse(
            task_id=task_id,
            status=status.value,
            retry_count=retry_count
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get task status: {str(e)}"
        )


@router.post(
    "/{goal_id}/cancel",
    response_model=CancelGoalResponse,
    summary="Cancel goal execution",
    description="Cancel all tasks for a goal."
)
async def cancel_goal(
    goal_id: str,
    scheduler: TaskScheduler = Depends()
) -> CancelGoalResponse:
    """Cancel all tasks for a goal.

    Args:
        goal_id: Goal identifier
        scheduler: Task scheduler instance

    Returns:
        Cancellation result
    """
    try:
        cancelled = await scheduler.cancel_goal(goal_id)

        return CancelGoalResponse(
            goal_id=goal_id,
            cancelled_tasks=cancelled,
            status="cancelled"
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to cancel goal: {str(e)}"
        )


@router.get(
    "/{goal_id}/batches/{batch_number}",
    response_model=ExecutionBatchResponse,
    summary="Get execution batch",
    description="Get a specific execution batch from a schedule."
)
async def get_batch(
    goal_id: str,
    batch_number: int,
    scheduler: TaskScheduler = Depends()
) -> ExecutionBatchResponse:
    """Get a specific execution batch.

    Args:
        goal_id: Goal identifier
        batch_number: Batch number
        scheduler: Task scheduler instance

    Returns:
        Execution batch
    """
    try:
        schedule = scheduler.get_schedule(goal_id)
        if not schedule:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No schedule found for goal {goal_id}"
            )

        for batch in schedule.batches:
            if batch.batch_number == batch_number:
                return ExecutionBatchResponse(**batch.to_dict())

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Batch {batch_number} not found in schedule for goal {goal_id}"
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get batch: {str(e)}"
        )


@router.get(
    "/{goal_id}/metrics",
    response_model=dict[str, Any],
    summary="Get schedule metrics",
    description="Get metrics and statistics for a schedule."
)
async def get_schedule_metrics(
    goal_id: str,
    scheduler: TaskScheduler = Depends()
) -> dict[str, Any]:
    """Get schedule metrics.

    Args:
        goal_id: Goal identifier
        scheduler: Task scheduler instance

    Returns:
        Schedule metrics
    """
    try:
        schedule = scheduler.get_schedule(goal_id)
        if not schedule:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No schedule found for goal {goal_id}"
            )

        # Calculate metrics
        total_tasks = sum(len(b.task_ids) for b in schedule.batches)
        avg_batch_size = total_tasks / len(schedule.batches) if schedule.batches else 0

        # Count tasks by status
        status_counts = {}
        for batch in schedule.batches:
            for task_id in batch.task_ids:
                status = scheduler.get_task_status(task_id)
                status_counts[status.value] = status_counts.get(status.value, 0) + 1

        return {
            "goal_id": goal_id,
            "total_tasks": total_tasks,
            "total_batches": len(schedule.batches),
            "avg_batch_size": round(avg_batch_size, 2),
            "parallelism_factor": round(schedule.parallelism_factor, 2),
            "estimated_duration": schedule.total_duration_estimate,
            "status_distribution": status_counts
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get metrics: {str(e)}"
        )
