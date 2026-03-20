"""Tests for the reasoning engine."""
import pytest
from unittest.mock import Mock, AsyncMock, patch

from ai_os.cognitive.reasoning_engine import (
    ReasoningEngine, ReasoningRequest, ReasoningTrace, ThoughtStep, ThoughtType,
    ReasoningStrategyType
)
from ai_os.cognitive.strategies.chain_of_thought import ChainOfThoughtStrategy
from ai_os.models.router import ModelRouter


@pytest.fixture
def mock_model_router():
    """Create a mock model router."""
    router = Mock(spec=ModelRouter)
    router.generate = AsyncMock()
    return router


def test_reasoning_engine_init(mock_model_router):
    """Test that reasoning engine initializes correctly."""
    engine = ReasoningEngine(model_router=mock_model_router)
    assert engine is not None
    assert engine.model_router == mock_model_router


def test_reasoning_request_creation():
    """Test creating a reasoning request."""
    request = ReasoningRequest(
        query="What is 2+2?",
        context={"key": "value"},
        max_steps=5,
        min_confidence=0.7
    )
    
    assert request.query == "What is 2+2?"
    assert request.context == {"key": "value"}
    assert request.max_steps == 5
    assert request.min_confidence == 0.7


def test_reasoning_trace_creation():
    """Test creating a reasoning trace."""
    trace = ReasoningTrace()
    
    assert trace.trace_id is not None
    assert trace.steps == []
    assert trace.final_answer == ""
    assert trace.final_confidence == 0.0


def test_thought_step_creation():
    """Test creating a thought step."""
    step = ThoughtStep(
        step_number=1,
        thought_type=ThoughtType.REASONING,
        content="This is a test thought",
        confidence=0.8
    )
    
    assert step.step_number == 1
    assert step.thought_type == ThoughtType.REASONING
    assert step.content == "This is a test thought"
    assert step.confidence == 0.8


def test_add_step_to_trace():
    """Test adding steps to a reasoning trace."""
    trace = ReasoningTrace()
    step = ThoughtStep(
        step_number=1,
        thought_type=ThoughtType.REASONING,
        content="Test step",
        confidence=0.9
    )
    
    trace.add_step(step)
    
    assert len(trace.steps) == 1
    assert trace.steps[0] == step


def test_trace_complete():
    """Test completing a reasoning trace."""
    trace = ReasoningTrace()
    trace.complete("Test answer", 0.95)
    
    assert trace.final_answer == "Test answer"
    assert trace.final_confidence == 0.95
    assert trace.completed_at is not None


def test_reasoning_strategy_selection(mock_model_router):
    """Test strategy selection in reasoning engine."""
    # Register a strategy
    strategy = ChainOfThoughtStrategy(mock_model_router)
    engine = ReasoningEngine(model_router=mock_model_router)
    engine.register_strategy(strategy)
    
    # Test request with specific strategy
    request = ReasoningRequest(
        query="Test query",
        strategy=ReasoningStrategyType.CHAIN_OF_THOUGHT
    )
    
    selected = engine._select_strategy(request)
    assert selected == strategy
    
    # Test auto-selection (should default to CoT)
    request_no_strategy = ReasoningRequest(query="Test query")
    selected_auto = engine._select_strategy(request_no_strategy)
    assert selected_auto == strategy


@pytest.mark.asyncio
async def test_reasoning_execute(mock_model_router):
    """Test executing reasoning."""
    # Setup mock response
    mock_response = Mock()
    mock_response.content = """
Step 1: Understand the problem
Step 2: Break it down
Conclusion: The answer is 42
"""
    mock_model_router.generate.return_value = mock_response
    
    # Create engine with CoT strategy
    strategy = ChainOfThoughtStrategy(mock_model_router)
    engine = ReasoningEngine(model_router=mock_model_router)
    engine.register_strategy(strategy)
    
    # Execute reasoning
    request = ReasoningRequest(
        query="What is the meaning of life?",
        max_steps=5
    )
    
    trace = await engine.reason(request)
    
    assert trace is not None
    assert len(trace.steps) > 0
    assert trace.final_answer is not None
    assert trace.strategy_used == ReasoningStrategyType.CHAIN_OF_THOUGHT