"""Performance analyzer for Phase 6 self-improvement.

Analyzes completed goals to identify weaknesses, root causes, and improvement suggestions.
"""

from __future__ import annotations

import asyncio
import json
import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
import logging
import structlog

logger = structlog.get_logger()

from ai_os.core.model_router import ModelRouter, TaskType
from ai_os.persistence.goal_persistence import GoalPersistence
from ai_os.planning.goal_manager import Goal, GoalStatus
from ai_os.improvement.eval_store import EvalStore


@dataclass
class WeakStep:
    """A step in execution that performed poorly or failed."""
    step_id: str = ""
    step_type: str = ""  # model_call, tool_call, skill_call
    description: str = ""
    error_message: Optional[str] = None
    exit_code: Optional[int] = None
    duration_ms: int = 0
    retry_count: int = 0
    severity: str = "medium"  # low, medium, high, critical


@dataclass
class RootCause:
    """Identified root cause of performance issues."""
    category: str = ""  # MISSING_TOOL, SKILL_QUALITY, BROKEN_TOOL, LOGIC_ERROR, RESOURCE_LIMIT, etc.
    description: str = ""
    confidence: float = 0.0  # 0.0 to 1.0
    evidence: List[str] = field(default_factory=list)


@dataclass
class Improvement:
    """Suggested improvement based on root cause analysis."""
    action: str = ""  # create_tool, optimize_skill, fix_tool, etc.
    description: str = ""
    priority: str = "medium"  # low, medium, high
    estimated_impact: float = 0.0  # 0.0 to 1.0
    related_tool_or_skill: Optional[str] = None


@dataclass
class PerformanceReport:
    """Complete performance analysis report."""
    goal_id: str = ""
    created_at: datetime = field(default_factory=datetime.utcnow)
    weak_steps: List[WeakStep] = field(default_factory=list)
    root_causes: List[RootCause] = field(default_factory=list)
    improvements: List[Improvement] = field(default_factory=list)
    success: bool = False
    total_duration_ms: int = 0
    total_cost_usd: float = 0.0


class RootCauseClassifier:
    """Classifies root causes of performance issues."""
    
    def __init__(self, model_router: ModelRouter):
        self.model_router = model_router
        try:
            self.logger = structlog.get_logger().bind(component="root_cause_classifier")
        except:
            self.logger = logging.getLogger(__name__).getChild("root_cause_classifier")
        
        # Rule-based patterns for common issues
        self.patterns = {
            "MISSING_TOOL": [
                r"module not found",
                r"no such file or directory",
                r"command not found",
                r"tool.*not.*available",
                r"import.*error"
            ],
            "SKILL_QUALITY": [
                r"does not understand",
                r"unclear instruction",
                r"failed to complete",
                r"skill.*failed",
                r"cannot.*perform"
            ],
            "BROKEN_TOOL": [
                r"tool.*failed",
                r"execution.*failed",
                r"returned.*non-zero",
                r"tool.*error",
                r"exception.*in.*tool"
            ],
            "LOGIC_ERROR": [
                r"infinite.*loop",
                r"recursion.*depth",
                r"logical.*error",
                r"invalid.*state",
                r"condition.*never.*met"
            ],
            "RESOURCE_LIMIT": [
                r"out of memory",
                r"timeout",
                r"rate.*limit",
                r"quota.*exceeded",
                r"resource.*exhausted"
            ]
        }
    
    async def classify(self, weak_steps: List[WeakStep], trace_data: Dict[str, Any]) -> List[RootCause]:
        """Classify root causes from weak steps and trace data.
        
        Args:
            weak_steps: List of weak steps identified in execution
            trace_data: Full execution trace data
            
        Returns:
            List of RootCause objects sorted by confidence
        """
        root_causes = []
        
        # Rule-based classification
        for step in weak_steps:
            # Combine description and error message for pattern matching
            text_to_check = f"{step.description} {step.error_message or ''}".lower()
            
            for category, patterns in self.patterns.items():
                for pattern in patterns:
                    if re.search(pattern, text_to_check, re.IGNORECASE):
                        # Found a match, create root cause
                        root_cause = RootCause(
                            category=category,
                            description=step.description,
                            confidence=0.8,  # Base confidence for rule-based match
                            evidence=[step.description]
                        )
                        if step.error_message:
                            root_cause.evidence.append(step.error_message)
                        root_causes.append(root_cause)
                        break  # Only need one match per category per step
        
        # If no root causes found, add a generic one
        if not root_causes:
            root_causes.append(RootCause(
                category="UNKNOWN",
                description="No specific root cause identified",
                confidence=0.5,
                evidence=["Goal completed but analysis found no specific issues"]
            ))
        
        # Deduplicate by category (keep highest confidence)
        seen_categories = {}
        for rc in root_causes:
            if rc.category not in seen_categories or seen_categories[rc.category].confidence < rc.confidence:
                seen_categories[rc.category] = rc
        
        # Return sorted by confidence (highest first)
        result = list(seen_categories.values())
        result.sort(key=lambda x: x.confidence, reverse=True)
        
        # Return top 3
        return result[:3]


