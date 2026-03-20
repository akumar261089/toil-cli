"""Tests for SkillOptimizer."""
import asyncio
import pytest
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch

from ai_os.improvement.skill_optimizer import SkillOptimizer, OptimizationResult
from ai_os.skills.base import SkillSpec
from ai_os.skills.registry import SkillRegistry
from ai_os.improvement.eval_store import EvalStore
from ai_os.improvement.trace_filter import TraceFilter


@pytest.fixture
def mock_skill_registry():
    """Create a mock skill registry."""
    return AsyncMock(spec=SkillRegistry)


@pytest.fixture
def mock_eval_store():
    """Create a mock eval store."""
    return AsyncMock(spec=EvalStore)


@pytest.fixture
def mock_trace_filter():
    """Create a mock trace filter."""
    return AsyncMock(spec=TraceFilter)


@pytest.fixture
def skill_optimizer(mock_skill_registry, mock_eval_store, mock_trace_filter):
    """Create a SkillOptimizer instance."""
    return SkillOptimizer(mock_skill_registry, mock_eval_store, mock_trace_filter)


@pytest.fixture
def sample_skill_spec():
    """Create a sample skill spec."""
    spec = MagicMock(spec=SkillSpec)
    spec.name = "test_skill"
    spec.version = "1.0.0"
    spec.inputs = {"param1": {"type": "string"}}
    spec.outputs = {"result": {"type": "string"}}
    return spec


class TestSkillOptimizer:
    """Test SkillOptimizer class."""
    
    def test_init(self, mock_skill_registry, mock_eval_store, mock_trace_filter):
        """Test SkillOptimizer initialization."""
        optimizer = SkillOptimizer(mock_skill_registry, mock_eval_store, mock_trace_filter)
        assert optimizer.skill_registry == mock_skill_registry
        assert optimizer.eval_store == mock_eval_store
        assert optimizer.trace_filter == mock_trace_filter
    
    @pytest.mark.asyncio
    async def test_optimize_skill_not_found(self, skill_optimizer, mock_skill_registry):
        """Test optimizing a skill that doesn't exist."""
        # Setup mock
        mock_skill_registry.get_skill_spec.return_value = None
        
        # Execute
        result = await skill_optimizer.optimize("nonexistent_skill", "1.0.0")
        
        # Verify
        assert result.success == False
        assert "not found" in result.error_message
        mock_skill_registry.get_skill_spec.assert_called_once_with("nonexistent_skill", "1.0.0")
    
    @pytest.mark.asyncio
    async def test_optimize_insufficient_data(self, skill_optimizer, mock_skill_registry, mock_eval_store, sample_skill_spec):
        """Test optimizing when there's insufficient data."""
        # Setup mocks
        mock_skill_registry.get_skill_spec.return_value = sample_skill_spec
        mock_eval_store.count.return_value = 3  # Less than minimum 5
        
        # Execute
        result = await skill_optimizer.optimize("test_skill", "1.0.0")
        
        # Verify
        assert result.success == False
        assert "Insufficient data" in result.error_message
        mock_eval_store.count.assert_called_once_with("test_skill", since=patch.ANY)
    
    @pytest.mark.asyncio
    async def test_optimize_success(self, skill_optimizer, mock_skill_registry, mock_eval_store, mock_trace_filter, sample_skill_spec):
        """Test successful skill optimization."""
        # Setup mocks
        mock_skill_registry.get_skill_spec.return_value = sample_skill_spec
        mock_eval_store.count.return_value = 10  # Sufficient data
        mock_trace_filter.select_demonstrations.return_value = []  # No demonstrations
        
        # Execute
        result = await skill_optimizer.optimize("test_skill", "1.0.0")
        
        # Verify
        assert result.success == True
        assert result.optimized_skill is not None
        assert result.optimized_skill.name == "test_skill"
        assert result.optimized_skill.version == "1.0.1"  # Version should be incremented
        mock_trace_filter.select_demonstrations.assert_called_once_with("test_skill", n=10)