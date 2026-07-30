"""Base tool interface for Hermes AI Copilot."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class BaseTool(ABC):
    """Abstract base for all Copilot tools.

    Each tool exposes a narrow, well-defined interface.
    All tools are READ-ONLY — no writes to any system.
    """

    name: str = "base"
    description: str = ""
    keywords: list[str] = []

    @abstractmethod
    async def execute(self, query: str, context: dict[str, Any] | None = None) -> dict[str, Any]:
        """Execute the tool with a natural language query.

        Returns: {"answer": str, "sources": list[dict], "data": Any}
        """
        ...

    def can_handle(self, query: str) -> float:
        """Score how well this tool matches the query (0.0 to 1.0)."""
        query_lower = query.lower()
        score = 0.0
        for kw in self.keywords:
            if kw in query_lower:
                score += 0.2
        return min(score, 1.0)
