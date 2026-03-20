"""Task Scheduler for AI OS Phase 2.

Schedules task execution with level-order traversal, parallel batching,
asyncio.Queue integration, and retry logic with exponential backoff.
"""

import asyncio
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Optional

import structlog

from ai_os.planning.dependency_resolver import TaskGraph, DependencyResolver
from ai_os.planning.task_decomposer import Task, TaskStatus

logger = structlog.get_logger()


@dataclass
class ExecutionBatch:
    """Batch of tasks that can execute in parallel.

    Attributes:
        batch_number: Sequential batch number
        task_ids: List of task IDs in this batch
        estimated_start: Estimated start time
        estimated_duration: Estimated duration in seconds
        status: Batch status
    """
    batch_number: int
    task_ids: list[str] = field(default_factory=list)
    estimated_start: datetime = field(default_factory=datetime.utcnow)
    estimated_duration: int = 0
    status: str = "pending"

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "batch_number": self.batch_number,
            "task_ids": self.task_ids,
            "estimated_start": self.estimated_start.isoformat(),
            "estimated_duration": self.estimated_duration,
            "status": self.status
        }


@dataclass
class ExecutionSchedule:
    """Complete execution schedule for a goal.

    Attributes:
        goal_id: Goal identifier
        batches: List of execution batches
        total_duration_estimate: Total estimated duration
        parallelism_factor: Average parallel tasks
        created_at: Creation timestamp
        updated_at: Last update timestamp
    """
    goal_id: str
    batches: list[ExecutionBatch] = field(default_factory=list)
    total_duration_estimate: int = 0
    parallelism_factor: float = 1.0
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "goal_id": self.goal_id,
            "batches": [b.to_dict() for b in self.batches],
            "total_duration_estimate": self.total_duration_estimate,
            "parallelism_factor": self.parallelism_factor,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat()
        }


@dataclass
class TaskReadyEvent:
    """Event emitted when a task is ready to execute.

    Attributes:
        task_id: Task identifier
        goal_id: Goal identifier
        batch_number: Batch number
        timestamp: Event timestamp
    """
    task_id: str
    goal_id: str
    batch_number: int
    timestamp: datetime = field(default_factory=datetime.utcnow)