class ImprovementSuggester:
    """Suggests improvements based on root causes."""
    
    def __init__(self):
        try:
            self.logger = structlog.get_logger().bind(component="improvement_suggester")
        except:
            self.logger = logging.getLogger(__name__).getChild("improvement_suggester")
    
    def suggest(self, root_causes: List[RootCause]) -> List[Improvement]:
        """Suggest improvements based on root causes."""
        improvements = []
        
        for cause in root_causes:
            improvement = self._suggest_for_cause(cause)
            if improvement:
                improvements.append(improvement)
                
        return improvements
    
    def _suggest_for_cause(self, cause: RootCause) -> Optional[Improvement]:
        """Suggest improvement for a specific root cause."""
        category = cause.category.upper()
        
        if category == "MISSING_TOOL":
            return Improvement(
                action="create_tool",
                description=f"Create tool to address: {cause.description}",
                priority="high",
                estimated_impact=0.8,
                related_tool_or_skill=None
            )
        elif category == "SKILL_QUALITY":
            return Improvement(
                action="optimize_skill",
                description=f"Optimize skill quality: {cause.description}",
                priority="high",
                estimated_impact=0.7,
                related_tool_or_skill=None
            )
        elif category == "BROKEN_TOOL":
            return Improvement(
                action="fix_tool",
                description=f"Fix broken tool: {cause.description}",
                priority="high",
                estimated_impact=0.9,
                related_tool_or_skill=None
            )
        elif category == "LOGIC_ERROR":
            return Improvement(
                action="fix_logic",
                description=f"Fix logic error: {cause.description}",
                priority="medium",
                estimated_impact=0.6,
                related_tool_or_skill=None
            )
        elif category == "RESOURCE_LIMIT":
            return Improvement(
                action="optimize_resources",
                description=f"Optimize resource usage: {cause.description}",
                priority="medium",
                estimated_impact=0.5,
                related_tool_or_skill=None
            )
        elif category == "UNKNOWN":
            return Improvement(
                action="investigate",
                description=f"Investigate unknown issue: {cause.description}",
                priority="low",
                estimated_impact=0.3,
                related_tool_or_skill=None
            )
        
        return None


