"""Tests for the model router."""

import pytest
from unittest.mock import AsyncMock, MagicMock

from ai_os.core.model_router import ModelRouter, TaskType
from ai_os.core.model_adapters import ModelAdapter, GenerationRequest, GenerationResponse


@pytest.fixture
def mock_adapter():
    """Create a mock model adapter."""
    adapter = MagicMock(spec=ModelAdapter)
    adapter.generate = AsyncMock(return_value=GenerationResponse(
        content="test response",
        model_used="test-model",
        tokens_in=10,
        tokens_out=5,
        cost_usd=0.001,
        latency_ms=100
    ))
    adapter.generate_stream = AsyncMock()
    adapter.health_check = AsyncMock(return_value=True)
    adapter.count_tokens = MagicMock(return_value=5)
    adapter.cost_per_1k_tokens = MagicMock(return_value=0.001)
    return adapter


def test_model_router_initialization():
    """Test that the model router initializes correctly."""
    router = ModelRouter()
    assert router is not None
    assert len(router.adapters) == 0


def test_register_adapter(mock_adapter):
    """Test registering an adapter."""
    router = ModelRouter()
    router.register_adapter("test-adapter", mock_adapter)
    assert "test-adapter" in router.adapters


def test_set_route(mock_adapter):
    """Setting a route."""
    router = ModelRouter()
    router.register_adapter("test-adapter", mock_adapter)
    router.set_route(TaskType.CODING, "test-adapter")
    assert router.routing_table[TaskType.CODING] == "test-adapter"


def test_set_fallbacks(mock_adapter):
    """Setting fallbacks."""
    router = ModelRouter()
    router.register_adapter("test-adapter", mock_adapter)
    router.set_fallbacks(TaskType.CODING, ["test-adapter"])
    assert router.fallback_lists[TaskType.CODING] == ["test-adapter"]


@pytest.mark.asyncio
async def test_generate(mock_adapter):
    """Test generate method."""
    router = ModelRouter()
    router.register_adapter("test-adapter", mock_adapter)
    router.set_route(TaskType.CODING, "test-adapter")

    request = GenerationRequest(
        messages=[{"role": "user", "content": "test"}],
        max_tokens=100,
        temperature=0.7
    )

    response = await router.generate(TaskType.CODING, request, session_id="test-session")
    
    assert response.content == "test response"
    assert response.model_used == "test-model"
    mock_adapter.generate.assert_called_once()


@pytest.mark.asyncio
async def test_generate_stream(mock_adapter):
    """Test generate_stream method."""
    router = ModelRouter()
    router.register_adapter("test-adapter", mock_adapter)
    router.set_route(TaskType.CODING, "test-adapter")

    request = GenerationRequest(
        messages=[{"role": "user", "content": "test"}],
        max_tokens=100,
        temperature=0.7
    )

    # Since our mock returns an async iterator, we need to set it up
    async def mock_stream():
        yield "chunk1"
        yield "chunk2"
    
    mock_adapter.generate_stream = AsyncMock(return_value=mock_stream())

    chunks = []
    async for chunk in router.generate_stream(TaskType.CODING, request, session_id="test-session"):
        chunks.append(chunk)
    
    assert chunks == ["chunk1", "chunk2"]
    mock_adapter.generate_stream.assert_called_once()


@pytest.mark.asyncio
async def test_health_check(mock_adapter):
    """Test health check."""
    router = ModelRouter()
    router.register_adapter("test-adapter", mock_adapter)
    
    health = await router.health_check()
    
    assert health == {"test-adapter": True}
    mock_adapter.health_check.assert_called_once()