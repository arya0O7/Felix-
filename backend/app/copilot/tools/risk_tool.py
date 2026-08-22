"""Risk Intelligence Tool."""

from __future__ import annotations

from typing import Any

from app.copilot.tools.base import BaseTool


class RiskTool(BaseTool):
    name = "risk"
    description = "Explain risk rejections, risk budget, drawdown, portfolio constraints."
    keywords = ["risk", "rejected", "drawdown", "budget", "constraint", "committee", "veto"]

    async def execute(self, query: str, context: dict[str, Any] | None = None) -> dict[str, Any]:
        return {
            "answer": "Querying risk committee for rejection history, drawdown status, and constraint state...",
            "sources": [{"type": "risk", "query": query}],
            "data": {"hint": "Use /api/v1/risk/approvals and /api/v1/risk/policies endpoints"},
        }
