"""Base class for reasoning strategies.

Provides the abstract base class that all reasoning strategies must implement.
"""

import re
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, AsyncIterator, Optional

import structlog

from ai_os.models.router import ModelRouter, GenerationRequest

logger = structlog.get_logger()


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
    strategy: Optional[str] = None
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
    strategy_used: Optional[str] = None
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
                "strategy": self.request.strategy if self.request else None,
                "session_id": self.request.session_id if self.request else None,
            },
            "steps": [s.to_dict() for s in self.steps],
            "final_answer": self.final_answer,
            "final_confidence": self.final_confidence,
            "strategy_used": self.strategy_used,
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
    def strategy_type(self) -> str:
        """Return the strategy type identifier."""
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
