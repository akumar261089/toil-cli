"""Eval set builder for Phase 6 self-improvement.

Implements EvalSetBuilder for automatically generating evaluation sets from successful execution traces.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
import structlog

from ai_os.improvement.eval_store import EvalStore
from ai_os.skills.registry import SkillRegistry

logger = structlog.get_logger()


@dataclass
class EvalSetBuilder:
    """Builds evaluation sets from successful execution traces."""
    
    def __init__(self, eval_store: EvalStore, skill_registry: SkillRegistry):
        """Initialize eval set builder.
        
        Args:
            eval_store: Store for evaluation records
            skill_registry: Registry for skill lookup
        """
        self.eval_store = eval_store
        self.skill_registry = skill_registry
        self.logger = logger.bind(component="eval_set_builder")
    
    async def build(self, skill_name: str, n: int = 50) -> None:
        """Build evaluation set for a skill from successful traces.
        
        Args:
            skill_name: Name of skill to build eval set for
            n: Number of successful traces to include
            
        Returns:
            None (writes to file system)
        """
        self.logger.info(
            "Building eval set",
            skill_name=skill_name,
            n=n
        )
        
        # Get successful execution traces (high score records)
        # Get records from last 30 days with score >= 0.8 (top quartile)
        since_date = datetime.utcnow() - timedelta(days=30)
        
        records = await self.eval_store.query(
            skill_name=skill_name,
            since=since_date,
            limit=n*2  # Get extra to account for filtering
        )
        
        # Filter for high-quality records (score >= 0.8)
        high_quality_records = [
            r for r in records 
            if r.score >= 0.8 and r.outputs is not None
        ]
        
        # Sort by score descending, then by creation date descending
        high_quality_records.sort(
            key=lambda r: (r.score, r.created_at),
            reverse=True
        )
        
        # Take top n records
        selected_records = high_quality_records[:n]
        
        if not selected_records:
            self.logger.warning(
                "No high-quality records found for eval set building",
                skill_name=skill_name
            )
            # Create empty eval set file to avoid errors
            await self._write_empty_eval_set(skill_name)
            return
        
        # Convert to eval set format
        eval_set_lines = []
        for record in selected_records:
            eval_line = {
                "inputs": record.inputs,
                "expected_outputs": record.outputs or {}
            }
            eval_set_lines.append(json.dumps(eval_line))
        
        # Write to file
        await self._write_eval_set(skill_name, eval_set_lines)
        
        self.logger.info(
            "Eval set built successfully",
            skill_name=skill_name,
            records_processed=len(records),
            high_quality_records=len(high_quality_records),
            selected_records=len(selected_records)
        )
    
    async def _write_eval_set(self, skill_name: str, eval_set_lines: List[str]) -> None:
        """Write eval set to file system.
        
        Args:
            skill_name: Name of skill
            eval_set_lines: List of JSONL lines for eval set
        """
        # Create eval_sets directory if it doesn't exist
        from pathlib import Path
        eval_sets_dir = Path("ai_os/config/eval_sets")
        eval_sets_dir.mkdir(parents=True, exist_ok=True)
        
        # Write eval set file
        file_path = eval_sets_dir / f"{skill_name}_eval.jsonl"
        with open(file_path, 'w') as f:
            for line in eval_set_lines:
                f.write(line + '\n')
        
        self.logger.debug(
            "Eval set written to file",
            skill_name=skill_name,
            file_path=str(file_path),
            line_count=len(eval_set_lines)
        )
    
    async def _write_empty_eval_set(self, skill_name: str) -> None:
        """Write an empty eval set file.
        
        Args:
            skill_name: Name of skill
        """
        from pathlib import Path
        eval_sets_dir = Path("ai_os/config/eval_sets")
        eval_sets_dir.mkdir(parents=True, exist_ok=True)
        
        file_path = eval_sets_dir / f"{skill_name}_eval.jsonl"
        with open(file_path, 'w') as f:
            # Write empty file
            pass
        
        self.logger.debug(
            "Empty eval set written to file",
            skill_name=skill_name,
            file_path=str(file_path)
        )


# In a real implementation, we would also create Celery tasks:
# 
# @app.task
# def build_eval_set_task(skill_name: str, n: int = 50):
#     """Celery task for building eval sets."""
#     # This would be implemented in a celery_tasks.py file
#     pass
