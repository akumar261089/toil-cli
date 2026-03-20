"""Base agent classes and types for the AI OS Agent System.

This module defines the abstract base class for all agents, state enums,
and configuration dataclasses used throughout the agent system.
"""

from __future__ import annotations

import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum, auto
from typing import Any, Optional

from ai_os.core.context import RequestContext


class AgentState(Enum):
    """Agent lifecycle states.

    States follow a defined lifecycle:
    CREATED -> INITIALIZING -> IDLE -> RUNNING -> PAUSED -> RESUMING -> RUNNING
    RUNNING -> COMPLETED/FAILED/TERMINATING -> TERMINATED
    """

    CREATED = auto()
    INITIALIZING = auto()
    IDLE = auto()
    RUNNING = auto()
    PAUSED = auto()
    RESUMING = auto()
    COMPLETED = auto()
    FAILED = auto()
    TERMINATING = auto()
    TERMINATED = auto()

    def is_active(self) -> bool:
        """Check if agent is in an active state."""
        return self in {
            AgentState.INITIALIZING,
            AgentState.IDLE,
            AgentState.RUNNING,
            AgentState.RESUMING,
        }

    def is_terminal(self) -> bool:
        """Check if agent is in a terminal state."""
        return self in {AgentState.COMPLETED, AgentState.FAILED, AgentState.TERMINATED}

    def can_transition_to(self, new_state: AgentState) -> bool:
        """Check if transition to new_state is valid."""
        valid_transitions = {
            AgentState.CREATED: {AgentState.INITIALIZING, AgentState.TERMINATING},
            AgentState.INITIALIZING: {AgentState.IDLE, AgentState.FAILED, AgentState.TERMINATING},
            AgentState.IDLE: {AgentState.RUNNING, AgentState.PAUSED, AgentState.TERMINATING},
            AgentState.RUNNING: {AgentState.PAUSED, AgentState.COMPLETED, AgentState.FAILED, AgentState.TERMINATING},
            AgentState.PAUSED: {AgentState.RESUMING, AgentState.TERMINATING},
            AgentState.RESUMING: {AgentState.RUNNING, AgentState.FAILED},
            AgentState.COMPLETED: set(),  # Terminal
            AgentState.FAILED: {AgentState.TERMINATING},
            AgentState.TERMINATING: {AgentState.TERMINATED},
            AgentState.TERMINATED: set(),  # Terminal
        }
        return new_state in valid_transitions.get(self, set())


class AgentType(Enum):
    """Agent types for the AI OS Agent System."""
    
    RESEARCH = "research"
    CODING = "coding"
    PLANNING = "planning"
    TESTING = "testing"
    DATA = "data"

    def is_active(self) -> bool:
        """Check if agent is in an active state."""
        return self in {
            AgentState.INITIALIZING,
            AgentState.IDLE,
            AgentState.RUNNING,
            AgentState.RESUMING,
        }

    def is_terminal(self) -> bool:
        """Check if agent is in a terminal state."""
        return self in {AgentState.COMPLETED, AgentState.FAILED, AgentState.TERMINATED}

    def can_transition_to(self, new_state: AgentState) -> bool:
        """Check if transition to new_state is valid."""
        valid_transitions = {
            AgentState.CREATED: {AgentState.INITIALIZING, AgentState.TERMINATING},
            AgentState.INITIALIZING: {AgentState.IDLE, AgentState.FAILED, AgentState.TERMINATING},
            AgentState.IDLE: {AgentState.RUNNING, AgentState.PAUSED, AgentState.TERMINATING},
            AgentState.RUNNING: {AgentState.PAUSED, AgentState.COMPLETED, AgentState.FAILED, AgentState.TERMINATING},
            AgentState.PAUSED: {AgentState.RESUMING, AgentState.TERMINATING},
            AgentState.RESUMING: {AgentState.RUNNING, AgentState.FAILED},
            AgentState.COMPLETED: set(),  # Terminal
            AgentState.FAILED: {AgentState.TERMINATING},
            AgentState.TERMINATING: {AgentState.TERMINATED},
            AgentState.TERMINATED: set(),  # Terminal
        }
        return new_state in valid_transitions.get(self, set())


