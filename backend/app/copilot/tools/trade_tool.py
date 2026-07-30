"""Trade Intelligence Tool — queries decision, strategy, execution history."""

from __future__ import annotations

from typing import Any

from app.copilot.tools.base import BaseTool


class TradeTool(BaseTool):
    name = "trade"
    description = "Search and explain trades, decisions, strategies, and executions."
    keywords = ["trade", "trades", "order", "orders", "decision", "execute", "filled",
                 "buy", "sell", "position", "ticket", "pnl", "profit"]

    async def execute(self, query: str, context: dict[str, Any] | None = None) -> dict[str, Any]:
        ctx = context or {}
        sources = []

        # Search decisions
        if any(w in query.lower() for w in ["decision", "decide", "rejected", "approved"]):
            sources.append({"type": "decisions", "query": "Decision records"})
            return {
                "answer": "Querying decision history for relevant records...",
                "sources": sources,
                "data": {"hint": "Use /api/v1/decisions endpoint for full data"},
            }

        # Search executions
        if any(w in query.lower() for w in ["execute", "fill", "order", "ticket"]):
            sources.append({"type": "executions", "query": "Execution history"})
            return {
                "answer": "Querying execution history for relevant records...",
                "sources": sources,
                "data": {"hint": "Use /api/v1/execution/orders endpoint"},
            }

        # Search strategies
        if any(w in query.lower() for w in ["strategy", "strategies"]):
            sources.append({"type": "strategies", "query": "Strategy records"})
            return {
                "answer": "Querying strategy engine for relevant records...",
                "sources": sources,
                "data": {"hint": "Use /api/v1/strategies endpoint"},
            }

        return {
            "answer": "I can help with trades, decisions, strategies, and executions. What specifically would you like to know?",
            "sources": [],
            "data": {},
        }
