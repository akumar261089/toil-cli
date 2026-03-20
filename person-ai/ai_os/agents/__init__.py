"""Agent Orchestration System for AI OS.

This module provides the multi-agent orchestration platform including:
- Agent lifecycle management (create, start, pause, resume, terminate)
- Agent registry and factory for dependency injection
- Specialized agent types for different tasks
- LangGraph-based workflow orchestration
"""

from ai_os.agents.base import Agent, AgentState, AgentConfig, AgentContext
from ai_os.agents.lifecycle import AgentLifecycleManager, LifecycleTransition
from ai_os.agents.registry import AgentRegistry
from ai_os.agents.manager import AgentManager
from ai_os.agents.factory import AgentFactory

__all__ = [
    "Agent",
    "AgentState",
    "AgentConfig",
    "AgentContext",
    "AgentLifecycleManager",
    "LifecycleTransition",
    "AgentRegistry",
    "AgentManager",
    "AgentFactory",
]
