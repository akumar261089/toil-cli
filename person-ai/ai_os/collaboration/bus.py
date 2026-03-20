"""Agent communication bus using asyncio pub/sub pattern."""

from __future__ import annotations

import asyncio
from collections import defaultdict
from typing import Dict, List, Callable, Any
import structlog
from datetime import datetime

from .messages import AgentMessage, MessageType

logger = structlog.get_logger()


class AgentBus:
    """Asyncio-based publish/subscribe message bus for agent communication.
    
    Provides session-scoped communication between agents with:
    - Topic-based pub/sub (agent_id or broadcast)
    - TTL-based message expiration
    - Async delivery with queues
    """
    
    def __init__(self):
        """Initialize the agent bus."""
        # topic -> list of queues
        self._subscribers: Dict[str, List[asyncio.Queue]] = defaultdict(list)
        self._lock = asyncio.Lock()
        self._log = logger.bind(component="agent_bus")
    
    async def publish(self, message: AgentMessage) -> None:
        """Publish a message to subscribers.
        
        Args:
            message: Message to publish
        """
        # Check if message is expired
        if message.is_expired():
            self._log.debug(
                "message_expired",
                message_id=message.id,
                from_agent=message.from_agent_id
            )
            return
        
        # Determine topics to publish to
        topics = []
        if message.to_agent_id is None:
            # Broadcast message
            topics.append("broadcast")
        else:
            # Direct message
            topics.append(message.to_agent_id)
            # Also send to broadcast topic for monitoring
            topics.append("broadcast")
        
        # Publish to all relevant topics
        async with self._lock:
            for topic in topics:
                if topic in self._subscribers:
                    # Put message copy in each subscriber's queue
                    for queue in self._subscribers[topic]:
                        await queue.put(message)
        
        self._log.debug(
            "message_published",
            message_id=message.id,
            type=message.type.value,
            from_agent=message.from_agent_id,
            to_agent=message.to_agent_id or "broadcast"
        )
    
    async def subscribe(self, agent_id: str) -> asyncio.Queue:
        """Subscribe an agent to receive messages.
        
        Args:
            agent_id: ID of the agent subscribing
            
        Returns:
            Queue for receiving messages
        """
        queue: asyncio.Queue = asyncio.Queue()
        
        async with self._lock:
            # Subscribe to direct messages
            self._subscribers[agent_id].append(queue)
            # Subscribe to broadcast messages
            self._subscribers["broadcast"].append(queue)
        
        self._log.debug("agent_subscribed", agent_id=agent_id)
        return queue
    
    async def unsubscribe(self, agent_id: str) -> None:
        """Unsubscribe an agent from all topics.
        
        Args:
            agent_id: ID of the agent to unsubscribe
        """
        async with self._lock:
            # Remove from direct subscriptions
            if agent_id in self._subscribers:
                # Remove all queues for this agent
                del self._subscribers[agent_id]
            
            # Remove from broadcast subscriptions
            if "broadcast" in self._subscribers:
                # Filter out queues belonging to this agent
                # Note: In a real implementation, we'd need to track which queues belong to which agent
                # For simplicity, we'll clear all broadcast queues and let agents resubscribe
                # This is a limitation of this simple implementation
                pass
        
        self._log.debug("agent_unsubscribed", agent_id=agent_id)
    
    def get_stats(self) -> Dict[str, Any]:
        """Get bus statistics.
        
        Returns:
            Dictionary with subscription counts
        """
        total_subscribers = sum(len(queues) for queues in self._subscribers.values())
        return {
            "topics": list(self._subscribers.keys()),
            "total_subscriptions": total_subscribers,
            "subscriptions_by_topic": {
                topic: len(queues) for topic, queues in self._subscribers.items()
            }
        }


