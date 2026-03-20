"""Integration tests for Model Router with Ollama provider."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from ai_os.models.router import (
    AllModelsFailedError,
    GenerationRequest,
    ModelConfig,
    ModelProvider,
    ModelRouter,
)
from ai_os.models.ollama_client import OllamaAdapter
from ai_os.core.exceptions import ModelUnavailableError


@pytest.mark.integration
class TestOllamaRouterIntegration:
    """Integration tests for Ollama provider in ModelRouter."""

    @pytest.fixture
    def ollama_config(self):
        """Create Ollama model configuration."""
        return ModelConfig(
            provider=ModelProvider.OLLAMA,
            model_name="llama3.2",
            api_key="",  # Ollama doesn't need API key
            base_url="http://localhost:11434",
            max_tokens=4096,
            cost_per_1k_input=0.0,
            cost_per_1k_output=0.0,
        )

    @pytest.fixture
    def router_with_ollama(self, ollama_config):
        """Create a router with Ollama as the only provider."""
        return ModelRouter(configs=[ollama_config], default_budget_usd=1.0)

    @pytest.mark.asyncio
    async def test_router_creates_ollama_adapter(self, ollama_config):
        """Test that router correctly creates OllamaAdapter."""
        router = ModelRouter(configs=[ollama_config])

        model_key = "ollama:llama3.2"
        assert model_key in router.adapters
        assert isinstance(router.adapters[model_key], OllamaAdapter)

    @pytest.mark.asyncio
    async def test_router_generate_with_ollama(self, router_with_ollama):
        """Test router generates text via Ollama."""
        mock_response = GenerationResponse(
            content="Hello from Ollama!",
            input_tokens=10,
            output_tokens=5,
            model="llama3.2",
            finish_reason="stop",
        )

        with patch.object(
            router_with_ollama.adapters["ollama:llama3.2"],
            "generate",
            return_value=mock_response,
        ):
            request = GenerationRequest(
                messages=[{"role": "user", "content": "Say hello"}],
            )

            response = await router_with_ollama.generate(request)

            assert response.content == "Hello from Ollama!"
            assert response.input_tokens == 10
            assert response.output_tokens == 5

    @pytest.mark.asyncio
    async def test_router_generate_stream_with_ollama(self, router_with_ollama):
        """Test router streams text via Ollama."""

        async def mock_stream():
            chunks = ["Hello", " ", "world", "!"]
            for chunk in chunks:
                yield chunk

        with patch.object(
            router_with_ollama.adapters["ollama:llama3.2"],
            "generate_stream",
            return_value=mock_stream(),
        ):
            request = GenerationRequest(
                messages=[{"role": "user", "content": "Say hello"}],
                stream=True,
            )

            chunks = []
            async for chunk in router_with_ollama.generate_stream(request):
                chunks.append(chunk)

            assert "".join(chunks) == "Hello world!"

    @pytest.mark.asyncio
    async def test_router_fallback_to_ollama(self):
        """Test router falls back to Ollama when primary fails."""
        primary_config = ModelConfig(
            provider=ModelProvider.OPENAI,
            model_name="gpt-4",
            api_key="fake-key",
        )
        ollama_config = ModelConfig(
            provider=ModelProvider.OLLAMA,
            model_name="llama3.2",
            api_key="",
            base_url="http://localhost:11434",
        )

        router = ModelRouter(configs=[primary_config, ollama_config])

        # Make primary fail
        primary_response = MagicMock()
        primary_response.status_code = 401
        primary_response.reason_phrase = "Unauthorized"
        primary_response.json.return_value = {"error": "Invalid API key"}

        ollama_success = GenerationResponse(
            content="Fallback success!",
            input_tokens=5,
            output_tokens=3,
            model="llama3.2",
            finish_reason="stop",
        )

        with patch(
            "ai_os.models.router.AsyncOpenAI"
        ) as mock_openai_class:
            mock_openai = MagicMock()
            mock_openai_class.return_value = mock_openai

            # First adapter (OpenAI) should fail
            mock_openai.chat.completions.create = AsyncMock(
                side_effect=Exception("API Error")
            )

            with patch.object(
                router.adapters["ollama:llama3.2"],
                "generate",
                return_value=ollama_success,
            ):
                request = GenerationRequest(
                    messages=[{"role": "user", "content": "Hello"}],
                )

                response = await router.generate(request)

                assert response.content == "Fallback success!"

    @pytest.mark.asyncio
    async def test_router_all_models_fail(self, router_with_ollama):
        """Test router raises AllModelsFailedError when Ollama fails."""
        with patch.object(
            router_with_ollama.adapters["ollama:llama3.2"],
            "generate",
            side_effect=ModelUnavailableError("llama3.2", "Connection refused"),
        ):
            request = GenerationRequest(
                messages=[{"role": "user", "content": "Hello"}],
            )

            with pytest.raises(AllModelsFailedError) as exc_info:
                await router_with_ollama.generate(request)

            assert "All models failed" in str(exc_info.value)
            assert exc_info.value.details["attempts"] == 1

    @pytest.mark.asyncio
    async def test_router_health_check_with_ollama(self, router_with_ollama):
        """Test health check includes Ollama status."""
        with patch.object(
            router_with_ollama.adapters["ollama:llama3.2"],
            "health_check",
            return_value=True,
        ):
            results = await router_with_ollama.health_check()

            assert "ollama:llama3.2" in results
            assert results["ollama:llama3.2"] is True

    @pytest.mark.asyncio
    async def test_router_budget_tracking_with_ollama(self, router_with_ollama):
        """Test budget tracking with Ollama (cost should be 0)."""
        mock_response = GenerationResponse(
            content="Test response",
            input_tokens=100,
            output_tokens=50,
            model="llama3.2",
            finish_reason="stop",
        )

        with patch.object(
            router_with_ollama.adapters["ollama:llama3.2"],
            "generate",
            return_value=mock_response,
        ):
            request = GenerationRequest(
                messages=[{"role": "user", "content": "Hello"}],
            )

            response = await router_with_ollama.generate(
                request, session_id="test-session"
            )

            # Check budget was created and cost tracked
            budget = router_with_ollama.get_or_create_budget("test-session")
            assert budget.current_cost == 0.0  # Ollama is free
            assert response.content == "Test response"

    @pytest.mark.asyncio
    async def test_router_with_multiple_ollama_models(self):
        """Test router with multiple Ollama models."""
        llama_config = ModelConfig(
            provider=ModelProvider.OLLAMA,
            model_name="llama3.2",
            api_key="",
            base_url="http://localhost:11434",
        )
        mistral_config = ModelConfig(
            provider=ModelProvider.OLLAMA,
            model_name="mistral",
            api_key="",
            base_url="http://localhost:11434",
        )

        router = ModelRouter(configs=[llama_config, mistral_config])

        assert "ollama:llama3.2" in router.adapters
        assert "ollama:mistral" in router.adapters
        assert router.priority_order == ["ollama:llama3.2", "ollama:mistral"]

    @pytest.mark.asyncio
    async def test_ollama_adapter_in_router_has_correct_config(self, ollama_config):
        """Test Ollama adapter receives correct configuration from router."""
        router = ModelRouter(configs=[ollama_config])

        adapter = router.adapters["ollama:llama3.2"]
        assert adapter.config.provider == ModelProvider.OLLAMA
        assert adapter.config.model_name == "llama3.2"
        assert adapter.base_url == "http://localhost:11434"

    @pytest.mark.asyncio
    async def test_ollama_environment_variable_config(self, monkeypatch):
        """Test Ollama respects OLLAMA_HOST environment variable."""
        monkeypatch.setenv("OLLAMA_HOST", "http://ollama-server:11434")

        config = ModelConfig(
            provider=ModelProvider.OLLAMA,
            model_name="llama3.2",
            api_key="",
        )

        router = ModelRouter(configs=[config])
        adapter = router.adapters["ollama:llama3.2"]

        assert adapter.base_url == "http://ollama-server:11434"


@pytest.mark.integration
class TestOllamaMixedProviders:
    """Tests with Ollama mixed with other providers."""

    @pytest.mark.asyncio
    async def test_ollama_with_anthropic_and_openai(self):
        """Test router with all three providers configured."""
        configs = [
            ModelConfig(
                provider=ModelProvider.ANTHROPIC,
                model_name="claude-3-sonnet",
                api_key="anthropic-key",
            ),
            ModelConfig(
                provider=ModelProvider.OPENAI,
                model_name="gpt-4",
                api_key="openai-key",
            ),
            ModelConfig(
                provider=ModelProvider.OLLAMA,
                model_name="llama3.2",
                api_key="",
                base_url="http://localhost:11434",
            ),
        ]

        router = ModelRouter(configs=configs)

        assert len(router.adapters) == 3
        assert "anthropic:claude-3-sonnet" in router.adapters
        assert "openai:gpt-4" in router.adapters
        assert "ollama:llama3.2" in router.adapters

    @pytest.mark.asyncio
    async def test_priority_order_respected(self):
        """Test that router respects priority order including Ollama."""
        configs = [
            ModelConfig(
                provider=ModelProvider.OLLAMA,
                model_name="llama3.2",
                api_key="",
            ),
            ModelConfig(
                provider=ModelProvider.OPENAI,
                model_name="gpt-4",
                api_key="openai-key",
            ),
        ]

        router = ModelRouter(configs=configs)

        # Ollama should be first in priority
        assert router.priority_order[0] == "ollama:llama3.2"
        assert router.priority_order[1] == "openai:gpt-4"
