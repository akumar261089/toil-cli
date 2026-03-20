"""Knowledge updater for Phase 6 self-improvement.

Implements KnowledgeUpdater for nightly batch consolidation of learnings into durable long-term memory.
"""

from __future__ import annotations

import asyncio
import json
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
import structlog

from ai_os.core.model_router import ModelRouter
from ai_os.improvement.fact_extractor import Fact, FactExtractor
from ai_os.improvement.belief_reviser import BeliefReviser, BeliefRevisionResult
from ai_os.improvement.eval_store import EvalStore
from ai_os.planning.goal_manager import Goal, GoalStatus
from ai_os.persistence.goal_persistence import GoalPersistence
from ai_os.skills.registry import SkillRegistry

logger = structlog.get_logger()


@dataclass
class KnowledgeUpdate:
    """Result of knowledge update batch job."""
    batch_date: datetime = field(default_factory=datetime.utcnow)
    processed_traces: int = 0
    extracted_facts: int = 0
    accepted_facts: int = 0
    updated_confidence_facts: int = 0
    conflicts_detected: int = 0
    entities_created: int = 0
    relations_created: int = 0
    processing_time_ms: int = 0


class KnowledgeUpdater:
    """Nightly batch consolidation of learnings into long-term memory."""
    
    def __init__(
        self,
        model_router: ModelRouter,
        goal_persistence: GoalPersistence,
        eval_store: EvalStore,
        skill_registry: SkillRegistry
    ):
        """Initialize knowledge updater.
        
        Args:
            model_router: Router for LLM calls
            goal_persistence: Persistence layer for goals and traces
            eval_store: Store for evaluation results
            skill_registry: Registry for skills
        """
        self.model_router = model_router
        self.goal_persistence = goal_persistence
        self.eval_store = eval_store
        self.skill_registry = skill_registry
        self.fact_extractor = FactExtractor(model_router)
        self.belief_reviser = BeliefReviser()
        self.logger = logger.bind(component="knowledge_updater")
    
    async def run_batch(self, batch_date: datetime) -> KnowledgeUpdate:
        """Run nightly knowledge update batch job.
        
        Args:
            batch_date: Date for which to process knowledge updates
            
        Returns:
            KnowledgeUpdate with results
        """
        start_time = datetime.utcnow()
        
        self.logger.info(
            "Starting knowledge update batch job",
            batch_date=batch_date.isoformat()
        )
        
        update = KnowledgeUpdate(batch_date=batch_date)
        
        try:
            # Load execution traces from the past 24h
            traces = await self._load_recent_traces(batch_date)
            update.processed_traces = len(traces)
            
            self.logger.info(
                "Loaded recent traces for processing",
                count=len(traces),
                batch_date=batch_date.isoformat()
            )
            
            # Process each trace
            all_facts = []
            for trace in traces:
                facts = await self._process_trace(trace)
                all_facts.extend(facts)
            
            update.extracted_facts = len(all_facts)
            
            # Apply belief revision to each fact
            accepted_facts = []
            updated_facts = []
            conflicts = []
            
            for fact in all_facts:
                revision_result = await self.belief_reviser.check(fact, fact.session_id)
                
                if revision_result.action == "accept":
                    accepted_facts.append(fact)
                    update.accepted_facts += 1
                elif revision_result.action == "update_confidence":
                    # Update the fact's confidence
                    fact.confidence = revision_result.confidence
                    updated_facts.append(fact)
                    update.updated_confidence_facts += 1
                elif revision_result.action == "conflict":
                    conflicts.append((fact, revision_result))
                    update.conflicts_detected += 1
            
            # Store accepted facts in knowledge graph and vector memory
            stored_entities, stored_relations = await self._store_facts(accepted_facts)
            update.entities_created = stored_entities
            update.relations_created = stored_relations
            
            # Store conflicting facts for human review
            await self._store_conflicts(conflicts)
            
            update.processing_time_ms = int((datetime.utcnow() - start_time).total_seconds() * 1000)
            
            self.logger.info(
                "Knowledge update batch job completed",
                batch_date=batch_date.isoformat(),
                processed_traces=update.processed_traces,
                extracted_facts=update.extracted_facts,
                accepted_facts=update.accepted_facts,
                updated_confidence_facts=update.updated_confidence_facts,
                conflicts_detected=update.conflicts_detected,
                entities_created=update.entities_created,
                relations_created=update.relations_created,
                processing_time_ms=update.processing_time_ms
            )
            
        except Exception as e:
            self.logger.error(
                "Failed to run knowledge update batch job",
                error=str(e),
                batch_date=batch_date.isoformat(),
                exc_info=True
            )
            update.processing_time_ms = int((datetime.utcnow() - start_time).total_seconds() * 1000)
        
        return update
    
    async def _load_recent_traces(self, batch_date: datetime) -> List[Dict[str, Any]]:
        """Load execution traces from the past 24 hours.
        
        Args:
            batch_date: Date for batch processing
            
        Returns:
            List of execution trace dictionaries
        """
        # In a real implementation, we would:
        # 1. Query the reasoning_traces, agent_messages, and test_runs tables
        # 2. Get data from the past 24 hours
        # 3. Combine into execution traces
        
        # For now, we'll load recent goals as a proxy for traces
        since_time = batch_date - timedelta(hours=24)
        
        try:
            # Load goals from persistence as a source of traces
            goals = await self.goal_persistence.load_pending(since=since_time)
            
            traces = []
            for goal in goals:
                trace = {
                    "goal_id": goal.id,
                    "goal_description": goal.description,
                    "goal_status": goal.status.value if hasattr(goal.status, 'value') else str(goal.status),
                    "goal_metadata": goal.metadata or {},
                    "created_at": goal.created_at.isoformat() if goal.created_at else None,
                    "updated_at": goal.updated_at.isoformat() if goal.updated_at else None,
                    # In a real implementation, we would add:
                    # - reasoning_traces: goal's reasoning steps
                    # - agent_messages: inter-agent communications
                    # - test_runs: skill/tool execution results
                }
                traces.append(trace)
            
            return traces
            
        except Exception as e:
            self.logger.error(
                "Failed to load recent traces",
                error=str(e),
                since_time=since_time.isoformat()
            )
            return []
    
    async def _process_trace(self, trace: Dict[str, Any]) -> List[Fact]:
        """Process a single execution trace to extract facts.
        
        Args:
            trace: Execution trace dictionary
            
        Returns:
            List of Fact objects extracted from the trace
        """
        # Convert trace to text for fact extraction
     
