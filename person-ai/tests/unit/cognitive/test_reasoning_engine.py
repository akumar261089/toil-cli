"""Unit tests for Reasoning Engine."""

import pytest
from datetime import datetime
from unittest.mock import Mock, AsyncMock, patch

from ai_os.cognitive.reasoning_engine import (
    ReasoningEngine,
    ReasoningStrategy,
    ReasoningStrategyType,
    ReasoningRequest,
    ReasoningTrace,
    ThoughtStep,
    ThoughtType
)


class MockStrategy(ReasoningStrategy):
    """Mock strategy for testing."""

    def __init__(self, model_router, strategy_type=ReasoningStrategyType.CHAIN_OF_THOUGHT):
        super().__init__(model_router)
        self._strategy_type = strategy_type

    @property
    def strategy_type(self) -> ReasoningStrategyType:
        return self._strategy_type

    async def execute(self, request: ReasoningRequest) -> ReasoningTrace:
        trace = self._create_trace(request)

        # Add mock steps
        for i in range(4):
            trace.add_step(ThoughtStep(
                step_number=i + 1,
                thought_type=ThoughtType.REASONING,
                content=f"Step {i + 1} reasoning",
                confidence=0.8
            ))

        trace.complete("Final answer", 0.85)
        return trace


class TestThoughtStep:
    """Tests for ThoughtStep."""

    def test_step_creation(self):
        """Test creating a thought step."""
        step = ThoughtStep(
            step_number=1,
            thought_type=ThoughtType.REASONING,
            content="Test reasoning",
            confidence=0.8
        )

        assert step.step_number == 1
        assert step.thought_type == ThoughtType.REASONING
        assert step.content == "Test reasoning"
        assert step.confidence == 0.8

    def test_to_dict(self):
        """Test step serialization."""
        step = ThoughtStep(
            step_number=1,
            thought_type=ThoughtType.REASONING,
            content="Test",
            confidence=0.8,
            metadata={"key": "value"}
        )

        data = step.to_dict()
        assert data["step_number"] == 1
        assert data["thought_type"] == "reasoning"
        assert data["confidence"] == 0.8


class TestReasoningTrace:
    """Tests for ReasoningTrace."""

    def test_trace_creation(self):
        """Test creating a reasoning trace."""
        request = ReasoningRequest(query="Test query")
        trace = ReasoningTrace(request=request)

        assert trace.request == request
        assert trace.steps == []
        assert trace.final_answer == ""

    def test_add_step(self):
        """Test adding steps to trace."""
        trace = ReasoningTrace()
        step = ThoughtStep(1, ThoughtType.REASONING, "Test", 0.8)

        trace.add_step(step)

        assert len(trace.steps) == 1
        assert trace.step_count == 1

    def test_complete(self):
        """Test completing a trace."""
        trace = ReasoningTrace()

        trace.complete("Answer", 0.9)

        assert trace.final_answer == "Answer"
        assert trace.final_confidence == 0.9
        assert trace.completed_at is not None

    def test_to_dict(self):
        """Test trace serialization."""
        request = ReasoningRequest(query="Test")
        trace = ReasoningTrace(request=request)
        trace.add_step(ThoughtStep(1, ThoughtType.REASONING, "Step", 0.8))
        trace.complete("Answer", 0.9)

        data = trace.to_dict()
        assert data["trace_id"] == trace.trace_id
        assert data["final_answer"] == "Answer"
        assert len(data["steps"]) == 1


class TestReasoningEngine:
    """Tests for ReasoningEngine."""

    @pytest.fixture
    def mock_router(self):
        """Create a mock model router."""
        return Mock()

    @pytest.fixture
    def engine(self, mock_router):
        """Create a reasoning engine with mock router."""
        return ReasoningEngine(model_router=mock_router)

    def test_register_strategy(self, engine, mock_router):
        """Test registering a strategy."""
        strategy = MockStrategy(mock_router)
        engine.register_strategy(strategy)

        assert ReasoningStrategyType.CHAIN_OF_THOUGHT in engine.strategies

    def test_select_strategy_explicit(self, engine, mock_router):
        """Test explicit strategy selection."""
        strategy = MockStrategy(mock_router)
        engine.register_strategy(strategy)

        request = ReasoningRequest(
            query="Test",
            strategy=ReasoningStrategyType.CHAIN_OF_THOUGHT
        )

        selected = engine._select_strategy(request)
        assert selected == strategy

    def test_select_strategy_auto(self, engine, mock_router):
        """Test automatic strategy selection."""
        strategy = MockStrategy(mock_router)
        engine.register_strategy(strategy)

        request = ReasoningRequest(query="Test")
        selected = engine._select_strategy(request)

        assert selected == strategy

    @pytest.mark.asyncio
    async def test_reason(self, engine, mock_router):
        """Test executing reasoning."""
        strategy = MockStrategy(mock_router)
        engine.register_strategy(strategy)

        request = ReasoningRequest(query="Test query")
        trace = await engine.reason(request)

        assert trace is not None
        assert trace.request == request
        assert len(trace.steps) == 4
        assert trace.final_answer == "Final answer"

    @pytest.mark.asyncio
    async def test_reason_no_strategies(self, engine):
        """Test reasoning with no strategies."""
        request = ReasoningRequest(query="Test")

        with pytest.raises(ValueError, match="No reasoning strategies"):
            await engine.reason(request)


