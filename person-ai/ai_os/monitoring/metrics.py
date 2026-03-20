"""Metrics collection for agent monitoring."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional
import structlog

from ai_os.agents.monitor import AgentMetrics


@dataclass
class MetricsConfig:
    """Configuration for metrics collection."""
    collection_interval_seconds: int = 15
    retention_period_hours: int = 24


class MetricsCollector:
    """Collects and stores agent metrics."""
    
    def __init__(
        self,
        redis_client,
        config: Optional[MetricsConfig] = None
    ):
        """Initialize metrics collector.
        
        Args:
            redis_client: Redis client for storage
            config: Metrics configuration
        """
        self.redis = redis_client
        self.config = config or MetricsConfig()
        
        self._log = structlog.get_logger().bind(component="metrics_collector")
        self._collection_task: Optional[any] = None
        self._running = False
    
    async def start(self) -> None:
        """Start the metrics collection task."""
        if self._running:
            return
        
        self._running = True
        self._collection_task = await asyncio.create_task(self._collection_loop())
        self._log.info("metrics_collector_started")
    
    async def stop(self) -> None:
        """Stop the metrics collection task."""
        self._running = False
        if self._collection_task:
            self._collection_task.cancel()
            try:
                await self._collection_task
            except asyncio.CancelledError:
                pass
        self._log.info("metrics_collector_stopped")
    
    async def _collection_loop(self) -> None:
        """Main metrics collection loop."""
        while self._running:
            try:
                await self._collect_metrics()
                await asyncio.sleep(self.config.collection_interval_seconds)
            except asyncio.CancelledError:
                break
            except Exception as e:
                self._log.error("metrics_collection_loop_error", error=str(e))
                await asyncio.sleep(self.config.collection_interval_seconds)
    
    async def _collect_metrics(self) -> None:
        """Collect metrics from all agents."""
        try:
            # In a real implementation, we would:
            # 1. Get all active agents from Redis or database
            # 2. Collect metrics from each agent
            # 3. Store metrics in Redis with appropriate TTL
            
            # Placeholder implementation
            self._log.debug("metrics_collection_cycle_completed")
            
        except Exception as e:
            self._log.error("error_collecting_metrics", error=str(e))
    
    async def record_agent_metrics(self, metrics: AgentMetrics) -> None:
        """Record metrics for a specific agent.
        
        Args:
            metrics: Agent metrics to record
        """
        try:
            # Store metrics in Redis with timestamp as part of the key
            timestamp = int(datetime.utcnow().timestamp())
            key = f"metrics:agent:{metrics.agent_id}:{timestamp}"
            
            # Serialize metrics
            import json
            data = {
                "agent_id": metrics.agent_id,
                "timestamp": metrics.timestamp.isoformat() if metrics.timestamp else None,
                "cpu_percent": metrics.cpu_percent,
                "memory_mb": metrics.memory_mb,
                "tasks_completed": metrics.tasks_completed,
                "tasks_failed": metrics.tasks_failed,
                "average_task_duration_ms": metrics.average_task_duration_ms,
                "last_heartbeat": metrics.last_heartbeat.isoformat() if metrics.last_heartbeat else None,
                "heartbeat_latency_ms": metrics.heartbeat_latency_ms,
                "error_rate": metrics.error_rate,
                "skill_invocations": metrics.skill_invocations
            }
            
            serialized = json.dumps(data)
            
            # Store with expiration
            retention_seconds = self.config.retention_period_hours * 3600
            await self.redis.set(key, serialized, ex=retention_seconds)
            
            # Also store in a sorted set for time-series queries
            await self.redis.zadd(
                f"metrics:agent:{metrics.agent_id}",
                {key: timestamp}
            )
            
            # Set expiration on the sorted set as well
            await self.redis.expire(f"metrics:agent:{metrics.agent_id}", retention_seconds)
            
            self._log.debug("agent_metrics_recorded", agent_id=metrics.agent_id)
            
        except Exception as e:
            self._log.error("error_recording_agent_metrics", agent_id=metrics.agent_id, error=str(e))
    
    async def get_agent_metrics(
        self,
        agent_id: str,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        limit: int = 100
    ) -> List[Dict[str, any]]:
        """Get metrics for a specific agent within a time range.
        
        Args:
            agent_id: Agent identifier
            start_time: Start time for query (inclusive)
            end_time: End time for query (inclusive)
            limit: Maximum number of metrics to return
            
        Returns:
            List of agent metrics
        """
        try:
            # In a real implementation, we would query Redis for metrics
            # For now, return empty list as placeholder
            return []
            
        except Exception as e:
            self._log.error("error_getting_agent_metrics", agent_id=agent_id, error=str(e))
            return []
    
    async def get_system_metrics(self) -> Dict[str, any]:
        """Get system-wide metrics.
        
        Returns:
            System metrics
        """
        try:
            # In a real implementation, we would aggregate metrics from all agents
            # For now, return placeholder data
            
            return {
                "total_agents": 0,
                "active_agents": 0,
                "healthy_agents": 0,
                "degraded_agents": 0,
                "unhealthy_agents": 0,
                "total_tasks_completed": 0,
                "total_tasks_failed": 0,
                "average_task_duration_ms": 0.0,
                "timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            self._log.error("error_getting_system_metrics", error=str(e))
            return {}