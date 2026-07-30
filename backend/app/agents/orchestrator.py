"""Agent Orchestrator — coordinates agents, delegates tasks, merges responses."""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone
from typing import Any

from app.agents.base import AgentContext, AgentResponse
from app.agents.registry import get_agent_registry

logger = logging.getLogger(__name__)


class AgentOrchestrator:
    """Central orchestration service for multi-agent collaboration.

    Receives user requests, determines required agents, routes tasks,
    merges responses, and returns unified results.
    Supports sequential workflows and parallel execution.
    """

    def __init__(self) -> None:
        self._registry = get_agent_registry()

    async def query(self, query: str, conversation_id: str | None = None,
                    user_id: str | None = None) -> dict[str, Any]:
        """Process a user query through the multi-agent pipeline."""
        agents = self._registry.find_agents_for_query(query)

        if not agents:
            return self._no_agent_response(query)

        context = AgentContext(
            query=query,
            user_id=user_id,
            conversation_id=conversation_id,
        )

        # Run agents in parallel
        tasks = [agent.execute(context) for agent in agents]
        responses = await asyncio.gather(*tasks, return_exceptions=True)

        # Collect results
        results: list[AgentResponse] = []
        for r in responses:
            if isinstance(r, AgentResponse):
                results.append(r)
            elif isinstance(r, Exception):
                logger.warning("Agent exception: %s", r)

        return self._merge_responses(query, results)

    async def query_sequential(self, query: str, agent_names: list[str],
                                user_id: str | None = None) -> dict[str, Any]:
        """Process a query through specific agents in sequence.

        Each agent receives the previous agents' results as context.
        """
        context = AgentContext(query=query, user_id=user_id)
        results: list[AgentResponse] = []

        for name in agent_names:
            agent = self._registry.get_agent(name)
            if not agent:
                continue
            # Pass previous results as context
            context.intermediate_results = {r.agent_name: r.details for r in results}
            try:
                response = await agent.execute(context)
                results.append(response)
            except Exception as e:
                results.append(AgentResponse(
                    agent_name=name, summary=f"Error: {e}", error=str(e),
                ))

        return self._merge_responses(query, results)

    def _merge_responses(self, query: str, results: list[AgentResponse]) -> dict[str, Any]:
        """Merge multiple agent responses into a unified result."""
        all_tools: set[str] = set()
        all_evidence: list[dict] = []
        total_confidence = 0.0
        agent_summaries: dict[str, str] = {}

        for r in results:
            agent_summaries[r.agent_name] = r.summary
            all_tools.update(r.tools_used)
            all_evidence.extend(r.evidence)
            total_confidence += r.confidence

        n = max(len(results), 1)
        unified_summary = " | ".join(
            f"[{name}] {summary}" for name, summary in agent_summaries.items()
        )

        return {
            "query": query,
            "agents_involved": [r.agent_name for r in results],
            "summary": unified_summary,
            "agent_details": {r.agent_name: {
                "summary": r.summary,
                "details": r.details,
                "tools_used": r.tools_used,
                "confidence": r.confidence,
            } for r in results},
            "tools_used": sorted(all_tools),
            "evidence_count": len(all_evidence),
            "confidence": round(total_confidence / n, 2),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    def _no_agent_response(self, query: str) -> dict[str, Any]:
        return {
            "query": query,
            "agents_involved": [],
            "summary": "I'm not sure which agent can help with that. Try asking about markets, risk, portfolio, execution, research, audit, operations, or knowledge.",
            "tools_used": [],
            "evidence_count": 0,
            "confidence": 0.0,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }


_orchestrator: AgentOrchestrator | None = None


def get_orchestrator() -> AgentOrchestrator:
    global _orchestrator
    if _orchestrator is None:
        _orchestrator = AgentOrchestrator()
    return _orchestrator