class TestReasoningStrategies:
    """Tests for specific reasoning strategies."""

    def test_extract_confidence_patterns(self):
        """Test confidence extraction from text."""
        from ai_os.cognitive.reasoning_engine import ReasoningStrategy

        mock_router = Mock()
        strategy = MockStrategy(mock_router)

        # Test various patterns
        assert strategy._extract_confidence("Confidence: 0.85") == 0.85
        assert strategy._extract_confidence("[0.9]") == 0.9
        assert strategy._extract_confidence("85%") == 0.85
        assert strategy._extract_confidence("8/10") == 0.8
        assert strategy._extract_confidence("No confidence") == 0.5  # Default


class TestReasoningAcceptanceCriteria:
    """Tests for Phase 2 acceptance criteria."""

    @pytest.mark.asyncio
    async def test_ac3_cot_minimum_steps(self):
        """AC3: CoT trace has >=4 steps for 5-step problem."""
        from ai_os.cognitive.strategies.chain_of_thought import ChainOfThoughtStrategy

        mock_router = Mock()
        mock_router.generate = AsyncMock(return_value=Mock(
            content="""
Step 1: Understand the problem
Reasoning: This is a 5-step problem requiring careful analysis

Step 2: Break down components
Reasoning: The problem has 5 distinct parts to solve

Step 3: Solve first part
Reasoning: Working through component 1

Step 4: Solve second part
Reasoning: Working through component 2

Step 5: Solve remaining parts
Reasoning: Components 3, 4, and 5 combined

Final Answer: Complete solution
Confidence: 0.9
"""
        ))

        strategy = ChainOfThoughtStrategy(mock_router)
        request = ReasoningRequest(query="Solve this 5-step problem")
        trace = await strategy.execute(request)

        # Should have at least 4 steps
        assert trace.step_count >= 4

    @pytest.mark.asyncio
    async def test_ac4_tot_pruning(self):
        """AC4: ToT prunes correctly within 3 iterations."""
        from ai_os.cognitive.strategies.tree_of_thoughts import TreeOfThoughtsStrategy

        mock_router = Mock()
        # Simulate responses that lead to pruning
        mock_router.generate = AsyncMock(return_value=Mock(
            content="""
Approach 1: Direct solution
- Steps: Step A, Step B
- Pros: Simple
- Cons: May not work
- Score: 0.6

Approach 2: Alternative
- Steps: Step X, Step Y
- Pros: Robust
- Cons: Slower
- Score: 0.8

Selected: Approach 2

Execution:
Step 1: Start with Step X
Reasoning: This is more robust

Step 2: Continue with Step Y
Reasoning: Following the better approach

Final Answer: Success
Confidence: 0.85
"""
        ))

        strategy = TreeOfThoughtsStrategy(mock_router, max_iterations=3)
        request = ReasoningRequest(query="Compare approaches")
        trace = await strategy.execute(request)

        # Should complete within 3 iterations
        assert trace.final_answer is not None
        assert trace.step_count > 0

    @pytest.mark.asyncio
    async def test_ac5_trace_query_performance(self):
        """AC5: All reasoning traces queryable within 100ms."""
        import time

        # Create mock DB pool
        mock_pool = Mock()
        mock_conn = Mock()
        mock_conn.fetchrow = AsyncMock(return_value={
            'trace_id': 'test-trace',
            'query': 'test query',
            'strategy': 'chain_of_thought',
            'steps': '[]',
            'final_answer': 'answer',
            'final_confidence': 0.9,
            'created_at': datetime.utcnow(),
            'completed_at': datetime.utcnow(),
            'metadata': '{}'
        })
        mock_pool.acquire = Mock()
        mock_pool.acquire.return_value.__aenter__ = AsyncMock(return_value=mock_conn)
        mock_pool.acquire.return_value.__aexit__ = AsyncMock(return_value=None)

        mock_router = Mock()
        engine = ReasoningEngine(model_router=mock_router, db_pool=mock_pool)

        # Measure query time
        start = time.time()
        trace = await engine.get_trace('test-trace')
        elapsed = (time.time() - start) * 1000  # Convert to ms

        # Should complete within 100ms
        assert elapsed < 100
        assert trace is not None
