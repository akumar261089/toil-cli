"""Agent manager for lifecycle and resource management.

Provides high-level agent management with resource allocation,
health monitoring, and automatic recovery.
"""

from __future__ import annotations

import asyncio
import time
from typing import Any, Optional, Type
from datetime import datetime

import structlog

from ai_os.agents.base import Agent, AgentConfig, AgentContext, AgentState
from ai_os.agents.registry import AgentRegistry
from ai_os.agents.lifecycle import AgentLifecycleManager

logger = structlog.get_logger()


class AgentManager:
    """High-level agent manager.

    Provides centralized agent management with:
    - Agent creation and destruction
    - Resource allocation and limits
    - Health monitoring
    - Automatic recovery
    - Task assignment

    Example:
        ```python
        manager = AgentManager(registry)
        agent = await manager.create_agent(ResearchAgent, config)
        result = await manager.execute_task(agent.agent_id, task)
        await manager.terminate_agent(agent.agent_id)
        ```
    """

    def __init__(
        self,
        registry: AgentRegistry,
        max_agents: int = 100,
        max_agents_per_session: int = 10,
        db_pool: Optional[Any] = None
    ):
        """Initialize agent manager.

        Args:
            registry: Agent registry
            max_agents: Maximum total agents
            max_agents_per_session: Maximum agents per session
            db_pool: Optional database pool
        """
        self.registry = registry
        self.lifecycle = AgentLifecycleManager(registry, db_pool)
        self.max_agents = max_agents
        self.max_agents_per_session = max_agents_per_session
        self._db_pool = db_pool
        self._lock = asyncio.Lock()
        self._log = logger.bind(component="agent_manager")

    async def create_agent(
        self,
        agent_class: Type[Agent],
        config: AgentConfig,
        context: Optional[AgentContext] = None,
        auto_start: bool = True
    ) -> Agent:
        """Create a new agent.

        Args:
            agent_class: Agent class to instantiate
            config: Agent configuration
            context: Optional runtime context
            auto_start: Whether to start the agent immediately

        Returns:
            Created agent instance

        Raises:
            ValueError: If limits exceeded
        """
        async with self._lock:
            # Check global limit
            current_count = await self.registry.count()
            if current_count >= self.max_agents:
                raise ValueError(
                    f"Maximum agent limit reached: {self.max_agents}"
                )

            # Check session limit
            if config.session_id:
                session_agents = await self.registry.list_by_session(config.session_id)
                if len(session_agents) >= self.max_agents_per_session:
                    raise ValueError(
                        f"Maximum agents per session reached: {self.max_agents_per_session}"
                    )

            # Create context if not provided
            if context is None:
                context = AgentContext(
                    session_id=config.session_id or str(time.time()),
                    created_at=datetime.utcnow()
                )

            # Create agent
            agent = agent_class(config, context)

            # Register agent
            await self.registry.register(agent)

            self._log.info(
                "agent_created",
                agent_id=agent.agent_id,
                agent_type=config.agent_type,
                session_id=config.session_id
            )

            # Start if requested
            if auto_start:
                await self.lifecycle.start_agent(agent)

            return agent

    async def terminate_agent(self, agent_id: str, reason: str = "User request") -> bool:
        """Terminate an agent.

        Args:
            agent_id: Agent ID
            reason: Termination reason

        Returns:
            True if terminated successfully
        """
        agent = await self.registry.get(agent_id)
        if not agent:
            self._log.warning("terminate_agent_not_found", agent_id=agent_id)
            return False

        try:
            await self.lifecycle.terminate_agent(agent, reason)
            await self.registry.unregister(agent_id)
            return True
        except Exception as e:
            self._log.error("terminate_agent_failed", agent_id=agent_id, error=str(e))
            return False

    async def pause_agent(self, agent_id: str) -> bool:
        """Pause an agent.

        Args:
            agent_id: Agent ID

        Returns:
            True if paused successfully
        """
        agent = await self.registry.get(agent_id)
        if not agent:
            return False

        try:
            await self.lifecycle.pause_agent(agent)
            return True
        except Exception as e:
            self._log.error("pause_agent_failed", agent_id=agent_id, error=str(e))
            return False

    async def resume_agent(self, agent_id: str) -> bool:
        """Resume a paused agent.

        Args:
            agent_id: Agent ID

        Returns:
            True if resumed successfully
        """
        agent = await self.registry.get(agent_id)
        if not agent:
            return False

        try:
            await self.lifecycle.resume_agent(agent)
            return True
        except Exception as e:
            self._log.error("resume_agent_failed", agent_id=agent_id, error=str(e))
            return False

    async def execute_task(
        self,
        agent_id: str,
        task: dict[str, Any]
    ) -> dict[str, Any]:
        """Execute a task on an agent.

        Args:
            agent_id: Agent ID
            task: Task specification

        Returns:
            Task execution result

        Raises:
            ValueError: If agent not found
        """
        agent = await self.registry.get(agent_id)
        if not agent:
            raise ValueError(f"Agent not found: {agent_id}")

        return await self.lifecycle.execute_task(agent, task)

    async def get_agent(self, agent_id: str) -> Optional[Agent]:
        """Get agent by ID.

        Args:
            agent_id: Agent ID

        Returns:
            Agent instance or None
        """
        return await self.registry.get(agent_id)

    async def list_agents(
        self,
        agent_type: Optional[str] = None,
        state: Optional[AgentState] = None,
        session_id: Optional[str] = None
    ) -> list[Agent]:
        """List agents with optional filtering.

        Args:
            agent_type: Filter by type
            state: Filter by state
            session_id: Filter by session

        Returns:
            List of matching agents
        """
        if agent_type:
            return await self.registry.list_by_type(agent_type)
        elif state:
            return await self.registry.list_by_state(state)
        elif session_id:
            return await self.registry.list_by_session(session_id)
        else:
            return await self.registry.list_all()

    async def get_stats(self) -> dict[str, Any]:
        """Get manager statistics.

        Returns:
            Dictionary with statistics
        """
        registry_stats = self.registry.get_stats()
        return {
            **registry_stats,
            "max_agents": self.max_agents,
            "max_agents_per_session": self.max_agents_per_session,
        }

    async def health_check(self, agent_id: str) -> dict[str, Any]:
        """Perform health check on an agent.

        Args:
            agent_id: Agent ID

        Returns:
            Health status dictionary
        """
        agent = await self.registry.get(agent_id)
        if not agent:
            return {"healthy": False, "error": "Agent not found"}

        return await agent.health_check()

    async def terminate_all(self, session_id: Optional[str] = None) -> int:
        """Terminate all agents.

        Args:
            session_id: Optional session to limit scope

        Returns:
            Number of agents terminated
        """
        if session_id:
            agents = await self.registry.list_by_session(session_id)
        else:
            agents = await self.registry.list_all()

        count = 0
        for agent in agents:
            if await self.terminate_agent(agent.agent_id, "Bulk termination"):
                count += 1

        return count
