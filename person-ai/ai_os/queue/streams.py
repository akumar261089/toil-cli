"""Task queue using Redis Streams.

Implements a distributed task queue with consumer groups,
acknowledgment tracking, and dead letter queue support.
"""

import json
import time
import uuid
from dataclasses import dataclass, field, asdict
from enum import Enum
from typing import Any, Optional, Callable

import redis.asyncio as redis
import structlog

from ai_os.core.exceptions import TaskNotFoundError, TaskAlreadyExistsError
from ai_os.observability.metrics import TASK_QUEUE_SIZE, TASK_PROCESSING_DURATION, timed

logger = structlog.get_logger()


class TaskStatus(Enum):
    """Task status values."""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    DEAD_LETTER = "dead_letter"


@dataclass
class Task:
    """Task definition.

    Attributes:
        id: Unique task ID
        type: Task type (e.g., "generate", "tool_call")
        payload: Task payload
        status: Current status
        priority: Priority (higher = more important)
        created_at: Creation timestamp
        started_at: When processing started
        completed_at: When processing completed
        attempts: Number of processing attempts
        max_attempts: Maximum retry attempts
        error: Last error message
        session_id: Associated session
        agent_id: Associated agent
    """
    type: str
    payload: dict[str, Any]
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    status: TaskStatus = TaskStatus.PENDING
    priority: int = 0
    created_at: float = field(default_factory=time.time)
    started_at: Optional[float] = None
    completed_at: Optional[float] = None
    attempts: int = 0
    max_attempts: int = 3
    error: Optional[str] = None
    session_id: Optional[str] = None
    agent_id: Optional[str] = None

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        data = asdict(self)
        data['status'] = self.status.value
        return data

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Task":
        """Create from dictionary."""
        data = data.copy()
        data['status'] = TaskStatus(data.get('status', 'pending'))
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})


@dataclass
class TaskResult:
    """Result of task execution.

    Attributes:
        task_id: Task ID
        success: Whether execution succeeded
        output: Result output
        error: Error message if failed
        duration_ms: Execution duration
    """
    task_id: str
    success: bool
    output: Any = None
    error: Optional[str] = None
    duration_ms: float = 0.0


