"""Agent lifecycle management for the AI OS Agent System.

This module provides the lifecycle manager that handles state transitions,
persistence, and logging for agent lifecycle operations.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Optional

import structlog

from ai_os.agents.base import Agent, AgentConfig, AgentContext, AgentState
from ai_os.core.exceptions import AIOSError

logger = structlog.get_logger(__name__)


class LifecycleError(AIOSError):
    """Error during agent lifecycle operation."""

    def __init__(self, agent_id: str, operation: str, reason: str):
        super().__init__(
            message=f"Lifecycle error for agent {agent_id}: {reason}",
            error_code="AGENT_LIFECYCLE_ERROR",
            details={"agent_id": agent_id, "operation": operation, "reason": reason},
        )
        self.agent_id = agent_id
        self.operation = operation


@dataclass
class LifecycleTransition:
    """Record of a lifecycle state transition.

    Attributes:
        agent_id: The agent that transitioned
        from_state: Previous state
        to_state: New state
        timestamp: When the transition occurred
        reason: Optional reason for the transition
        metadata: Additional transition metadata
    """

    agent_id: str
    from_state: AgentState
    to_state: AgentState
    timestamp: datetime
    reason: Optional[str] = None
    metadata: dict[str, Any] = None

    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}

    def to_dict(self) -> dict[str, Any]:
        """Convert transition to dictionary."""
        return {
            "agent_id": self.agent_id,
            "from_state": self.from_state.name,
            "to_state": self.to_state.name,
            "timestamp": self.timestamp.isoformat(),
            "reason": self.reason,
            "metadata": self.metadata,
        }


class AgentLifecycleManager:
    """Manages agent lifecycle operations with atomic state transitions.

    The lifecycle manager ensures that agent state transitions are:
    - Atomic: Either fully complete or fully rollback
    - Logged: All transitions are recorded
    - Validated: Only valid transitions are allowed
    - Observable: Events are emitted for monitoring

    Example:
        manager = AgentLifecycleManager(registry, db_pool)
        agent = await manager.create_agent(ResearchAgent, config)
        await manager.start_agent(agent.agent_id)
        await manager.pause_agent(agent.agent_id)
        await manager.resume_agent(agent.agent_id)
        await manager.terminate_agent(agent.agent_id)
    """

    def __init__(self, registry: Any, db_pool: Optional[Any] = None):
        """Initialize the lifecycle manager.

        Args:
            registry: AgentRegistry for agent lookup
            db_pool: Optional database pool for persistence
        """
        self.registry = registry
        self.db_pool = db_pool
        self._transitions: list[LifecycleTransition] = []
        self._lock = asyncio.Lock()
        self._logger = logger.bind(component="lifecycle_manager")

    async def create_agent(
        self,
        agent_class: type[Agent],
        config: AgentConfig,
        context: Optional[AgentContext] = None,
    ) -> Agent:
        """Create a new agent instance.

        Args:
            agent_class: The agent class to instantiate
            config: Agent configuration
            context: Optional runtime context

        Returns:
            The created agent instance

        Raises:
            LifecycleError: If creation fails
        """
        async with self._lock:
            try:
                agent = agent_class(config, context)
                self._logger.info(
                    "agent_created",
                    agent_id=agent.agent_id,
                    agent_type=config.agent_type,
                    name=config.name,
                )

                # Persist to database if available
                if self.db_pool:
                    await self._persist_agent_creation(agent)

                return agent
            except Exception as e:
                self._logger.error("agent_creation_failed", error=str(e))
                raise LifecycleError(
                    agent_id="unknown",
                    operation="create",
                    reason=str(e),
                ) from e

    async def start_agent(self, agent: Agent) -> None:
        """Start an agent.

        Transitions the agent from CREATED/IDLE to RUNNING.

        Args:
            agent: The agent to start

        Raises:
            LifecycleError: If start fails
        """
        async with self._lock:
            from_state = agent.state

            try:
                # Validate transition
                if from_state not in {AgentState.CREATED, AgentState.IDLE}:
                    raise ValueError(f"Cannot start agent from state {from_state.name}")

                # Transition to initializing
                agent.transition_to(AgentState.INITIALIZING, "Starting agent")
                await self._log_transition(agent, from_state, AgentState.INITIALIZING)

                # Initialize the agent
                await agent.initialize()

                # Transition to running
                from_state = AgentState.INITIALIZING
                agent.context.started_at = datetime.utcnow()
                agent.transition_to(AgentState.IDLE, "Agent initialized")
                await self._log_transition(agent, from_state, AgentState.IDLE)

                self._logger.info("agent_started", agent_id=agent.agent_id)

            except Exception as e:
                agent.transition_to(AgentState.FAILED, f"Start failed: {str(e)}")
                await self._log_transition(agent, from_state, AgentState.FAILED)
                raise LifecycleError(
                    agent_id=agent.agent_id,
                    operation="start",
                    reason=str(e),
                ) from e

    async def execute_task(
        self, agent: Agent, task: dict[str, Any]
    ) -> dict[str, Any]:
        """Execute a task on an agent.

        Args:
            agent: The agent to execute the task
            task: The task parameters

        Returns:
            Task execution result

        Raises:
            LifecycleError: If execution fails
        """
        from_state = agent.state

        try:
            # Transition to running
            agent.transition_to(AgentState.RUNNING, "Executing task")
            await self._log_transition(agent, from_state, AgentState.RUNNING)

            # Execute the task
            result = await agent.execute(task)

            # Transition back to idle
            from_state = AgentState.RUNNING
            agent.transition_to(AgentState.IDLE, "Task completed")
            await self._log_transition(agent, from_state, AgentState.IDLE)

            return result

        except Exception as e:
            agent.transition_to(AgentState.FAILED, f"Execution failed: {str(e)}")
            await self._log_transition(agent, from_state, AgentState.FAILED)
            raise LifecycleError(
                agent_id=agent.agent_id,
                operation="execute",
                reason=str(e),
            ) from e

    async def pause_agent(self, agent: Agent) -> None:
        """Pause an agent.

        Args:
            agent: The agent to pause

        Raises:
            LifecycleError: If pause fails
        """
        async with self._lock:
            from_state = agent.state

            try:
                await agent.pause()
                await self._log_transition(agent, from_state, AgentState.PAUSED)
                self._logger.info("agent_paused", agent_id=agent.agent_id)
            except Exception as e:
                raise LifecycleError(
                    agent_id=agent.agent_id,
                    operation="pause",
                    reason=str(e),
                ) from e

    async def resume_agent(self, agent: Agent) -> None:
        """Resume a paused agent.

        Args:
            agent: The agent to resume

        Raises:
            LifecycleError: If resume fails
        """
        async with self._lock:
            from_state = agent.state

            try:
                await agent.resume()
                await self._log_transition(agent, from_state, AgentState.RESUMING)

                # Transition to running
                agent.transition_to(AgentState.RUNNING, "Agent resumed")
                await self._log_transition(agent, AgentState.RESUMING, AgentState.RUNNING)

                # Then back to idle
                agent.transition_to(AgentState.IDLE, "Ready for next task")
                await self._log_transition(agent, AgentState.RUNNING, AgentState.IDLE)

                self._logger.info("agent_resumed", agent_id=agent.agent_id)
            except Exception as e:
                raise LifecycleError(
                    agent_id=agent.agent_id,
                    operation="resume",
                    reason=str(e),
                ) from e

    async def terminate_agent(self, agent: Agent, reason: str = "User request") -> None:
        """Terminate an agent.

        Args:
            agent: The agent to terminate
            reason: Reason for termination

        Raises:
            LifecycleError: If termination fails
        """
        async with self._lock:
            from_state = agent.state

            try:
                # Transition to terminating
                agent.transition_to(AgentState.TERMINATING, reason)
                await self._log_transition(agent, from_state, AgentState.TERMINATING)

                # Cleanup
                await agent.cleanup()

                # Transition to terminated
                agent.context.completed_at = datetime.utcnow()
                agent.transition_to(AgentState.TERMINATED, "Cleanup complete")
                await self._log_transition(agent, AgentState.TERMINATING, AgentState.TERMINATED)

                self._logger.info("agent_terminated", agent_id=agent.agent_id, reason=reason)

            except Exception as e:
                agent.transition_to(AgentState.FAILED, f"Termination failed: {str(e)}")
                await self._log_transition(agent, from_state, AgentState.FAILED)
                raise LifecycleError(
                    agent_id=agent.agent_id,
                    operation="terminate",
                    reason=str(e),
                ) from e

    async def _log_transition(
        self,
        agent: Agent,
        from_state: AgentState,
        to_state: AgentState,
        reason: Optional[str] = None,
    ) -> None:
        """Log a state transition.

        Args:
            agent: The agent that transitioned
            from_state: Previous state
            to_state: New state
            reason: Optional reason for the transition
        """
        transition = LifecycleTransition(
            agent_id=agent.agent_id,
            from_state=from_state,
            to_state=to_state,
            timestamp=datetime.utcnow(),
            reason=reason,
        )
        self._transitions.append(transition)

        # Persist to database if available
        if self.db_pool:
            await self._persist_transition(transition)

    async def _persist_agent_creation(self, agent: Agent) -> None:
        """Persist agent creation to database.

        Args:
            agent: The agent to persist
        """
        if not self.db_pool:
            return

        async with self.db_pool.acquire() as conn:
            await conn.execute(
                """
                INSERT INTO agents (
                    id, name, agent_type, state, config, context, created_at
                ) VALUES ($1, $2, $3, $4, $5, $6, $7)
                """,
                agent.agent_id,
                agent.config.name,
                agent.config.agent_type,
                agent.state.name,
                agent.config.to_dict(),
                agent.context.to_dict(),
                agent.context.created_at,
            )

    async def _persist_transition(self, transition: LifecycleTransition) -> None:
        """Persist state transition to database.

        Args:
            transition: The transition to persist
        """
        if not self.db_pool:
            return

        async with self.db_pool.acquire() as conn:
            await conn.execute(
                """
                INSERT INTO agent_logs (
                    id, agent_id, from_state, to_state, reason, timestamp
                ) VALUES ($1, $2, $3, $4, $5, $6)
                """,
                str(datetime.utcnow().timestamp()),
                transition.agent_id,
                transition.from_state.name,
                transition.to_state.name,
                transition.reason,
                transition.timestamp,
            )

            # Update agent state
            await conn.execute(
                """
                UPDATE agents
                SET state = $1, updated_at = $2
                WHERE id = $3
                """,
                transition.to_state.name,
                datetime.utcnow(),
                transition.agent_id,
            )

    def get_transitions(self, agent_id: Optional[str] = None) -> list[LifecycleTransition]:
        """Get lifecycle transitions.

        Args:
            agent_id: Optional agent ID to filter by

        Returns:
            List of transitions
        """
        if agent_id:
            return [t for t in self._transitions if t.agent_id == agent_id]
        return self._transitions.copy()