class TaskScheduler:
    """Scheduler for task execution.

    Manages task scheduling with:
    - Level-order traversal for dependency ordering
    - Parallel batching of independent tasks
    - asyncio.Queue for task events
    - Retry logic with exponential backoff
    - Status cascade on failures

    Attributes:
        db_pool: PostgreSQL connection pool
        task_queue: asyncio.Queue for task events
        resolver: Dependency resolver
        max_retries: Maximum retry attempts
    """

    def __init__(
        self,
        db_pool: Optional[Any] = None,
        max_retries: int = 2
    ):
        """Initialize task scheduler.

        Args:
            db_pool: PostgreSQL asyncpg pool
            max_retries: Maximum retry attempts per task
        """
        self.db_pool = db_pool
        self.max_retries = max_retries
        self.resolver = DependencyResolver(db_pool)
        self.task_queue: asyncio.Queue[TaskReadyEvent] = asyncio.Queue()
        self.logger = logger.bind(component="task_scheduler")

        # Track task states
        self._task_status: dict[str, TaskStatus] = {}
        self._task_retries: dict[str, int] = {}
        self._schedules: dict[str, ExecutionSchedule] = {}

    async def create_schedule(
        self,
        goal_id: str,
        graph: TaskGraph
    ) -> ExecutionSchedule:
        """Create execution schedule from task graph.

        Uses level-order traversal to create batches of tasks
        that can execute in parallel.

        Args:
            goal_id: Goal identifier
            graph: Task graph

        Returns:
            Execution schedule
        """
        schedule = ExecutionSchedule(goal_id=goal_id)

        # Get execution order (level-order)
        levels = self.resolver.get_execution_order(graph)

        task_map = {t.id: t for t in graph.nodes}
        current_time = datetime.utcnow()

        for level_num, level in enumerate(levels, 1):
            # Calculate batch duration (max of tasks in batch)
            batch_duration = max(
                (task_map[tid].estimated_duration for tid in level if tid in task_map),
                default=60
            )

            batch = ExecutionBatch(
                batch_number=level_num,
                task_ids=list(level),
                estimated_start=current_time,
                estimated_duration=batch_duration
            )
            schedule.batches.append(batch)

            # Advance time
            current_time += timedelta(seconds=batch_duration)

        # Calculate metrics
        schedule.total_duration_estimate = sum(
            b.estimated_duration for b in schedule.batches
        )

        if schedule.batches:
            total_tasks = sum(len(b.task_ids) for b in schedule.batches)
            schedule.parallelism_factor = total_tasks / len(schedule.batches)

        self._schedules[goal_id] = schedule

        self.logger.info(
            "Schedule created",
            goal_id=goal_id,
            batches=len(schedule.batches),
            total_duration=schedule.total_duration_estimate
        )

        return schedule

    async def start_execution(
        self,
        goal_id: str,
        schedule: Optional[ExecutionSchedule] = None
    ) -> None:
        """Start executing a schedule.

        Emits TaskReadyEvents to the task queue as tasks become ready.

        Args:
            goal_id: Goal identifier
            schedule: Optional pre-created schedule
        """
        if schedule is None:
            schedule = self._schedules.get(goal_id)

        if not schedule:
            self.logger.error(f"No schedule found for goal {goal_id}")
            return

        self.logger.info(
            "Starting execution",
            goal_id=goal_id,
            batches=len(schedule.batches)
        )

        # Process each batch
        for batch in schedule.batches:
            self.logger.debug(
                f"Processing batch {batch.batch_number}",
                task_count=len(batch.task_ids)
            )

            # Emit events for all tasks in batch
            for task_id in batch.task_ids:
                event = TaskReadyEvent(
                    task_id=task_id,
                    goal_id=goal_id,
                    batch_number=batch.batch_number
                )
                await self.task_queue.put(event)
                self._task_status[task_id] = TaskStatus.READY

            batch.status = "running"

            # Wait for batch completion (in production, this would be event-driven)
            await self._wait_for_batch_completion(batch)

            batch.status = "completed"

        self.logger.info(f"Execution complete for goal {goal_id}")

    async def _wait_for_batch_completion(self, batch: ExecutionBatch) -> None:
        """Wait for all tasks in a batch to complete.

        Args:
            batch: Execution batch
        """
        # In production, this would wait for actual task completion
        # For now, simulate with a short delay
        await asyncio.sleep(0.1)

    async def update_task_status(
        self,
        task_id: str,
        new_status: TaskStatus,
        graph: TaskGraph,
        reason: str = ""
    ) -> list[str]:
        """Update task status and handle cascades.

        Args:
            task_id: Task identifier
            new_status: New status
            graph: Task graph
            reason: Reason for change

        Returns:
            List of affected task IDs
        """
        old_status = self._task_status.get(task_id)
        self._task_status[task_id] = new_status

        affected = [task_id]

        # Handle failure cascade
        if new_status == TaskStatus.FAILED:
            affected.extend(await self._handle_failure(task_id, graph))

        # Handle completion - check if dependents can now run
        elif new_status == TaskStatus.COMPLETED:
            affected.extend(await self._handle_completion(task_id, graph))

        # Persist status change
        if self.db_pool:
            await self._persist_status_change(task_id, old_status, new_status, reason)

        self.logger.info(
            "Task status updated",
            task_id=task_id,
            old_status=old_status.value if old_status else None,
            new_status=new_status.value,
            affected=len(affected)
        )

        return affected

    async def _handle_failure(self, task_id: str, graph: TaskGraph) -> list[str]:
        """Handle task failure with retry logic and cascade.

        Args:
            task_id: Failed task ID
            graph: Task graph

        Returns:
            List of affected task IDs
        """
        affected = []

        # Check retry count
        retry_count = self._task_retries.get(task_id, 0)

        if retry_count < self.max_retries:
            # Retry with exponential backoff
            self._task_retries[task_id] = retry_count + 1
            backoff = 2 ** retry_count  # 1s, 2s, 4s

            self.logger.info(
                f"Retrying task {task_id} in {backoff}s",
                attempt=retry_count + 1
            )

            await asyncio.sleep(backoff)

            # Re-queue task
            await self.task_queue.put(TaskReadyEvent(
                task_id=task_id,
                goal_id=graph.goal_id,
                batch_number=0  # Will be determined
            ))

            self._task_status[task_id] = TaskStatus.READY
        else:
            # Max retries exceeded - mark as FAILED and cascade
            self.logger.warning(
                f"Task {task_id} failed after {self.max_retries} retries"
            )

            # Cascade BLOCKED status to dependents
            dependents = self.resolver.get_dependents(graph, task_id)
            for dep_id in dependents:
                self._task_status[dep_id] = TaskStatus.BLOCKED
                affected.append(dep_id)

                # Persist
                if self.db_pool:
                    await self._persist_status_change(
                        dep_id, None, TaskStatus.BLOCKED,
                        f"Dependency {task_id} failed"
                    )

        return affected

    async def _handle_completion(self, task_id: str, graph: TaskGraph) -> list[str]:
        """Handle task completion - check if dependents can run.

        Args:
            task_id: Completed task ID
            graph: Task graph

        Returns:
            List of newly ready task IDs
        """
        ready = []
        dependents = self.resolver.get_dependents(graph, task_id)

        for dep_id in dependents:
            # Check if all dependencies are complete
            deps = self.resolver.get_dependencies(graph, dep_id)
            all_complete = all(
                self._task_status.get(d) == TaskStatus.COMPLETED
                for d in deps
            )

            if all_complete and self._task_status.get(dep_id) == TaskStatus.PENDING:
                self._task_status[dep_id] = TaskStatus.READY
                ready.append(dep_id)

                # Emit ready event
                await self.task_queue.put(TaskReadyEvent(
                    task_id=dep_id,
                    goal_id=graph.goal_id,
                    batch_number=0
                ))

        return ready

    async def _persist_status_change(
        self,
        task_id: str,
        old_status: Optional[TaskStatus],
        new_status: TaskStatus,
        reason: str
    ) -> None:
        """Persist status change to database."""
        if not self.db_pool:
            return

        try:
            async with self.db_pool.acquire() as conn:
                # Update task status
                await conn.execute(
                    """
                    UPDATE tasks
                    SET status = $1, updated_at = NOW()
                    WHERE id = $2
                    """,
                    new_status.value,
                    task_id
                )

                # Add to history
                await conn.execute(
                    """
                    INSERT INTO task_status_history (
                        id, task_id, from_status, to_status, reason, changed_at
                    ) VALUES ($1, $2, $3, $4, $5, NOW())
                    """,
                    str(uuid.uuid4()),
                    task_id,
                    old_status.value if old_status else None,
                    new_status.value,
                    reason
                )
        except Exception as e:
            self.logger.error(f"Failed to persist status change: {e}")

    async def recompute_schedule(self, goal_id: str) -> Optional[ExecutionSchedule]:
        """Recompute schedule after status changes.

        Args:
            goal_id: Goal identifier

        Returns:
            Updated schedule or None
        """
        schedule = self._schedules.get(goal_id)
        if not schedule:
            return None

        # Update timestamps based on current status
        current_time = datetime.utcnow()
        remaining_duration = 0

        for batch in schedule.batches:
            # Check if batch is complete
            all_complete = all(
                self._task_status.get(tid) == TaskStatus.COMPLETED
                for tid in batch.task_ids
            )

            if all_complete:
                batch.status = "completed"
            else:
                batch.estimated_start = current_time
                current_time += timedelta(seconds=batch.estimated_duration)
                remaining_duration += batch.estimated_duration

        schedule.total_duration_estimate = remaining_duration
        schedule.updated_at = datetime.utcnow()

        self.logger.info(
            "Schedule recomputed",
            goal_id=goal_id,
            remaining_duration=remaining_duration
        )

        return schedule

    def get_task_status(self, task_id: str) -> TaskStatus:
        """Get current status of a task.

        Args:
            task_id: Task identifier

        Returns:
            Current task status
        """
        return self._task_status.get(task_id, TaskStatus.PENDING)

    def get_schedule(self, goal_id: str) -> Optional[ExecutionSchedule]:
        """Get schedule for a goal.

        Args:
            goal_id: Goal identifier

        Returns:
            Execution schedule if exists
        """
        return self._schedules.get(goal_id)

    async def cancel_goal(self, goal_id: str) -> int:
        """Cancel all tasks for a goal.

        Args:
            goal_id: Goal identifier

        Returns:
            Number of tasks cancelled
        """
        schedule = self._schedules.get(goal_id)
        if not schedule:
            return 0

        cancelled = 0
        for batch in schedule.batches:
            for task_id in batch.task_ids:
                if self._task_status.get(task_id) not in (
                    TaskStatus.COMPLETED, TaskStatus.FAILED
                ):
                    self._task_status[task_id] = TaskStatus.BLOCKED
                    cancelled += 1

        self.logger.info(f"Cancelled {cancelled} tasks for goal {goal_id}")
        return cancelled
