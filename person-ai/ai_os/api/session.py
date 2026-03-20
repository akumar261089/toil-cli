"""Session management for API."""

import time
import uuid
from typing import Dict, Optional
from datetime import datetime, timedelta

import structlog

from ai_os.core.exceptions import SessionError


class Session:
    """User session with metadata."""
    
    def __init__(
        self,
        user_id: str,
        session_id: Optional[str] = None,
        max_cost_usd: float = 10.0,
        max_concurrent_tasks: int = 5
    ):
        self.id = session_id or str(uuid.uuid4())
        self.user_id = user_id
        self.created_at = datetime.utcnow()
        self.last_activity = self.created_at
        self.expires_at = self.created_at + timedelta(hours=4)  # Default 4 hour max duration
        self.max_cost_usd = max_cost_usd
        self.max_concurrent_tasks = max_concurrent_tasks
        self.current_cost = 0.0
        self.active_tasks = 0
        self.status = "active"  # active, expired, closed
    
    def is_expired(self) -> bool:
        """Check if session has expired."""
        now = datetime.utcnow()
        
        # Check hard expiration
        if now > self.expires_at:
            return True
        
        # Check idle timeout (30 minutes)
        idle_limit = self.last_activity + timedelta(minutes=30)
        if now > idle_limit:
            return True
        
        return False
    
    def can_accept_task(self) -> tuple[bool, str]:
        """Check if session can accept new task."""
        if self.status != "active":
            return False, f"Session is {self.status}"
        
        if self.is_expired():
            return False, "Session expired"
        
        if self.active_tasks >= self.max_concurrent_tasks:
            return False, "Max concurrent tasks reached"
        
        if self.current_cost >= self.max_cost_usd:
            return False, "Session budget exceeded"
        
        return True, "ok"
    
    def record_activity(self):
        """Update last activity timestamp."""
        self.last_activity = datetime.utcnow()
    
    def add_cost(self, cost: float):
        """Add to session cost."""
        self.current_cost += cost
    
    def to_dict(self) -> dict:
        """Convert to dictionary for API responses."""
        return {
            "id": self.id,
            "user_id": self.user_id,
            "status": self.status,
            "created_at": self.created_at.isoformat(),
            "expires_at": self.expires_at.isoformat(),
            "last_activity": self.last_activity.isoformat(),
            "current_cost_usd": round(self.current_cost, 4),
            "active_tasks": self.active_tasks,
            "max_cost_usd": self.max_cost_usd,
            "max_concurrent_tasks": self.max_concurrent_tasks
        }


class SessionManager:
    """Manages user sessions."""
    
    def __init__(self):
        self.sessions: Dict[str, Session] = {}
    
    def create_session(
        self,
        user_id: str,
        max_cost_usd: float = 10.0,
        max_concurrent_tasks: int = 5
    ) -> Session:
        """Create a new session."""
        session = Session(
            user_id=user_id,
            max_cost_usd=max_cost_usd,
            max_concurrent_tasks=max_concurrent_tasks
        )
        self.sessions[session.id] = session
        return session
    
    def get_session(self, session_id: str) -> Optional[Session]:
        """Get session by ID."""
        session = self.sessions.get(session_id)
        if session and session.is_expired():
            # Remove expired session
            del self.sessions[session_id]
            return None
        return session
    
    def close_session(self, session_id: str) -> bool:
        """Close a session."""
        if session_id in self.sessions:
            session = self.sessions[session_id]
            session.status = "closed"
            del self.sessions[session_id]
            return True
        return False
    
    def cleanup_expired_sessions(self):
        """Remove expired sessions."""
        expired_ids = []
        for session_id, session in self.sessions.items():
            if session.is_expired():
                expired_ids.append(session_id)
        
        for session_id in expired_ids:
            del self.sessions[session_id]
    
    def get_active_sessions_count(self) -> int:
        """Get count of active (non-expired) sessions."""
        count = 0
        for session in self.sessions.values():
            if not session.is_expired():
                count += 1
        return count