"""Model adapters for different LLM providers."""

import asyncio
from typing import AsyncIterator, Optional

import structlog
from anthropic import AsyncAnthropic
from openai import AsyncOpenAI

from ai_os.core.model_router import (
    ModelAdapter,
    GenerationRequest,
    GenerationResponse,
    StreamingChunk,
)
from ai_os.core.exceptions import ModelUnavailableError
from ai_os.core.context import get_current_context

logger = structlog.get_logger()


class AnthropicAdapter(ModelAdapter):
    """Anthropic Claude adapter."""

    def __init__(self, api_key: str, model: str = "claude-3-5-sonnet-20241022"):
        self.client = AsyncAnthropic(api_key=api_key)
        self.model = model
        self.logger = logger.bind(provider="anthropic", model=model)

    async def generate(self, request: GenerationRequest) -> GenerationResponse:
        """Generate using Anthropic API."""
        try:
            response = await self.client.messages.create(
                model=self.model,
                max_tokens=request.max_tokens,
                temperature=request.temperature,
                system=request.system_prompt,
                messages=request.messages
            )

            content = "".join(
                block.text for block in response.content
                if block.type == "text"
            )

            return GenerationResponse(
                content=content,
                input_tokens=response.usage.input_tokens,
                output_tokens=response.usage.output_tokens,
                model=self.model,
                finish_reason=response.stop_reason or "unknown"
            )

        except Exception as e:
            self.logger.error("Anthropic generation failed", error=str(e))
            raise ModelUnavailableError(self.model, str(e))

    async def generate_stream(
        self,
        request: GenerationRequest
    ) -> AsyncIterator[StreamingChunk]:
        """Generate with streaming."""
        try:
            async with self.client.messages.stream(
                model=self.model,
                max_tokens=request.max_tokens,
                temperature=request.temperature,
                system=request.system_prompt,
                messages=request.messages
            ) as stream:
                async for event in stream:
                    if event.type == "content_block_delta":
                        if event.delta.type == "text_delta":
                            yield StreamingChunk(content=event.delta.text)
                        elif event.delta.type == "tool_use":
                            yield StreamingChunk(
                                content="",
                                is_tool_call=True,
                                tool_name=event.delta.name,
                                tool_args=event.delta.input
                            )
                    elif event.type == "message_stop":
                        yield StreamingChunk(content="", is_finished=True)
        except Exception as e:
            self.logger.error("Anthropic streaming failed", error=str(e))
            raise ModelUnavailableError(self.model, str(e))


class OpenAIAdapter(ModelAdapter):
    """OpenAI GPT adapter."""

    def __init__(self, api_key: str, model: str = "gpt-4o"):
        self.client = AsyncOpenAI(api_key=api_key)
        self.model = model
        self.logger = logger.bind(provider="openai", model=model)

    async def generate(self, request: GenerationRequest) -> GenerationResponse:
        """Generate using OpenAI API."""
        try:
            messages = []
            if request.system_prompt:
                messages.append({"role": "system", "content": request.system_prompt})
            messages.extend(request.messages)

            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                max_tokens=request.max_tokens,
                temperature=request.temperature
            )

            choice = response.choices[0]
            usage = response.usage

            return GenerationResponse(
                content=choice.message.content or "",
                input_tokens=usage.prompt_tokens,
                output_tokens=usage.completion_tokens,
                model=self.model,
                finish_reason=choice.finish_reason or "unknown"
            )

        except Exception as e:
            self.logger.error("OpenAI generation failed", error=str(e))
            raise ModelUnavailableError(self.model, str(e))

    async def generate_stream(
        self,
        request: GenerationRequest
    ) -> AsyncIterator[StreamingChunk]:
        """Generate with streaming."""
        try:
            messages = []
            if request.system_prompt:
                messages.append({"role": "system", "content": request.system_prompt})
            messages.extend(request.messages)

            stream = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                max_tokens=request.max_tokens,
                temperature=request.temperature,
                stream=True
            )

            async for chunk in stream:
                if chunk.choices and chunk.choices[0].delta.content:
                    yield StreamingChunk(content=chunk.choices[0].delta.content)
        except Exception as e:
            self.logger.error("OpenAI streaming failed", error=str(e))
            raise ModelUnavailableError(self.model, str(e))


class OllamaAdapter(ModelAdapter):
    """Ollama local model adapter."""

    def __init__(self, base_url: str = "http://localhost:11434", model: str = "llama3.2"):
        self.base_url = base_url
        self.model = model
        self.client = None  # Will be initialized lazily
        self.logger = logger.bind(provider="ollama", model=model)

    async def _get_client(self):
        if self.client is None:
            self.client = AsyncOpenAI(
                base_url=self.base_url,
                api_key="ollama"  # Ollama doesn't require a real API key
            )
        return self.client

    async def generate(self, request: GenerationRequest) -> GenerationResponse:
        """Generate using Ollama API."""
        try:
            client = await self._get_client()
            messages = []
            if request.system_prompt:
                messages.append({"role": "system", "content": request.system_prompt})
            messages.extend(request.messages)

            response = await client.chat.completions.create(
                model=self.model,
                messages=messages,
                max_tokens=request.max_tokens,
                temperature=request.temperature
            )

            choice = response.choices[0]
            usage = response.usage

            return GenerationResponse(
                content=choice.message.content or "",
                input_tokens=usage.prompt_tokens,
                output_tokens=usage.completion_tokens,
                model=self.model,
                finish_reason=choice.finish_reason or "unknown"
            )

        except Exception as e:
            self.logger.error("Ollama generation failed", error=str(e))
            raise ModelUnavailableError(self.model, str(e))

    async def generate_stream(
        self,
        request: GenerationRequest
    ) -> AsyncIterator[StreamingChunk]:
        """Generate with streaming."""
        try:
            client = await self._get_client()
            messages = []
            if request.system_prompt:
                messages.append({"role": "system", "content": request.system_prompt})
            messages.extend(request.messages)

            stream = await client.chat.completions.create(
                model=self.model,
                messages=messages,
                max_tokens=request.max_tokens,
                temperature=request.temperature,
                stream=True
            )

            async for chunk in stream:
                if chunk.choices and chunk.choices[0].delta.content:
                    yield StreamingChunk(content=chunk.choices[0].delta.content)
        except Exception as e:
            self.logger.error("Ollama streaming failed", error=str(e))
            raise ModelUnavailableError(self.model, str(e))