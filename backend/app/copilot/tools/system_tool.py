"""Operations Intelligence Tool — health, latency, queues, broker."""

from __future__ import annotations

from typing import Any

from app.copilot.tools.base import BaseTool


class SystemTool(BaseTool):
    name = "system"
    description = "Report on engine health, latency, failed services, queue depth, broker status."
    keywords = ["health", "status", "latency", "uptime", "error", "fail", "down",
                 "queue", "service", "engine", "broker"]

    async def execute(self, query: str, context: dict[str, Any] | None = None) -> dict[str, Any]:
        return {
            "answer": "Querying system health, service status, and broker state...",
            "sources": [{"type": "system", "query": query}],
            "data": {"hint": "Use /api/v1/health, /api/v1/broker/status, /api/v1/system endpoints"},
        }
