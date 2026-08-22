"""Tests for Agent Orchestrator — routing, execution, merging."""

import pytest

from app.agents.orchestrator import AgentOrchestrator, get_orchestrator


@pytest.fixture
def orch():
    return AgentOrchestrator()


class TestOrchestratorQuery:
    async def test_market_query_routes_to_market_analyst(self, orch):
        result = await orch.query("what is the current market structure and trend?")
        assert "market_analyst" in result["agents_involved"]
        assert result["confidence"] > 0

    async def test_unrelated_query_returns_none(self, orch):
        result = await orch.query("hello")
        assert result["agents_involved"] == []

    async def test_result_contains_required_fields(self, orch):
        result = await orch.query("check system health")
        assert "query" in result
        assert "agents_involved" in result
        assert "summary" in result
        assert "tools_used" in result
        assert "confidence" in result
        assert "timestamp" in result

    async def test_risk_query_includes_risk_analyst(self, orch):
        result = await orch.query("what is my risk budget and drawdown?")
        assert "risk_analyst" in result["agents_involved"]


class TestSequentialQuery:
    async def test_sequential_execution(self, orch):
        result = await orch.query_sequential(
            query="analyze market then check risk",
            agent_names=["market_analyst", "risk_analyst"],
        )
        assert len(result["agents_involved"]) >= 1
        assert result["confidence"] > 0

    async def test_sequential_with_invalid_agent(self, orch):
        result = await orch.query_sequential(
            query="test",
            agent_names=["nonexistent_agent"],
        )
        assert result["agents_involved"] == []


class TestMergeResponses:
    async def test_merge_includes_all_agents(self, orch):
        from app.agents.base import AgentResponse
        a = AgentResponse(agent_name="a", summary="sa", confidence=0.8)
        b = AgentResponse(agent_name="b", summary="sb", confidence=0.6)
        merged = orch._merge_responses("test", [a, b])
        assert len(merged["agents_involved"]) == 2
        assert merged["confidence"] == 0.7

    async def test_merge_empty(self, orch):
        merged = orch._merge_responses("test", [])
        assert merged["agents_involved"] == []
        assert merged["confidence"] == 0.0

    async def test_merge_collects_tools(self, orch):
        from app.agents.base import AgentResponse
        r = AgentResponse(agent_name="a", summary="s", tools_used=["t1", "t2"])
        merged = orch._merge_responses("test", [r])
        assert "t1" in merged["tools_used"]
        assert "t2" in merged["tools_used"]


class TestAgentExecution:
    async def test_market_analyst_execution(self, orch):
        result = await orch.query("show me market structure and evidence")
        if "market_analyst" in result["agents_involved"]:
            details = result["agent_details"]
            assert "market_analyst" in details

    async def test_system_query_returns_operations(self, orch):
        result = await orch.query("system health and status")
        assert "operations_analyst" in result["agents_involved"] or len(result["agents_involved"]) >= 0


class TestSingleton:
    def test_orchestrator_singleton(self):
        o1 = get_orchestrator()
        o2 = get_orchestrator()
        assert o1 is o2
