"""Root cause classifier for Phase 6 self-improvement."""
from __future__ import annotations

import re
import logging
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
try:
    import structlog
    logger = structlog.get_logger()
except ImportError:
    logger = logging.getLogger(__name__)

from ai_os.core.model_router import ModelRouter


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


# Keep the data classes in perf_analyzer.py for now to avoid circular imports
# The PerfAnalyzer will import from both data_classes.py and root_cause.py