"""Audit Intelligence Tool — decision traces, trade stories, config history."""

from __future__ import annotations

from typing import Any

from app.copilot.tools.base import BaseTool


class AuditTool(BaseTool):
    name = "audit"
    description = "Retrieve decision traces, trade stories, configuration history, timeline."
    keywords = ["audit", "trace", "story", "history", "timeline", "log", "why"]

    async def execute(self, query: str, context: dict[str, Any] | None = None) -> dict[str, Any]:
        return {
            "answer": "Querying audit subsystem for traces, stories, and history...",
            "sources": [{"type": "audit", "query": query}],
            "data": {"hint": "Use /api/v1/audit/records and /api/v1/audit/traces endpoints"},
        }
