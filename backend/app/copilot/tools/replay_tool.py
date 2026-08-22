"""Replay Intelligence Tool."""

from __future__ import annotations

from typing import Any

from app.copilot.tools.base import BaseTool


class ReplayTool(BaseTool):
    name = "replay"
    description = "Open replay, summarize sessions, explain market evolution, compare sessions."
    keywords = ["replay", "simulat", "backtest", "session", "compare", "evolution"]

    async def execute(self, query: str, context: dict[str, Any] | None = None) -> dict[str, Any]:
        return {
            "answer": "Querying replay platform for simulation sessions and journals...",
            "sources": [{"type": "replay", "query": query}],
            "data": {"hint": "Use /api/v1/replay/datasets and /api/v1/replay/sessions endpoints"},
        }