class PerfAnalyzer:
    """Analyzes completed goal executions to produce performance reports."""
    
    def __init__(
        self, 
        model_router: ModelRouter,
        goal_persistence: GoalPersistence
    ):
        """Initialize performance analyzer.
        
        Args:
            model_router: Router for LLM calls
            goal_persistence: Persistence layer for loading goal data
        """
        self.model_router = model_router
        self.goal_persistence = goal_persistence
        self.root_cause_classifier = RootCauseClassifier(model_router)
        self.improvement_suggester = ImprovementSuggester()
        try:
            self.logger = structlog.get_logger().bind(component="perf_analyzer")
        except:
            self.logger = logging.getLogger(__name__).getChild("perf_analyzer")
    
    async def analyze(self, completed_goal: Goal) -> PerformanceReport:
        """Analyze a completed goal and produce performance report.
        
        Args:
            completed_goal: Goal object that has completed execution
            
        Returns:
            PerformanceReport with analysis results
        """
        self.logger.info(
            "Starting performance analysis",
            goal_id=completed_goal.id,
            status=completed_goal.status.value if hasattr(completed_goal.status, 'value') else str(completed_goal.status)
        )
        
        # Load full execution trace
        trace_data = await self._load_execution_trace(completed_goal.id)
        
        # Parse trace into weak steps
        weak_steps = self._parse_trace_into_weak_steps(trace_data, completed_goal)
        
        # Classify root causes
        root_causes = await self.root_cause_classifier.classify(weak_steps, trace_data)
        
        # Suggest improvements
        improvements = self.improvement_suggester.suggest(root_causes)
        
        # Extract metrics
        total_duration_ms = await self._extract_total_duration(trace_data)
        total_cost_usd = await self._extract_total_cost(trace_data)
        
        # Create report
        report = PerformanceReport(
            goal_id=completed_goal.id,
            weak_steps=weak_steps,
            root_causes=root_causes,
            improvements=improvements,
            success=(completed_goal.status == GoalStatus.SUCCESS if hasattr(GoalStatus, 'SUCCESS') 
                     else str(completed_goal.status) == "SUCCESS"),
            total_duration_ms=total_duration_ms,
            total_cost_usd=total_cost_usd
        )
        
        # Persist report
        await self._persist_report(report)
        
        self.logger.info(
            "Performance analysis completed",
            goal_id=completed_goal.id,
            weak_steps_count=len(weak_steps),
            root_causes_count=len(root_causes),
            improvements_count=len(improvements),
            success=report.success
        )
        
        return report
    
    async def _load_execution_trace(self, goal_id: str) -> Dict[str, Any]:
        """Load execution trace data for a goal.
        
        Args:
            goal_id: ID of goal to load trace for
            
        Returns:
            Dictionary containing trace data from various sources
        """
        trace_data = {
            "goal_id": goal_id,
            "reasoning_traces": [],
            "agent_messages": [],
            "test_runs": [],
            "goal_info": {}
        }
        
        try:
            # Load goal from persistence
            goals = await self.goal_persistence.load_pending()
            goal = next((g for g in goals if g.id == goal_id), None)
            if goal:
                trace_data["goal_info"] = {
                    "description": goal.description,
                    "user_priority": goal.user_priority,
                    "deadline": goal.deadline,
                    "status": goal.status.value if hasattr(goal.status, 'value') else str(goal.status),
                    "computed_priority": goal.computed_priority,
                    "created_at": goal.created_at.isoformat() if goal.created_at else None,
                    "updated_at": goal.updated_at.isoformat() if goal.updated_at else None,
                    "metadata": goal.metadata
                }
            
            # In a real implementation, we would load:
            # - reasoning_traces from agent execution logs
            # - agent_messages from inter-agent communication
            # - test_runs from skill/tool execution results
            # For now, we'll simulate with basic goal data
            
        except Exception as e:
            self.logger.error(
                "Failed to load execution trace",
                error=str(e),
                goal_id=goal_id
            )
        
        return trace_data
    
    def _parse_trace_into_weak_steps(
        self, 
        trace_data: Dict[str, Any], 
        goal: Goal
    ) -> List[WeakStep]:
        """Parse execution trace into weak steps.
        
        Args:
            trace_data: Execution trace data
            goal: Goal object
            
        Returns:
            List of WeakStep objects
        """
        weak_steps = []
        
        # Check if goal failed or had issues
        goal_status = goal.status.value if hasattr(goal.status, 'value') else str(goal.status)
        if goal_status != "SUCCESS":
            # Create a weak step for the overall goal failure
            weak_step = WeakStep(
                step_id="goal_execution",
                step_type="skill_call",
                description=f"Goal execution failed with status: {goal_status}",
                error_message=goal.metadata.get("error") if goal.metadata else None,
                exit_code=1,  # Non-zero exit code indicates failure
                severity="high"
            )
            weak_steps.append(weak_step)
        
        # Analyze metadata for additional weak steps
        metadata = goal.metadata or {}
        
        # Check for retry counts
        retry_count = metadata.get("retry_count", 0)
        if retry_count > 0:
            weak_step = WeakStep(
                step_id="goal_retries",
                step_type="skill_call",
                description=f"Goal required {retry_count} retries",
            )
            weak_steps.append(weak_step)
            
        return weak_steps
    
    async def _extract_total_duration(self, trace_data: Dict[str, Any]) -> int:
        """Extract total duration from trace data.
        
        Args:
            trace_data: Execution trace data
            
        Returns:
            Total duration in milliseconds
        """
        # In a real implementation, this would calculate from actual timestamps
        # For now, return a default value
        return 5000  # 5 seconds default
    
    async def _extract_total_cost(self, trace_data: Dict[str, Any]) -> float:
        """Extract total cost from trace data.
        
        Args:
            trace_data: Execution trace data
            
        Returns:
            Total cost in USD
        """
        # In a real implementation, this would sum up costs from API calls
        # For now, return a default value
        return 0.01  # $0.01 default
    
    async def _persist_report(self, report: PerformanceReport) -> None:
        """Persist performance report to storage.
        
        Args:
            report: PerformanceReport to persist
        """
        # In a real implementation, this would save to database
        # For now, just log it
        self.logger.info(
            "Persisting performance report",
            goal_id=report.goal_id,
            weak_steps=len(report.weak_steps),
            root_causes=len(report.root_causes),
            improvements=len(report.improvements)
        )