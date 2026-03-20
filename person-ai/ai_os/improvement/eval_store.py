"""Evaluation store and harness for Phase 6 self-improvement.

Implements EvalStore for persisting evaluation results and EvalHarness
for running skills on evaluation sets.
"""

from __future__ import annotations

import asyncio
import json
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Union
import structlog

from ai_os.core.model_router import ModelRouter, TaskType
from ai_os.persistence.goal_persistence import GoalPersistence
from ai_os.skills.registry import SkillRegistry, SkillSpec
from ai_os.skills.base import SkillResult
from ai_os.skills.invoker import SkillInvoker

logger = structlog.get_logger()


@dataclass
class EvalRecord:
    """Single evaluation record."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    skill_name: str = ""
    version: str = ""
    inputs: Dict[str, Any] = field(default_factory=dict)
    outputs: Optional[Dict[str, Any]] = None
    expected_outputs: Optional[Dict[str, Any]] = None
    score: float = 0.0
    scoring_method: str = ""
    created_at: datetime = field(default_factory=datetime.utcnow)
    session_id: Optional[str] = None
    goal_id: Optional[str] = None


@dataclass
class EvalSummary:
    """Summary of evaluation results."""
    skill_name: str = ""
    version: str = ""
    score_mean: float = 0.0
    score_std: float = 0.0
    n_samples: int = 0
    duration_ms: int = 0


class EvalStore:
    """Store for evaluation records."""
    
    def __init__(self, db_pool: Any = None):
        """Initialize eval store.
        
        Args:
            db_pool: PostgreSQL asyncpg connection pool
        """
        self.db_pool = db_pool
        self.logger = logger.bind(component="eval_store")
    
    async def save(self, record: EvalRecord) -> None:
        """Save evaluation record to database.
        
        Args:
            record: EvalRecord to save
        """
        if not self.db_pool:
            self.logger.warning("No database pool available")
            return
        
        try:
            async with self.db_pool.acquire() as conn:
                await conn.execute(
                    """
                    INSERT INTO eval_records (
                        id, skill_name, version, inputs, outputs, expected_outputs,
                        score, scoring_method, created_at, session_id, goal_id
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)
                    """,
                    record.id,
                    record.skill_name,
                    record.version,
                    json.dumps(record.inputs),
                    json.dumps(record.outputs) if record.outputs else None,
                    json.dumps(record.expected_outputs) if record.expected_outputs else None,
                    record.score,
                    record.scoring_method,
                    record.created_at,
                    record.session_id,
                    record.goal_id
                )
            
            self.logger.debug(
                "Eval record saved",
                record_id=record.id,
                skill_name=record.skill_name,
                version=record.version,
                score=record.score
            )
        
        except Exception as e:
            self.logger.error(
                "Failed to save eval record",
                error=str(e),
                record_id=record.id
            )
    
    async def query(
        self, 
        skill_name: str, 
        version: Optional[str] = None,
        since: Optional[datetime] = None,
        limit: int = 100
    ) -> List[EvalRecord]:
        """Query evaluation records.
        
        Args:
            skill_name: Name of skill to query
            version: Optional version filter
            since: Optional datetime to filter records created after
            limit: Maximum number of records to return
            
        Returns:
            List of EvalRecord objects
        """
        if not self.db_pool:
            self.logger.warning("No database pool available")
            return []
        
        try:
            # Build query dynamically
            query_parts = ["SELECT * FROM eval_records WHERE skill_name = $1"]
            params = [skill_name]
            param_idx = 2
            
            if version:
                query_parts.append(f"AND version = ${param_idx}")
                params.append(version)
                param_idx += 1
            
            if since:
                query_parts.append(f"AND created_at >= ${param_idx}")
                params.append(since)
                param_idx += 1
            
            query_parts.append(f"ORDER BY created_at DESC LIMIT ${param_idx}")
            params.append(limit)
            
            query = " ".join(query_parts)
            
            async with self.db_pool.acquire() as conn:
                rows = await conn.fetch(query, *params)
            
            records = []
            for row in rows:
                record = EvalRecord(
                    id=str(row['id']),
                    skill_name=row['skill_name'],
                    version=row['version'],
                    inputs=json.loads(row['inputs']) if row['inputs'] else {},
                    outputs=json.loads(row['outputs']) if row['outputs'] else None,
                    expected_outputs=json.loads(row['expected_outputs']) if row['expected_outputs'] else None,
                    score=row['score'],
                    scoring_method=row['scoring_method'],
                    created_at=row['created_at'],
                    session_id=str(row['session_id']) if row['session_id'] else None,
                    goal_id=row['goal_id']
                )
                records.append(record)
            
            return records
        
        except Exception as e:
            self.logger.error(
                "Failed to query eval records",
                error=str(e),
                skill_name=skill_name,
                version=version
            )
            return []
    
    async def get_baseline(self, skill_name: str, version: str) -> float:
        """Get baseline average score for skill version.
        
        Args:
            skill_name: Name of skill
            version: Version of skill
            
        Returns:
            Average score over last 50 records, or 0.0 if no records
        """
        records = await self.query(skill_name, version, limit=50)
        if not records:
            return 0.0
        
        total_score = sum(record.score for record in records)
        return total_score / len(records)
    
    async def get_recent_failures(self, skill_name: str, n: int = 20) -> List[EvalRecord]:
        """Get recent failing evaluations (score < 0.5).
        
        Args:
            skill_name: Name of skill
            n: Maximum number of failures to return
            
        Returns:
            List of failing EvalRecord objects
        """
        # This would ideally be done in the query for efficiency
        # For now, we'll get recent records and filter
        records = await self.query(skill_name, limit=n*3)  # Get extra to account for filtering
        failures = [r for r in records if r.score < 0.5]
        return failures[:n]
    
    async def count(self, skill_name: str, since: Optional[datetime] = None) -> int:
         """Count evaluation records for skill.
         
         Args:
             skill_name: Name of skill
             since: Optional datetime to count records after
             
         Returns:
             Number of records
         """
         if not self.db_pool:
             return 0
         
         try:
             if since:
                 query = """
                     SELECT COUNT(*) FROM eval_records 
                     WHERE skill_name = $1 AND created_at >= $2
                 """
                 async with self.db_pool.acquire() as conn:
                     result = await conn.fetchval(query, skill_name, since)
             else:
                 query = """
                     SELECT COUNT(*) FROM eval_records 
                     WHERE skill_name = $1
                 """
                 async with self.db_pool.acquire() as conn:
                     result = await conn.fetchval(query, skill_name)
             return result
         except Exception as e:
             self.logger.error(
                 "Failed to count evaluation records",
                 error=str(e),
                 skill_name=skill_name,
                 since=since
             )
             return 0
                