@dataclass
class AgentConfig:
    """Configuration for agent instantiation.

    Attributes:
        name: Human-readable agent name
        agent_type: Type identifier (e.g., "research", "coding")
        model: Model to use for LLM operations
        max_iterations: Maximum execution iterations
        timeout_seconds: Execution timeout
        memory_limit_mb: Memory limit in MB
        permissions: List of permission scopes
        metadata: Additional configuration metadata
    """

    name: str
    agent_type: str
    model: str = "default"
    max_iterations: int = 10
    timeout_seconds: float = 300.0
    memory_limit_mb: int = 512
    permissions: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Convert config to dictionary."""
        return {
            "name": self.name,
            "agent_type": self.agent_type,
            "model": self.model,
            "max_iterations": self.max_iterations,
            "timeout_seconds": self.timeout_seconds,
            "memory_limit_mb": self.memory_limit_mb,
            "permissions": self.permissions,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> AgentConfig:
        """Create config from dictionary."""
        return cls(
            name=data["name"],
            agent_type=data["agent_type"],
            model=data.get("model", "default"),
            max_iterations=data.get("max_iterations", 10),
            timeout_seconds=data.get("timeout_seconds", 300.0),
            memory_limit_mb=data.get("memory_limit_mb", 512),
            permissions=data.get("permissions", []),
            metadata=data.get("metadata", {}),
        )


@dataclass
class AgentContext:
    """Runtime context for agent execution.

    Attributes:
        agent_id: Unique agent identifier
        session_id: Session this agent belongs to
        request_context: HTTP request context for tracing
        parent_agent_id: Optional parent agent ID for hierarchical agents
        created_at: Creation timestamp
        started_at: Execution start timestamp
        completed_at: Execution completion timestamp
        state_data: Persistent state data
    """

    agent_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    session_id: Optional[str] = None
    request_context: Optional[RequestContext] = None
    parent_agent_id: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    state_data: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Convert context to dictionary."""
        return {
            "agent_id": self.agent_id,
            "session_id": self.session_id,
            "parent_agent_id": self.parent_agent_id,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "state_data": self.state_data,
        }


class Agent(ABC):
    """Abstract base class for all agents in the AI OS.

    All agent implementations must inherit from this class and implement
    the abstract methods. The base class provides common functionality
    for state management, logging, and lifecycle operations.

    Example:
        class MyAgent(Agent):
            async def initialize(self) -> None:
                # Setup code here
                pass

            async def execute(self, task: dict[str, Any]) -> dict[str, Any]:
                # Execution logic here
                return {"result": "success"}

            async def cleanup(self) -> None:
                # Cleanup code here
                pass
    """

    def __init__(
        self,
        config: AgentConfig,
        context: Optional[AgentContext] = None,
    ):
        """Initialize the agent.

        Args:
            config: Agent configuration
            context: Optional runtime context
        """
        self.config = config
        self.context = context or AgentContext()
        self._state = AgentState.CREATED
        self._state_history: list[tuple[datetime, AgentState, Optional[str]]] = []
        self._record_state_transition(AgentState.CREATED, "Agent created")

    @property
    def agent_id(self) -> str:
        """Get the agent's unique ID."""
        return self.context.agent_id

    @property
    def state(self) -> AgentState:
        """Get the current agent state."""
        return self._state

    @property
    def state_history(self) -> list[tuple[datetime, AgentState, Optional[str]]]:
        """Get the state transition history."""
        return self._state_history.copy()

    def _record_state_transition(
        self, new_state: AgentState, reason: Optional[str] = None
    ) -> None:
        """Record a state transition."""
        self._state = new_state
        self._state_history.append((datetime.utcnow(), new_state, reason))

    def transition_to(self, new_state: AgentState, reason: Optional[str] = None) -> None:
        """Transition to a new state.

        Args:
            new_state: The state to transition to
            reason: Optional reason for the transition

        Raises:
            ValueError: If the transition is invalid
        """
        if not self._state.can_transition_to(new_state):
            raise ValueError(
                f"Invalid state transition from {self._state.name} to {new_state.name}"
            )
        self._record_state_transition(new_state, reason)

    @abstractmethod
    async def initialize(self) -> None:
        """Initialize the agent.

        Called once when the agent is started. Perform any setup
        required before the agent can execute tasks.

        Raises:
            Exception: If initialization fails
        """
        pass

    @abstractmethod
    async def execute(self, task: dict[str, Any]) -> dict[str, Any]:
        """Execute a task.

        Args:
            task: The task to execute, containing task parameters

        Returns:
            Task execution result

        Raises:
            Exception: If execution fails
        """
        pass

    @abstractmethod
    async def cleanup(self) -> None:
        """Clean up agent resources.

        Called when the agent is being terminated. Release any
        resources held by the agent.
        """
        pass

    async def pause(self) -> None:
        """Pause agent execution.

        Called when the agent needs to be temporarily stopped.
        The agent should save its state for later resumption.
        """
        self.transition_to(AgentState.PAUSED, "Agent paused")

    async def resume(self) -> None:
        """Resume agent execution.

        Called after a pause to resume execution.
        """
        self.transition_to(AgentState.RESUMING, "Agent resuming")

    def to_dict(self) -> dict[str, Any]:
        """Convert agent to dictionary representation."""
        return {
            "agent_id": self.agent_id,
            "name": self.config.name,
            "agent_type": self.config.agent_type,
            "state": self.state.name,
            "config": self.config.to_dict(),
            "context": self.context.to_dict(),
            "state_history": [
                {
                    "timestamp": ts.isoformat(),
                    "state": st.name,
                    "reason": reason,
                }
                for ts, st, reason in self._state_history
            ],
        }

    def __repr__(self) -> str:
        return (
            f"{self.__class__.__name__}("
            f"agent_id={self.agent_id!r}, "
            f"name={self.config.name!r}, "
            f"state={self.state.name}"
            f")"
        )
