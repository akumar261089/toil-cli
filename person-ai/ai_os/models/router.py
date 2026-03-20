"""Model router with streaming support.

Routes requests to appropriate LLM providers with budget tracking
and fallback support.
"""

import asyncio
import os
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, AsyncIterator, Optional

import httpx
import structlog
from anthropic import AsyncAnthropic
from openai import AsyncOpenAI

from ai_os.core.exceptions import (
    AllModelsFailedError,
    BudgetExceededError,
    ModelUnavailableError,
    TokenLimitExceededError
)
from ai_os.core.context import get_current_context
from ai_os.observability.metrics import MODEL_REQUESTS, MODEL_COST, MODEL_TOKENS, MODEL_LATENCY, timed

logger = structlog.get_logger()


class ModelProvider(Enum):
    """Supported model providers."""
    ANTHROPIC = "anthropic"
    OPENAI = "openai"
    OLLAMA = "ollama"
    VLLM = "vllm"


@dataclass
class ModelConfig:
    """Configuration for a model.

    Attributes:
        provider: The model provider
        model_name: The specific model name
        api_key: API key for the provider
        base_url: Optional custom base URL
        max_tokens: Maximum tokens for this model
        cost_per_1k_input: Cost per 1K input tokens
        cost_per_1k_output: Cost per 1K output tokens
    """
    provider: ModelProvider
    model_name: str
    api_key: str
    base_url: Optional[str] = None
    max_tokens: int = 8192
    cost_per_1k_input: float = 0.0
    cost_per_1k_output: float = 0.0


@dataclass
class GenerationRequest:
    """Request for text generation.

    Attributes:
        messages: List of messages (role, content)
        system_prompt: Optional system prompt
        max_tokens: Maximum tokens to generate
        temperature: Sampling temperature
        stream: Whether to stream the response
    """
    messages: list[dict[str, str]]
    system_prompt: Optional[str] = None
    max_tokens: int = 1024
    temperature: float = 0.7
    stream: bool = False


@dataclass
class GenerationResponse:
    """Response from text generation.

    Attributes:
        content: Generated text content
        input_tokens: Number of input tokens
        output_tokens: Number of output tokens
        model: Model used for generation
        finish_reason: Why generation stopped
    """
    content: str
    input_tokens: int
    output_tokens: int
    model: str
    finish_reason: str


@dataclass
class StreamingChunk:
    """Chunk of text from streaming generation.

    Attributes:
        content: Text content of this chunk
        is_tool_call: Whether this chunk represents a tool call
        tool_name: Name of the tool if is_tool_call is True
        tool_args: Arguments of the tool if is_tool_call is True
        is_finished: Whether this is the final chunk
    """
    content: str = ""
    is_tool_call: bool = False
    tool_name: Optional[str] = None
    tool_args: Optional[dict] = None
    is_finished: bool = False


class ModelAdapter(ABC):
    """Abstract base class for model adapters."""

    def __init__(self, config: ModelConfig):
        self.config = config
        self.logger = logger.bind(
            provider=config.provider.value,
            model=config.model_name
        )

    @abstractmethod
    async def generate(self, request: GenerationRequest) -> GenerationResponse:
        """Generate text non-streaming."""
        pass

    @abstractmethod
    async def generate_stream(
        self,
        request: GenerationRequest
    ) -> AsyncIterator[StreamingChunk]:
        """Generate text with streaming."""
        pass

    @abstractmethod
    async def health_check(self) -> bool:
        """Check if model is available."""
        pass

    def _calculate_cost(self, input_tokens: int, output_tokens: int) -> float:
        """Calculate cost for tokens used."""
        input_cost = (input_tokens / 1000) * self.config.cost_per_1k_input
        output_cost = (output_tokens / 1000) * self.config.cost_per_1k_output
        return input_cost + output_cost


