"""Market Analyst — analyzes market conditions, structure, smart money, evidence."""

from __future__ import annotations

from typing import Any

from app.agents.base import AgentContext, AgentResponse, BaseAgent


class MarketAnalystAgent(BaseAgent):
    name = "market_analyst"
    description = "Analyze current market conditions, structure, smart money, evidence, and scenarios."
    capabilities = ["market", "structure", "trend", "bos", "choch", "order block", "fvg",
                    "liquidity", "evidence", "scenario", "session", "regime", "volatility"]
    required_permissions = ["read:market"]
    tools = ["market_context", "evidence", "scenarios"]

    async def execute(self, context: AgentContext) -> AgentResponse:
        all_tools: list[str] = []
        all_evidence: list[dict[str, Any]] = []
        details: dict[str, Any] = {}

        try:
            from app.ai.tools import get_tool_registry
            from app.ai.tools.registry import register_all_tools
            register_all_tools()
            registry = get_tool_registry()

            # Market context
            mc_result = await registry.execute("market_context", {})
            data = mc_result.get("result", {})
            snapshots = data if isinstance(data, list) else data.get("snapshots", [])
            if snapshots:
                details["market_context"] = snapshots[:3]
                all_tools.append("market_context")
            all_evidence.append({"source": "market_context", "data": data})

            # Evidence
            ev_result = await registry.execute("evidence", {"limit": 10})
            items = ev_result.get("result", [])
            if isinstance(items, list) and items:
                details["evidence"] = items[:5]
                all_tools.append("evidence")

            # Scenarios
            sc_result = await registry.execute("scenarios", {"limit": 10})
            scenarios = sc_result.get("result", [])
            if isinstance(scenarios, list) and scenarios:
                details["scenarios"] = scenarios[:5]
                all_tools.append("scenarios")

        except Exception as e:
            return AgentResponse(
                agent_name=self.name,
                summary=f"Error querying market systems: {e}",
                error=str(e),
            )

        summary = self._build_summary(details)
        confidence = min(0.9, 0.4 + 0.1 * len(all_tools))
        return AgentResponse(
            agent_name=self.name,
            summary=summary,
            details=details,
            tools_used=all_tools,
            evidence=all_evidence,
            confidence=confidence,
        )

    @staticmethod
    def _build_summary(d: dict) -> str:
        parts = []
        ctx = d.get("market_context", [])
        if ctx:
            c = ctx[0]
            parts.append(f"Regime: {c.get('regime', 'N/A')}, Session: {c.get('session', 'N/A')}")
        ev = d.get("evidence", [])
        if ev:
            parts.append(f"Active evidence: {len(ev)} items")
        sc = d.get("scenarios", [])
        if sc:
            parts.append(f"Active scenarios: {len(sc)}")
        return " | ".join(parts) if parts else "No market data available."
