"""Transition conditions for LangGraph workflows."""

from typing import Literal
from .state import AgentState


class TransitionConditions:
    """Static class containing transition condition functions."""
    
    @staticmethod
    def is_valid_output(state: AgentState) -> Literal["valid", "invalid"]:
        """Check if output is valid."""
        return state.get("status", "invalid")
    
    @staticmethod
    def should_retry_or_escalate(state: AgentState) -> Literal["execute_searches", "end"]:
        """Determine if we should retry or escalate after error handling."""
        if state.get("retry_count", 0) < 2:
            return "execute_searches"
        return "end"
    
    @staticmethod
    def should_commit_or_fix(state: AgentState) -> Literal["commit", "analyze_failure", "handle_error"]:
        """Determine next step after running tests."""
        # Check if tests passed (simplified logic)
        if state.get("tool_results", []):
            last_result = state["tool_results"][-1]
            if last_result.get("result", {}).get("exit_code") == 0:
                return "commit"
        
        # Check retry limit
        if state.get("retry_count", 0) >= 3:
            return "handle_error"
            
        return "analyze_failure"
    
    @staticmethod
    def is_strategy_good_enough(state: AgentState) -> Literal["produce_plan", "refine_strategy"]:
        """Determine if strategy is good enough or needs refinement."""
        # For now, always produce plan (in real implementation would evaluate)
        return "produce_plan"
