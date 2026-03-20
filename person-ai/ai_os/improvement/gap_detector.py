"""Gap detector for Phase 6 self-improvement.

Implements GapDetector for detecting missing tools from performance reports.
"""

from __future__ import annotations

import asyncio
import json
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
import structlog

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from ai_os.core.model_router import ModelRouter
from ai_os.improvement.eval_store import EvalStore
from ai_os.improvement.perf_analyzer import PerformanceReport, Improvement
from ai_os.persistence.goal_persistence import GoalPersistence

logger = structlog.get_logger()


@dataclass
class ToolGap:
    """Detected gap in tool capabilities."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    description: str = ""
    frequency: int = 0  # Number of times this gap was detected
    first_detected: datetime = field(default_factory=datetime.utcnow)
    last_detected: datetime = field(default_factory=datetime.utcnow)
    related_performance_reports: List[str] = field(default_factory=list)
    status: str = "detected"  # detected, generated, tested, validated, registered, rejected
    gap_metadata: Dict[str, Any] = field(default_factory=dict)


class GapDetector:
    """Detects missing tools by analyzing performance reports."""
    
    def __init__(
        self,
        goal_persistence: GoalPersistence,
        model_router: ModelRouter,
        min_gap_frequency: int = 3,
        similarity_threshold: float = 0.7
    ):
        """Initialize gap detector.
        
        Args:
            goal_persistence: Persistence layer for loading performance reports
            model_router: Router for LLM calls (used for embedding generation)
            min_gap_frequency: Minimum frequency to consider a gap valid
            similarity_threshold: Cosine similarity threshold for clustering
        """
        self.goal_persistence = goal_persistence
        self.model_router = model_router
        self.min_gap_frequency = min_gap_frequency
        self.similarity_threshold = similarity_threshold
        self.logger = logger.bind(component="gap_detector")
        
        # In a real implementation, we would use the model router to generate embeddings
        # For now, we'll use TF-IDF as a placeholder
        self.vectorizer = TfidfVectorizer(
            max_features=1000,
            stop_words='english',
            ngram_range=(1, 2)
        )
    
    async def scan(
        self, 
        perf_reports: List[PerformanceReport]
    ) -> List[ToolGap]:
        """Scan performance reports to detect tool gaps.
        
        Args:
            perf_reports: List of performance reports to analyze
            
        Returns:
            List of detected ToolGap objects
        """
        self.logger.info(
            "Starting gap detection scan",
            report_count=len(perf_reports)
        )
        
        # Extract improvement suggestions where action == "create_tool"
        tool_gap_suggestions = []
        for report in perf_reports:
            for improvement in report.improvements:
                if improvement.action == "create_tool":
                    tool_gap_suggestions.append({
                        "description": improvement.description,
                        "report_id": report.goal_id,  # In real implementation, this would be report.id
                        "related_tool_or_skill": improvement.related_tool_or_skill,
                        "priority": improvement.priority,
                        "estimated_impact": improvement.estimated_impact
                    })
        
        if not tool_gap_suggestions:
            self.logger.info("No tool gap suggestions found in performance reports")
            return []
        
        self.logger.info(
            "Found tool gap suggestions",
            count=len(tool_gap_suggestions)
        )
        
        # Cluster similar suggestions
        clustered_gaps = await self._cluster_suggestions(tool_gap_suggestions)
        
        # Filter by minimum frequency
        valid_gaps = [
            gap for gap in clustered_gaps
            if gap.frequency >= self.min_gap_frequency
        ]
        
        self.logger.info(
            "Gap detection completed",
            total_suggestions=len(tool_gap_suggestions),
            clustered_gaps=len(clustered_gaps),
            valid_gaps=len(valid_gaps)
        )
        
        return valid_gaps
    
    async def _cluster_suggestions(
        self, 
        suggestions: List[Dict[str, Any]]
    ) -> List[ToolGap]:
        """Cluster similar tool gap suggestions.
        
        Args:
            suggestions: List of tool gap suggestion dictionaries
            
        Returns:
            List of clustered ToolGap objects
        """
        if not suggestions:
            return []
        
        # Extract descriptions for vectorization
        descriptions = [s["description"] for s in suggestions]
        
        try:
            # Vectorize descriptions
            tfidf_matrix = self.vectorizer.fit_transform(descriptions)
            
            # Calculate similarity matrix
            similarity_matrix = cosine_similarity(tfidf_matrix)
            
            # Perform clustering (simple threshold-based clustering)
            clusters = self._simple_cluster_similarity(similarity_matrix, suggestions)
            
            # Convert clusters to ToolGap objects
            tool_gaps = []
            for i, cluster_indices in enumerate(clusters):
                cluster_suggestions = [suggestions[idx] for idx in cluster_indices]
                
                # Create consolidated description
                descriptions_in_cluster = [s["description"] for s in cluster_suggestions]
                consolidated_description = self._consolidate_descriptions(descriptions_in_cluster)
                
                # Create ToolGap
                tool_gap = ToolGap(
                    description=consolidated_description,
                    frequency=len(cluster_suggestions),
                    first_detected=datetime.utcnow(),  # Would extract from reports in real implementation
                    last_detected=datetime.utcnow(),
                    related_performance_reports=[
                        s["report_id"] for s in cluster_suggestions
                    ],
                    status="detected",
                    gap_metadata={
                        "avg_priority": self._avg_priority(cluster_suggestions),
                        "avg_impact": self._avg_impact(cluster_suggestions),
                        "related_tools_skills": list(set(
                            s["related_tool_or_skill"] for s in cluster_suggestions 
                            if s["related_tool_or_skill"]
                        ))
                    }
                )
                tool_gaps.append(tool_gap)
            
            return tool_gaps
            
        except Exception as e:
            self.logger.error(
                "Failed to cluster suggestions",
                error=str(e)
            )
            # Fallback: treat each suggestion as its own gap
            return [
                ToolGap(
                    description=s["description"],
                    frequency=1,
                    first_detected=datetime.utcnow(),
                    last_detected=datetime.utcnow(),
                    related_performance_reports=[s["report_id"]],
                    status="detected",
                    gap_metadata={}
                )
                for s in suggestions
            ]
    
    def _simple_cluster_similarity(
        self, 
        similarity_matrix: np.ndarray, 
        suggestions: List[Dict[str, Any]]
    ) -> List[List[int]]:
        """Simple clustering based on similarity threshold.
        
        Args:
            similarity_matrix: Matrix of cosine similarities
            suggestions: Original suggestions
       
