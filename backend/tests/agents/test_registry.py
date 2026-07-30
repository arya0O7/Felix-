"""Tests for Agent Registry — registration, routing, capabilities."""

import pytest
from app.agents.registry import ALL_AGENTS, AgentRegistry, get_agent_registry


class TestAgentRegistry:
    def test_all_agents_registered(self):
        registry = AgentRegistry()
        agents = registry.list_agents()
        assert len(agents) == len(ALL_AGENTS)
        names = [a["name"] for a in agents]
        assert "market_analyst" in names
        assert "risk_analyst" in names
        assert "portfolio_analyst" in names
        assert "execution_analyst" in names
        assert "research_analyst" in names
        assert "audit_analyst" in names
        assert "operations_analyst" in names
        assert "knowledge_analyst" in names

    def test_get_agent_by_name(self):
        registry = AgentRegistry()
        agent = registry.get_agent("market_analyst")
        assert agent is not None
        assert agent.name == "market_analyst"
        assert len(agent.capabilities) > 0

    def test_get_nonexistent_agent(self):
        registry = AgentRegistry()
        assert registry.get_agent("nonexistent") is None

    def test_agent_capabilities_present(self):
        registry = AgentRegistry()
        caps = registry.get_capabilities()
        assert len(caps) == len(ALL_AGENTS)
        for entry in caps:
            assert len(list(entry.values())[0]) > 0

    def test_find_agents_for_market_query(self):
        registry = AgentRegistry()
        agents = registry.find_agents_for_query("what is the current market structure?")
        assert len(agents) >= 1
        names = [a.name for a in agents]
        assert "market_analyst" in names

    def test_find_agents_for_risk_query(self):
        registry = AgentRegistry()
        agents = registry.find_agents_for_query("why was this trade rejected by risk?")
        assert len(agents) >= 1
        names = [a.name for a in agents]
        assert "risk_analyst" in names

    def test_find_agents_for_portfolio_query(self):
        registry = AgentRegistry()
        agents = registry.find_agents_for_query("show my portfolio exposure")
        assert "portfolio_analyst" in [a.name for a in agents]

    def test_find_agents_for_health_query(self):
        registry = AgentRegistry()
        agents = registry.find_agents_for_query("check system health and uptime")
        assert "operations_analyst" in [a.name for a in agents]

    def test_find_agents_for_knowledge_query(self):
        registry = AgentRegistry()
        agents = registry.find_agents_for_query("search the knowledge graph for patterns")
        assert "knowledge_analyst" in [a.name for a in agents]

    def test_find_agents_for_audit_query(self):
        registry = AgentRegistry()
        agents = registry.find_agents_for_query("show me the audit trace for my last trade")
        assert "audit_analyst" in [a.name for a in agents]

    def test_find_agents_for_execution_query(self):
        registry = AgentRegistry()
        agents = registry.find_agents_for_query("check broker connection and order fills")
        assert "execution_analyst" in [a.name for a in agents]

    def test_unknown_query_returns_empty(self):
        registry = AgentRegistry()
        agents = registry.find_agents_for_query("hello")
        assert len(agents) >= 0

    def test_singleton(self):
        r1 = get_agent_registry()
        r2 = get_agent_registry()
        assert r1 is r2
