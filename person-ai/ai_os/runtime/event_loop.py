"""EventLoop - the persistent runtime core of AI OS.

Implements a long-running asyncio coroutine that processes events from various sources,
manages goal lifecycle, and integrates with all system components.
"""

from __future__ import annotations

import asyncio
import signal
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Set
import structlog

from ai_os.core.model_router import ModelRouter, TaskType
from ai_os.planning.goal_manager import GoalManager, Goal, GoalStatus
from ai_os.persistence.goal_persistence import GoalPersistence
from ai_os.agents.manager import AgentManager
from ai_os.improvement.perf_analyzer import PerfAnalyzer
from ai_os.improvement.eval_store import EvalStore

logger = structlog.get_logger()


class EventType(Enum):
    """Types of system events."""
    GOAL_SUBMITTED = "goal_submitted"
    GOAL_COMPLETE = "goal_complete"
    TASK_COMPLETE = "task_complete"
    CRON = "cron"
    WEBHOOK = "webhook"
    PUBSUB = "pubsub"
    AGENT_HEARTBEAT = "agent_heartbeat"
    SYSTEM_SHUTDOWN = "system_shutdown"


@dataclass
class SystemEvent:
    """System event for inter-component communication."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    type: EventType = EventType.GOAL_SUBMITTED
    payload: Dict[str, Any] = field(default_factory=dict)
    source: str = ""
    session_id: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    priority: int = 5  # 1-10, where 1 is highest priority


class EventLoop:
    """Main event loop for AI OS - the persistent runtime core."""
    
    def __init__(
        self,
        model_router: ModelRouter,
        goal_manager: GoalManager,
        goal_persistence: GoalPersistence,
        agent_manager: AgentManager,
        perf_analyzer: PerfAnalyzer,
        eval_store: EvalStore
    ):
        """Initialize the event loop.
        
        Args:
            model_router: Router for LLM calls
            goal_manager: Manager for goal lifecycle
            goal_persistence: Persistence layer for goals
            agent_manager: Manager for agent lifecycle
            perf_analyzer: Performance analyzer for self-improvement
            eval_store: Store for evaluation results
        """
        self.model_router = model_router
        self.goal_manager = goal_manager
        self.goal_persistence = goal_persistence
        self.agent_manager = agent_manager
        self.perf_analyzer = perf_analyzer
        self.eval_store = eval_store
        
        self._running = False
        self._event_queue: asyncio.Queue[SystemEvent] = asyncio.Queue()
        self._tasks: Set[asyncio.Task] = set()
        self._logger = logger.bind(component="event_loop")
        
        # Setup signal handlers for graceful shutdown
        signal.signal(signal.SIGTERM, self._signal_handler)
        signal.signal(signal.SIGINT, self._signal_handler)
    
    async def _startup(self) -> None:
        """Initialize all system components and start event sources."""
        self._logger.info("Starting EventLoop")
        
        # Connect to databases and services would happen here
        # In a real implementation, we'd initialize connections to:
        # - PostgreSQL (via goal_persistence.db_pool)
        # - Redis
        # - Qdrant
        # - Neo4j
        
        # Load pending goals from persistence and re-enqueue
        await self._load_and_reenqueue_pending_goals()
        
        # Start event sources (would be implemented as background tasks)
        # For now, we'll simulate with placeholder tasks
        self._logger.info("EventLoop startup complete")
    
    async def _shutdown(self) -> None:
        """Gracefully shutdown the event loop."""
        self._logger.info("Shutting down EventLoop")
        self._running = False
        
        # Wait for current event processing to complete (with timeout)
        if self._tasks:
            await asyncio.wait_for(
                asyncio.gather(*self._tasks, return_exceptions=True),
                timeout=30.0
            )
        
        # Checkpoint all active agents
        await self.agent_manager.checkpoint_all()
        
        # Save all in-progress goals
        await self.goal_persistence.save_all()
        
        # Flush pending log records (handled by structlog)
        self._logger.info("EventLoop shutdown complete")
    
    def _signal_handler(self, signum, frame) -> None:
        """Handle shutdown signals."""
        self._logger.info("Received shutdown signal", signal=signum)
        asyncio.create_task(self._shutdown())
    
    async def _load_and_reenqueue_pending_goals(self) -> None:
        """Load pending goals from persistence and re-enqueue them."""
        try:
            pending_goals = await self.goal_persistence.load_pending()
            for goal in pending_goals:
                # Re-enqueue as GOAL_SUBMITTED event
                event = SystemEvent(
                    type=EventType.GOAL_SUBMITTED,
                    payload={"goal": goal.to_dict()},
                    source="persistence_recovery",
                    session_id=goal.session_id
                )
                await self.emit(event)
            
            self._logger.info(
                "Re-enqueued pending goals from persistence",
                count=len(pending_goals)
            )
        except Exception as e:
            self._logger.error(
                "Failed to load pending goals from persistence",
                error=str(e)
            )
    
    async def emit(self, event: SystemEvent) -> None:
        """Emit an event to the event loop.
        
        Args:
            event: SystemEvent to emit
        """
        await self._event_queue.put(event)
        self._logger.debug(
            "Event emitted",
            event_id=event.id,
            event_type=event.type.value,
            source=event.source
        )
    
    async def _process_event(self, event: SystemEvent) -> None:
        """Process a single system event.
        
        Args:
            event: SystemEvent to process
        """
        self._logger.info(
            "Processing event",
            event_id=event.id,
            event_type=event.type.value,
            source=event.source
        )
        
        try:
            if event.type == EventType.GOAL_SUBMITTED:
                await self._handle_goal_submitted(event)
            elif event.type == EventType.GOAL_COMPLETE:
                await self._handle_goal_complete(event)
            elif event.type == EventType.TASK_COMPLETE:
                await self._handle_task_complete(event)
            elif event.type == EventType.CRON:
                await self._handle_cron_event(event)
            elif event.type == EventType.WEBHOOK:
                await self._handle_webhook_event(event)
            elif event.type == EventType.PUBSUB:
                await self._handle_pubsub_event(event)
            elif event.type == EventType.AGENT_HEARTBEAT:
                await self._handle_agent_heartbeat(event)
            elif event.type == EventType.SYSTEM_SHUTDOWN:
                await self._handle_system_shutdown(event)
            else:
                self._logger.warning(
                    "Unknown event type",
                    event_type=event.type.value
                )
        except Exception as e:
            self._logger.error(
                "Failed to process event",
                error=str(e),
                event_id=event.id,
                event_type=event.type.value,
                exc_info=True
            )
    
    async def _handle_goal_submitted(self, event: SystemEvent) -> None:
        """Handle a goal submitted event.
        
        Args:
            event: GOAL_SUBMITTED system event
        """
        try:
            goal_data = event.payload.get("goal", {})
            if not goal_data:
                self._logger.warning("Goal submitted with empty payload")
                return
            
            # Create G
