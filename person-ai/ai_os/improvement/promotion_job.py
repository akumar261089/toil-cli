"""Promotion job for Phase 6 self-improvement.

Implements PromotionJob for comparing A/B test results and promoting/rolling back skill versions.
"""

from __future__ import annotations

import asyncio
import json
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, List, Optional
import structlog

from ai_os.improvement.eval_store import EvalStore
from ai_os.skills.registry import SkillRegistry


@dataclass
class ABTestResult:
    """Result of A/B test comparison."""
    skill_name: str = ""
    baseline_version: str = ""
    candidate_version: str = ""
    baseline_score: float = 0.0
    candidate_score: float = 0.0
    improvement: float = 0.0  # candidate - baseline
    confidence: float = 0.0  # Statistical confidence
    sample_size_baseline: int = 0
    sample_size_candidate: int = 0
    recommendation: str = "hold"  # promote, rollback, hold
    tested_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class PromotionDecision:
    """Decision from promotion job."""
    skill_name: str = ""
    version: str = ""
    action: str = ""  # promote, rollback, hold
    reason: str = ""
    confidence: float = 0.0
    evaluated_at: datetime = field(default_factory=datetime.utcnow)


class PromotionJob:
    """Compares A/B test results and promotes/rollback skill versions."""
    
    def __init__(
        self,
        eval_store: EvalStore,
        skill_registry: SkillRegistry,
        min_sample_size: int = 10,
        min_improvement: float = 0.02
    ):
        """Initialize promotion job.
        
        Args:
            eval_store: Store for evaluation records
            skill_registry: Registry for skill lookup
            min_sample_size: Minimum samples per version for valid comparison
            min_improvement: Minimum improvement to trigger promotion
        """
        self.eval_store = eval_store
        self.skill_registry = skill_registry
        self.min_sample_size = min_sample_size
        self.min_improvement = min_improvement
        self.logger = structlog.get_logger().bind(component="promotion_job")
    
    async def run(self, skill_name: str) -> PromotionDecision:
        """Run promotion job for a skill.
        
        Args:
            skill_name: Name of skill to evaluate for promotion
            
        Returns:
            PromotionDecision with action to take
        """
        self.logger.info(
            "Starting promotion job",
            skill_name=skill_name
        )
        
        # In a real implementation, we would:
        # 1. Get the current baseline and candidate versions from A/B test tracking
        # 2. Collect scores from A/B window (last 24h)
        # 3. Compare means and make decision
        
        # For now, we'll simulate getting baseline and candidate versions
        # In reality, these would be tracked when the A/B test starts
        baseline_version = "1.0.0"  # Would come from A/B test manager
        candidate_version = "1.0.1"  # Would be the optimized version from SkillOptimizer
        
        # Collect scores from A/B window
        baseline_scores = await self._collect_version_scores(
            skill_name, baseline_version, hours=24
        )
        candidate_scores = await self._collect_version_scores(
            skill_name, candidate_version, hours=24
        )
        
        # Check if we have enough samples
        if len(baseline_scores) < self.min_sample_size or len(candidate_scores) < self.min_sample_size:
            return PromotionDecision(
                skill_name=skill_name,
                version=candidate_version,
                action="hold",
                reason=f"Insufficient samples: baseline={len(baseline_scores)}, candidate={len(candidate_scores)}",
                confidence=0.0
            )
        
        # Calculate statistics
        baseline_mean = sum(baseline_scores) / len(baseline_scores)
        candidate_mean = sum(candidate_scores) / len(candidate_scores)
        
        # Calculate improvement
        improvement = candidate_mean - baseline_mean
        
        # Calculate standard deviations for confidence calculation
        baseline_var = sum((x - baseline_mean) ** 2 for x in baseline_scores) / len(baseline_scores) if len(baseline_scores) > 1 else 0.0
        candidate_var = sum((x - candidate_mean) ** 2 for x in candidate_scores) / len(candidate_scores) if len(candidate_scores) > 1 else 0.0
        
        # Simple confidence calculation (in reality would use proper statistical test)
        # For now, we'll use a simplified version based on improvement magnitude and sample size
        if improvement != 0:
            # Normalize improvement by pooled standard deviation
            pooled_std = ((baseline_var + candidate_var) / 2) ** 0.5
            if pooled_std > 0:
                effect_size = abs(improvement) / pooled_std
                # Convert effect size to confidence (simplified)
                confidence = min(0.99, effect_size * 0.1 + 0.5)
            else:
                confidence = 0.8  # High confidence if no variance
        else:
            confidence = 0.0
        
        # Make decision
        if improvement >= self.min_improvement:
            action = "promote"
            reason = f"Candidate outperformed baseline by {improvement:.3f}"
        elif improvement <= -self.min_improvement:
            action = "rollback"
            reason = f"Candidate underperformed baseline by {abs(improvement):.3f}"
        else:
            action = "hold"
            reason = f"Difference ({improvement:.3f}) within noise threshold"
        
        decision = PromotionDecision(
            skill_name=skill_name,
            version=candidate_version,
            action=action,
            reason=reason,
            confidence=confidence,
            evaluated_at=datetime.utcnow()
        )
        
        self.logger.info(
            "Promotion job completed",
            skill_name=skill_name,
            action=action,
            reason=reason,
            confidence=confidence
        )
        
        return decision
    
    async def _collect_version_scores(
        self, 
        skill_name: str, 
        version: str, 
        hours: int = 24
    ) -> List[float]:
        """Collect scores for a specific skill version from eval store.
        
        Args:
            skill_name: Name of skill
            version: Version of skill
            hours: Number of hours to look back
            
        Returns:
            List of scores for that version
        """
        since_time = datetime.utcnow() - timedelta(hours=hours)
        
        records = await self.eval_store.query(
            skill_name=skill_name,
            version=version,
            since=since_time,
            limit=1000  # Reasonable limit
        )
        
        return [record.score for record in records if record.score is not None]
    
    # In a real implementation, we would also have methods to:
    # - Start/stop A/B tests for skills
    # - Track which version is baseline vs candidate for each skill
    # - Persist A/B test assignments and results
