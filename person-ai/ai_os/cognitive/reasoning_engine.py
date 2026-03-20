"""Reasoning Engine for AI OS Phase 2.

Provides multiple reasoning strategies (CoT, ToT, ReAct) with
confidence extraction and trace persistence to PostgreSQL.
"""

import asyncio
import json
import re
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field, asdict
from datetime import datetime
from enum import Enum
from typing import Any, AsyncIterator, Optional

import structlog
from pydantic import BaseModel, Field

from ai_os.models.router import ModelRouter, GenerationRequest

logger = structlog.get_logger()


class ReasoningStrategyType(Enum):
    """Available reasoning strategies."""
    CHAIN_OF_THOUGHT = "chain_of_thought"
    TREE_OF_THOUGHTS = "tree_of_thoughts"
    REACT = "react"


class ThoughtType(Enum):
    """Types of thoughts in reasoning traces."""
    REASONING = "reasoning"
    ACTION = "action"
    OBSERVATION = "observation"
    CONCLUSION = "conclusion"
    PLANNING = "planning"


@dataclass
class ThoughtStep:
    """A single step in a reasoning process.

    Attributes:
        step_number: Sequential step number
        thought_type: Type of thought
        content: The thought content
        confidence: Confidence score (0.0-1.0)
        metadata: Additional metadata
        timestamp: When the step was created
    """
    step_number: int
    thought_type: ThoughtType
    content: str
    confidence: float = 0.0
    metadata: dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "step_number": self.step_number,
            "thought_type": self.thought_type.value,
            "content": self.content,
            "confidence": self.confidence,
            "metadata": self.metadata,
            "timestamp": self.timestamp.isoformat()
        }


@dataclass
class ReasoningRequest:
    """Request for reasoning.

    Attributes:
        query: The query/problem to reason about
        context: Additional context
        max_steps: Maximum reasoning steps allowed
        min_confidence: Minimum confidence threshold
        strategy: Preferred reasoning strategy
        session_id: Session identifier
    """
    query: str
    context: dict[str, Any] = field(default_factory=dict)
    max_steps: int = 10
    min_confidence: float = 0.7
    strategy: Optional[ReasoningStrategyType] = None
    session_id: Optional[str] = None


@dataclass
class ReasoningTrace:
    """Complete trace of a reasoning process.

    Attributes:
        trace_id: Unique trace identifier
        request: Original request
        steps: List of thought steps
        final_answer: Final answer/conclusion
        final_confidence: Overall confidence
        strategy_used: Strategy that was used
        created_at: Creation timestamp
        completed_at: Completion timestamp
        metadata: Additional metadata
    """
    trace_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    request: Optional[ReasoningRequest] = None
    steps: list[ThoughtStep] = field(default_factory=list)
    final_answer: str = ""
    final_confidence: float = 0.0
    strategy_used: Optional[ReasoningStrategyType] = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def add_step(self, step: ThoughtStep) -> None:
        """Add a step to the trace."""
        self.steps.append(step)

    def complete(self, answer: str, confidence: float) -> None:
        """Mark the trace as complete."""
        self.final_answer = answer
        self.final_confidence = confidence
        self.completed_at = datetime.utcnow()

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "trace_id": self.trace_id,
            "request": {
                "query": self.request.query if self.request else None,
                "context": self.request.context if self.request else {},
                "max_steps": self.request.max_steps if self.request else 10,
                "min_confidence": self.request.min_confidence if self.request else 0.7,
                "strategy": self.request.strategy.value if self.request and self.request.strategy else None,
                "session_id": self.request.session_id if self.request else None,
            },
            "steps": [s.to_dict() for s in self.steps],
            "final_answer": self.final_answer,
            "final_confidence": self.final_confidence,
            "strategy_used": self.strategy_used.value if self.strategy_used else None,
            "created_at": self.created_at.isoformat(),
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "metadata": self.metadata
        }

    @property
    def step_count(self) -> int:
        """Number of steps in the trace."""
        return len(self.steps)


