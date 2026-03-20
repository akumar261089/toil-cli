"""Model router with routing table and fallback logic."""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional

import structlog

from ai_os.core.model_adapters import ModelAdapter, GenerationRequest, GenerationResponse, StreamingChunk
from ai_os.core.exceptions import (
    AllModelsFailedError,
    BudgetExceededError,
    ModelUnavailableError,
    ModelError,
)
from ai_os.core.context import get_current_context

logger = structlog.get_logger()


class TaskType(Enum):
    """Task types for routing."""
    CODING = "coding"
    REASONING = "reasoning"
    FAST = "fast"
    EMBEDDING = "embedding"
    LOCAL = "local"


@dataclass
class ModelResponse:
    """Response from a model."""
    text: str
    model_used: str
    tokens_in: int
    tokens_out: int
    cost_usd: float
    latency_ms: int
    finish_reason: Optional[str] = None


@dataclass
class SessionBudget:
    """Budget tracking for a session."""
    session_id: str
    max_cost_usd: float = 10.0
    current_cost: float = field(default=0.0)

    def can_spend(self, amount: float) -> bool:
        """Check if budget allows spending amount."""
        return (self.current_cost + amount) <= self.max_cost_usd

    def add_cost(self, amount: float) -> None:
        """Add cost to current spend."""
        self.current_cost += amount


class CostLedger:
    """Tracks costs per session."""

    def __init__(self):
        self.session_budgets: Dict[str, SessionBudget] = {}

    def get_or_create_budget(self, session_id: str) -> SessionBudget:
        """Get or create budget for session."""
        if session_id not in self.session_budgets:
            self.session_budgets[session_id] = SessionBudget(session_id=session_id)
        return self.session_budgets[session_id]

    def set_session_budget(self, session_id: str, max_cost_usd: float) -> None:
        """Set budget for a session."""
        self.session_budgets[session_id] = SessionBudget(
            session_id=session_id,
            max_cost_usd=max_cost_usd
        )


class FallbackManager:
    """Manages fallback logic for model adapters."""

    def __init__(self, max_retries: int = 3, base_delay: float = 1.0):
        self.max_retries = max_retries
        self.base_delay = base_delay

    async def execute_with_fallback(
        self,
        adapter: ModelAdapter,
        operation: str,
        *args,
        **kwargs
    ) -> Any:
        """Execute an operation with fallback retry logic."""
        last_exception = None
        delay = self.base_delay

        for attempt in range(self.max_retries + 1):
            try:
                if operation == "generate":
                    return await adapter.generate(*args, **kwargs)
                elif operation == "generate_stream":
                    # For simplicity, we'll just call generate for now
                    # In a full implementation, this would handle streaming
                    return await adapter.generate(*args, **kwargs)
                else:
                    raise ValueError(f"Unknown operation: {operation}")
            except Exception as e:
                last_exception = e
                if attempt < self.max_retries:
                    logger.warning(
                        "Operation failed, retrying",
                        operation=operation,
                        attempt=attempt + 1,
                        max_retries=self.max_retries,
                        error=str(e)
                    )
                    await asyncio.sleep(delay)
                    delay *= 2  # Exponential backoff
                else:
                    logger.error(
                        "Operation failed after all retries",
                        operation=operation,
                        attempts=self.max_retries + 1,
                        error=str(e)
                    )

        if last_exception is not None:
            raise last_exception
        else:
            raise RuntimeError("Fallback manager executed without setting last_exception")


class ModelRouter:
    """Routes requests to models with fallback and budget tracking."""

    def __init__(self):
        """Initialize model router."""
        self.adapters: Dict[str, ModelAdapter] = {}
        self.routing_table: Dict[TaskType, str] = {}
        self.fallback_lists: Dict[TaskType, List[str]] = {}
        self.cost_ledger = CostLedger()
        self.fallback_manager = FallbackManager()
        logger.info("Model router initialized")

    def register_adapter(self, name: str, adapter: ModelAdapter) -> None:
        """Register a model adapter."""
        self.adapters[name] = adapter
        logger.info("Adapter registered", name=name)

    def set_route(self, task_type: TaskType, adapter_name: str) -> None:
        """Set the primary adapter for a task type."""
        self.routing_table[task_type] = adapter_name
        logger.info("Route set", task_type=task_type.value, adapter=adapter_name)

    def set_fallbacks(self, task_type: TaskType, adapter_names: List[str]) -> None:
        """Set fallback adapters for a task type."""
        self.fallback_lists[task_type] = adapter_names
        logger.info("Fallbacks set", task_type=task_type.value, fallbacks=adapter_names)

    async def generate(
        self,
        task_type: TaskType,
        prompt: str,
        tools: list[dict] | None = None,
        max_tokens: int = 4096,
        temperature: float = 0.7,
        session_id: Optional[str] = None
    ) -> ModelResponse:
        """Generate with fallback and budget tracking."""
        adapter_name = self.routing_table.get(task_type)
        if not adapter_name or adapter_name not in self.adapters:
            raise ModelUnavailableError(f"No adapter for task type {task_type}")

        adapter = self.adapters[adapter_name]
        budget = None
        if session_id:
            budget = self.cost_ledger.get_or_create_budget(session_id)

        try:
            # Check budget before call (rough estimate)
            if budget and not budget.can_spend(0.001):  # Conservative estimate
                raise BudgetExceededError(
                    session_id,
                    budget.current_cost,
                    budget.max_cost_usd
                )

            # Try primary adapter with fallback
            response = await self.fallback_manager.execute_with_fallback(
                adapter, "generate",
                prompt, tools, max_tokens, temperature
            )

            # Track actual cost
            if budget:
                cost = adapter.cost_per_1k_tokens(
                    response.tokens_in, response.tokens_out
                )
                budget.add_cost(cost)

            return response

        except (ModelUnavailableError, BudgetExceededError):
            raise
        except Exception as e:
            logger.error("Generation failed", error=str(e))
            raise ModelUnavailableError(f"Adapter {adapter_name} failed: {str(e)}")

    async def generate_stream(
        self,
        task_type: TaskType,
        prompt: str,
        tools: list[dict] | None = None,
        max_tokens: int = 4096,
        temperature: float = 0.7,
        session_id: Optional[str] = None
    ):
        """Generate with streaming and fallback."""
        # For now, delegate to generate (simplified)
        # In a full implementation, this would return an async iterator
        response = await self.generate(
            task_type, prompt, tools, max_tokens, temperature, session_id
        )
        # Yield the entire response as a single chunk for now
        # This is a simplification - real streaming would yield chunks
        yield response.text

    async def health_check(self) -> Dict[str, bool]:
        """Check health of all models."""
        results = {}
        for name, adapter in self.adapters.items():
            try:
                results[name] = await adapter.health_check()
            except Exception as e:
                logger.warning("Health check failed", adapter=name, error=str(e))
                results[name] = False
        return results