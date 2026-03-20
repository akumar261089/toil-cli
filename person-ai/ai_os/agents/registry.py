"""Agent registry for managing agent instances.

Provides centralized agent discovery and catalog management.
"""

from __future__ import annotations

import asyncio
from typing import Any, Optional
from datetime import datetime

import structlog

from ai_os.agents.base import Agent, AgentConfig, AgentState

logger = structlog.get_logger()


class AgentRegistry:
    """Centralized registry for agent instances.

    Provides in-memory and persistent agent catalog with:
    - Agent registration and unregistration
    - Agent lookup by ID, type, or session
    - State filtering and querying
    - Persistence to database

    Example:
        ```python
        registry = AgentRegistry()
        await registry.register(agent)
        agent = await registry.get(agent_id)
        agents = await registry.list_by_type("research")
        ```
    """

    def __init__(self, db_pool: Optional[Any] = None):
        """Initialize registry.

        Args:
            db_pool: Optional database pool for persistence
        """
        self._agents: dict[str, Agent] = {}
        self._by_type: dict[str, set[str]] = {}
        self._by_session: dict[str, set[str]] = {}
        self._by_state: dict[AgentState, set[str]] = {state: set() for state in AgentState}
        self._db_pool = db_pool
        self._lock = asyncio.Lock()
        self._log = logger.bind(component="agent_registry")

    async def register(self, agent: Agent) -> None:
        """Register an agent.

        Args:
            agent: Agent instance to register

        Raises:
            ValueError: If agent already registered
        """
        async with self._lock:
            if agent.agent_id in self._agents:
                raise ValueError(f"Agent {agent.agent_id} already registered")

            self._agents[agent.agent_id] = agent

            # Index by type
            agent_type = agent.config.agent_type
            if agent_type not in self._by_type:
                self._by_type[agent_type] = set()
            self._by_type[agent_type].add(agent.agent_id)

            # Index by session
            session_id = agent.config.session_id
            if session_id:
                if session_id not in self._by_session:
                    self._by_session[session_id] = set()
                self._by_session[session_id].add(agent.agent_id)

            # Index by state
            self._by_state[agent.state].add(agent.agent_id)

            self._log.info(
                "agent_registered",
                agent_id=agent.agent_id,
                agent_type=agent_type,
                session_id=session_id
            )

    async def unregister(self, agent_id: str) -> Optional[Agent]:
        """Unregister an agent.

        Args:
            agent_id: Agent ID to unregister

        Returns:
            The unregistered agent, or None if not found
        """
        async with self._lock:
            agent = self._agents.pop(agent_id, None)
            if not agent:
                return None

            # Remove from type index
            agent_type = agent.config.agent_type
            if agent_type in self._by_type:
                self._by_type[agent_type].discard(agent_id)

            # Remove from session index
            session_id = agent.config.session_id
            if session_id and session_id in self._by_session:
                self._by_session[session_id].discard(agent_id)

            # Remove from state index
            self._by_state[agent.state].discard(agent_id)

            self._log.info("agent_unregistered", agent_id=agent_id)
            return agent

    async def get(self, agent_id: str) -> Optional[Agent]:
        """Get agent by ID.

        Args:
            agent_id: Agent ID

        Returns:
            Agent instance or None
        """
        return self._agents.get(agent_id)

    async def update_state(self, agent_id: str, old_state: AgentState, new_state: AgentState) -> None:
        """Update agent state index.

        Args:
            agent_id: Agent ID
            old_state: Previous state
            new_state: New state
        """
        async with self._lock:
            self._by_state[old_state].discard(agent_id)
            self._by_state[new_state].add(agent_id)

    async def list_all(self) -> list[Agent]:
        """List all registered agents.

        Returns:
            List of all agents
        """
        return list(self._agents.values())

    async def list_by_type(self, agent_type: str) -> list[Agent]:
        """List agents by type.

        Args:
            agent_type: Agent type

        Returns:
            List of matching agents
        """
        agent_ids = self._by_type.get(agent_type, set())
        return [self._agents[aid] for aid in agent_ids if aid in self._agents]

    async def list_by_session(self, session_id: str) -> list[Agent]:
        """List agents by session.

        Args:
            session_id: Session ID

        Returns:
            List of matching agents
        """
        agent_ids = self._by_session.get(session_id, set())
        return [self._agents[aid] for aid in agent_ids if aid in self._agents]

    async def list_by_state(self, state: AgentState) -> list[Agent]:
        """List agents by state.

        Args:
            state: Agent state

        Returns:
            List of matching agents
        """
        agent_ids = self._by_state.get(state, set())
        return [self._agents[aid] for aid in agent_ids if aid in self._agents]

    async def count(self) -> int:
        """Get total agent count.

        Returns:
            Number of registered agents
        """
        return len(self._agents)

    async def count_by_type(self, agent_type: str) -> int:
        """Get count by type.

        Args:
            agent_type: Agent type

        Returns:
            Number of matching agents
        """
        return len(self._by_type.get(agent_type, set()))

    async def count_by_state(self, state: AgentState) -> int:
        """Get count by state.

        Args:
            state: Agent state

        Returns:
            Number of matching agents
        """
        return len(self._by_state.get(state, set()))

    async def exists(self, agent_id: str) -> bool:
        """Check if agent exists.

        Args:
            agent_id: Agent ID

        Returns:
            True if agent exists
        """
        return agent_id in self._agents

    async def clear(self) -> None:
        """Clear all registrations."""
        async with self._lock:
            self._agents.clear()
            self._by_type.clear()
            self._by_session.clear()
            for state in AgentState:
                self._by_state[state] = set()

    def get_stats(self) -> dict[str, Any]:
        """Get registry statistics.

        Returns:
            Dictionary with statistics
        """
        return {
            "total_agents": len(self._agents),
            "by_type": {k: len(v) for k, v in self._by_type.items()},
            "by_state": {k.name: len(v) for k, v in self._by_state.items()},
            "by_session": len(self._by_session),
        }