class ReasoningStrategy(ABC):
    """Abstract base class for reasoning strategies.

    All reasoning strategies must implement the execute method
    and provide a way to stream intermediate steps.
    """

    def __init__(self, model_router: ModelRouter):
        """Initialize the strategy.

        Args:
            model_router: Model router for LLM calls
        """
        self.model_router = model_router
        self.logger = logger.bind(strategy=self.__class__.__name__)

    @property
    @abstractmethod
    def strategy_type(self) -> ReasoningStrategyType:
        """Return the strategy type."""
        pass

    @abstractmethod
    async def execute(self, request: ReasoningRequest) -> ReasoningTrace:
        """Execute the reasoning strategy.

        Args:
            request: Reasoning request

        Returns:
            Complete reasoning trace
        """
        pass

    async def execute_stream(
        self,
        request: ReasoningRequest
    ) -> AsyncIterator[ThoughtStep]:
        """Execute with streaming of intermediate steps.

        Args:
            request: Reasoning request

        Yields:
            ThoughtStep as they are generated
        """
        # Default implementation just yields from execute
        trace = await self.execute(request)
        for step in trace.steps:
            yield step

    def _extract_confidence(self, text: str) -> float:
        """Extract confidence score from model output.

        Looks for patterns like:
        - "Confidence: 0.85"
        - "confidence score: 85%"
        - "[0.9]"

        Args:
            text: Model output text

        Returns:
            Confidence score between 0.0 and 1.0
        """
        # Try various patterns
        patterns = [
            r'confidence[:\s]+(\d+\.?\d*)',
            r'\[(\d+\.?\d*)\]',
            r'(\d+\.?\d*)\s*%',
            r'(\d+\.?\d*)\s*/\s*10',
        ]

        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                value = float(match.group(1))
                # Normalize to 0-1 range
                if value > 1.0 and value <= 10.0:
                    value = value / 10.0
                elif value > 1.0 and value <= 100.0:
                    value = value / 100.0
                return min(max(value, 0.0), 1.0)

        # Default confidence if not found
        return 0.5

    async def _call_llm(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: int = 1024,
        temperature: float = 0.7
    ) -> str:
        """Call the LLM through the model router.

        Args:
            prompt: User prompt
            system_prompt: Optional system prompt
            max_tokens: Max tokens to generate
            temperature: Sampling temperature

        Returns:
            Generated text
        """
        request = GenerationRequest(
            messages=[{"role": "user", "content": prompt}],
            system_prompt=system_prompt,
            max_tokens=max_tokens,
            temperature=temperature,
            stream=False
        )

        try:
            response = await self.model_router.generate(request)
            return response.content
        except Exception as e:
            self.logger.error("LLM call failed", error=str(e))
            raise

    def _create_trace(self, request: ReasoningRequest) -> ReasoningTrace:
        """Create a new reasoning trace."""
        return ReasoningTrace(
            request=request,
            strategy_used=self.strategy_type
        )


