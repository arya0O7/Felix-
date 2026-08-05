"""LLM Gateway — abstracts all language model providers."""

from __future__ import annotations

import logging
import os
import time
from dataclasses import dataclass, field
from typing import Any

logger = logging.getLogger(__name__)


@dataclass
class LLMResponse:
    """Standardized response from any LLM provider."""
    content: str
    model: str
    provider: str
    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float = 0.0
    latency_ms: float = 0.0
    tool_calls: list[dict[str, Any]] = field(default_factory=list)
    finish_reason: str = "stop"


@dataclass
class LLMRequest:
    """Standardized request to any LLM provider."""
    prompt: str
    model: str | None = None
    system: str | None = None
    temperature: float = 0.2
    max_tokens: int = 4096
    tools: list[dict[str, Any]] | None = None
    tool_choice: str | None = None
    metadata: dict[str, Any] | None = None


# --- Provider Implementations ---


class BaseLLMProvider:
    """Abstract base for LLM providers."""
    name: str = "base"

    async def generate(self, request: LLMRequest) -> LLMResponse:
        raise NotImplementedError

    async def health_check(self) -> bool:
        return True


class OpenAIProvider(BaseLLMProvider):
    """OpenAI API provider (GPT-5.5, GPT-4.1, etc.)."""
    name = "openai"

    def __init__(self, api_key: str, base_url: str | None = None) -> None:
        self._api_key = api_key
        self._base_url = base_url

    async def generate(self, request: LLMRequest) -> LLMResponse:
        try:
            import openai
            client = openai.AsyncOpenAI(api_key=self._api_key, base_url=self._base_url)
            kwargs: dict[str, Any] = {
                "model": request.model or os.environ.get("HERMES_AI_DEFAULT_MODEL", "auto/best-fast"),
                "messages": self._build_messages(request),
                "temperature": request.temperature,
                "max_tokens": request.max_tokens,
            }
            if request.tools:
                kwargs["tools"] = request.tools
            if request.tool_choice:
                kwargs["tool_choice"] = request.tool_choice

            t0 = time.monotonic()
            resp = await client.chat.completions.create(**kwargs)
            latency = (time.monotonic() - t0) * 1000

            choice = resp.choices[0]
            tool_calls = []
            if choice.message.tool_calls:
                for tc in choice.message.tool_calls:
                    tool_calls.append({
                        "id": tc.id,
                        "function": {"name": tc.function.name, "arguments": tc.function.arguments},
                    })

            return LLMResponse(
                content=choice.message.content or "",
                model=resp.model,
                provider="openai",
                input_tokens=resp.usage.prompt_tokens if resp.usage else 0,
                output_tokens=resp.usage.completion_tokens if resp.usage else 0,
                latency_ms=latency,
                tool_calls=tool_calls,
                finish_reason=choice.finish_reason or "stop",
            )
        except ImportError:
            logger.warning("openai package not installed")
            return LLMResponse(content="", model=request.model or "", provider="openai", finish_reason="error")

    def _build_messages(self, request: LLMRequest) -> list[dict]:
        msgs = []
        if request.system:
            msgs.append({"role": "system", "content": request.system})
        msgs.append({"role": "user", "content": request.prompt})
        return msgs


class AnthropicProvider(BaseLLMProvider):
    """Anthropic Claude provider."""
    name = "anthropic"

    def __init__(self, api_key: str) -> None:
        self._api_key = api_key

    async def generate(self, request: LLMRequest) -> LLMResponse:
        try:
            import anthropic
            client = anthropic.AsyncAnthropic(api_key=self._api_key)
            t0 = time.monotonic()
            resp = await client.messages.create(
                model=request.model or "claude-sonnet-4-20250514",
                max_tokens=request.max_tokens,
                temperature=request.temperature,
                system=request.system or "You are a helpful AI assistant.",
                messages=[{"role": "user", "content": request.prompt}],
            )
            latency = (time.monotonic() - t0) * 1000

            return LLMResponse(
                content=resp.content[0].text if resp.content else "",
                model=resp.model,
                provider="anthropic",
                input_tokens=resp.usage.input_tokens if resp.usage else 0,
                output_tokens=resp.usage.output_tokens if resp.usage else 0,
                latency_ms=latency,
                finish_reason=resp.stop_reason or "stop",
            )
        except ImportError:
            logger.warning("anthropic package not installed")
            return LLMResponse(content="", model=request.model or "", provider="anthropic", finish_reason="error")


class OllamaProvider(BaseLLMProvider):
    """Local Ollama provider for private inference."""
    name = "ollama"

    def __init__(self, base_url: str = "http://localhost:11434") -> None:
        self._base_url = base_url

    async def generate(self, request: LLMRequest) -> LLMResponse:
        try:
            import httpx
            t0 = time.monotonic()
            async with httpx.AsyncClient() as client:
                resp = await client.post(
                    f"{self._base_url}/api/chat",
                    json={
                        "model": request.model or "llama3",
                        "messages": self._build_messages(request),
                        "stream": False,
                    },
                    timeout=120,
                )
                data = resp.json()
            latency = (time.monotonic() - t0) * 1000
            return LLMResponse(
                content=data.get("message", {}).get("content", ""),
                model=request.model or "llama3",
                provider="ollama",
                input_tokens=data.get("prompt_eval_count", 0),
                output_tokens=data.get("eval_count", 0),
                latency_ms=latency,
            )
        except Exception as e:
            logger.warning("Ollama error: %s", e)
            return LLMResponse(content="", model=request.model or "", provider="ollama", finish_reason="error")

    def _build_messages(self, request: LLMRequest) -> list[dict]:
        msgs = []
        if request.system:
            msgs.append({"role": "system", "content": request.system})
        msgs.append({"role": "user", "content": request.prompt})
        return msgs


