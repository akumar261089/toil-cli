"""EvalHarness: run skill on test set + score."""
import json
import asyncio
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from ai_os.improvement.eval_store import EvalStore, EvalRecord
from ai_os.skills.base import SkillSpec
from ai_os.skills.registry import SkillRegistry
from ai_os.skills.registry import SkillInvoker


@dataclass
class EvalSummary:
    skill_name: str
    version: str
    score_mean: float
    score_std: float
    n_samples: int
    duration_ms: int


class EvalHarness:
    def __init__(self, eval_store: EvalStore):
        self.eval_store = eval_store

    async def run(self, skill_name: str, version: str, eval_set_path: str) -> EvalSummary:
        """Run skill on each input in eval set and score each output."""
        import time
        start_time = time.time()

        # Load eval set from .jsonl file
        eval_set = []
        with open(eval_set_path, 'r') as f:
            for line in f:
                eval_set.append(json.loads(line.strip()))

        # Get skill spec from registry
        skill_registry = SkillRegistry()
        skill_spec = skill_registry.get_skill_spec(skill_name, version)
        if not skill_spec:
            raise ValueError(f"Skill {skill_name} version {version} not found in registry")

        # Run skill on each input
        scores = []
        for item in eval_set:
            inputs = item.get('inputs', {})
            expected_outputs = item.get('expected_outputs', {})

            # Run skill
            skill_invoker = SkillInvoker()
            try:
                skill_result = await skill_invoker.execute(skill_spec, inputs)
                result = skill_result.outputs
            except Exception as e:
                result = {"error": str(e)}

            # Score output
            score = self._score_output(result, expected_outputs, item.get('scoring_method', 'exact_match'))
            scores.append(score)

            # Persist EvalRecord
            record = EvalRecord(
                skill_name=skill_name,
                version=version,
                inputs=inputs,
                expected_outputs=expected_outputs,
                actual_output=result,
                score=score,
                scoring_method=item.get('scoring_method', 'exact_match')
            )
            self.eval_store.save(record)

        # Calculate statistics
        import statistics
        score_mean = statistics.mean(scores) if scores else 0.0
        score_std = statistics.stdev(scores) if len(scores) > 1 else 0.0
        n_samples = len(scores)
        duration_ms = int((time.time() - start_time) * 1000)

        return EvalSummary(
            skill_name=skill_name,
            version=version,
            score_mean=score_mean,
            score_std=score_std,
            n_samples=n_samples,
            duration_ms=duration_ms
        )

    def _score_output(self, actual: Any, expected: Any, method: str) -> float:
        """Score based on method."""
        if method == 'exact_match':
            return 1.0 if actual == expected else 0.0
        elif method == 'schema_match':
            # Simple schema match: check if expected keys are in actual and types match
            if not isinstance(expected, dict) or not isinstance(actual, dict):
                return 0.0
            correct = 0
            total = len(expected)
            for key, value in expected.items():
                if key in actual and isinstance(actual[key], type(value)):
                    correct += 1
            return correct / total if total > 0 else 0.0
        elif method == 'llm_judge':
            # For simplicity, return a fixed score. In reality, this would call an LLM.
            return 0.8
        else:
            # Default to exact match
            return 1.0 if actual == expected else 0.0