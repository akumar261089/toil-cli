"""Unit tests for Ollama client adapter."""

import json
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

from ai_os.models.ollama_client import OllamaAdapter
from ai_os.models.router import (
    GenerationRequest,
    GenerationResponse,
    ModelConfig,
    ModelProvider,
)
from ai_os.core.exceptions import ModelUnavailableError


@pytest.fixture
def ollama_config():
    """Create a test Ollama configuration."""
    return ModelConfig(
        provider=ModelProvider.OLLAMA,
        model_name="llama3.2",
        api_key="",  # Ollama doesn't require API key
        base_url="http://localhost:11434",
        max_tokens=4096,
        cost_per_1k_input=0.0,  # Local models are free
        cost_per_1k_output=0.0,
    )


@pytest.fixture
async def ollama_adapter(ollama_config):
    """Create an Ollama adapter for testing."""
    adapter = OllamaAdapter(ollama_config)
    yield adapter
    await adapter.close()


@pytest.mark.unit
class TestOllamaAdapter:
    """Test suite for OllamaAdapter."""

    async def test_initialization(self, ollama_config):
        """Test OllamaAdapter initializes correctly."""
        adapter = OllamaAdapter(ollama_config)

        assert adapter.config == ollama_config
        assert adapter.base_url == "http://localhost:11434"
        await adapter.close()

    async def test_initialization_with_env_var(self, ollama_config, monkeypatch):
        """Test OllamaAdapter reads base URL from environment."""
        monkeypatch.setenv("OLLAMA_HOST", "http://custom:8080")

        adapter = OllamaAdapter(ollama_config)
        assert adapter.base_url == "http://custom:8080"
        await adapter.close()

    async def test_initialization_trailing_slash(self, ollama_config):
        """Test OllamaAdapter handles trailing slashes in base_url."""
        config = ModelConfig(
            provider=ModelProvider.OLLAMA,
            model_name="llama3.2",
            api_key="",
            base_url="http://localhost:11434/",
        )
        adapter = OllamaAdapter(config)
        assert adapter.base_url == "http://localhost:11434"
        await adapter.close()

    @pytest.mark.asyncio
    async def test_generate_success(self, ollama_adapter):
        """Test successful text generation."""
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "model": "llama3.2",
            "message": {
                "role": "assistant",
                "content": "Hello! How can I help you today?",
            },
            "done": True,
            "prompt_eval_count": 10,
            "eval_count": 8,
        }
        mock_response.raise_for_status = MagicMock()

        with patch.object(
            ollama_adapter.client, "post", return_value=mock_response
        ) as mock_post:
            request = GenerationRequest(
                messages=[{"role": "user", "content": "Hello!"}],
                system_prompt="You are a helpful assistant.",
                max_tokens=100,
                temperature=0.7,
            )

            response = await ollama_adapter.generate(request)

            assert isinstance(response, GenerationResponse)
            assert response.content == "Hello! How can I help you today?"
            assert response.input_tokens == 10
            assert response.output_tokens == 8
            assert response.model == "llama3.2"
            assert response.finish_reason == "stop"

            # Verify the API was called correctly
            mock_post.assert_called_once()
            call_args = mock_post.call_args
            assert call_args[0][0] == "http://localhost:11434/api/chat"

            # Check payload
            payload = call_args[1]["json"]
            assert payload["model"] == "llama3.2"
            assert payload["stream"] is False
            assert len(payload["messages"]) == 2  # system + user

    @pytest.mark.asyncio
    async def test_generate_with_token_estimation(self, ollama_adapter):
        """Test generation falls back to token estimation when counts not provided."""
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "model": "llama3.2",
            "message": {
                "role": "assistant",
                "content": "Short.",
            },
            "done": True,
            # No token counts provided
        }
        mock_response.raise_for_status = MagicMock()

        with patch.object(ollama_adapter.client, "post", return_value=mock_response):
            request = GenerationRequest(
                messages=[{"role": "user", "content": "Hello!"}],
            )

            response = await ollama_adapter.generate(request)

            assert response.input_tokens > 0  # Estimated
            assert response.output_tokens > 0  # Estimated

    @pytest.mark.asyncio
    async def test_generate_connection_error(self, ollama_adapter):
        """Test handling of connection errors."""
        with patch.object(
            ollama_adapter.client,
            "post",
            side_effect=httpx.ConnectError("Connection refused"),
        ):
            request = GenerationRequest(messages=[{"role": "user", "content": "Hi"}])

            with pytest.raises(ModelUnavailableError) as exc_info:
                await ollama_adapter.generate(request)

            assert "Cannot connect to Ollama" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_generate_http_error(self, ollama_adapter):
        """Test handling of HTTP errors."""
        mock_response = MagicMock()
        mock_response.status_code = 404
        mock_response.reason_phrase = "Not Found"
        mock_response.json.return_value = {"error": "model not found"}

        error = httpx.HTTPStatusError(
            "Not Found", request=MagicMock(), response=mock_response
        )

        with patch.object(ollama_adapter.client, "post", side_effect=error):
            request = GenerationRequest(messages=[{"role": "user", "content": "Hi"}])

            with pytest.raises(ModelUnavailableError) as exc_info:
                await ollama_adapter.generate(request)

            assert "model not found" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_generate_stream_success(self, ollama_adapter):
        """Test streaming text generation."""

        async def mock_stream():
            """Mock streaming response."""
            chunks = [
                b'{"message": {"content": "Hello"}}',
                b'{"message": {"content": " there"}}',
                b'{"message": {"content": "!"}}',
            ]
            for chunk in chunks:
                yield chunk

        mock_response = MagicMock()
        mock_response.aiter_lines = mock_stream
        mock_response.raise_for_status = AsyncMock()

        with patch.object(
            ollama_adapter.client, "stream", return_value=mock_response
        ) as mock_stream_call:
            mock_response.__aenter__ = AsyncMock(return_value=mock_response)
            mock_response.__aexit__ = AsyncMock(return_value=None)

            request = GenerationRequest(
                messages=[{"role": "user", "content": "Say hello"}],
                stream=True,
            )

            chunks = []
            async for chunk in ollama_adapter.generate_stream(request):
                chunks.append(chunk)

            # Should concatenate to "Hello there!"
            assert chunks == ["Hello", " there", "!"]

            # Verify streaming was requested
            mock_stream_call.assert_called_once()
            call_kwargs = mock_stream_call.call_args[1]
            assert call_kwargs["json"]["stream"] is True

    @pytest.mark.asyncio
    async def test_generate_stream_connection_error(self, ollama_adapter):
        """Test streaming with connection error."""
        with patch.object(
            ollama_adapter.client,
            "stream",
            side_effect=httpx.ConnectError("Connection refused"),
        ):
            request = GenerationRequest(messages=[{"role": "user", "content": "Hi"}])

            with pytest.raises(ModelUnavailableError) as exc_info:
                async for _ in ollama_adapter.generate_stream(request):
                    pass

            assert "Cannot connect to Ollama" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_health_check_success(self, ollama_adapter):
        """Test successful health check."""
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "models": [
                {"name": "llama3.2:latest", "size": 2013265920},
                {"name": "mistral:latest", "size": 4105659904},
            ]
        }
        mock_response.raise_for_status = MagicMock()

        with patch.object(
            ollama_adapter.client, "get", return_value=mock_response
        ) as mock_get:
            result = await ollama_adapter.health_check()

            assert result is True
            mock_get.assert_called_once_with(
                "http://localhost:11434/api/tags", timeout=5.0
            )

    @pytest.mark.asyncio
    async def test_health_check_connection_failure(self, ollama_adapter):
        """Test health check when Ollama is not running."""
        with patch.object(
            ollama_adapter.client,
            "get",
            side_effect=httpx.ConnectError("Connection refused"),
        ):
            result = await ollama_adapter.health_check()
            assert result is False

    @pytest.mark.asyncio
    async def test_health_check_http_error(self, ollama_adapter):
        """Test health check with HTTP error."""
        with patch.object(
            ollama_adapter.client,
            "get",
            side_effect=httpx.HTTPStatusError(
                "Server Error",
                request=MagicMock(),
                response=MagicMock(status_code=500),
            ),
        ):
            result = await ollama_adapter.health_check()
            assert result is False

    @pytest.mark.asyncio
    async def test_list_models_success(self, ollama_adapter):
        """Test listing available models."""
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "models": [
                {"name": "llama3.2:latest", "size": 2013265920},
                {"name": "mistral:latest", "size": 4105659904},
            ]
        }
        mock_response.raise_for_status = MagicMock()

        with patch.object(ollama_adapter.client, "get", return_value=mock_response):
            models = await ollama_adapter.list_models()

            assert len(models) == 2
            assert models[0]["name"] == "llama3.2:latest"

    @pytest.mark.asyncio
    async def test_list_models_connection_error(self, ollama_adapter):
        """Test list models with connection error."""
        with patch.object(
            ollama_adapter.client,
            "get",
            side_effect=httpx.ConnectError("Connection refused"),
        ):
            with pytest.raises(ModelUnavailableError) as exc_info:
                await ollama_adapter.list_models()

            assert "Cannot connect to Ollama" in str(exc_info.value)

    def test_build_payload(self, ollama_adapter):
        """Test payload construction."""
        request = GenerationRequest(
            messages=[{"role": "user", "content": "Hello"}],
            system_prompt="Be helpful",
            temperature=0.5,
        )

        payload = ollama_adapter._build_payload(request, stream=False)

        assert payload["model"] == "llama3.2"
        assert payload["stream"] is False
        assert len(payload["messages"]) == 2  # system + user
        assert payload["messages"][0]["role"] == "system"
        assert payload["messages"][0]["content"] == "Be helpful"
        assert payload["messages"][1]["role"] == "user"

    def test_build_payload_with_temperature(self, ollama_adapter):
        """Test payload includes temperature when non-default."""
        request = GenerationRequest(
            messages=[{"role": "user", "content": "Hello"}],
            temperature=0.5,  # Different from default 0.7
        )

        payload = ollama_adapter._build_payload(request, stream=True)

        assert "options" in payload
        assert payload["options"]["temperature"] == 0.5

    def test_extract_content(self, ollama_adapter):
        """Test content extraction from response."""
        data = {
            "message": {
                "role": "assistant",
                "content": "Test response",
            }
        }
        content = ollama_adapter._extract_content(data)
        assert content == "Test response"

    def test_extract_content_empty(self, ollama_adapter):
        """Test content extraction with missing data."""
        data = {}
        content = ollama_adapter._extract_content(data)
        assert content == ""

    def test_parse_stream_chunk(self, ollama_adapter):
        """Test parsing stream chunks."""
        line = '{"message": {"content": "Hello"}}'
        result = ollama_adapter._parse_stream_chunk(line)
        assert result == "Hello"

    def test_parse_stream_chunk_empty(self, ollama_adapter):
        """Test parsing empty stream chunks."""
        line = '{"message": {"content": ""}}'
        result = ollama_adapter._parse_stream_chunk(line)
        assert result is None

    def test_parse_stream_chunk_invalid_json(self, ollama_adapter):
        """Test parsing invalid JSON in stream."""
        line = "invalid json"
        result = ollama_adapter._parse_stream_chunk(line)
        assert result is None

    def test_estimate_tokens(self, ollama_adapter):
        """Test token estimation."""
        # ~4 chars per token
        assert ollama_adapter._estimate_tokens("Hello world") == 2
        assert ollama_adapter._estimate_tokens("a" * 40) == 10

    def test_estimate_tokens_with_messages(self, ollama_adapter):
        """Test token estimation with message list."""
        messages = [
            {"role": "user", "content": "Hello"},
            {"role": "assistant", "content": "Hi there!"},
        ]
        result = ollama_adapter._estimate_tokens(messages)
        assert result > 0

    def test_calculate_cost(self, ollama_adapter):
        """Test cost calculation for local model (should be free)."""
        cost = ollama_adapter._calculate_cost(1000, 500)
        assert cost == 0.0  # Ollama is free

    @pytest.mark.asyncio
    async def test_close(self, ollama_adapter):
        """Test client cleanup."""
        with patch.object(ollama_adapter.client, "aclose") as mock_close:
            await ollama_adapter.close()
            mock_close.assert_called_once()
