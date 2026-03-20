"""Main agent monitoring system."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import structlog

from ai_os.agents.monitor import AgentMonitor, AlertType, MonitorAlert
from .heartbeat import HeartbeatManager
from .health import HealthChecker
from .metrics import MetricsCollector
from .recovery import RecoveryManager
from .alerting import AlertManager


@dataclass
class MonitoringConfig:
    """Configuration for the monitoring system."""
    # Heartbeat settings
    heartbeat_interval_seconds: int = 10
    heartbeat_timeout_multiplier: int = 3
    
    # Health check settings
    health_check_interval_seconds: int = 15
    stuck_threshold_seconds: int = 30
    loop_window_size: int = 10
    loop_repeat_threshold: int = 3
    budget_warning_percentage: float = 0.8
    budget_critical_percentage: float = 1.0
    
    # Metrics settings
    metrics_collection_interval_seconds: int = 15
    metrics_retention_period_hours: int = 24
    
    # Recovery settings
    max_restart_attempts: int = 3
    restart_cooldown_seconds: int = 60
    
    # Alerting settings
    alert_cooldown_seconds: int = 300  # 5 minutes


class AgentMonitoringSystem:
    """Main agent monitoring system that coordinates all monitoring components."""
    
    def __init__(
        self,
        redis_client,
        cost_ledger,
        config: Optional[MonitoringConfig] = None
    ):
        """Initialize the agent monitoring system.
        
        Args:
            redis_client: Redis client for storage
            cost_ledger: Cost ledger for budget tracking
            config: Monitoring configuration
        """
        self.redis = redis_client
        self.cost_ledger = cost_ledger
        self.config = config or MonitoringConfig()
        
        self._log = structlog.get_logger().bind(component="agent_monitoring_system")
        
        # Initialize components
        self.agent_monitor = AgentMonitor(
            redis_client=redis_client,
            cost_ledger=cost_ledger,
            stuck_threshold_s=self.config.stuck_threshold_seconds,
            loop_window_size=self.config.loop_window_size,
            loop_repeat_threshold=self.config.loop_repeat_threshold,
            budget_warn_pct=self.config.budget_warning_percentage,
            budget_hard_stop_pct=self.config.budget_critical_percentage,
            monitor_poll_interval_s=self.config.health_check_interval_seconds,
            heartbeat_interval_s=self.config.heartbeat_interval_seconds
        )
        
        self.health_checker = HealthChecker(
            agent_monitor=self.agent_monitor,
            # Health check config would be passed here in a full implementation
        )
        
        self.metrics_collector = MetricsCollector(
            redis_client=redis_client,
            config=None  # Metrics config would be passed here
        )
        
        self.recovery_manager = RecoveryManager(
            # Recovery manager config would be passed here
        )
        
        self.alert_manager = AlertManager(
            # Alert manager config would be passed here
        )
        
        # Track active agents for monitoring
        self._active_agents: Dict[str, HeartbeatManager] = {}
        self._monitoring_task: Optional[asyncio.Task] = None
        self._running = False
    
    async def start(self) -> None:
        """Start the monitoring system."""
        if self._running:
            return
        
        self._running = True
        self._log.info("agent_monitoring_system_started")
        
        # Start all component systems
        await self.agent_monitor.start()
        await self.metrics_collector.start()
        
        # Start the main monitoring loop
        self._monitoring_task = asyncio.create_task(self._monitoring_loop())
    
    async def stop(self) -> None:
        """Stop the monitoring system."""
        self._running = False
        self._log.info("agent_monitoring_system_stopping")
        
        # Stop the main monitoring loop
        if self._monitoring_task:
            self._monitoring_task.cancel()
            try:
                await self._monitoring_task
            except asyncio.CancelledError:
                pass
        
        # Stop all component systems
        await self.agent_monitor.stop()
        await self.metrics_collector.stop()
        
        # Stop all heartbeat managers
        for heartbeat_manager in self._active_agents.values():
            await heartbeat_manager.stop()
        self._active_agents.clear()
    
    async def register_agent(self, agent_id: str, session_id: str) -> HeartbeatManager:
        """Register an agent for monitoring.
        
        Args:
            agent_id: Agent identifier
            session_id: Session identifier
            
        Returns:
            HeartbeatManager for the agent
        """
        if agent_id in self._active_agents:
            self._log.warning("agent_already_registered", agent_id=agent_id)
            return self._active_agents[agent_id]
        
        heartbeat_manager = HeartbeatManager(
            agent_id=agent_id,
            session_id=session_id,
            redis_client=self.redis,
            config=None  # Heartbeat config would be passed here
        )
        
        await heartbeat_manager.start()
        self._active_agents[agent_id] = heartbeat_manager
        
        self._log.info("agent_registered_for_monitoring", agent_id=agent_id, session_id=session_id)
        return heartbeat_manager
    
    async def unregister_agent(self, agent_id: str) -> None:
        """Unregister an agent from monitoring.
        
        Args:
            agent_id: Agent identifier
        """
        if agent_id not in self._active_agents:
            self._log.warning("agent_not_registered", agent_id=agent_id)
            return
        
        heartbeat_manager = self._active_agents[agent_id]
        await heartbeat_manager.stop()
        del self._active_agents[agent_id]
        
        self._log.info("agent_unregistered_from_monitoring", agent_id=agent_id)
    
    async def _monitoring_loop(self) -> None:
        """Main monitoring loop that coordinates health checks, metrics, and recovery."""
        while self._running:
            try:
                await self._perform_health_checks()
                await self._collect_and_store_metrics()
                await self._check_for_recovery_actions()
                await asyncio.sleep(self.config.health_check_interval_seconds)
            except asyncio.CancelledError:
                break
            except Exception as e:
                self._log.error("monitoring_loop_error", error=str(e))
                await asyncio.sleep(self.config.health_check_interval_seconds)
    
    async def _perform_health_checks(self) -> None:
        """Perform health checks on all registered agents."""
        try:
            for agent_id, heartbeat_manager in self._active_agents.items():
                # Get session ID from heartbeat manager (would need to be stored)
                # For now, we'll skip detailed health checks
                pass
            
            self._log.debug("health_checks_completed", agent_count=len(self._active_agents))
            
        except Exception as e:
            self._log.error("error_performing_health_checks", error=str(e))
    
    async def _collect_and_store_metrics(self) -> None:
        """Collect and store metrics for all registered agents."""
        try:
            # In a real implementation, we would collect metrics from each agent
            # For now, we'll just log that we're doing it
            self._log.debug("metrics_collection_completed", agent_count=len(self._active_agents))
            
        except Exception as e:
            self._log.error("error_collecting_metrics", error=str(e))
    
    async def _check_for_recovery_actions(self) -> None:
        """Check if any agents need recovery actions."""
        try:
            # In a real implementation, we would check alerts and trigger recovery
            # For now, we'll just log that we're checking
            self._log.debug("recovery_check_completed")
            
        except Exception as e:
            self._log.error("error_checking_recovery_actions", error=str(e))
    
    def get_status(self) -> Dict[str, any]:
        """Get the current status of the monitoring system.
        
        Returns:
            Monitoring system status
        """
        return {
            "running": self._running,
            "registered_agents": len(self._active_agents),
            "agent_ids": list(self._active_agents.keys()),
            "components": {
                "agent_monitor": self.agent_monitor.get_stats(),
                "metrics_collector": {
                    "running": self.metrics_collector._running if hasattr(self.metrics_collector, '_running') else False
                }
            }
        }