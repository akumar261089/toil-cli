"""Agent monitoring system for detecting stuck agents, loops, and budget overruns."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Dict, List, Optional, Set, Tuple, Any
import structlog
import hashlib
import json

from ai_os.agents.base import Agent, AgentState
from ai_os.core.cost_ledger import CostLedger

logger = structlog.get_logger()


class AlertType(Enum):
    """Types of monitoring alerts."""
    STUCK = "stuck"           # No heartbeat for threshold period
    LOOP = "loop"             # Repeating the same tool call
    BUDGET = "budget"         # Budget threshold exceeded
    CRASH = "crash"           # Agent crashed or failed unexpectedly


@dataclass
class MonitorAlert:
    """Monitoring alert for agent issues."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    type: AlertType = AlertType.STUCK
    agent_id: str = ""
    session_id: str = ""
    details: Dict[str, Any] = field(default_factory=dict)
    recommended_action: str = ""
    severity: str = "warn"  # warn or critical
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class AgentHeartbeat:
    """Heartbeat emitted by agents for monitoring."""
    agent_id: str
    session_id: str
    status: AgentState
    current_node: Optional[str] = None
    last_tool_called: Optional[str] = None
    last_tool_args_hash: Optional[str] = None
    cost_so_far_usd: float = 0.0
    step_count: int = 0
    timestamp: datetime = field(default_factory=datetime.utcnow)


