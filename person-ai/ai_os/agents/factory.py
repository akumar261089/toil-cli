"""Agent factory for creating agent instances.

Provides dependency injection and agent instantiation.
"""

from __future__ import annotations

from typing import Any, Optional, Type
from datetime import datetime

import structlog

from ai_os.agents.base import Agent, AgentConfig, AgentContext, AgentType

logger = structlog.get_logger()


class AgentFactory:
    """Factory for creating agent instances.

    Provides agent creation with:
    - Dependency injection
    - Configuration validation
    - Context initialization
    - Agent type registration

    Example:
        ```python
        factory = AgentFactory()
        factory.register(AgentType.RESEARCH, ResearchAgent)
        agent = factory.create(AgentType.RESEARCH, config)
        ```
    """

    def __init__(self):
        """Initialize agent factory."""
        self._agent_types: dict[str, Type[Agent]] = {}
        self._log = logger.bind(component="agent_factory")
        # Register built-in agent types
        from ai_os.agents.types import AGENT_TYPE_MAP
        for agent_type, agent_class in AGENT_TYPE_MAP.items():
            self.register(agent_type, agent_class)

    def register(self, agent_type: str | AgentType, agent_class: Type[Agent]) -> None:
        """Register an agent type.

        Args:
            agent_type: Agent type identifier
            agent_class: Agent class

        Raises:
            ValueError: If agent type already registered
        """
        type_key = agent_type.value if isinstance(agent_type, AgentType) else agent_type

        if type_key in self._agent_types:
            raise ValueError(f"Agent type {type_key} already registered")

        self._agent_types[type_key] = agent_class
        self._log.info("agent_type_registered", agent_type=type_key)

    def unregister(self, agent_type: str | AgentType) -> Optional[Type[Agent]]:
        """Unregister an agent type.

        Args:
            agent_type: Agent type identifier

        Returns:
            The unregistered class, or None
        """
        type_key = agent_type.value if isinstance(agent_type, AgentType) else agent_type
        return self._agent_types.pop(type_key, None)

    def create(
        self,
        agent_type: str | AgentType,
        config: Optional[AgentConfig] = None,
        context: Optional[AgentContext] = None,
        **kwargs
    ) -> Agent:
        """Create an agent instance.

        Args:
            agent_type: Agent type identifier
            config: Optional agent configuration
            context: Optional runtime context
            **kwargs: Additional configuration parameters

        Returns:
            Created agent instance

        Raises:
            ValueError: If agent type not registered
        """
        type_key = agent_type.value if isinstance(agent_type, AgentType) else agent_type

        if type_key not in self._agent_types:
            raise ValueError(f"Unknown agent type: {type_key}")

        agent_class = self._agent_types[type_key]

        # Create config if not provided
        if config is None:
            config = AgentConfig(
                agent_type=type_key if isinstance(agent_type, str) else agent_type,
                name=kwargs.get("name", f"{type_key}_agent"),
                description=kwargs.get("description", ""),
                max_memory_mb=kwargs.get("max_memory_mb", 512),
                timeout_seconds=kwargs.get("timeout_seconds", 300),
                skills=kwargs.get("skills", []),
                permissions=kwargs.get("permissions", []),
                identity_profile=kwargs.get("identity_profile", "default"),
                session_id=kwargs.get("session_id"),
            )

        # Create context if not provided
        if context is None:
            context = AgentContext(
                session_id=config.session_id or str(datetime.utcnow().timestamp()),
                goal=kwargs.get("goal"),
                memory=kwargs.get("memory", {}),
                tools=kwargs.get("tools", []),
                metadata=kwargs.get("metadata", {}),
            )

        # Create agent
        agent = agent_class(config, context)

        self._log.info(
            "agent_created",
            agent_id=agent.agent_id,
            agent_type=type_key,
            name=config.name
        )

        return agent

    def get_registered_types(self) -> list[str]:
        """Get list of registered agent types.

        Returns:
            List of agent type identifiers
        """
        return list(self._agent_types.keys())

    def is_registered(self, agent_type: str | AgentType) -> bool:
        """Check if agent type is registered.

        Args:
            agent_type: Agent type identifier

        Returns:
            True if registered
        """
        type_key = agent_type.value if isinstance(agent_type, AgentType) else agent_type
        return type_key in self._agent_types

    def get_agent_class(self, agent_type: str | AgentType) -> Optional[Type[Agent]]:
        """Get agent class for type.

        Args:
            agent_type: Agent type identifier

        Returns:
            Agent class or None
        """
        type_key = agent_type.value if isinstance(agent_type, AgentType) else agent_type
        return self._agent_types.get(type_key)


# Global factory instance
_agent_factory: Optional[AgentFactory] = None


def get_agent_factory() -> AgentFactory:
    """Get global agent factory instance.

    Returns:
        Global AgentFactory
    """
    global _agent_factory
    if _agent_factory is None:
        _agent_factory = AgentFactory()
    return _agent_factory


def reset_agent_factory() -> None:
    """Reset global agent factory."""
    global _agent_factory
    _agent_factory = None