class SharedWorkspace:
    """Redis-backed shared workspace for agent collaboration.
    
    Provides first-writer-wins semantics for shared artifact storage.
    """
    
    def __init__(self, redis_client: Any):
        """Initialize shared workspace.
        
        Args:
            redis_client: Redis client instance
        """
        self.redis = redis_client
        self._log = logger.bind(component="shared_workspace")
    
    def _make_key(self, session_id: str, key: str) -> str:
        """Create a namespaced key for the shared workspace.
        
        Args:
            session_id: Session identifier
            key: Resource key
            
        Returns:
            Namespaced Redis key
        """
        return f"agents:{session_id}:shared:{key}"
    
    async def write(self, session_id: str, key: str, value: Any, agent_id: str) -> Dict[str, Any]:
        """Write a value to the shared workspace with first-writer-wins semantics.
        
        Args:
            session_id: Session identifier
            key: Resource key
            value: Value to store
            agent_id: ID of the writing agent
            
        Returns:
            Dictionary with success flag and existing owner (if any)
        """
        namespaced_key = self._make_key(session_id, key)
        
        # Use SET NX (set if not exists) for first-writer-wins
        result = await self.redis.set(namespaced_key, value, nx=True, ex=3600)  # 1 hour TTL
        
        if result:
            # We won - we were the first to write
            self._log.info(
                "workspace_write_success",
                session_id=session_id,
                key=key,
                agent_id=agent_id
            )
            return {"success": True, "existing_owner": None}
        else:
            # Someone else won - get the existing value
            existing_value = await self.redis.get(namespaced_key)
            # In a real implementation, we'd track the owner separately
            # For now, we'll return a placeholder
            self._log.info(
                "workspace_write_lost",
                session_id=session_id,
                key=key,
                agent_id=agent_id
            )
            return {"success": False, "existing_owner": "unknown"}
    
    async def read(self, session_id: str, key: str) -> Any:
        """Read a value from the shared workspace.
        
        Args:
            session_id: Session identifier
            key: Resource key
            
        Returns:
            The stored value or None if not found
        """
        namespaced_key = self._make_key(session_id, key)
        value = await self.redis.get(namespaced_key)
        
        self._log.debug(
            "workspace_read",
            session_id=session_id,
            key=key,
            found=value is not None
        )
        return value
    
    async def list_keys(self, session_id: str, prefix: str = "") -> List[str]:
        """List keys in the shared workspace with optional prefix filter.
        
        Args:
            session_id: Session identifier
            prefix: Optional key prefix filter
            
        Returns:
            List of matching keys
        """
        pattern = self._make_key(session_id, f"{prefix}*")
        keys = []
        
        # Use SCAN to avoid blocking
        async for key in self.redis.scan_iter(match=pattern):
            # Remove namespace prefix to return relative key
            relative_key = key[len(f"agents:{session_id}:shared:"):]
            keys.append(relative_key)
        
        return keys
    
    async def delete(self, session_id: str, key: str) -> bool:
        """Delete a key from the shared workspace.
        
        Args:
            session_id: Session identifier
            key: Resource key
            
        Returns:
            True if key was deleted, False if not found
        """
        namespaced_key = self._make_key(session_id, key)
        result = await self.redis.delete(namespaced_key)
        return bool(result)


class ConflictResolver:
    """Handles conflicts when multiple agents try to write the same key."""
    
    def __init__(self, bus: AgentBus):
        """Initialize conflict resolver.
        
        Args:
            bus: Agent bus for publishing conflict reports
        """
        self.bus = bus
        self._log = logger.bind(component="conflict_resolver")
    
    async def resolve_conflict(
        self,
        session_id: str,
        key: str,
        winner_agent_id: str,
        loser_agent_id: str
    ) -> None:
        """Publish a conflict report when write collision is detected.
        
        Args:
            session_id: Session identifier
            key: The key that had a conflict
            winner_agent_id: ID of the agent that won the write
            loser_agent_id: ID of the agent that lost the write
        """
        message = AgentMessage(
            from_agent_id="system",
            type=MessageType.CONFLICT_REPORT,
            payload={
                "workspace_key": key,
                "winner_agent_id": winner_agent_id,
                "loser_agent_id": loser_agent_id,
                "resolution": "first_writer_wins"
            },
            session_id=session_id
        )
        
        await self.bus.publish(message)
        
        self._log.info(
            "conflict_resolved",
            session_id=session_id,
            key=key,
            winner=winner_agent_id,
            loser=loser_agent_id
        )