class AgentMonitor:
    """Background task that monitors agents for issues."""
    
    def __init__(
        self,
        redis_client: Any,
        cost_ledger: CostLedger,
        stuck_threshold_s: int = 30,
        loop_window_size: int = 10,
        loop_repeat_threshold: int = 3,
        budget_warn_pct: float = 0.80,
        budget_hard_stop_pct: float = 1.00,
        monitor_poll_interval_s: int = 15,
        heartbeat_interval_s: int = 10
    ):
        """Initialize the agent monitor.
        
        Args:
            redis_client: Redis client for heartbeat storage
            cost_ledger: Cost ledger for budget tracking
            stuck_threshold_s: Seconds without heartbeat before stuck alert
            loop_window_size: Size of sliding window for loop detection
            loop_repeat_threshold: Number of repetitions to trigger loop alert
            budget_warn_pct: Budget percentage for warning alert
            budget_hard_stop_pct: Budget percentage for hard stop
            monitor_poll_interval_s: How often to check for issues
            heartbeat_interval_s: Expected heartbeat interval
        """
        self.redis = redis_client
        self.cost_ledger = cost_ledger
        self.stuck_threshold_s = stuck_threshold_s
        self.loop_window_size = loop_window_size
        self.loop_repeat_threshold = loop_repeat_threshold
        self.budget_warn_pct = budget_warn_pct
        self.budget_hard_stop_pct = budget_hard_stop_pct
        self.monitor_poll_interval_s = monitor_poll_interval_s
        self.heartbeat_interval_s = heartbeat_interval_s
        
        self._log = logger.bind(component="agent_monitor")
        self._monitor_task: Optional[asyncio.Task] = None
        self._running = False
    
    async def start(self) -> None:
        """Start the monitoring background task."""
        if self._running:
            return
        
        self._running = True
        self._monitor_task = asyncio.create_task(self._monitor_loop())
        self._log.info("agent_monitor_started")
    
    async def stop(self) -> None:
        """Stop the monitoring background task."""
        self._running = False
        if self._monitor_task:
            self._monitor_task.cancel()
            try:
                await self._monitor_task
            except asyncio.CancelledError:
                pass
        self._log.info("agent_monitor_stopped")
    
    async def _monitor_loop(self) -> None:
        """Main monitoring loop."""
        while self._running:
            try:
                await self._check_all_sessions()
                await asyncio.sleep(self.monitor_poll_interval_s)
            except asyncio.CancelledError:
                break
            except Exception as e:
                self._log.error("monitor_loop_error", error=str(e))
                await asyncio.sleep(self.monitor_poll_interval_s)
    
    async def _check_all_sessions(self) -> None:
        """Check all sessions for agent issues."""
        # In a real implementation, we would get all session IDs from Redis
        # For now, we'll skip this implementation detail
        pass
    
    async def _check_session(self, session_id: str) -> List[MonitorAlert]:
        """Check a specific session for agent issues.
        
        Args:
            session_id: Session to check
            
        Returns:
            List of alerts generated
        """
        alerts = []
        
        # Check for stuck agents
        stuck_alerts = await self._check_stuck_agents(session_id)
        alerts.extend(stuck_alerts)
        
        # Check for looping agents
        loop_alerts = await self._check_looping_agents(session_id)
        alerts.extend(loop_alerts)
        
        # Check budget
        budget_alerts = await self._check_budget(session_id)
        alerts.extend(budget_alerts)
        
        return alerts
    
    async def _check_stuck_agents(self, session_id: str) -> List[MonitorAlert]:
        """Check for agents that haven't sent heartbeats recently.
        
        Args:
            session_id: Session to check
            
        Returns:
            List of stuck agent alerts
        """
        alerts = []
        
        # Get all heartbeats for this session
        heartbeat_key = f"{session_id}:heartbeats"
        heartbeats = await self.redis.hgetall(heartbeat_key)
        
        now = datetime.utcnow()
        
        for agent_id_str, timestamp_str in heartbeats.items():
            try:
                agent_id = agent_id_str.decode() if isinstance(agent_id_str, bytes) else agent_id_str
                timestamp = datetime.fromisoformat(timestamp_str.decode() if isinstance(timestamp_str, bytes) else timestamp_str)
                
                # Check if heartbeat is too old
                age_s = (now - timestamp).total_seconds()
                if age_s > self.stuck_threshold_s:
                    alert = MonitorAlert(
                        type=AlertType.STUCK,
                        agent_id=agent_id,
                        session_id=session_id,
                        details={
                            "last_seen": timestamp.isoformat(),
                            "age_seconds": age_s,
                            "threshold_seconds": self.stuck_threshold_s
                        },
                        recommended_action="Check agent logs and consider terminating if unresponsive",
                        severity="warn" if age_s < self.stuck_threshold_s * 2 else "critical"
                    )
                    alerts.append(alert)
                    
                    self._log.warning(
                        "stuck_agent_detected",
                        agent_id=agent_id,
                        session_id=session_id,
                        age_seconds=age_s
                    )
                    
            except Exception as e:
                self._log.error(
                    "error_processing_heartbeat",
                    agent_id=agent_id_str,
                    error=str(e)
                )
        
        return alerts
    
    async def _check_looping_agents(self, session_id: str) -> List[MonitorAlert]:
        """Check for agents that are repeating the same tool calls.
        
        Args:
            session_id: Session to check
            
        Returns:
            List of loop agent alerts
        """
        alerts = []
        
        # Check loop window for each agent
        # In a real implementation, we would get all agent IDs for the session
        # For now, we'll skip the detailed implementation
        
        return alerts
    
    async def _check_budget(self, session_id: str) -> List[MonitorAlert]:
        """Check if session budget has been exceeded.
        
        Args:
            session_id: Session to check
            
        Returns:
            List of budget alerts
        """
        alerts = []
        
        try:
            # Get session total cost
            total_cost = await self.cost_ledger.session_total(session_id)
            
            # Get session budget (would come from config in real implementation)
            session_budget = 100.0  # Placeholder - in reality this would be configurable
            
            if session_budget > 0:
                budget_pct = total_cost / session_budget
                
                if budget_pct >= self.budget_hard_stop_pct:
                    alert = MonitorAlert(
                        type=AlertType.BUDGET,
                        agent_id="system",  # Budget alert is session-level
                        session_id=session_id,
                        details={
                            "total_cost": total_cost,
                            "budget": session_budget,
                            "percentage": budget_pct
                        },
                        recommended_action="Terminate all agents in session and block new agent creation",
                        severity="critical"
                    )
                    alerts.append(alert)
                    
                    self._log.error(
                        "budget_hard_stop",
                        session_id=session_id,
                        total_cost=total_cost,
                        budget=session_budget,
                        percentage=budget_pct
                    )
                    
                elif budget_pct >= self.budget_warn_pct:
                    alert = MonitorAlert(
                        type=AlertType.BUDGET,
                        agent_id="system",
                        session_id=session_id,
                        details={
                            "total_cost": total_cost,
                            "budget": session_budget,
                            "percentage": budget_pct
                        },
                        recommended_action="Warn operators and consider stopping non-essential agents",
                        severity="warn"
                    )
                    alerts.append(alert)
                    
                    self._log.warning(
                        "budget_warning",
                        session_id=session_id,
                        total_cost=total_cost,
                        budget=session_budget,
                        percentage=budget_pct
                    )
                    
        except Exception as e:
            self._log.error("error_checking_budget", session_id=session_id, error=str(e))
        
        return alerts
    
    async def emit_heartbeat(self, heartbeat: AgentHeartbeat) -> None:
        """Store an agent heartbeat in Redis.
        
        Args:
            heartbeat: Heartbeat data from an agent
        """
        try:
            heartbeat_key = f"{heartbeat.session_id}:heartbeats"
            await self.redis.hset(
                heartbeat_key,
                heartbeat.agent_id,
                heartbeat.timestamp.isoformat()
            )
            # Set expiration to cleanup old heartbeats
            await self.redis.expire(heartbeat_key, int(self.stuck_threshold_s * 3))
            
            self._log.debug(
                "heartbeat_received",
                agent_id=heartbeat.agent_id,
                session_id=heartbeat.session_id
            )
            
        except Exception as e:
            self._log.error(
                "error_storing_heartbeat",
                agent_id=heartbeat.agent_id,
                error=str(e)
            )
    
    async def get_recent_alerts(
        self,
        session_id: Optional[str] = None,
        alert_type: Optional[AlertType] = None,
        since: Optional[datetime] = None,
        limit: int = 100
    ) -> List[MonitorAlert]:
        """Get recent monitoring alerts.
        
        Args:
            session_id: Filter by session ID
            alert_type: Filter by alert type
            since: Only return alerts after this time
            limit: Maximum number of alerts to return
            
        Returns:
            List of monitoring alerts
        """
        # In a real implementation, we would query a database or Redis for alerts
        # For now, return empty list as placeholder
        return []
    
    def get_stats(self) -> Dict[str, Any]:
        """Get monitor statistics.
        
        Returns:
            Dictionary with monitor stats
        """
        return {
            "running": self._running,
            "stuck_threshold_s": self.stuck_threshold_s,
            "loop_window_size": self.loop_window_size,
            "loop_repeat_threshold": self.loop_repeat_threshold,
            "budget_warn_pct": self.budget_warn_pct,
            "budget_hard_stop_pct": self.budget_hard_stop_pct,
            "monitor_poll_interval_s": self.monitor_poll_interval_s,
            "heartbeat_interval_s": self.heartbeat_interval_s
        }


# Import uuid at the top to avoid circular import issues
import uuid