"""Agent type implementations for the AI OS Agent System.

This module provides concrete agent implementations for different task types:
- ResearchAgent: Information gathering and synthesis
- CodingAgent: Code generation, analysis, and refactoring
- PlanningAgent: Task decomposition and execution planning
- TestingAgent: Test generation, execution, and reporting
- DataAgent: Data processing, analysis, and transformation
"""

from __future__ import annotations

from ai_os.agents.types.research import ResearchAgent
from ai_os.agents.types.coding import CodingAgent
from ai_os.agents.types.planning import PlanningAgent
from ai_os.agents.types.testing import TestingAgent
from ai_os.agents.types.data import DataAgent

__all__ = [
    "ResearchAgent",
    "CodingAgent",
    "PlanningAgent",
    "TestingAgent",
    "DataAgent",
]

# Agent type registry for factory
AGENT_TYPE_MAP = {
    "research": ResearchAgent,
    "coding": CodingAgent,
    "planning": PlanningAgent,
    "testing": TestingAgent,
    "data": DataAgent,
}


def get_agent_class(agent_type: str) -> type:
    """Get agent class by type string.

    Args:
        agent_type: Agent type identifier

    Returns:
        Agent class

    Raises:
        ValueError: If agent type not found
    """
    agent_class = AGENT_TYPE_MAP.get(agent_type.lower())
    if not agent_class:
        raise ValueError(f"Unknown agent type: {agent_type}. "
                        f"Available types: {list(AGENT_TYPE_MAP.keys())}")
    return agent_class


def list_agent_types() -> list[str]:
    """List available agent types.

    Returns:
        List of agent type identifiers
    """
    return list(AGENT_TYPE_MAP.keys())
