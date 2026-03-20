"""VLLM LLM client adapter.

Provides LLM inference via VLLM HTTP API.
See https://docs.vllm.ai/en/latest/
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


class VLLMAdapter(ModelAdapter):
    """VLLM local LLM adapter.

    Supports chat/completions via VLLM's HTTP API.
    Handles streaming and non-streaming responses.
    """

    def __init__(self, config: ModelConfig):
        super().__init__(config)
        self.base_url = config.base_url or "http://localhost:8000"
        self.client = httpx.AsyncClient(base_url=self.base_url, timeout=30.0)

    async def generate(self, request: GenerationRequest) -> GenerationResponse:
        """Generate using VLLM API."""
        try:
            # VLLM uses OpenAI-compatible API
            # Prepare messages in OpenAI format
            messages = []
            if request.system_prompt:
                messages.append({"role": "system", "content": request.system_prompt})
            messages.extend(request.messages)

            payload = {
                "model": self.config.model_name,
                "messages": messages,
                "max_tokens": request.max_tokens,
                "temperature": request.temperature,
                "stream": False
            }

            response = await self.client.post("/v1/chat/completions", json=payload)
            response.raise_for_status()
            result = response.json()

            choice = result["choices"][0]
            usage = result["usage"]

            return GenerationResponse(
                content=choice["message"]["content"],
                input_tokens=usage["prompt_tokens"],
                output_tokens=usage["completion_tokens"],
                model=self.config.model_name,
                finish_reason=choice["finish_reason"] or "unknown"
            )

        except Exception as e:
            self.logger.error("VLLM generation failed", error=str(e))
            raise ModelUnavailableError(self.config.model_name, str(e))

    async def generate_stream(
        self,
        request: GenerationRequest
    ) -> AsyncIterator[str]:
        """Generate with streaming."""
        try:
            # VLLM uses OpenAI-compatible API for streaming
            messages = []
            if request.system_prompt:
                messages.append({"role": "system", "content": request.system_prompt})
            messages.extend(request.messages)

            payload = {
                "model": self.config.model_name,
                "messages": messages,
                "max_tokens": request.max_tokens,
                "temperature": request.temperature,
                "stream": True
            }

            async with self.client.stream(
                "POST", "/v1/chat/completions", json=payload
            ) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if line.startswith("data: "):
                        data = line[6:]
                        if data.strip() == "[DONE]":
                            break
                        try:
                            import json
                            chunk = json.loads(data)
                            if chunk["choices"][0]["delta"].get("content"):
                                yield chunk["choices"][0]["delta"]["content"]
                        except json.JSONDecodeError:
                            continue

        except Exception as e:
            self.logger.error("VLLM streaming failed", error=str(e))
            raise ModelUnavailableError(self.config.model_name, str(e))

    async def health_check(self) -> bool:
        """Check VLLM API health."""
        try:
            # Simple health check - check if the models endpoint is available
            response = await self.client.get("/v1/models")
            response.raise_for_status()
            return True
        except Exception:
            return False