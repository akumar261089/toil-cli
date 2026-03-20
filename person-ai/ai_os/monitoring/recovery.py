"""Recovery manager for agent auto-recovery."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Dict, List, Optional
import structlog

from ai_os.agents.monitor import AlertType, MonitorAlert


@dataclass
class RecoveryConfig:
    """Configuration for recovery manager."""
    max_restart_attempts: int = 3
    restart_cooldown_seconds: int = 60
    # Additional recovery strategies can be added here


class RecoveryManager:
    """Manages recovery actions for unhealthy agents."""
    
    def __init__(self, config: Optional[RecoveryConfig] = None):
        """Initialize recovery manager.
        
        Args:
            config: Recovery configuration
        """
        self.config = config or RecoveryConfig()
        
        self._log = structlog.get_logger().bind(component="recovery_manager")
        # Track restart attempts per agent
        self._restart_attempts: Dict[str, int] = {}
        self._last_restart_time: Dict[str, float] = {}
    
    async def handle_alert(self, alert: MonitorAlert) -> None:
        """Handle a monitoring alert by taking appropriate recovery action.
        
        Args:
            alert: Monitoring alert to handle
        """
        try:
            self._log.info("handling_alert", alert_type=alert.type, agent_id=alert.agent_id)
            
            if alert.type == AlertType.STUCK:
                await self._handle_stuck_agent(alert)
            elif alert.type == AlertType.LOOP:
                await self._handle_looping_agent(alert)
            elif alert.type == AlertType.BUDGET:
                await self._handle_budget_exceeded(alert)
            elif alert.type == AlertType.CRASH:
                await self._handle_crashed_agent(alert)
            else:
                self._log.warning("unknown_alert_type", alert_type=alert.type)
                
        except Exception as e:
            self._log.error("error_handling_alert", alert_type=alert.type, error=str(e))
    
    async def _handle_stuck_agent(self, alert: MonitorAlert) -> None:
        """Handle a stuck agent alert.
        
        Args:
            alert: Stuck agent alert
        """
        agent_id = alert.agent_id
        if not agent_id or agent_id == "system":
            # System-level alert (e.g., budget) - handle differently
            self._log.info("system_stuck_alert", details=alert.details)
            return
        
        # Check if we should attempt recovery based on cooldown and attempt count
        if not self._should_attempt_recovery(agent_id):
            self._log.warning("recovery_cooldown_active", agent_id=agent_id)
            return
        
        # In a real implementation, we would:
        # 1. Attempt to pause the agent
        # 2. Collect diagnostic information
        # 3. Attempt to restart the agent
        # 4. If restart fails, escalate to human operator
        
        # For now, we'll just log the action
        self._log.info("attempting_stuck_agent_recovery", agent_id=agent_id)
        
        # Update restart tracking
        self._record_restart_attempt(agent_id)
    
    async def _handle_looping_agent(self, alert: MonitorAlert) -> None:
        """Handle a looping agent alert.
        
        Args:
            alert: Looping agent alert
        """
        agent_id = alert.agent_id
        if not agent_id or agent_id == "system":
            self._log.info("system_loop_alert", details=alert.details)
            return
        
        if not self._should_attempt_recovery(agent_id):
            self._log.warning("recovery_cooldown_active", agent_id=agent_id)
            return
        
        # For looping agents, we might try to:
        # 1. Send a signal to break the loop
        # 2. If that fails, restart the agent
        
        self._log.info("attempting_looping_agent_recovery", agent_id=agent_id)
        self._record_restart_attempt(agent_id)
    
    async def _handle_budget_exceeded(self, alert: MonitorAlert) -> None:
        """Handle a budget exceeded alert.
        
        Args:
            alert: Budget exceeded alert
        """
        # Budget alerts are typically session-level
        self._log.warning("budget_exceeded_alert", details=alert.details)
        
        # In a real implementation, we might:
        # 1. Notify operators
        # 2. Prevent new agent creation in the session
        # 3. Gracefully shut down non-essential agents
    
    async def _handle_crashed_agent(self, alert: MonitorAlert) -> None:
        """Handle a crashed agent alert.
        
        Args:
            alert: Crashed agent alert
        """
        agent_id = alert.agent_id
        if not agent_id or agent_id == "system":
            self._log.info("system_crash_alert", details=alert.details)
            return
        
        if not self._should_attempt_recovery(agent_id):
            self._log.warning("recovery_cooldown_active", agent_id=agent_id)
            return
        
        # For crashed agents, we attempt to restart
        self._log.info("attempting_crashed_agent_recovery", agent_id=agent_id)
        self._record_restart_attempt(agent_id)
    
    def _should_attempt_recovery(self, agent_id: str) -> bool:
        """Determine if we should attempt recovery for an agent.
        
        Args:
            agent_id: Agent identifier
            
        Returns:
            True if recovery should be attempted
        """
        # Check if we've exceeded max restart attempts
        attempts = self._restart_attempts.get(agent_id, 0)
        if attempts >= self.config.max_restart_attempts:
            self._log.warning("max_restart_attempts_exceeded", agent_id=agent_id, attempts=attempts)
            return False
        
        # Check if we're in cooldown period
        last_restart = self._last_restart_time.get(agent_id, 0)
        import time
        if time.time() - last_restart < self.config.restart_cooldown_seconds:
            self._log.warning("in_restart_cooldown", agent_id=agent_id, 
                            last_restart=last_restart, cooldown=self.config.restart_cooldown_seconds)
            return False
        
        return True
    
    def _record_restart_attempt(self, agent_id: str) -> None:
        """Record a restart attempt for an agent.
        
        Args:
            agent_id: Agent identifier
        """
        import time
        self._restart_attempts[agent_id] = self._restart_attempts.get(agent_id, 0) + 1
        self._last_restart_time[agent_id] = time.time()
        
        self._log.debug("restart_attempt_recorded", agent_id=agent_id, 
                       attempts=self._restart_attempts[agent_id])
    
    def get_stats(self) -> Dict[str, any]:
        """Get recovery manager statistics.
        
        Returns:
            Recovery manager stats
        """
        return {
            "config": {
                "max_restart_attempts": self.config.max_restart_attempts,
                "restart_cooldown_seconds": self.config.restart_cooldown_seconds
            },
            "restart_attempts": self._restart_attempts.copy(),
            "last_restart_time": self._last_restart_time.copy()
        }