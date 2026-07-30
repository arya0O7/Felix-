"""Tests for LLM Gateway — provider routing, health, fallback."""

import pytest
from app.ai.gateway import (
    LLMGateway, LLMRequest, LLMResponse,
    OpenAIProvider, AnthropicProvider, OllamaProvider, MockProvider,
    get_gateway,
)


class TestMockProvider:
    async def test_generate_returns_response(self):
        provider = MockProvider()
        resp = await provider.generate(LLMRequest(prompt="hello"))
        assert "Mock response" in resp.content
        assert resp.provider == "mock"
        assert resp.input_tokens > 0

    async def test_health_check(self):
        provider = MockProvider()
        assert await provider.health_check() is True


class TestGateway:
    def test_register_provider(self):
        gw = LLMGateway()
        gw.register_provider(MockProvider())
        assert gw._providers.get("mock") is not None

    def test_set_default(self):
        gw = LLMGateway()
        gw.register_provider(MockProvider())
        gw.set_default("mock")
        assert gw._default_provider == "mock"

    def test_map_model(self):
        gw = LLMGateway()
        gw.register_provider(MockProvider())
        gw.map_model("gpt-5.5", "mock")
        assert gw._model_map["gpt-5.5"] == "mock"

    async def test_generate_mock(self):
        gw = LLMGateway()
        gw.register_provider(MockProvider())
        gw.set_default("mock")
        resp = await gw.generate(LLMRequest(prompt="test"))
        assert resp.provider == "mock"
        assert "Mock response" in resp.content

    async def test_generate_with_model_mapping(self):
        gw = LLMGateway()
        gw.register_provider(MockProvider())
        gw.map_model("gpt-5.5", "mock")
        resp = await gw.generate(LLMRequest(prompt="test", model="gpt-5.5"))
        assert resp.provider == "mock"

    async def test_health(self):
        gw = LLMGateway()
        gw.register_provider(MockProvider())
        health = await gw.health()
        assert health["mock"] is True

    async def test_unknown_model_falls_back(self):
        gw = LLMGateway()
        gw.register_provider(MockProvider())
        gw.set_default("mock")
        resp = await gw.generate(LLMRequest(prompt="test", model="nonexistent"))
        assert resp.provider == "mock"


class TestGlobalGateway:
    def test_singleton(self):
        gw1 = get_gateway()
        gw2 = get_gateway()
        assert gw1 is gw2
