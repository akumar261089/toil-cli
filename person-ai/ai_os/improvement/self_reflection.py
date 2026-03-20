"""Self reflection for Phase 6 self-improvement.

Implements SelfReflection for generating weekly meta-reflection reports.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
import structlog

from ai_os.core.model_router import ModelRouter
from ai_os.improvement.weekly_summarizer import WeeklySummarizer, WeeklyPerformanceSummary

logger = structlog.get_logger()


@dataclass
class MetaReflectionReport:
    """Weekly meta-reflection report."""
    week_start: datetime = field(default_factory=datetime.utcnow)
    week_end: datetime = field(default_factory=datetime.utcnow)
    generated_at: datetime = field(default_factory=datetime.utcnow)
    
    # Summary of the week's performance
    performance_summary: WeeklyPerformanceSummary = field(default_factory=WeeklyPerformanceSummary)
    
    # Meta-analysis results
    systemic_issues: List[Dict[str, Any]] = field(default_factory=list)
    proposed_new_skills: List[Dict[str, Any]] = field(default_factory=list)
    principle_updates: List[Dict[str, Any]] = field(default_factory=list)
    new_tools_proposed: List[Dict[str, Any]] = field(default_factory=list)
    
    # Overall assessment
    overall_assessment: str = ""
    confidence: float = 0.0  # Confidence in the assessment (0.0-1.0)
    flag_for_human_review: bool = False
    
    # Recommendations
    recommendations: List[Dict[str, Any]] = field(default_factory=list)


class SelfReflection:
    """Generates weekly meta-reflection reports using Tree of Thoughts reasoning."""
    
    def __init__(
        self,
        model_router: ModelRouter,
        weekly_summarizer: WeeklySummarizer
    ):
        """Initialize self-reflection system.
        
        Args:
            model_router: Router for LLM calls
            weekly_summarizer: Weekly summarizer for performance data
        """
        self.model_router = model_router
        self.weekly_summarizer = weekly_summarizer
        self.logger = logger.bind(component="self_reflection")
    
    async def reflect(self, summary: WeeklyPerformanceSummary) -> MetaReflectionReport:
        """Generate meta-reflection report from weekly performance summary.
        
        Args:
            summary: Weekly performance summary to reflect on
            
        Returns:
            MetaReflectionReport with meta-analysis
        """
        self.logger.info(
            "Generating meta-reflection report",
            week_start=summary.week_start.isoformat(),
            week_end=summary.week_end.isoformat()
        )
        
        # Create the report
        report = MetaReflectionReport(
            week_start=summary.week_start,
            week_end=summary.week_end,
            performance_summary=summary
        )
        
        try:
            # Perform meta-analysis using Tree of Thoughts reasoning
            await self._perform_meta_analysis(summary, report)
            
            # Generate overall assessment
            report.overall_assessment = await self._generate_overall_assessment(summary, report)
            
            # Calculate confidence
            report.confidence = await self._calculate_confidence(summary, report)
            
            # Determine if human review is needed
            report.flag_for_human_review = await self._should_flag_for_human_review(summary, report)
            
            # Generate recommendations
            report.recommendations = await self._generate_recommendations(summary, report)
            
            self.logger.info(
                "Meta-reflection report generated",
                week_start=summary.week_start.isoformat(),
                week_end=summary.week_end.isoformat(),
                systemic_issues_count=len(report.systemic_issues),
                proposed_skills_count=len(report.proposed_new_skills),
                principle_updates_count=len(report.principle_updates),
                new_tools_count=len(report.new_tools_proposed),
                overall_assessment_length=len(report.overall_assessment),
                confidence=report.confidence,
                flag_for_human_review=report.flag_for_human_review
            )
            
        except Exception as e:
            self.logger.error(
                "Failed to generate meta-reflection report",
                error=str(e),
                week_start=summary.week_start.isoformat(),
                week_end=summary.week_end.isoformat(),
                exc_info=True
            )
            # Return a basic report even on failure
            report.overall_assessment = f"Error generating reflection: {str(e)}"
            report.confidence = 0.0
            report.flag_for_human_review = True
        
        return report
    
    async def _perform_meta_analysis(
        self, 
        summary: WeeklyPerformanceSummary, 
        report: MetaReflectionReport
    ) -> None:
        """Perform meta-analysis using Tree of Thoughts reasoning.
        
        Args:
            summary: Weekly performance summary
            report: Report to update with analysis results
        """
        self.logger.info(
            "Performing meta-analysis with Tree of Thoughts",
            week_start=summary.week_start.isoformat()
        )
        
        # Create prompt for meta-analysis
        prompt = self._create_meta_analysis_prompt(summary)
        
        try:
            # Generate reflection using model router
            response = await self.model_router.generate(
                TaskType.REASONING,
                prompt,
                max_tokens=2000,
                temperature=0.7  # Higher temperature for creative thinking
            )
            
            # Extract JSON from response
            if hasattr(response, 'text'):
                response_text = response.text
            elif isinstance(response, dict) and 'text' in response:
                response_text = response['text']
            else:
                response_text = str(response)
            
            # Try to parse as JSON
            try:
                reflection_data = json.loads(response_text)
                
                # Update report with reflection data
                if 'systemic_issues' in reflection_data:
                    report.systemic_issues = reflection_data['systemic_issues']
                if 'proposed_new_skills' in reflection_data:
                    report.proposed_new_skills = reflection_data['proposed_new_skills']
                if 'principle_updates' in reflection_data:
                    report.principle_updates = reflection_data['principle_updates']
                if 'new_tools_proposed' in reflection_data:
                    report.new_tools_proposed = reflection_data['new_tools_proposed']
                if 'overall_assessment' in reflection_data:
                    report.overall_assessment = reflection_data['overall_assessment']
                if 'confidence' in reflection_data:
                    report.confidence = float(reflection_data['confidence'])
                if 'flag_for_human_review' in reflection_data:
                    report.flag_for_human_review = bool(reflection_data['flag_for_human_review'])
                if 'recommendations' in reflection_data:
                    report.recommendations = reflection_data['recommendations']
                    
            except json.JSONDecodeError:
                # If not JSON, extract information from text
                self.logger.warning(
                    "Reflection response not in JSON format, extracting from text",
                    response_text=response_text[:200]
                )
                await self._extract_reflection_from_text(response_text, report)
                
        except Exception as e:
            self.logger.error(
                "Failed to perform meta-analysis",
                error=str(e),
                exc_info=True
            )
            # Set default values on failure
            report.systemic_issues
