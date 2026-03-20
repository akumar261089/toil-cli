"""Weekly summarizer for Phase 6 self-improvement.

Implements WeeklySummarizer for generating weekly performance summaries.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
import structlog

from ai_os.core.model_router import ModelRouter
from ai_os.improvement.eval_store import EvalStore
from ai_os.improvement.perf_analyzer import PerformanceReport
from ai_os.planning.goal_manager import Goal, GoalStatus
from ai_os.persistence.goal_persistence import GoalPersistence

logger = structlog.get_logger()


@dataclass
class WeeklyPerformanceSummary:
    """Weekly performance summary."""
    week_start: datetime = field(default_factory=datetime.utcnow)
    week_end: datetime = field(default_factory=datetime.utcnow)
    goals_submitted: int = 0
    goals_active: int = 0
    goals_completed: int = 0
    goals_failed: int = 0
    goals_blocked: int = 0
    goals_cancelled: int = 0
    success_rate: float = 0.0
    average_completion_time_hours: float = 0.0
    total_cost_usd: float = 0.0
    average_cost_per_goal: float = 0.0
    top_failure_modes: List[Dict[str, Any]] = field(default_factory=list)
    best_performing_skills: List[Dict[str, Any]] = field(default_factory=list)
    worst_performing_skills: List[Dict[str, Any]] = field(default_factory=list)
    most_common_tool_gaps: List[Dict[str, Any]] = field(default_factory=list)
    cost_trend: List[float] = field(default_factory=list)  # Last 4 weeks
    knowledge_growth: Dict[str, int] = field(default_factory=dict)  # Facts, entities, relations
    generated_at: datetime = field(default_factory=datetime.utcnow)


class WeeklySummarizer:
    """Generates weekly performance summaries."""
    
    def __init__(
        self,
        model_router: ModelRouter,
        goal_persistence: GoalPersistence,
        eval_store: EvalStore,
        perf_analyzer: Optional[PerfAnalyzer] = None
    ):
        """Initialize weekly summarizer.
        
        Args:
            model_router: Router for LLM calls
            goal_persistence: Persistence layer for goals
            eval_store: Store for evaluation results
            perf_analyzer: Optional performance analyzer
        """
        self.model_router = model_router
        self.goal_persistence = goal_persistence
        self.eval_store = eval_store
        self.perf_analyzer = perf_analyzer
        self.logger = logger.bind(component="weekly_summarizer")
    
    async def summarize(self, since: datetime) -> WeeklyPerformanceSummary:
        """Generate weekly performance summary.
        
        Args:
            since: Start date for the weekly summary
            
        Returns:
            WeeklyPerformanceSummary with weekly metrics
        """
        self.logger.info(
            "Generating weekly performance summary",
            since=since.isoformat()
        )
        
        week_end = since + timedelta(days=7)
        
        # Load goals for the week
        goals = await self._load_goals_for_week(since, week_end)
        
        # Calculate basic metrics
        summary = WeeklyPerformanceSummary(
            week_start=since,
            week_end=week_end,
            goals_submitted=len(goals),
            goals_active=len([g for g in goals if g.status == GoalStatus.ACTIVE]),
            goals_completed=len([g for g in goals if g.status == GoalStatus.SUCCESS]),
            goals_failed=len([g for g in goals if g.status == GoalStatus.FAILED]),
            goals_blocked=len([g for g in goals if g.status == GoalStatus.BLOCKED]),
            goals_cancelled=len([g for g in goals if g.status == GoalStatus.CANCELLED])
        )
        
        # Calculate success rate
        if summary.goals_submitted > 0:
            summary.success_rate = summary.goals_completed / summary.goals_submitted
        
        # Calculate completion times and costs
        await self._calculate_timing_and_cost_metrics(goals, summary)
        
        # Analyze skill performance
        await self._analyze_skill_performance(goals, summary)
        
        # Analyze failure modes
        await self._analyze_failure_modes(goals, summary)
        
        # Get tool gaps from recent performance reports
        await self._analyze_tool_gaps(summary)
        
        # Calculate cost trend (last 4 weeks)
        summary.cost_trend = await self._get_cost_trend()
        
        # Get knowledge growth metrics
        summary.knowledge_growth = await self._get_knowledge_growth(since, week_end)
        
        self.logger.info(
            "Weekly performance summary generated",
            week_start=since.isoformat(),
            week_end=week_end.isoformat(),
            goals_processed=summary.goals_submitted,
            success_rate=summary.success_rate
        )
        
        return summary
    
    async def _load_goals_for_week(self, since: datetime, until: datetime) -> List[Goal]:
        """Load goals created within the specified time period.
        
        Args:
            since: Start date
            until: End date
            
        Returns:
            List of Goal objects
        """
        # In a real implementation, we would query the goals table with date filters
        # For now, we'll load recent goals as an approximation
        
        try:
            # Load recent goals (this is a simplification)
            goals = await self.goal_persistence.load_pending()
            
            # Filter by date range (simplified - in reality would use proper date filtering)
            filtered_goals = []
            for goal in goals:
                goal_date = goal.created_at if hasattr(goal, 'created_at') and goal.created_at else datetime.utcnow()
                if since <= goal_date <= until:
                    filtered_goals.append(goal)
            
            return filtered_goals
        except Exception as e:
            self.logger.error(
                "Failed to load goals for week",
                error=str(e),
                since=since.isoformat(),
                until=until.isoformat()
            )
            return []
    
    async def _calculate_timing_and_cost_metrics(
        self, 
        goals: List[Goal], 
        summary: WeeklyPerformanceSummary
    ) -> None:
        """Calculate timing and cost metrics from goals.
        
        Args:
            goals: List of goals to analyze
            summary: Summary object to update
        """
        completion_times = []
        costs = []
        
        for goal in goals:
            if goal.status == GoalStatus.SUCCESS:
                # Calculate completion time
                if (hasattr(goal, 'created_at') and goal.created_at and 
                    hasattr(goal, 'updated_at') and goal.updated_at):
                    try:
                        start = goal.created_at
                        end = goal.updated_at
                        duration_hours = (end - start).total_seconds() / 3600
                        completion_times.append(duration_hours)
                    except Exception:
                        pass
                
                # Extract cost
                if hasattr(goal, 'metadata') and goal.metadata:
                    cost = goal.metadata.get('total_cost_usd', 0.0)
                    if isinstance(cost, (int, float)) and cost >= 0:
                        costs.append(cost)
        
        if completion_times:
            summary.average_completion_time_hours = sum(completion_times) / len(completion_times)
        
        if costs:
            summary.total_cost_usd = sum(costs)
            summary.average_cost_per_goal = summary.total_cost_usd / len(costs) if costs else 0.0
    
    async def _analyze_skill_performance(
        self, 
        goals: List[Goal], 
        summary: WeeklyPerformanceSummary
    ) -> None:
        """Analyze skill performance from goals.
        
        Args:
            goals: List of goals to analyze
            summary: Summary object to update
        """
        # Group goals
