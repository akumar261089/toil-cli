"""Ollama LLM client adapter.

Provides local LLM inference via Ollama HTTP API.
See https://github.com/ollama/ollama/blob/main/docs/api.md
"""

import os
from typing import Any, AsyncIterator

import httpx
import structlog

from ai_os.core.exceptions import ModelUnavailableError
from ai_os.models.router import (
    GenerationRequest,
    GenerationResponse,
    ModelAdapter,
    ModelConfig,
    ModelProvider,
)

logger = structlog.get_logger()


class OllamaAdapter(ModelAdapter):
    """Ollama local LLM adapter.

    Supports chat/completions via Ollama's HTTP API.
    Handles streaming and non-streaming responses.

    Attributes:
        config: Model configuration
        base_url: Ollama server URL (default: http://localhost:11434)
        client: Async HTTP client
    """

    DEFAULT_BASE_URL = "http://localhost:11434"
    CHAT_ENDPOINT = "/api/chat"
    TAGS_ENDPOINT = "/api/tags"

    def __init__(self, config: ModelConfig):
        """Initialize Ollama adapter.

        Args:
            config: Model configuration with provider OLLAMA
        """
        super().__init__(config)
        self.base_url = config.base_url or os.getenv(
            "OLLAMA_HOST", self.DEFAULT_BASE_URL
        )
        # Remove trailing slash for consistency
        self.base_url = self.base_url.rstrip("/")
        self.client = httpx.AsyncClient(timeout=120.0)
        self.logger = logger.bind(
            provider=config.provider.value,
            model=config.model_name,
            base_url=self.base_url,
        )

    async def generate(self, request: GenerationRequest) -> GenerationResponse:
        """Generate text using Ollama API.

        Args:
            request: Generation request with messages and parameters

        Returns:
            GenerationResponse with generated content and token counts

        Raises:
            ModelUnavailableError: If Ollama is not running or model not found
        """
        try:
            payload = self._build_payload(request, stream=False)

            self.logger.debug(
                "Sending Ollama chat request",
                model=self.config.model_name,
                message_count=len(request.messages),
            )

            response = await self.client.post(
                f"{self.base_url}{self.CHAT_ENDPOINT}",
                json=payload,
                headers={"Content-Type": "application/json"},
            )
            response.raise_for_status()

            data = response.json()
            content = self._extract_content(data)

            # Estimate tokens if not provided by Ollama
            input_tokens = data.get("prompt_eval_count", 0)
            output_tokens = data.get("eval_count", 0)

            # Fallback estimation if token counts not available
            if input_tokens == 0:
                input_tokens = self._estimate_tokens(
                    request.system_prompt or "", request.messages
                )
            if output_tokens == 0:
                output_tokens = self._estimate_tokens(content)

            return GenerationResponse(
                content=content,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                model=self.config.model_name,
                finish_reason="stop" if data.get("done", True) else "unknown",
            )

        except httpx.ConnectError as e:
            self.logger.error("Cannot connect to Ollama", error=str(e))
            raise ModelUnavailableError(
                self.config.model_name, f"Cannot connect to Ollama at {self.base_url}: {e}"
            )
        except httpx.HTTPStatusError as e:
            self.logger.error(
                "Ollama HTTP error",
                status_code=e.response.status_code,
                error=str(e),
            )
            error_msg = self._parse_error_response(e.response)
            raise ModelUnavailableError(self.config.model_name, error_msg)
        except Exception as e:
            self.logger.error("Ollama generation failed", error=str(e))
            raise ModelUnavailableError(self.config.model_name, str(e))

    async def generate_stream(
        self, request: GenerationRequest
    ) -> AsyncIterator[str]:
        """Generate text with streaming.

        Args:
            request: Generation request with stream=True

        Yields:
            Text chunks as they are generated

        Raises:
            ModelUnavailableError: If Ollama is not running or model not found
        """
        try:
            payload = self._build_payload(request, stream=True)

            self.logger.debug(
                "Starting Ollama streaming request",
                model=self.config.model_name,
            )

            async with self.client.stream(
                "POST",
                f"{self.base_url}{self.CHAT_ENDPOINT}",
                json=payload,
                headers={"Content-Type": "application/json"},
            ) as response:
                response.raise_for_status()

                async for line in response.aiter_lines():
                    if not line.strip():
                        continue

                    try:
                        chunk = self._parse_stream_chunk(line)
                        if chunk:
                            yield chunk
                    except Exception as e:
                        self.logger.warning("Failed to parse stream chunk", error=str(e))
                        continue

        except httpx.ConnectError as e:
            self.logger.error("Cannot connect to Ollama for streaming", error=str(e))
            raise ModelUnavailableError(
                self.config.model_name, f"Cannot connect to Ollama at {self.base_url}: {e}"
            )
        except httpx.HTTPStatusError as e:
            self.logger.error(
                "Ollama streaming HTTP error",
                status_code=e.response.status_code,
                error=str(e),
            )
            error_msg = self._parse_error_response(e.response)
            raise ModelUnavailableError(self.config.model_name, error_msg)
        except Exception as e:
            self.logger.error("Ollama streaming failed", error=str(e))
            raise ModelUnavailableError(self.config.model_name, str(e))

    async def health_check(self) -> bool:
        """Check if Ollama is available.

        Returns:
            True if Ollama is running and responsive, False otherwise
        """
        try:
            response = await self.client.get(
                f"{self.base_url}{self.TAGS_ENDPOINT}",
                timeout=5.0,
            )
            response.raise_for_status()

            # Check if the configured model is available
            data = response.json()
            models = data.get("models", [])
            model_names = [m.get("name", "").split(":")[0] for m in models]

            # Accept if Ollama is running, even if specific model isn't pulled yet
            # The model will be pulled automatically on first use or user can pre-pull
            self.logger.debug(
                "Ollama health check passed",
                available_models=len(model_names),
                target_model=self.config.model_name,
            )
            return True

        except httpx.ConnectError:
            self.logger.warning(
                "Ollama health check failed - cannot connect",
                base_url=self.base_url,
            )
            return False
        except httpx.HTTPStatusError as e:
            self.logger.warning(
                "Ollama health check failed - HTTP error",
                status_code=e.response.status_code,
            )
            return False
        except Exception as e:
            self.logger.warning("Ollama health check failed", error=str(e))
            return False

    async def list_models(self) -> list[dict[str, Any]]:
        """List available models from Ollama.

        Returns:
            List of model information dictionaries

        Raises:
            ModelUnavailableError: If Ollama is not running
        """
        try:
            response = await self.client.get(f"{self.base_url}{self.TAGS_ENDPOINT}")
            response.raise_for_status()
            data = response.json()
            return data.get("models", [])
        except httpx.ConnectError as e:
            raise ModelUnavailableError(
                "ollama", f"Cannot connect to Ollama at {self.base_url}: {e}"
            )
        except Exception as e:
            raise ModelUnavailableError("ollama", str(e))

    def _build_payload(self, request: GenerationRequest, stream: bool) -> dict[str, Any]:
        """Build Ollama API request payload.

        Args:
            request: Generation request
            stream: Whether to stream the response

        Returns:
            Dictionary payload for Ollama API
        """
        messages = []

        # Add system message if present
        if request.system_prompt:
            messages.append({"role": "system", "content": request.system_prompt})

        # Add user/assistant messages
        messages.extend(request.messages)

        payload: dict[str, Any] = {
            "model": self.config.model_name,
            "messages": messages,
            "stream": stream,
        }

        # Add optional parameters
        if request.temperature != 0.7:  # Only add if non-default
            payload["options"] = {"temperature": request.temperature}

        return payload

    def _extract_content(self, data: dict[str, Any]) -> str:
        """Extract content from Ollama response.

        Args:
            data: Response JSON from Ollama

        Returns:
            Extracted text content
        """
        message = data.get("message", {})
        content = message.get("content", "")
        return content

    def _parse_stream_chunk(self, line: str) -> str | None:
        """Parse a streaming response chunk.

        Args:
            line: Raw line from stream

        Returns:
            Text content if available, None otherwise
        """
        import json

        try:
            data = json.loads(line)
            message = data.get("message", {})
            content = message.get("content", "")
            return content if content else None
        except json.JSONDecodeError:
            return None

    def _parse_error_response(self, response: httpx.Response) -> str:
        """Parse error message from HTTP response.

        Args:
            response: HTTP error response

        Returns:
            Human-readable error message
        """
        try:
            data = response.json()
            if "error" in data:
                return data["error"]
        except Exception:
            pass
        return f"HTTP {response.status_code}: {response.reason_phrase}"

    def _estimate_tokens(self, *texts: str | list[dict[str, str]]) -> int:
        """Estimate token count from text.

        Uses a rough approximation of 4 characters per token.

        Args:
            texts: Strings or message lists to count

        Returns:
            Estimated token count
        """
        total_chars = 0
        for text in texts:
            if isinstance(text, str):
                total_chars += len(text)
            elif isinstance(text, list):
                for msg in text:
                    content = msg.get("content", "") if isinstance(msg, dict) else ""
                    total_chars += len(content)
        return max(1, total_chars // 4)

    async def close(self) -> None:
        """Close the HTTP client."""
        await self.client.aclose()
