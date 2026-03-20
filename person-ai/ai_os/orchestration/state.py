"""AgentState definition for LangGraph workflows."""

from typing import TypedDict, List, Dict, Any, Optional
from datetime import datetime


class AgentState(TypedDict):
    """Shared state structure for all agent workflows."""
    task: Dict[str, Any]
    steps: List[Dict[str, Any]]
    tool_results: List[Dict[str, Any]]
    reasoning_trace: Optional[str]
    status: str
    error: Optional[str]
    result: Optional[str]
    cost_usd: float
    retry_count: int
