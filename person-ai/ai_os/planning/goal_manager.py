"""Goal Manager for AI OS Phase 2.

Manages goal lifecycle including submission, priority computation,
conflict detection, and status transitions.
"""

import asyncio
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Optional

import structlog

from ai_os.cognitive.reasoning_engine import ReasoningEngine, ReasoningRequest
from ai_os.models.router import ModelRouter

logger = structlog.get_logger()


class GoalStatus(Enum):
    """Status of a goal."""
    PENDING = "pending"
    ACTIVE = "active"
    BLOCKED = "blocked"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    CONFLICTED = "conflicted"


class ConflictSeverity(Enum):
    """Severity of a goal conflict."""
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


@dataclass
class ConflictReport:
    """Report of conflicting goals.

    Attributes:
        id: Unique conflict identifier
        goal_id: Primary goal ID
        conflicting_goal_ids: List of conflicting goal IDs
        severity: Conflict severity level
        reason: Explanation of the conflict
        suggested_resolution: Suggested way to resolve
        detected_at: When the conflict was detected
    """
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    goal_id: str = ""
    conflicting_goal_ids: list[str] = field(default_factory=list)
    severity: ConflictSeverity = ConflictSeverity.MEDIUM
    reason: str = ""
    suggested_resolution: str = ""
    detected_at: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "goal_id": self.goal_id,
            "conflicting_goal_ids": self.conflicting_goal_ids,
            "severity": self.severity.value,
            "reason": self.reason,
            "suggested_resolution": self.suggested_resolution,
            "detected_at": self.detected_at.isoformat()
        }


@dataclass
class Goal:
    """A goal to be achieved by the system.

    Attributes:
        id: Unique goal identifier
        user_id: ID of the user who submitted the goal
        session_id: Session identifier
        description: Natural language description
        user_priority: Priority set by user (1-10)
        deadline: Optional deadline
        status: Current status
        computed_priority: System-computed priority score
        created_at: Creation timestamp
        updated_at: Last update timestamp
        metadata: Additional metadata
    """
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str = ""
    session_id: str = ""
    description: str = ""
    user_priority: int = 5
    deadline: Optional[datetime] = None
    status: GoalStatus = GoalStatus.PENDING
    computed_priority: float = 0.0
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "user_id": self.user_id,
            "session_id": self.session_id,
            "description": self.description,
            "user_priority": self.user_priority,
            "deadline": self.deadline.isoformat() if self.deadline else None,
            "status": self.status.value,
            "computed_priority": self.computed_priority,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "metadata": self.metadata
        }


