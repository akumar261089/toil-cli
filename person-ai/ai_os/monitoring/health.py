"""Health checks for agent monitoring."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import structlog

from ai_os.agents.monitor import AgentMonitor, AlertType, MonitorAlert


@dataclass
class HealthCheckConfig:
    """Configuration for health checks."""
    stuck_threshold_seconds: int = 30
    loop_window_size: int = 10
    loop_repeat_threshold: int = 3
    budget_warning_percentage: float = 0.8
    budget_critical_percentage: float = 1.0


class HealthChecker:
    """Performs health checks on agents."""
    
    def __init__(
        self,
        agent_monitor: AgentMonitor,
        config: Optional[HealthCheckConfig] = None
    ):
        """Initialize health checker.
        
        Args:
            agent_monitor: Agent monitor instance
            config: Health check configuration
        """
        self.agent_monitor = agent_monitor
        self.config = config or HealthCheckConfig()
        
        self._log = structlog.get_logger().bind(component="health_checker")
    
    async def check_agent_health(self, agent_id: str, session_id: str) -> Dict[str, any]:
        """Check the health of a specific agent.
        
        Args:
            agent_id: Agent identifier
            session_id: Session identifier
            
        Returns:
            Health check result
        """
        try:
            # Get agent status from monitor (this would be implemented in the monitor)
            # For now, we'll return a placeholder result
            
            health_status = {
                "agent_id": agent_id,
                "session_id": session_id,
                "timestamp": datetime.utcnow().isoformat(),
                "is_healthy": True,
                "issues": [],
                "metrics": {}
            }
            
            # In a real implementation, we would:
            # 1. Check heartbeat freshness
            # 2. Check for looping behavior
            # 3. Check budget utilization
            # 4. Check error rates
            # 5. Check resource utilization
            
            # Placeholder implementation
            health_status["metrics"] = {
                "heartbeat_age_seconds": 5.0,  # Placeholder
                "loop_count": 0,  # Placeholder
                "budget_usage_percentage": 0.3,  # Placeholder
                "error_rate": 0.0  # Placeholder
            }
            
            # Determine health based on metrics
            issues = []
            
            # Check heartbeat
            if health_status["metrics"]["heartbeat_age_seconds"] > self.config.stuck_threshold_seconds:
                issues.append({
                    "type": "stuck",
                    "message": f"No heartbeat for {health_status['metrics']['heartbeat_age_seconds']:.1f} seconds",
                    "severity": "warning" if health_status["metrics"]["heartbeat_age_seconds"] < self.config.stuck_threshold_seconds * 2 else "critical"
                })
            
            # Check loops
            if health_status["metrics"]["loop_count"] >= self.config.loop_repeat_threshold:
                issues.append({
                    "type": "loop",
                    "message": f"Agent has repeated the same action {health_status['metrics']['loop_count']} times",
                    "severity": "warning"
                })
            
            # Check budget
            budget_pct = health_status["metrics"]["budget_usage_percentage"]
            if budget_pct >= self.config.budget_critical_percentage:
                issues.append({
                    "type": "budget",
                    "message": f"Budget exceeded: {budget_pct:.1%}",
                    "severity": "critical"
                })
            elif budget_pct >= self.config.budget_warning_percentage:
                issues.append({
                    "type": "budget",
                    "message": f"Budget warning: {budget_pct:.1%}",
                    "severity": "warning"
                })
            
            health_status["is_healthy"] = len(issues) == 0
            health_status["issues"] = issues
            
            return health_status
            
        except Exception as e:
            self._log.error("error_checking_agent_health", agent_id=agent_id, error=str(e))
            return {
                "agent_id": agent_id,
                "session_id": session_id,
                "timestamp": datetime.utcnow().isoformat(),
                "is_healthy": False,
                "issues": [{
                    "type": "check_failed",
                    "message": f"Health check failed: {str(e)}",
                    "severity": "critical"
                }],
                "metrics": {}
            }
    
    async def check_session_health(self, session_id: str) -> Dict[str, any]:
        """Check the health of all agents in a session.
        
        Args:
            session_id: Session identifier
            
        Returns:
            Session health check result
        """
        try:
            # In a real implementation, we would get all agent IDs for the session
            # For now, we'll return a placeholder result
            
            session_health = {
                "session_id": session_id,
                "timestamp": datetime.utcnow().isoformat(),
                "is_healthy": True,
                "agent_count": 0,
                "healthy_agents": 0,
                "unhealthy_agents": 0,
                "agents": [],
                "issues": []
            }
            
            # Placeholder implementation - in reality we would query for actual agents
            
            return session_health
            
        except Exception as e:
            self._log.error("error_checking_session_health", session_id=session_id, error=str(e))
            return {
                "session_id": session_id,
                "timestamp": datetime.utcnow().isoformat(),
                "is_healthy": False,
                "agent_count": 0,
                "healthy_agents": 0,
                "unhealthy_agents": 0,
                "agents": [],
                "issues": [{
                    "type": "check_failed",
                    "message": f"Session health check failed: {str(e)}",
                    "severity": "critical"
                }]
            }