"""Reasoning Trace API Routes.

Provides endpoints for reasoning trace management and querying.
"""

from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status, Request
from pydantic import BaseModel, Field

from ai_os.cognitive.reasoning_engine import (
    ReasoningEngine,
    ReasoningTrace,
    ThoughtStep,
    ReasoningStrategyType
)


async def get_reasoning_engine(request: Request) -> ReasoningEngine:
    return request.app.state.reasoning_engine

router = APIRouter(prefix="/reasoning", tags=["reasoning"])


# =============================================================================
# Pydantic Models
# =============================================================================

class ThoughtStepResponse(BaseModel):
    """Thought step response model."""
    step_number: int
    thought_type: str
    content: str
    confidence: float
    metadata: dict[str, Any]
    timestamp: str


class ReasoningRequestModel(BaseModel):
    """Reasoning request model."""
    query: str = Field(..., min_length=1, description="Query to reason about")
    context: dict[str, Any] = Field(default_factory=dict, description="Additional context")
    max_steps: int = Field(default=10, ge=1, le=50, description="Maximum reasoning steps")
    min_confidence: float = Field(default=0.7, ge=0, le=1, description="Minimum confidence threshold")
    strategy: Optional[str] = Field(None, description="Preferred strategy (chain_of_thought, tree_of_thoughts, react)")
    session_id: Optional[str] = Field(None, description="Session identifier")


class ReasoningTraceResponse(BaseModel):
    """Reasoning trace response model."""
    trace_id: str
    query: Optional[str]
    context: dict[str, Any]
    max_steps: int
    min_confidence: float
    strategy: Optional[str]
    session_id: Optional[str]
    steps: list[ThoughtStepResponse]
    final_answer: str
    final_confidence: float
    strategy_used: Optional[str]
    created_at: str
    completed_at: Optional[str]
    metadata: dict[str, Any]


class ReasoningListResponse(BaseModel):
    """List of reasoning traces response."""
    traces: list[ReasoningTraceResponse]
    total: int
    limit: int
    offset: int


class StrategyInfoResponse(BaseModel):
    """Strategy information response."""
    strategies: list[dict[str, Any]]


# =============================================================================
# Routes
# =============================================================================

@router.post(
    "/execute",
    response_model=ReasoningTraceResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Execute reasoning",
    description="Execute a reasoning process and return the complete trace."
)
async def execute_reasoning(
    request: ReasoningRequestModel,
    engine: ReasoningEngine = Depends(get_reasoning_engine)
) -> ReasoningTraceResponse:
    """Execute reasoning for a query.

    Args:
        request: Reasoning request
        engine: Reasoning engine instance

    Returns:
        Complete reasoning trace
    """
    try:
        from ai_os.cognitive.reasoning_engine import ReasoningRequest

        # Parse strategy
        strategy = None
        if request.strategy:
            try:
                strategy = ReasoningStrategyType(request.strategy.lower())
            except ValueError:
                valid = [s.value for s in ReasoningStrategyType]
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid strategy: {request.strategy}. Valid: {valid}"
                )

        reasoning_request = ReasoningRequest(
            query=request.query,
            context=request.context,
            max_steps=request.max_steps,
            min_confidence=request.min_confidence,
            strategy=strategy,
            session_id=request.session_id
        )

        trace = await engine.reason(reasoning_request)

        return ReasoningTraceResponse(
            trace_id=trace.trace_id,
            query=trace.request.query if trace.request else None,
            context=trace.request.context if trace.request else {},
            max_steps=trace.request.max_steps if trace.request else 10,
            min_confidence=trace.request.min_confidence if trace.request else 0.7,
            strategy=trace.request.strategy.value if trace.request and trace.request.strategy else None,
            session_id=trace.request.session_id if trace.request else None,
            steps=[ThoughtStepResponse(**s.to_dict()) for s in trace.steps],
            final_answer=trace.final_answer,
            final_confidence=trace.final_confidence,
            strategy_used=trace.strategy_used.value if trace.strategy_used else None,
            created_at=trace.created_at.isoformat(),
            completed_at=trace.completed_at.isoformat() if trace.completed_at else None,
            metadata=trace.metadata
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to execute reasoning: {str(e)}"
        )