class ReasoningEngine:
    """Engine for managing reasoning strategies.

    Provides strategy selection, execution, and trace persistence.

    Attributes:
        model_router: Model router for LLM calls
        strategies: Dictionary of loaded strategies
        db_pool: Optional database pool for persistence
    """

    def __init__(
        self,
        model_router: ModelRouter,
        db_pool: Optional[Any] = None
    ):
        """Initialize the reasoning engine.

        Args:
            model_router: Model router for LLM calls
            db_pool: Optional asyncpg pool for database persistence
        """
        self.model_router = model_router
        self.db_pool = db_pool
        self.strategies: dict[ReasoningStrategyType, ReasoningStrategy] = {}
        self.logger = logger

    def register_strategy(self, strategy: ReasoningStrategy) -> None:
        """Register a reasoning strategy."""
        # Convert string to enum if needed
        if isinstance(strategy.strategy_type, str):
            # Find matching enum
            strategy_enum = None
            for enum_val in ReasoningStrategyType:
                if enum_val.value == strategy.strategy_type:
                    strategy_enum = enum_val
                    break
            if strategy_enum is None:
                # Default to CHAIN_OF_THOUGHT if not found
                strategy_enum = ReasoningStrategyType.CHAIN_OF_THOUGHT
            self.strategies[strategy_enum] = strategy
            self.logger.info(
                "Strategy registered",
                strategy=strategy.strategy_type
            )
        else:
            self.strategies[strategy.strategy_type] = strategy
            self.logger.info(
                "Strategy registered",
                strategy=strategy.strategy_type.value
            )

    def _select_strategy(
        self,
        request: ReasoningRequest
    ) -> Optional[ReasoningStrategy]:
        """Select the appropriate strategy for a request.

        If request specifies a strategy, use it. Otherwise, auto-select
        based on query characteristics.

        Args:
            request: Reasoning request

        Returns:
            Selected reasoning strategy
        """
        if request.strategy and request.strategy in self.strategies:
            return self.strategies[request.strategy]

        # Auto-selection logic
        query_lower = request.query.lower()

        # Use ReAct for tool-related queries
        if any(word in query_lower for word in ['tool', 'execute', 'run', 'call']):
            if ReasoningStrategyType.REACT in self.strategies:
                return self.strategies[ReasoningStrategyType.REACT]

        # Use ToT for complex multi-step problems
        if any(word in query_lower for word in ['compare', 'evaluate', 'options', 'best']):
            if ReasoningStrategyType.TREE_OF_THOUGHTS in self.strategies:
                return self.strategies[ReasoningStrategyType.TREE_OF_THOUGHTS]

        # Default to CoT
        if ReasoningStrategyType.CHAIN_OF_THOUGHT in self.strategies:
            return self.strategies[ReasoningStrategyType.CHAIN_OF_THOUGHT]
        # Fallback to first available strategy
        elif self.strategies:
            return list(self.strategies.values())[0]
        else:
            return None  # No strategies available

    async def reason(self, request: ReasoningRequest) -> ReasoningTrace:
        """Execute reasoning for a request.

        Args:
            request: Reasoning request

        Returns:
            Complete reasoning trace
        """
        strategy = self._select_strategy(request)

        if not strategy:
            raise ValueError("No reasoning strategies available")

        self.logger.info(
            "Starting reasoning",
            strategy=strategy.strategy_type if isinstance(strategy.strategy_type, str) else strategy.strategy_type.value,
            query=request.query[:100]
        )

        trace = await strategy.execute(request)

        # Persist trace if database is available
        if self.db_pool:
            await self._persist_trace(trace)

        return trace

    async def reason_stream(
        self,
        request: ReasoningRequest
    ) -> AsyncIterator[ThoughtStep]:
        """Execute reasoning with streaming.

        Args:
            request: Reasoning request

        Yields:
            ThoughtStep as they are generated
        """
        strategy = self._select_strategy(request)

        if not strategy:
            raise ValueError("No reasoning strategies available")

        async for step in strategy.execute_stream(request):
            yield step

    async def _persist_trace(self, trace: ReasoningTrace) -> None:
        """Persist a reasoning trace to PostgreSQL.

        Args:
            trace: Reasoning trace to persist
        """
        if not self.db_pool:
            return

        try:
            async with self.db_pool.acquire() as conn:
                await conn.execute(
                    """
                    INSERT INTO reasoning_traces (
                        trace_id, query, strategy, steps, final_answer,
                        final_confidence, created_at, completed_at,
                        session_id, metadata
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10)
                    """,
                    trace.trace_id,
                    trace.request.query if trace.request else "",
                    trace.strategy_used.value if trace.strategy_used else None,
                    json.dumps([s.to_dict() for s in trace.steps]),
                    trace.final_answer,
                    trace.final_confidence,
                    trace.created_at,
                    trace.completed_at,
                    trace.request.session_id if trace.request else None,
                    json.dumps(trace.metadata)
                )

            self.logger.debug("Trace persisted", trace_id=trace.trace_id)

        except Exception as e:
            self.logger.error("Failed to persist trace", error=str(e))

    async def get_trace(self, trace_id: str) -> Optional[ReasoningTrace]:
        """Retrieve a reasoning trace by ID.

        Args:
            trace_id: Trace identifier

        Returns:
            ReasoningTrace if found, None otherwise
        """
        if not self.db_pool:
            return None

        try:
            async with self.db_pool.acquire() as conn:
                row = await conn.fetchrow(
                    "SELECT * FROM reasoning_traces WHERE trace_id = $1",
                    trace_id
                )

                if row:
                    return self._row_to_trace(row)

        except Exception as e:
            self.logger.error("Failed to retrieve trace", error=str(e))

        return None

    async def query_traces(
        self,
        session_id: Optional[str] = None,
        strategy: Optional[ReasoningStrategyType] = None,
        limit: int = 100,
        offset: int = 0
    ) -> list[ReasoningTrace]:
        """Query reasoning traces.

        Args:
            session_id: Optional session filter
            strategy: Optional strategy filter
            limit: Maximum results
            offset: Result offset

        Returns:
            List of matching traces
        """
        if not self.db_pool:
            return []

        try:
            async with self.db_pool.acquire() as conn:
                query = "SELECT * FROM reasoning_traces WHERE 1=1"
                params = []
                param_idx = 1

                if session_id:
                    query += f" AND session_id = ${param_idx}"
                    params.append(session_id)
                    param_idx += 1

                if strategy:
                    query += f" AND strategy = ${param_idx}"
                    params.append(strategy.value)
                    param_idx += 1

                query += f" ORDER BY created_at DESC LIMIT ${param_idx} OFFSET ${param_idx + 1}"
                params.extend([limit, offset])

                rows = await conn.fetch(query, *params)
                return [self._row_to_trace(row) for row in rows]

        except Exception as e:
            self.logger.error("Failed to query traces", error=str(e))
            return []

    def _row_to_trace(self, row: Any) -> ReasoningTrace:
        """Convert database row to ReasoningTrace."""
        steps_data = json.loads(row['steps']) if row['steps'] else []
        steps = [
            ThoughtStep(
                step_number=s['step_number'],
                thought_type=ThoughtType(s['thought_type']),
                content=s['content'],
                confidence=s['confidence'],
                metadata=s.get('metadata', {}),
                timestamp=datetime.fromisoformat(s['timestamp'])
            )
            for s in steps_data
        ]

        return ReasoningTrace(
            trace_id=row['trace_id'],
            steps=steps,
            final_answer=row['final_answer'],
            final_confidence=row['final_confidence'],
            strategy_used=ReasoningStrategyType(row['strategy']) if row['strategy'] else None,
            created_at=row['created_at'],
            completed_at=row['completed_at'],
            metadata=json.loads(row['metadata']) if row['metadata'] else {}
        )
