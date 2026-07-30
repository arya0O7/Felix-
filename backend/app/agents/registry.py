"""Agent Registry — manages all specialized agents and their routing."""

from __future__ import annotations

import logging
from typing import Any

from app.agents.base import BaseAgent, AgentContext, AgentResponse
from app.agents.market_analyst import MarketAnalystAgent
from app.agents.risk_analyst import RiskAnalystAgent
from app.agents.portfolio_analyst import PortfolioAnalystAgent
from app.agents.execution_analyst import ExecutionAnalystAgent
from app.agents.research_analyst import ResearchAnalystAgent
from app.agents.audit_analyst import AuditAnalystAgent
from app.agents.operations_analyst import OperationsAnalystAgent
from app.agents.knowledge_analyst import KnowledgeAnalystAgent

logger = logging.getLogger(__name__)

ALL_AGENTS: list[type[BaseAgent]] = [
    MarketAnalystAgent,
    RiskAnalystAgent,
    PortfolioAnalystAgent,
    ExecutionAnalystAgent,
    ResearchAnalystAgent,
    AuditAnalystAgent,
    OperationsAnalystAgent,
    KnowledgeAnalystAgent,
]


class AgentRegistry:
    """Central registry for all AI agents. Routes queries to the right agents."""

    def __init__(self) -> None:
        self._agents: dict[str, BaseAgent] = {}
        for cls in ALL_AGENTS:
            agent = cls()
            self._agents[agent.name] = agent

    def get_agent(self, name: str) -> BaseAgent | None:
        return self._agents.get(name)

    def list_agents(self) -> list[dict[str, Any]]:
        return [{
            "name": a.name, "description": a.description,
            "capabilities": a.capabilities,
            "permissions": a.required_permissions,
            "tools": a.tools,
        } for a in self._agents.values()]

    def find_agents_for_query(self, query: str, top_k: int = 3) -> list[BaseAgent]:
        """Find the best matching agents for a query."""
        scored = [(a, a.can_handle(query)) for a in self._agents.values()]
        scored.sort(key=lambda x: x[1], reverse=True)
        return [a for a, s in scored if s > 0][:top_k]

    def get_capabilities(self) -> list[dict[str, Any]]:
        return [{agent.name: agent.capabilities} for agent in self._agents.values()]


_registry: AgentRegistry | None = None


def get_agent_registry() -> AgentRegistry:
    global _registry
    if _registry is None:
        _registry = AgentRegistry()
    return _registry