@router.get(
    "/{trace_id}",
    response_model=ReasoningTraceResponse,
    summary="Get reasoning trace",
    description="Retrieve a specific reasoning trace by ID."
)
async def get_trace(
    trace_id: str,
    engine: ReasoningEngine = Depends(get_reasoning_engine)
) -> ReasoningTraceResponse:
    """Get a reasoning trace by ID.

    Args:
        trace_id: Trace identifier
        engine: Reasoning engine instance

    Returns:
        Reasoning trace
    """
    try:
        trace = await engine.get_trace(trace_id)
        if not trace:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Trace {trace_id} not found"
            )

        return ReasoningTraceResponse(
            trace_id=trace.trace_id,
            query=trace.request.query if trace.request else None,
            context=trace.request.context if trace.request else {},
            max_steps=trace.request.max_steps if trace.request else 10,
            min_confidence=trace.request.min_confidence if trace.request else 0.7,
            strategy=trace.request.strategy.value if trace.request and trace.request.strategy else None,
            session_id=trace.request.session_id if trace.request else None,
            steps=[ThoughtStepResponse(**s.to_dict()) for s in trace.steps],
            final_answer=trace.final_answer,
            final_confidence=trace.final_confidence,
            strategy_used=trace.strategy_used.value if trace.strategy_used else None,
            created_at=trace.created_at.isoformat(),
            completed_at=trace.completed_at.isoformat() if trace.completed_at else None,
            metadata=trace.metadata
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get trace: {str(e)}"
        )


@router.get(
    "/",
    response_model=ReasoningListResponse,
    summary="Query reasoning traces",
    description="Query reasoning traces with optional filtering by session and strategy."
)
async def query_traces(
    session_id: Optional[str] = Query(None, description="Filter by session"),
    strategy: Optional[str] = Query(None, description="Filter by strategy"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum results"),
    offset: int = Query(0, ge=0, description="Result offset"),
    engine: ReasoningEngine = Depends(get_reasoning_engine)
) -> ReasoningListResponse:
    """Query reasoning traces.

    Args:
        session_id: Optional session filter
        strategy: Optional strategy filter
        limit: Maximum results
        offset: Result offset
        engine: Reasoning engine instance

    Returns:
        List of matching traces
    """
    try:
        # Parse strategy
        strategy_filter = None
        if strategy:
            try:
                strategy_filter = ReasoningStrategyType(strategy.lower())
            except ValueError:
                valid = [s.value for s in ReasoningStrategyType]
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid strategy: {strategy}. Valid: {valid}"
                )

        traces = await engine.query_traces(
            session_id=session_id,
            strategy=strategy_filter,
            limit=limit,
            offset=offset
        )

        return ReasoningListResponse(
            traces=[
                ReasoningTraceResponse(
                    trace_id=t.trace_id,
                    query=t.request.query if t.request else None,
                    context=t.request.context if t.request else {},
                    max_steps=t.request.max_steps if t.request else 10,
                    min_confidence=t.request.min_confidence if t.request else 0.7,
                    strategy=t.request.strategy.value if t.request and t.request.strategy else None,
                    session_id=t.request.session_id if t.request else None,
                    steps=[ThoughtStepResponse(**s.to_dict()) for s in t.steps],
                    final_answer=t.final_answer,
                    final_confidence=t.final_confidence,
                    strategy_used=t.strategy_used.value if t.strategy_used else None,
                    created_at=t.created_at.isoformat(),
                    completed_at=t.completed_at.isoformat() if t.completed_at else None,
                    metadata=t.metadata
                )
                for t in traces
            ],
            total=len(traces),
            limit=limit,
            offset=offset
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to query traces: {str(e)}"
        )


@router.get(
    "/strategies/info",
    response_model=StrategyInfoResponse,
    summary="Get strategy information",
    description="Get information about available reasoning strategies."
)
async def get_strategies() -> StrategyInfoResponse:
    """Get information about available reasoning strategies.

    Returns:
        List of available strategies with descriptions
    """
    strategies = [
        {
            "id": "chain_of_thought",
            "name": "Chain of Thought",
            "description": "Step-by-step reasoning with explicit intermediate steps",
            "best_for": "Simple to moderate complexity problems requiring clear reasoning"
        },
        {
            "id": "tree_of_thoughts",
            "name": "Tree of Thoughts",
            "description": "Explores multiple reasoning paths and selects the best",
            "best_for": "Complex problems with multiple possible approaches"
        },
        {
            "id": "react",
            "name": "ReAct",
            "description": "Interleaves reasoning and action, using tools when needed",
            "best_for": "Problems requiring tool use or external information"
        }
    ]

    return StrategyInfoResponse(strategies=strategies)


@router.get(
    "/{trace_id}/steps/{step_number}",
    response_model=ThoughtStepResponse,
    summary="Get specific step",
    description="Get a specific step from a reasoning trace."
)
async def get_step(
    trace_id: str,
    step_number: int,
    engine: ReasoningEngine = Depends(get_reasoning_engine)
) -> ThoughtStepResponse:
    """Get a specific step from a reasoning trace.

    Args:
        trace_id: Trace identifier
        step_number: Step number
        engine: Reasoning engine instance

    Returns:
        Thought step
    """
    try:
        trace = await engine.get_trace(trace_id)
        if not trace:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Trace {trace_id} not found"
            )

        for step in trace.steps:
            if step.step_number == step_number:
                return ThoughtStepResponse(**step.to_dict())

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Step {step_number} not found in trace {trace_id}"
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get step: {str(e)}"
        )
