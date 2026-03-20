"""Heartbeat manager for agent liveness tracking."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import datetime
from typing import Optional
import structlog

from ai_os.agents.monitor import AgentHeartbeat


@dataclass
class HeartbeatConfig:
    """Configuration for heartbeat manager."""
    interval_seconds: int = 10
    timeout_multiplier: int = 3  # How many intervals before considering agent stuck


class HeartbeatManager:
    """Manages heartbeat emission for agents."""
    
    def __init__(
        self,
        agent_id: str,
        session_id: str,
        redis_client,
        config: Optional[HeartbeatConfig] = None
    ):
        """Initialize heartbeat manager.
        
        Args:
            agent_id: Unique identifier for the agent
            session_id: Session identifier
            redis_client: Redis client for storage
            config: Heartbeat configuration
        """
        self.agent_id = agent_id
        self.session_id = session_id
        self.redis = redis_client
        self.config = config or HeartbeatConfig()
        
        self._log = structlog.get_logger().bind(
            component="heartbeat_manager",
            agent_id=agent_id,
            session_id=session_id
        )
        
        self._heartbeat_task: Optional[asyncio.Task] = None
        self._running = False
        self._last_heartbeat: Optional[datetime] = None
    
    async def start(self) -> None:
        """Start the heartbeat emission task."""
        if self._running:
            return
        
        self._running = True
        self._heartbeat_task = asyncio.create_task(self._heartbeat_loop())
        self._log.info("heartbeat_manager_started")
    
    async def stop(self) -> None:
        """Stop the heartbeat emission task."""
        self._running = False
        if self._heartbeat_task:
            self._heartbeat_task.cancel()
            try:
                await self._heartbeat_task
            except asyncio.CancelledError:
                pass
        self._log.info("heartbeat_manager_stopped")
    
    async def _heartbeat_loop(self) -> None:
        """Main heartbeat emission loop."""
        while self._running:
            try:
                await self._emit_heartbeat()
                await asyncio.sleep(self.config.interval_seconds)
            except asyncio.CancelledError:
                break
            except Exception as e:
                self._log.error("heartbeat_loop_error", error=str(e))
                await asyncio.sleep(self.config.interval_seconds)
    
    async def _emit_heartbeat(self) -> None:
        """Emit a single heartbeat."""
        try:
            heartbeat = AgentHeartbeat(
                agent_id=self.agent_id,
                session_id=self.session_id,
                status=self._get_agent_status(),
                timestamp=datetime.utcnow()
            )
            
            # Store heartbeat in Redis
            heartbeat_key = f"{self.session_id}:heartbeats"
            await self.redis.hset(
                heartbeat_key,
                self.agent_id,
                heartbeat.timestamp.isoformat()
            )
            
            # Set expiration to cleanup old heartbeats
            expiration_time = self.config.interval_seconds * self.config.timeout_multiplier
            await self.redis.expire(heartbeat_key, int(expiration_time))
            
            self._last_heartbeat = datetime.utcnow()
            self._log.debug("heartbeat_emitted")
            
        except Exception as e:
            self._log.error("error_emitting_heartbeat", error=str(e))
    
    def _get_agent_status(self) -> str:
        """Get current agent status.
        
        In a real implementation, this would get the actual status from the agent.
        For now, we return a placeholder.
        """
        # This would be implemented to get the actual agent status
        # For now, return a default status
        return "running"
    
    def get_last_heartbeat(self) -> Optional[datetime]:
        """Get the timestamp of the last heartbeat.
        
        Returns:
            Last heartbeat timestamp or None if no heartbeat has been sent
        """
        return self._last_heartbeat