"""Context Manager for AI OS Phase 2.

Manages active task windows, session state, and working memory
for reasoning and planning processes.
"""

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

import structlog

logger = structlog.get_logger()


@dataclass
class TaskWindow:
    """Represents the active window of tasks being processed.
    
    Attributes:
        goal_id: The goal these tasks belong to
        task_ids: List of task IDs in the active window
        focus_task_id: Currently focused task (if any)
        created_at: When the window was created
        last_updated: When the window was last updated
    """
    goal_id: str
    task_ids: List[str] = field(default_factory=list)
    focus_task_id: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    last_updated: datetime = field(default_factory=datetime.utcnow)
    
    def add_task(self, task_id: str) -> None:
        """Add a task to the window."""
        if task_id not in self.task_ids:
            self.task_ids.append(task_id)
            self.last_updated = datetime.utcnow()
    
    def remove_task(self, task_id: str) -> None:
        """Remove a task from the window."""
        if task_id in self.task_ids:
            self.task_ids.remove(task_id)
            if self.focus_task_id == task_id:
                self.focus_task_id = None
            self.last_updated = datetime.utcnow()
    
    def set_focus(self, task_id: str) -> None:
        """Set the focused task."""
        if task_id in self.task_ids:
            self.focus_task_id = task_id
            self.last_updated = datetime.utcnow()


@dataclass
class SessionState:
    """Represents the session state for a user/session.
    
    Attributes:
        session_id: Unique session identifier
        user_id: User identifier
        active_goals: List of currently active goal IDs
        completed_goals: List of completed goal IDs
        created_at: When the session was created
        last_activity: Last activity timestamp
        metadata: Additional session metadata
    """
    session_id: str
    user_id: str = ""
    active_goals: List[str] = field(default_factory=list)
    completed_goals: List[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.utcnow)
    last_activity: datetime = field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def update_activity(self) -> None:
        """Update the last activity timestamp."""
        self.last_activity = datetime.utcnow()
    
    def add_active_goal(self, goal_id: str) -> None:
        """Add a goal to active goals."""
        if goal_id not in self.active_goals:
            self.active_goals.append(goal_id)
            self.update_activity()
    
    def remove_active_goal(self, goal_id: str) -> None:
        """Remove a goal from active goals."""
        if goal_id in self.active_goals:
            self.active_goals.remove(goal_id)
            self.update_activity()
    
    def add_completed_goal(self, goal_id: str) -> None:
        """Add a goal to completed goals."""
        if goal_id not in self.completed_goals:
            self.completed_goals.append(goal_id)
            self.update_activity()


class ContextManager:
    """Manages context for reasoning and planning processes.
    
    Provides interfaces for:
    - Active task window management
    - Session state tracking
    - Working memory for intermediate results
    - Context propagation between components
    """
    
    def __init__(self):
        """Initialize the context manager."""
        self._task_windows: Dict[str, TaskWindow] = {}
        self._session_states: Dict[str, SessionState] = {}
        self._working_memory: Dict[str, Any] = {}
        self.logger = logger.bind(component="context_manager")
    
    def create_task_window(self, goal_id: str) -> TaskWindow:
        """Create a new task window for a goal.
        
        Args:
            goal_id: The goal identifier
            
        Returns:
            The created TaskWindow
        """
        window = TaskWindow(goal_id=goal_id)
        self._task_windows[goal_id] = window
        self.logger.info("Task window created", goal_id=goal_id)
        return window
    
    def get_task_window(self, goal_id: str) -> Optional[TaskWindow]:
        """Get the task window for a goal.
        
        Args:
            goal_id: The goal identifier
            
        Returns:
            The TaskWindow if found, None otherwise
        """
        return self._task_windows.get(goal_id)
    
    def update_task_window(self, goal_id: str, 
                          task_ids: Optional[List[str]] = None,
                          focus_task_id: Optional[str] = None) -> bool:
        """Update a task window.
        
        Args:
            goal_id: The goal identifier
            task_ids: Optional list of task IDs to set
            focus_task_id: Optional focus task ID
            
        Returns:
            True if window was updated, False if not found
        """
        window = self._task_windows.get(goal_id)
        if not window:
            return False
        
        if task_ids is not None:
            window.task_ids = task_ids
        if focus_task_id is not None:
            window.focus_task_id = focus_task_id
        
        window.last_updated = datetime.utcnow()
        self.logger.debug("Task window updated", goal_id=goal_id)
        return True
    
    def create_session_state(self, session_id: str, user_id: str = "") -> SessionState:
        """Create a new session state.
        
        Args:
            session_id: The session identifier
            user_id: The user identifier
            
        Returns:
            The created SessionState
        """
        state = SessionState(session_id=session_id, user_id=user_id)
        self._session_states[session_id] = state
        self.logger.info("Session state created", session_id=session_id, user_id=user_id)
        return state
    
    def get_session_state(self, session_id: str) -> Optional[SessionState]:
        """Get the session state for a session.
        
        Args:
            session_id: The session identifier
            
        Returns:
            The SessionState if found, None otherwise
        """
        return self._session_states.get(session_id)
    
    def update_session_activity(self, session_id: str) -> bool:
        """Update session activity timestamp.
        
        Args:
            session_id: The session identifier
            
        Returns:
            True if session was updated, False if not found
        """
        state = self._session_states.get(session_id)
        if state:
            state.update_activity()
            return True
        return False
    
    def set_working_memory(self, key: str, value: Any) -> None:
        """Set a value in working memory.
        
        Args:
            key: Memory key
            value: Value to store
        """
        self._working_memory[key] = value
        self.logger.debug("Working memory set", key=key)
    
    def get_working_memory(self, key: str, default: Any = None) -> Any:
        """Get a value from working memory.
        
        Args:
            key: Memory key
            default: Default value if key not found
            
        Returns:
            The stored value or default
        """
        return self._working_memory.get(key, default)
    
    def clear_working_memory(self, key: Optional[str] = None) -> None:
        """Clear working memory.
        
        Args:
            key: Specific key to clear, or None to clear all
        """
        if key is None:
            self._working_memory.clear()
            self.logger.debug("Working memory cleared")
        elif key in self._working_memory:
            del self._working_memory[key]
            self.logger.debug("Working memory key cleared", key=key)
    
    def cleanup_old_windows(self, max_age_hours: int = 24) -> int:
        """Clean up old task windows.
        
        Args:
            max_age_hours: Maximum age in hours before cleanup
            
        Returns:
            Number of windows cleaned up
        """
        cutoff = datetime.utcnow() - timedelta(hours=max_age_hours)
        to_remove = []
        
        for goal_id, window in self._task_windows.items():
            if window.last_updated < cutoff:
                to_remove.append(goal_id)
        
        for goal_id in to_remove:
            del self._task_windows[goal_id]
        
        if to_remove:
            self.logger.info("Cleaned up old task windows", count=len(to_remove))
        
        return len(to_remove)
    
    def get_summary(self) -> Dict[str, Any]:
        """Get a summary of the context manager state.
        
        Returns:
            Dictionary with summary information
        """
        return {
            "task_windows": len(self._task_windows),
            "session_states": len(self._session_states),
            "working_memory_entries": len(self._working_memory),
            "active_goals": sum(
                len(state.active_goals) 
                for state in self._session_states.values()
            )
        }