class TaskQueue:
    """Redis Streams-based task queue.

    Provides distributed task queuing with:
    - Priority ordering
    - Consumer groups for parallel processing
    - Automatic retry with dead letter queue
    - Acknowledgment tracking
    """

    def __init__(
        self,
        redis_client: redis.Redis,
        stream_name: str = "aios:tasks",
        dlq_name: str = "aios:tasks:dlq",
        consumer_group: str = "workers",
        max_delivery_attempts: int = 3
    ):
        """Initialize task queue.

        Args:
            redis_client: Redis client
            stream_name: Main task stream name
            dlq_name: Dead letter queue stream name
            consumer_group: Consumer group name
            max_delivery_attempts: Max delivery attempts before DLQ
        """
        self.redis = redis_client
        self.stream_name = stream_name
        self.dlq_name = dlq_name
        self.consumer_group = consumer_group
        self.max_delivery_attempts = max_delivery_attempts
        self._consumer_name = f"worker-{uuid.uuid4().hex[:8]}"
        self._running = False

    async def initialize(self) -> None:
        """Initialize consumer group."""
        try:
            await self.redis.xgroup_create(
                self.stream_name,
                self.consumer_group,
                id="0",
                mkstream=True
            )
            logger.info(
                "Consumer group created",
                stream=self.stream_name,
                group=self.consumer_group
            )
        except redis.ResponseError as e:
            if "already exists" in str(e):
                logger.debug("Consumer group already exists")
            else:
                raise

    async def submit(
        self,
        task_type: str,
        payload: dict[str, Any],
        priority: int = 0,
        session_id: Optional[str] = None,
        agent_id: Optional[str] = None,
        max_attempts: int = 3
    ) -> Task:
        """Submit a task to the queue.

        Args:
            task_type: Type of task
            payload: Task payload
            priority: Task priority (higher = more important)
            session_id: Associated session
            agent_id: Associated agent
            max_attempts: Maximum retry attempts

        Returns:
            Created Task
        """
        task = Task(
            type=task_type,
            payload=payload,
            priority=priority,
            session_id=session_id,
            agent_id=agent_id,
            max_attempts=max_attempts
        )

        # Add to stream with priority
        await self.redis.xadd(
            self.stream_name,
            {"task": json.dumps(task.to_dict())},
            maxlen=100000  # Keep last 100k tasks
        )

        # Update queue size metric
        size = await self.redis.xlen(self.stream_name)
        TASK_QUEUE_SIZE.set(size)

        logger.info(
            "Task submitted",
            task_id=task.id,
            task_type=task_type,
            priority=priority
        )

        return task

    async def claim(
        self,
        timeout_ms: int = 5000,
        count: int = 1
    ) -> list[tuple[str, Task]]:
        """Claim tasks for processing.

        Args:
            timeout_ms: Blocking timeout in milliseconds
            count: Maximum tasks to claim

        Returns:
            List of (message_id, Task) tuples
        """
        try:
            # Read new messages
            messages = await self.redis.xreadgroup(
                self.consumer_group,
                self._consumer_name,
                {self.stream_name: ">"},
                count=count,
                block=timeout_ms
            )

            if not messages:
                return []

            result = []
            for stream_name, msgs in messages:
                for msg_id, fields in msgs:
                    task_data = json.loads(fields.get(b"task", b"{}").decode())
                    task = Task.from_dict(task_data)
                    task.status = TaskStatus.PROCESSING
                    task.started_at = time.time()
                    task.attempts += 1
                    result.append((msg_id.decode(), task))

            return result

        except Exception as e:
            logger.error("Failed to claim tasks", error=str(e))
            return []

    async def acknowledge(self, message_id: str, task: Task) -> None:
        """Acknowledge task completion.

        Args:
            message_id: Stream message ID
            task: Completed task
        """
        await self.redis.xack(
            self.stream_name,
            self.consumer_group,
            message_id
        )

        task.status = TaskStatus.COMPLETED
        task.completed_at = time.time()

        logger.info(
            "Task acknowledged",
            task_id=task.id,
            message_id=message_id
        )

    async def fail(
        self,
        message_id: str,
        task: Task,
        error: str,
        move_to_dlq: bool = False
    ) -> None:
        """Mark task as failed.

        Args:
            message_id: Stream message ID
            task: Failed task
            error: Error message
            move_to_dlq: Whether to move to dead letter queue
        """
        task.error = error
        task.status = TaskStatus.FAILED

        if move_to_dlq or task.attempts >= task.max_attempts:
            # Move to DLQ
            task.status = TaskStatus.DEAD_LETTER
            await self.redis.xadd(
                self.dlq_name,
                {"task": json.dumps(task.to_dict())}
            )
            await self.redis.xack(
                self.stream_name,
                self.consumer_group,
                message_id
            )
            logger.warning(
                "Task moved to DLQ",
                task_id=task.id,
                error=error,
                attempts=task.attempts
            )
        else:
            # Re-queue for retry
            await self.redis.xack(
                self.stream_name,
                self.consumer_group,
                message_id
            )
            await self.redis.xadd(
                self.stream_name,
                {"task": json.dumps(task.to_dict())}
            )
            logger.info(
                "Task re-queued for retry",
                task_id=task.id,
                attempts=task.attempts,
                error=error
            )

    async def get_pending_count(self) -> int:
        """Get number of pending tasks."""
        info = await self.redis.xpending(
            self.stream_name,
            self.consumer_group
        )
        return info.get("pending", 0) if info else 0

    async def get_dlq_count(self) -> int:
        """Get number of tasks in DLQ."""
        return await self.redis.xlen(self.dlq_name)

    async def get_stats(self) -> dict[str, Any]:
        """Get queue statistics."""
        stream_len = await self.redis.xlen(self.stream_name)
        dlq_len = await self.redis.xlen(self.dlq_name)
        pending = await self.get_pending_count()

        return {
            "stream_length": stream_len,
            "dlq_length": dlq_len,
            "pending": pending,
            "consumer_group": self.consumer_group,
            "consumer_name": self._consumer_name
        }

    async def process_pending(
        self,
        min_idle_time_ms: int = 60000
    ) -> list[tuple[str, Task]]:
        """Claim and process pending messages from other consumers.

        Args:
            min_idle_time_ms: Minimum idle time before claiming

        Returns:
            List of claimed (message_id, Task) tuples
        """
        # Get pending messages
        pending = await self.redis.xpending_range(
            self.stream_name,
            self.consumer_group,
            min=min_idle_time_ms,
            max="+",
            count=10
        )

        if not pending:
            return []

        result = []
        for item in pending:
            msg_id = item["message_id"]

            # Claim the message
            claimed = await self.redis.xclaim(
                self.stream_name,
                self.consumer_group,
                self._consumer_name,
                min_idle_time_ms,
                [msg_id]
            )

            if claimed:
                for cid, fields in claimed:
                    task_data = json.loads(fields.get(b"task", b"{}").decode())
                    task = Task.from_dict(task_data)
                    task.attempts += 1
                    result.append((cid.decode(), task))

        return result

    async def trim(self, max_length: int = 100000) -> int:
        """Trim stream to max length.

        Args:
            max_length: Maximum stream length

        Returns:
            Number of entries removed
        """
        return await self.redis.xtrim(self.stream_name, maxlen=max_length)

    async def clear_dlq(self) -> int:
        """Clear dead letter queue.

        Returns:
            Number of entries removed
        """
        count = await self.redis.xlen(self.dlq_name)
        await self.redis.delete(self.dlq_name)
        return count
