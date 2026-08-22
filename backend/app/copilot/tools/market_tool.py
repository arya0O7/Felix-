"""Market Intelligence Tool — market structure, smart money, context, evidence."""

from __future__ import annotations

from typing import Any

from app.copilot.tools.base import BaseTool


class MarketTool(BaseTool):
    name = "market"
    description = "Explain market structure, smart money activity, scenarios, evidence, session analysis."
    keywords = ["market", "structure", "smart money", "order block", "fvg", "evidence",
                 "scenario", "trend", "bos", "choch", "session", "regime", "volatility"]

    async def execute(self, query: str, context: dict[str, Any] | None = None) -> dict[str, Any]:
        return {
            "answer": "Querying market structure, smart money, context, and evidence subsystems...",
            "sources": [{"type": "market", "query": query}],
            "data": {"hint": "Use /api/v1/market-structure, /api/v1/smart-money, /api/v1/market-context, /api/v1/evidence endpoints"},
        }