class GeminiProvider(BaseLLMProvider):
    """Google Gemini API provider."""
    name = "gemini"

    def __init__(self, api_key: str) -> None:
        self._api_key = api_key

    async def generate(self, request: LLMRequest) -> LLMResponse:
        try:
            import google.generativeai as genai
            genai.configure(api_key=self._api_key)
            model = genai.GenerativeModel(request.model or "gemini-2.0-flash")
            t0 = time.monotonic()
            resp = model.generate_content(request.prompt)
            latency = (time.monotonic() - t0) * 1000
            return LLMResponse(
                content=resp.text,
                model=request.model or "gemini-2.0-flash",
                provider="gemini",
                input_tokens=resp.usage_metadata.prompt_token_count if resp.usage_metadata else 0,
                output_tokens=resp.usage_metadata.candidates_token_count if resp.usage_metadata else 0,
                latency_ms=latency,
            )
        except ImportError:
            logger.warning("google.generativeai not installed")
            return LLMResponse(content="", model=request.model or "", provider="gemini", finish_reason="error")
        except Exception as e:
            return LLMResponse(content="", model=request.model or "", provider="gemini", finish_reason="error")


class OpenRouterProvider(BaseLLMProvider):
    """OpenRouter API provider — routes to any model through OpenRouter."""
    name = "openrouter"

    def __init__(self, api_key: str) -> None:
        self._api_key = api_key

    async def generate(self, request: LLMRequest) -> LLMResponse:
        try:
            import httpx
            t0 = time.monotonic()
            msgs = []
            if request.system:
                msgs.append({"role": "system", "content": request.system})
            msgs.append({"role": "user", "content": request.prompt})
            async with httpx.AsyncClient() as client:
                resp = await client.post(
                    "https://openrouter.ai/api/v1/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self._api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": request.model or "openai/gpt-4o",
                        "messages": msgs,
                        "temperature": request.temperature,
                        "max_tokens": request.max_tokens,
                    },
                    timeout=120,
                )
                data = resp.json()
            latency = (time.monotonic() - t0) * 1000
            choice = data["choices"][0]
            usage = data.get("usage", {})
            return LLMResponse(
                content=choice["message"]["content"],
                model=data.get("model", request.model or ""),
                provider="openrouter",
                input_tokens=usage.get("prompt_tokens", 0),
                output_tokens=usage.get("completion_tokens", 0),
                latency_ms=latency,
            )
        except Exception as e:
            logger.warning("OpenRouter error: %s", e)
            return LLMResponse(content="", model=request.model or "", provider="openrouter", finish_reason="error")


class MockProvider(BaseLLMProvider):
    """Mock provider for testing."""
    name = "mock"

    async def generate(self, request: LLMRequest) -> LLMResponse:
        return LLMResponse(
            content=f"Mock response for: {request.prompt[:100]}",
            model=request.model or "mock-model",
            provider="mock",
            input_tokens=10,
            output_tokens=20,
            latency_ms=5.0,
        )


# --- Gateway ---


class LLMGateway:
    """Single entry point for all LLM operations.

    No other component should call an LLM directly.
    Routes requests to the appropriate provider based on model/config.
    """

    def __init__(self) -> None:
        self._providers: dict[str, BaseLLMProvider] = {}
        self._model_map: dict[str, str] = {}  # model_name → provider_name
        self._default_provider: str = "mock"

    def register_provider(self, provider: BaseLLMProvider) -> None:
        self._providers[provider.name] = provider
        logger.info("Registered LLM provider: %s", provider.name)

    def set_default(self, provider_name: str) -> None:
        self._default_provider = provider_name

    def map_model(self, model: str, provider: str) -> None:
        """Map a model name to a provider (e.g., 'gpt-5.5' → 'openai')."""
        self._model_map[model] = provider

    def _resolve_provider(self, model: str | None) -> BaseLLMProvider:
        if model and model in self._model_map:
            provider_name = self._model_map[model]
        else:
            provider_name = self._default_provider
        return self._providers.get(provider_name, MockProvider())

    async def generate(self, request: LLMRequest) -> LLMResponse:
        """Route LLM request to appropriate provider."""
        provider = self._resolve_provider(request.model)
        try:
            return await provider.generate(request)
        except Exception as e:
            logger.error("LLM provider %s failed: %s", provider.name, e)
            return LLMResponse(
                content=f"Error: {e}",
                model=request.model or "",
                provider=provider.name,
                finish_reason="error",
            )

    async def health(self) -> dict[str, bool]:
        """Check health of all registered providers."""
        results = {}
        for name, provider in self._providers.items():
            try:
                results[name] = await provider.health_check()
            except Exception:
                results[name] = False
        return results


# --- Global Gateway ---


_gateway: LLMGateway | None = None


def get_gateway() -> LLMGateway:
    global _gateway
    if _gateway is None:
        _gateway = LLMGateway()
        # Register Hermes X Ai (OpenAI compatible) endpoint
        api_key = os.environ.get("OPENAI_API_KEY")
        if not api_key:
            raise ValueError(
                "OPENAI_API_KEY environment variable is required. "
                "Please set it before running the application."
            )
        base_url = os.environ.get("OPENAI_BASE_URL", "http://localhost:20128/v1")
        openai_provider = OpenAIProvider(api_key=api_key, base_url=base_url)
        _gateway.register_provider(openai_provider)
        _gateway.map_model("auto/best-fast", "openai")
        _gateway.set_default("openai")
    return _gateway
