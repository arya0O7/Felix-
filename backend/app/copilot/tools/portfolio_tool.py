"""Portfolio Intelligence Tool."""

from __future__ import annotations

from typing import Any

from app.copilot.tools.base import BaseTool


class PortfolioTool(BaseTool):
    name = "portfolio"
    description = "Answer questions about portfolio exposure, risk utilization, diversification, capital allocation."
    keywords = ["portfolio", "exposure", "allocation", "diversif", "capital", "holdings"]

    async def execute(self, query: str, context: dict[str, Any] | None = None) -> dict[str, Any]:
        return {
            "answer": "Querying portfolio state for current exposure, allocation, and risk metrics...",
            "sources": [{"type": "portfolio", "query": query}],
            "data": {"hint": "Use /api/v1/execution/positions and /api/v1/paper/positions for portfolio data"},
        }
