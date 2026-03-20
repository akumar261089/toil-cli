"""Shared workspace for agent collaboration."""

import json
import structlog
from typing import Any, Optional, Dict, List
from redis import Redis
from datetime import datetime, timedelta

logger = structlog.get_logger()


class SharedWorkspace:
    """Shared workspace for inter-agent communication and state sharing."""
    
    def __init__(self, redis_client: Redis, session_id: str):
        """Initialize shared workspace.
        
        Args:
            redis_client: Redis client instance
            session_id: Session ID for namespacing
        """
        self.redis = redis_client
        self.session_id = session_id
        self.namespace = f"workspace:{session_id}"
        self._log = logger.bind(component="shared_workspace", session_id=session_id)
    
    def _make_key(self, key: str) -> str:
        """Create namespaced key."""
        return f"{self.namespace}:{key}"
    
    def write(self, key: str, value: Any, agent_id: str) -> Dict[str, Any]:
        """Write value to workspace with first-writer-wins semantics.
        
        Args:
            key: Workspace key
            value: Value to store (must be JSON serializable)
            agent_id: ID of agent writing the value
            
        Returns:
            Dict with success flag and existing owner if applicable
        """
        namespaced_key = self._make_key(key)
        
        # Try to set with NX (only if not exists)
        result = self.redis.set(
            namespaced_key,
            json.dumps(value),
            nx=True,
            ex=3600  # 1 hour expiration
        )
        
        if result:
            # We won - first to write
            self._log.info("workspace_write_success", key=key, agent_id=agent_id)
            return {
                "success": True,
                "existing_owner": None
            }
        else:
            # Key already exists, get current owner
            existing_value = self.redis.get(namespaced_key)
            if existing_value:
                try:
                    existing_data = json.loads(existing_value)
                    # In a real implementation, we'd store owner info with the value
                    # For now, we'll return that it exists
                    existing_owner = "unknown"  # Would be stored with value
                except:
                    existing_owner = "unknown"
            else:
                existing_owner = "unknown"
            
            self._log.warning("workspace_write_conflict", key=key, agent_id=agent_id, existing_owner=existing_owner)
            return {
                "success": False,
                "existing_owner": existing_owner
            }
    
    def read(self, key: str) -> Optional[Any]:
        """Read value from workspace.
        
        Args:
            key: Workspace key
            
        Returns:
            Value if found, None otherwise
        """
        namespaced_key = self._make_key(key)
        value = self.redis.get(namespaced_key)
        
        if value is None:
            return None
            
        try:
            return json.loads(value)
        except json.JSONDecodeError:
            # Return raw value if not JSON
            return value.decode('utf-8') if isinstance(value, bytes) else value
    
    def list_keys(self, prefix: str = "") -> List[str]:
        """List keys in workspace with optional prefix filter.
        
        Args:
            prefix: Optional prefix to filter keys
            
        Returns:
            List of matching keys (without namespace prefix)
        """
        pattern = self._make_key(f"{prefix}*")
        keys = self.redis.keys(pattern)
        
        # Remove namespace prefix from returned keys
        prefix_len = len(self.namespace) + 1  # +1 for the colon
        return [key.decode('utf-8')[prefix_len:] for key in keys]
    
    def delete(self, key: str) -> bool:
        """Delete key from workspace.
        
        Args:
            key: Workspace key
            
        Returns:
            True if key was deleted, False if not found
        """
        namespaced_key = self._make_key(key)
        result = self.redis.delete(namespaced_key)
        return bool(result)
    
    def exists(self, key: str) -> bool:
        """Check if key exists in workspace.
        
        Args:
            key: Workspace key
            
        Returns:
            True if key exists
        """
        namespaced_key = self._make_key(key)
        return bool(self.redis.exists(namespaced_key))
    
    def increment(self, key: str, amount: int = 1) -> Optional[int]:
        """Increment a numeric value in workspace.
        
        Args:
            key: Workspace key
            amount: Amount to increment by
            
        Returns:
            New value after increment, or None if key doesn't exist or isn't numeric
        """
        namespaced_key = self._make_key(key)
        try:
            new_value = self.redis.incrby(namespaced_key, amount)
            return new_value
        except Exception:
            # Key might not exist or not be integer
            return None
    
    def set_expiration(self, key: str, seconds: int) -> bool:
        """Set expiration time for a key.
        
        Args:
            key: Workspace key
            seconds: Expiration time in seconds
            
        Returns:
            True if expiration was set
        """
        namespaced_key = self._make_key(key)
        return bool(self.redis.expire(namespaced_key, seconds))
    
    def get_ttl(self, key: str) -> int:
        """Get time to live for a key.
        
        Args:
            key: Workspace key
            
        Returns:
            TTL in seconds, -1 if no expiration, -2 if key doesn't exist
        """
        namespaced_key = self._make_key(key)
        return self.redis.ttl(namespaced_key)