class GoalManager:
    """Manager for goals and their lifecycle.

    Handles goal submission, priority computation, conflict detection,
    and status transitions. Integrates with Redis for priority queue
    and PostgreSQL for persistence.

    Attributes:
        db_pool: PostgreSQL connection pool
        redis_client: Redis client for priority queue
        model_router: Model router for conflict detection
        reasoning_engine: Reasoning engine for goal analysis
    """

    def __init__(
        self,
        db_pool: Optional[Any] = None,
        redis_client: Optional[Any] = None,
        model_router: Optional[ModelRouter] = None,
        reasoning_engine: Optional[ReasoningEngine] = None
    ):
        """Initialize goal manager.

        Args:
            db_pool: PostgreSQL asyncpg pool
            redis_client: Redis client
            model_router: Model router for LLM calls
            reasoning_engine: Reasoning engine
        """
        self.db_pool = db_pool
        self.redis = redis_client
        self.model_router = model_router
        self.reasoning_engine = reasoning_engine
        self.logger = logger.bind(component="goal_manager")

        # In-memory cache for goals (for testing without DB)
        self._goals: dict[str, Goal] = {}
        self._conflicts: dict[str, ConflictReport] = {}

    def _compute_priority(
        self,
        user_priority: int,
        deadline: Optional[datetime],
        created_at: datetime
    ) -> float:
        """Compute system priority score.

        Formula: user_priority × urgency × age_boost

        Args:
            user_priority: User-set priority (1-10)
            deadline: Optional deadline
            created_at: When goal was created

        Returns:
            Computed priority score
        """
        # Normalize user priority to 0-1
        normalized_priority = user_priority / 10.0

        # Calculate urgency based on deadline
        urgency = 1.0
        if deadline:
            now = datetime.utcnow()
            time_remaining = (deadline - now).total_seconds()
            if time_remaining < 0:
                urgency = 2.0  # Overdue
            elif time_remaining < 3600:  # Less than 1 hour
                urgency = 1.5
            elif time_remaining < 86400:  # Less than 1 day
                urgency = 1.2
            else:
                urgency = 1.0

        # Age boost (older goals get slight boost)
        age_hours = (datetime.utcnow() - created_at).total_seconds() / 3600
        age_boost = 1.0 + min(age_hours / 24, 0.2)  # Max 20% boost after 24h

        # Compute final priority
        computed = normalized_priority * urgency * age_boost

        return round(min(computed, 2.0), 3)  # Cap at 2.0

    async def submit_goal(
        self,
        description: str,
        user_id: str,
        session_id: str,
        user_priority: int = 5,
        deadline: Optional[datetime] = None,
        metadata: Optional[dict[str, Any]] = None
    ) -> tuple[Goal, Optional[ConflictReport]]:
        """Submit a new goal.

        Args:
            description: Goal description
            user_id: User identifier
            session_id: Session identifier
            user_priority: User priority (1-10)
            deadline: Optional deadline
            metadata: Additional metadata

        Returns:
            Tuple of (Goal, Optional[ConflictReport])
        """
        # Validate priority
        user_priority = max(1, min(10, user_priority))

        # Create goal
        goal = Goal(
            user_id=user_id,
            session_id=session_id,
            description=description,
            user_priority=user_priority,
            deadline=deadline,
            metadata=metadata or {},
            computed_priority=self._compute_priority(user_priority, deadline, datetime.utcnow())
        )

        self.logger.info(
            "Goal submitted",
            goal_id=goal.id,
            user_id=user_id,
            priority=goal.computed_priority
        )

        # Check for conflicts
        conflict = await self._check_conflicts(goal)

        if conflict and conflict.severity == ConflictSeverity.HIGH:
            goal.status = GoalStatus.CONFLICTED
            self._conflicts[conflict.id] = conflict

        # Store goal
        self._goals[goal.id] = goal

        # Persist to database
        if self.db_pool:
            await self._persist_goal(goal)

        # Add to priority queue
        if self.redis:
            await self._add_to_queue(goal)

        return goal, conflict

    async def _check_conflicts(self, new_goal: Goal) -> Optional[ConflictReport]:
        """Check for conflicts with existing goals.

        Args:
            new_goal: New goal to check

        Returns:
            ConflictReport if conflict found, None otherwise
        """
        conflicts = []
        severity = ConflictSeverity.LOW

        for existing in self._goals.values():
            if existing.id == new_goal.id:
                continue
            if existing.status in (GoalStatus.COMPLETED, GoalStatus.CANCELLED):
                continue

            # Check for resource conflicts
            if self._has_resource_conflict(new_goal, existing):
                conflicts.append(existing.id)
                severity = ConflictSeverity.HIGH

            # Check for timing conflicts
            elif self._has_timing_conflict(new_goal, existing):
                conflicts.append(existing.id)
                if severity < ConflictSeverity.MEDIUM:
                    severity = ConflictSeverity.MEDIUM

            # Check for semantic conflicts using model
            elif await self._has_semantic_conflict(new_goal, existing):
                conflicts.append(existing.id)
                if severity < ConflictSeverity.LOW:
                    severity = ConflictSeverity.LOW

        if conflicts:
            return ConflictReport(
                goal_id=new_goal.id,
                conflicting_goal_ids=conflicts,
                severity=severity,
                reason=f"Goal conflicts with {len(conflicts)} existing goal(s)",
                suggested_resolution="Consider rescheduling or cancelling conflicting goals"
            )

        return None

    def _has_resource_conflict(self, goal1: Goal, goal2: Goal) -> bool:
        """Check if two goals have resource conflicts."""
        # Check for same session (can't run multiple goals in same session)
        if goal1.session_id == goal2.session_id:
            if goal1.status == GoalStatus.ACTIVE or goal2.status == GoalStatus.ACTIVE:
                return True
        return False

    def _has_timing_conflict(self, goal1: Goal, goal2: Goal) -> bool:
        """Check if two goals have timing conflicts."""
        if not goal1.deadline or not goal2.deadline:
            return False

        # Check if deadlines are very close
        time_diff = abs((goal1.deadline - goal2.deadline).total_seconds())
        return time_diff < 300  # 5 minutes

    async def _has_semantic_conflict(self, goal1: Goal, goal2: Goal) -> bool:
        """Check for semantic conflicts using LLM."""
        if not self.model_router:
            return False

        # Simple keyword-based check first
        words1 = set(goal1.description.lower().split())
        words2 = set(goal2.description.lower().split())
        overlap = len(words1 & words2) / max(len(words1), len(words2))

        if overlap < 0.3:
            return False

        # Use LLM for semantic similarity
        try:
            from ai_os.models.router import GenerationRequest

            prompt = f"""Compare these two goals for potential conflicts:

Goal 1: {goal1.description}
Goal 2: {goal2.description}

Do these goals conflict or interfere with each other? Respond with just "YES" or "NO"."""

            request = GenerationRequest(
                messages=[{"role": "user", "content": prompt}],
                max_tokens=10,
                temperature=0.1
            )

            response = await self.model_router.generate(request)
            return "YES" in response.content.upper()

        except Exception as e:
            self.logger.warning(f"Semantic conflict check failed: {e}")
            return False

    async def _persist_goal(self, goal: Goal) -> None:
        """Persist goal to database."""
        if not self.db_pool:
            return

        try:
            async with self.db_pool.acquire() as conn:
                await conn.execute(
                    """
                    INSERT INTO goals (
                        id, user_id, session_id, description, user_priority,
                        deadline, status, computed_priority, created_at, updated_at, metadata
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)
                    ON CONFLICT (id) DO UPDATE SET
                        status = EXCLUDED.status,
                        computed_priority = EXCLUDED.computed_priority,
                        updated_at = EXCLUDED.updated_at
                    """,
                    goal.id, goal.user_id, goal.session_id, goal.description,
                    goal.user_priority, goal.deadline, goal.status.value,
                    goal.computed_priority, goal.created_at, goal.updated_at,
                    goal.metadata
                )
        except Exception as e:
            self.logger.error("Failed to persist goal", error=str(e))

    async def _add_to_queue(self, goal: Goal) -> None:
        """Add goal to Redis priority queue."""
        if not self.redis:
            return

        try:
            # Use sorted set with computed priority as score
            await self.redis.zadd(
                "goals:pending",
                {goal.id: goal.computed_priority}
            )
        except Exception as e:
            self.logger.error("Failed to add to queue", error=str(e))

    async def get_goal(self, goal_id: str) -> Optional[Goal]:
        """Get a goal by ID.

        Args:
            goal_id: Goal identifier

        Returns:
            Goal if found, None otherwise
        """
        # Check cache first
        if goal_id in self._goals:
            return self._goals[goal_id]

        # Query database
        if self.db_pool:
            try:
                async with self.db_pool.acquire() as conn:
                    row = await conn.fetchrow(
                        "SELECT * FROM goals WHERE id = $1",
                        goal_id
                    )
                    if row:
                        goal = self._row_to_goal(row)
                        self._goals[goal_id] = goal
                        return goal
            except Exception as e:
                self.logger.error("Failed to get goal", error=str(e))

        return None

    async def list_goals(
        self,
        user_id: Optional[str] = None,
        status: Optional[GoalStatus] = None,
        min_priority: Optional[float] = None,
        limit: int = 50,
        offset: int = 0
    ) -> list[Goal]:
        """List goals with filtering.

        Args:
            user_id: Filter by user
            status: Filter by status
            min_priority: Minimum computed priority
            limit: Maximum results
            offset: Result offset

        Returns:
            List of matching goals
        """
        goals = []

        # Filter from cache
        for goal in self._goals.values():
            if user_id and goal.user_id != user_id:
                continue
            if status and goal.status != status:
                continue
            if min_priority and goal.computed_priority < min_priority:
                continue
            goals.append(goal)

        # Sort by computed priority descending
        goals.sort(key=lambda g: g.computed_priority, reverse=True)

        return goals[offset:offset + limit]

    async def update_status(
        self,
        goal_id: str,
        new_status: GoalStatus,
        reason: str = ""
    ) -> Optional[Goal]:
        """Update goal status.

        Args:
            goal_id: Goal identifier
            new_status: New status
            reason: Reason for change

        Returns:
            Updated goal if found
        """
        goal = await self.get_goal(goal_id)
        if not goal:
            return None

        old_status = goal.status
        goal.status = new_status
        goal.updated_at = datetime.utcnow()

        self.logger.info(
            "Goal status updated",
            goal_id=goal_id,
            old_status=old_status.value,
            new_status=new_status.value,
            reason=reason
        )

        # Persist change
        if self.db_pool:
            await self._persist_goal(goal)

        # Update queue
        if self.redis:
            if new_status == GoalStatus.ACTIVE:
                await self.redis.zrem("goals:pending", goal_id)
            elif new_status == GoalStatus.PENDING:
                await self._add_to_queue(goal)

        return goal

    async def cancel_goal(self, goal_id: str) -> tuple[Optional[Goal], int]:
        """Cancel a goal and cascade to dependents.

        Args:
            goal_id: Goal identifier

        Returns:
            Tuple of (cancelled goal, number of affected tasks)
        """
        goal = await self.get_goal(goal_id)
        if not goal:
            return None, 0

        if goal.status in (GoalStatus.COMPLETED, GoalStatus.CANCELLED):
            return goal, 0

        # Update goal status
        goal.status = GoalStatus.CANCELLED
        goal.updated_at = datetime.utcnow()

        # Persist
        if self.db_pool:
            await self._persist_goal(goal)

        # Remove from queue
        if self.redis:
            await self.redis.zrem("goals:pending", goal_id)

        # Cascade to tasks (would be handled by task scheduler)
        affected_count = await self._cascade_cancellation(goal_id)

        self.logger.info(
            "Goal cancelled",
            goal_id=goal_id,
            affected_tasks=affected_count
        )

        return goal, affected_count

    async def _cascade_cancellation(self, goal_id: str) -> int:
        """Cascade cancellation to tasks.

        Args:
            goal_id: Goal identifier

        Returns:
            Number of affected tasks
        """
        if not self.db_pool:
            return 0

        try:
            async with self.db_pool.acquire() as conn:
                result = await conn.execute(
                    """
                    UPDATE tasks
                    SET status = 'BLOCKED', updated_at = NOW()
                    WHERE goal_id = $1 AND status NOT IN ('COMPLETED', 'FAILED')
                    """,
                    goal_id
                )
                # Extract count from result
                return 0  # Would parse result in production
        except Exception as e:
            self.logger.error("Failed to cascade cancellation", error=str(e))
            return 0

    async def resolve_conflict(
        self,
        conflict_id: str,
        resolution: str,
        cancel_conflicting: Optional[list[str]] = None
    ) -> bool:
        """Resolve a conflict.

        Args:
            conflict_id: Conflict identifier
            resolution: Resolution strategy
            cancel_conflicting: Goals to cancel

        Returns:
            True if resolved
        """
        conflict = self._conflicts.get(conflict_id)
        if not conflict:
            return False

        # Cancel conflicting goals if specified
        if cancel_conflicting:
            for goal_id in cancel_conflicting:
                await self.cancel_goal(goal_id)

        # Update goal status
        goal = await self.get_goal(conflict.goal_id)
        if goal:
            goal.status = GoalStatus.PENDING
            if self.db_pool:
                await self._persist_goal(goal)

        # Mark conflict as resolved
        del self._conflicts[conflict_id]

        self.logger.info(
            "Conflict resolved",
            conflict_id=conflict_id,
            resolution=resolution
        )

        return True

    async def get_next_goal(self) -> Optional[Goal]:
        """Get the next goal from the priority queue.

        Returns:
            Highest priority pending goal
        """
        if self.redis:
            try:
                # Get highest priority goal from sorted set
                result = await self.redis.zrevrange(
                    "goals:pending", 0, 0, withscores=True
                )
                if result:
                    goal_id = result[0][0].decode() if isinstance(result[0][0], bytes) else result[0][0]
                    return await self.get_goal(goal_id)
            except Exception as e:
                self.logger.error("Failed to get next goal from queue", error=str(e))

        # Fallback: get from cache
        pending = [
            g for g in self._goals.values()
            if g.status == GoalStatus.PENDING
        ]
        if pending:
            return max(pending, key=lambda g: g.computed_priority)

        return None

    def _row_to_goal(self, row: Any) -> Goal:
        """Convert database row to Goal."""
        return Goal(
            id=str(row['id']),
            user_id=str(row['user_id']),
            session_id=str(row['session_id']),
            description=row['description'],
            user_priority=row['user_priority'],
            deadline=row['deadline'],
            status=GoalStatus(row['status']),
            computed_priority=row['computed_priority'],
            created_at=row['created_at'],
            updated_at=row['updated_at'],
            metadata=row['metadata'] or {}
        )

    async def get_status_summary(self, goal_id: str) -> dict[str, Any]:
        """Get status summary for a goal.

        Args:
            goal_id: Goal identifier

        Returns:
            Status summary dictionary
        """
        goal = await self.get_goal(goal_id)
        if not goal:
            return {"error": "Goal not found"}

        # Get task counts
        task_counts = {"total": 0, "completed": 0, "running": 0, "pending": 0}

        if self.db_pool:
            try:
                async with self.db_pool.acquire() as conn:
                    rows = await conn.fetch(
                        """
                        SELECT status, COUNT(*) as count
                        FROM tasks
                        WHERE goal_id = $1
                        GROUP BY status
                        """,
                        goal_id
                    )
                    for row in rows:
                        task_counts["total"] += row['count']
                        status = row['status'].lower()
                        if status == 'completed':
                            task_counts["completed"] = row['count']
                        elif status == 'running':
                            task_counts["running"] = row['count']
                        elif status in ('pending', 'ready'):
                            task_counts["pending"] += row['count']
            except Exception as e:
                self.logger.error("Failed to get task counts", error=str(e))

        # Calculate progress
        total = task_counts["total"]
        completed = task_counts["completed"]
        progress_percent = (completed / total * 100) if total > 0 else 0

        return {
            "goal_id": goal_id,
            "status": goal.status.value,
            "progress": {
                "percent": round(progress_percent, 1),
                "completed_tasks": completed,
                "total_tasks": total
            },
            "computed_priority": goal.computed_priority,
            "created_at": goal.created_at.isoformat(),
            "updated_at": goal.updated_at.isoformat()
        }
