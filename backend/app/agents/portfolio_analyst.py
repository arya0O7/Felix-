"""Portfolio Analyst — capital allocation, exposure, diversification."""

from __future__ import annotations
from typing import Any
from app.agents.base import BaseAgent, AgentContext, AgentResponse


class PortfolioAnalystAgent(BaseAgent):
    name = "portfolio_analyst"
    description = "Analyze capital allocation, exposure, diversification, position sizing, portfolio health."
    capabilities = ["portfolio", "position", "exposure", "allocation", "diversif", "capital", "holding"]
    required_permissions = ["read:portfolio"]
    tools = ["portfolio"]

    async def execute(self, context: AgentContext) -> AgentResponse:
        try:
            from app.ai.tools import get_tool_registry
            from app.ai.tools.registry import register_all_tools
            register_all_tools()
            registry = get_tool_registry()
            result = await registry.execute("portfolio", {})
            data = result.get("result", {})
            positions = data.get("positions", [])
            summary = f"Open positions: {len(positions)}"
            if positions:
                total_pnl = sum(p.get("pnl", 0) or 0 for p in positions)
                summary += f" | Unrealized P&L: {total_pnl:.2f}"
            return AgentResponse(
                agent_name=self.name, summary=summary,
                details={"positions": positions, "total_positions": len(positions)},
                tools_used=["portfolio"],
            )
        except Exception as e:
            return AgentResponse(agent_name=self.name, summary="Portfolio query error", error=str(e))