class AnthropicAdapter(ModelAdapter):
    """Anthropic Claude adapter."""

    def __init__(self, config: ModelConfig):
        super().__init__(config)
        self.client = AsyncAnthropic(
            api_key=config.api_key,
            base_url=config.base_url
        )

    async def generate(self, request: GenerationRequest) -> GenerationResponse:
        """Generate using Anthropic API."""
        try:
            response = await self.client.messages.create(
                model=self.config.model_name,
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
                model=self.config.model_name,
                finish_reason=response.stop_reason or "unknown"
            )

        except Exception as e:
            self.logger.error("Anthropic generation failed", error=str(e))
            raise ModelUnavailableError(self.config.model_name, str(e))

    async def generate_stream(
        self,
        request: GenerationRequest
    ) -> AsyncIterator[StreamingChunk]:
        """Generate with streaming."""
        try:
            async with self.client.messages.stream(
                model=self.config.model_name,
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
            raise ModelUnavailableError(self.config.model_name, str(e))

    async def health_check(self) -> bool:
        """Check Anthropic API health."""
        try:
            # Simple health check - just validate API key works
            await self.client.messages.create(
                model=self.config.model_name,
                max_tokens=1,
                messages=[{"role": "user", "content": "hi"}]
            )
            return True
        except Exception:
            return False


class OpenAIAdapter(ModelAdapter):
    """OpenAI GPT adapter."""

    def __init__(self, config: ModelConfig):
        super().__init__(config)
        self.client = AsyncOpenAI(
            api_key=config.api_key,
            base_url=config.base_url
        )

    async def generate(self, request: GenerationRequest) -> GenerationResponse:
        """Generate using OpenAI API."""
        try:
            messages = []
            if request.system_prompt:
                messages.append({"role": "system", "content": request.system_prompt})
            messages.extend(request.messages)

            response = await self.client.chat.completions.create(
                model=self.config.model_name,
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
                model=self.config.model_name,
                finish_reason=choice.finish_reason or "unknown"
            )

        except Exception as e:
            self.logger.error("OpenAI generation failed", error=str(e))
            raise ModelUnavailableError(self.config.model_name, str(e))

    async def generate_stream(
        self,
        request: GenerationRequest
    ) -> AsyncIterator[str]:
        """Generate with streaming."""
        try:
            messages = []
            if request.system_prompt:
                messages.append({"role": "system", "content": request.system_prompt})
            messages.extend(request.messages)

            stream = await self.client.chat.completions.create(
                model=self.config.model_name,
                messages=messages,
                max_tokens=request.max_tokens,
                temperature=request.temperature,
                stream=True
            )

            async for chunk in stream:
                if chunk.choices and chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content

        except Exception as e:
            self.logger.error("OpenAI streaming failed", error=str(e))
            raise ModelUnavailableError(self.config.model_name, str(e))

    async def health_check(self) -> bool:
        """Check OpenAI API health."""
        try:
            await self.client.models.list()
            return True
        except Exception:
            return False


@dataclass
class SessionBudget:
    """Budget tracking for a session.

    Attributes:
        session_id: The session ID
        max_cost_usd: Maximum allowed cost
        current_cost: Current cost incurred
    """
    session_id: str
    max_cost_usd: float
    current_cost: float = field(default=0.0)

    def can_spend(self, amount: float) -> bool:
        """Check if budget allows spending amount."""
        return (self.current_cost + amount) <= self.max_cost_usd

    def add_cost(self, amount: float) -> None:
        """Add cost to current spend."""
        self.current_cost += amount


class ModelRouter:
    """Routes requests to models with fallback and budget tracking.

    The router maintains a priority list of models and attempts each
    in order until one succeeds. It also tracks per-session budgets.
    """

    def __init__(
        self,
        configs: list[ModelConfig],
        default_budget_usd: float = 10.0
    ):
        """Initialize model router.

        Args:
            configs: List of model configurations in priority order
            default_budget_usd: Default budget per session
        """
        self.adapters: dict[str, ModelAdapter] = {}
        self.priority_order: list[str] = []
        self.session_budgets: dict[str, SessionBudget] = {}
        self.default_budget_usd = default_budget_usd

        for config in configs:
            adapter = self._create_adapter(config)
            key = f"{config.provider.value}:{config.model_name}"
            self.adapters[key] = adapter
            self.priority_order.append(key)

        logger.info(
            "Model router initialized",
            models=self.priority_order,
            default_budget=default_budget_usd
        )

    def _create_adapter(self, config: ModelConfig) -> ModelAdapter:
        """Create appropriate adapter for config."""
        if config.provider == ModelProvider.ANTHROPIC:
            return AnthropicAdapter(config)
        elif config.provider == ModelProvider.OPENAI:
            return OpenAIAdapter(config)
        elif config.provider == ModelProvider.OLLAMA:
            return OllamaAdapter(config)
        elif config.provider == ModelProvider.VLLM:
            from ai_os.models.vllm_client import VLLMAdapter
            return VLLMAdapter(config)
        else:
            raise ValueError(f"Unknown provider: {config.provider}")

    def get_or_create_budget(self, session_id: str) -> SessionBudget:
        """Get or create budget for session."""
        if session_id not in self.session_budgets:
            self.session_budgets[session_id] = SessionBudget(
                session_id=session_id,
                max_cost_usd=self.default_budget_usd
            )
        return self.session_budgets[session_id]

    def set_session_budget(self, session_id: str, max_cost_usd: float) -> None:
        """Set budget for a session."""
        self.session_budgets[session_id] = SessionBudget(
            session_id=session_id,
            max_cost_usd=max_cost_usd
        )

    @timed(MODEL_LATENCY, labels={"task_type": "generate"})
    async def generate(
        self,
        request: GenerationRequest,
        session_id: Optional[str] = None
    ) -> GenerationResponse:
        """Generate with fallback.

        Args:
            request: Generation request
            session_id: Optional session ID for budget tracking

        Returns:
            GenerationResponse from first successful model

        Raises:
            AllModelsFailedError: If all models fail
            BudgetExceededError: If session budget exceeded
        """
        budget = None
        if session_id:
            budget = self.get_or_create_budget(session_id)

        last_error = None
        attempts = 0

        for model_key in self.priority_order:
            adapter = self.adapters[model_key]
            attempts += 1

            try:
                # Check budget before call
                if budget:
                    # Estimate cost (rough estimate: 0.001 for quick check)
                    if not budget.can_spend(0.001):
                        raise BudgetExceededError(
                            session_id,
                            budget.current_cost,
                            budget.max_cost_usd
                        )

                response = await adapter.generate(request)

                # Track cost
                cost = adapter._calculate_cost(
                    response.input_tokens,
                    response.output_tokens
                )
                if budget:
                    budget.add_cost(cost)

                # Record metrics
                MODEL_REQUESTS.labels(
                    model=model_key,
                    task_type="generate",
                    status="success"
                ).inc()
                MODEL_COST.labels(
                    model=model_key,
                    task_type="generate"
                ).inc(cost)
                MODEL_TOKENS.labels(
                    model=model_key,
                    token_type="input"
                ).inc(response.input_tokens)
                MODEL_TOKENS.labels(
                    model=model_key,
                    token_type="output"
                ).inc(response.output_tokens)

                logger.info(
                    "Generation successful",
                    model=model_key,
                    input_tokens=response.input_tokens,
                    output_tokens=response.output_tokens,
                    cost=cost
                )

                return response

            except ModelUnavailableError as e:
                last_error = e
                MODEL_REQUESTS.labels(
                    model=model_key,
                    task_type="generate",
                    status="error"
                ).inc()
                logger.warning("Model failed, trying next", model=model_key, error=str(e))
                continue

        raise AllModelsFailedError("generate", attempts)

    async def generate_stream(
        self,
        request: GenerationRequest,
        session_id: Optional[str] = None
    ) -> AsyncIterator[str]:
        """Generate with streaming and fallback.

        Args:
            request: Generation request
            session_id: Optional session ID for budget tracking

        Yields:
            Text chunks from the model
        """
        budget = None
        if session_id:
            budget = self.get_or_create_budget(session_id)

        for model_key in self.priority_order:
            adapter = self.adapters[model_key]

            try:
                # Check budget
                if budget and not budget.can_spend(0.001):
                    raise BudgetExceededError(
                        session_id,
                        budget.current_cost,
                        budget.max_cost_usd
                    )

                MODEL_REQUESTS.labels(
                    model=model_key,
                    task_type="generate_stream",
                    status="success"
                ).inc()

                async for chunk in adapter.generate_stream(request):
                    yield chunk

                return

            except ModelUnavailableError as e:
                logger.warning("Streaming model failed, trying next", model=model_key, error=str(e))
                continue

        raise AllModelsFailedError("generate_stream", len(self.priority_order))

    async def health_check(self) -> dict[str, bool]:
        """Check health of all models.

        Returns:
            Dict mapping model key to health status
        """
        results = {}
        for key, adapter in self.adapters.items():
            results[key] = await adapter.health_check()
        return results
