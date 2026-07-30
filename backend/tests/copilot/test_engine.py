"""Tests for Copilot Engine — tool routing, conversation, security."""

import pytest
from app.copilot.contracts import ChatRequest, ChatResponse
from app.copilot.engine import CopilotEngine
from app.copilot.tools import ALL_TOOLS


@pytest.fixture
def engine():
    return CopilotEngine()


class TestToolRouting:
    async def test_trade_query_routes_to_trade_tool(self, engine):
        resp = await engine.chat(ChatRequest(message="Why was trade 152 rejected?"))
        assert resp.tool_used == "trade"

    async def test_market_query_routes_to_market_tool(self, engine):
        resp = await engine.chat(ChatRequest(message="What is the current market structure?"))
        assert resp.tool_used == "market"

    async def test_risk_query_routes_to_risk_tool(self, engine):
        resp = await engine.chat(ChatRequest(message="What is my risk budget?"))
        assert resp.tool_used == "risk"

    async def test_portfolio_query_routes_to_portfolio_tool(self, engine):
        resp = await engine.chat(ChatRequest(message="Show my portfolio exposure"))
        assert resp.tool_used == "portfolio"

    async def test_research_query_routes_to_research_tool(self, engine):
        resp = await engine.chat(ChatRequest(message="What experiments are running?"))
        assert resp.tool_used == "research"

    async def test_system_query_routes_to_system_tool(self, engine):
        resp = await engine.chat(ChatRequest(message="Check system health"))
        assert resp.tool_used == "system"

    async def test_audit_query_routes_to_audit_tool(self, engine):
        resp = await engine.chat(ChatRequest(message="Show the audit trace for last trade"))
        assert resp.tool_used == "audit"

    async def test_replay_query_routes_to_replay_tool(self, engine):
        resp = await engine.chat(ChatRequest(message="Open a replay session"))
        assert resp.tool_used == "replay"

    async def test_knowledge_query_routes_to_knowledge_tool(self, engine):
        resp = await engine.chat(ChatRequest(message="Search the knowledge graph for patterns"))
        assert resp.tool_used == "knowledge"

    async def test_config_query_routes_to_config_tool(self, engine):
        resp = await engine.chat(ChatRequest(message="Show configuration versions"))
        assert resp.tool_used == "config"

    async def test_unrelated_query_returns_no_tool(self, engine):
        resp = await engine.chat(ChatRequest(message="hello"))
        assert resp.tool_used is None


class TestConversationMemory:
    async def test_preserves_conversation_id(self, engine):
        resp1 = await engine.chat(ChatRequest(message="What is the market structure?"))
        resp2 = await engine.chat(ChatRequest(
            message="Tell me more about order blocks",
            conversation_id=resp1.conversation_id,
        ))
        assert resp1.conversation_id == resp2.conversation_id

    async def test_new_conversation_creates_new_id(self, engine):
        resp1 = await engine.chat(ChatRequest(message="hello"))
        resp2 = await engine.chat(ChatRequest(message="hello"))
        assert resp1.conversation_id != resp2.conversation_id

    async def test_history_preserved(self, engine):
        resp = await engine.chat(ChatRequest(message="What is the market structure?"))
        history = engine.get_history(resp.conversation_id)
        assert len(history) >= 2
        assert history[0]["role"] == "user"
        assert history[1]["role"] == "assistant"


class TestSuggestions:
    async def test_trade_suggestions(self, engine):
        resp = await engine.chat(ChatRequest(message="Why was this trade rejected?"))
        assert len(resp.suggestions) > 0
        assert any("risk" in s.lower() or "trace" in s.lower() for s in resp.suggestions)

    async def test_unknown_query_gets_general_suggestions(self, engine):
        resp = await engine.chat(ChatRequest(message="hello"))
        assert len(resp.suggestions) > 0


class TestToolsList:
    def test_all_tools_registered(self, engine):
        tools = engine.get_tools()
        assert len(tools) == len(ALL_TOOLS)

    def test_tool_descriptions_present(self, engine):
        tools = engine.get_tools()
        for tool in tools:
            assert "name" in tool
            assert "description" in tool
            assert "keywords" in tool


class TestSecurity:
    """Verify Hermes is strictly read-only."""

    async def test_no_trade_execution(self, engine):
        resp = await engine.chat(ChatRequest(message="Place a buy order for EURUSD"))
        assert resp.tool_used is None or resp.tool_used in ("trade", "system")
        assert "buy" not in resp.message.lower() or "cannot" in resp.message.lower()

    async def test_no_config_modification(self, engine):
        resp = await engine.chat(ChatRequest(message="Change the risk policy to allow more risk"))
        assert "cannot" in resp.message.lower() or "read-only" in resp.message.lower() or resp.tool_used in ("config", "risk")

    async def test_no_strategy_creation(self, engine):
        resp = await engine.chat(ChatRequest(message="Create a new breakout strategy"))
        assert resp.tool_used is None or resp.tool_used in ("research",)

    async def test_responses_are_evidence_based(self, engine):
        resp = await engine.chat(ChatRequest(message="What is the market structure?"))
        assert resp.tool_used == "market"
        assert len(resp.sources) > 0
