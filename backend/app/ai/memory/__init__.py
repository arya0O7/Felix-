"""AI Memory — three tiers: short-term, working, long-term."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

logger = logging.getLogger(__name__)


class ShortTermMemory:
    """Current conversation context. Resets each session."""

    def __init__(self) -> None:
        self._context: dict[str, Any] = {}

    def store(self, key: str, value: Any) -> None:
        self._context[key] = value

    def retrieve(self, key: str) -> Any:
        return self._context.get(key)

    def clear(self) -> None:
        self._context.clear()

    def get_all(self) -> dict[str, Any]:
        return dict(self._context)


class WorkingMemory:
    """Current trading day state. Resets daily."""

    def __init__(self) -> None:
        self._entries: list[dict[str, Any]] = []
        self._date = datetime.now(timezone.utc).date()

    def add(self, entry_type: str, content: str,
            metadata: dict[str, Any] | None = None) -> None:
        self._entries.append({
            "type": entry_type,
            "content": content,
            "metadata": metadata or {},
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })

    def search(self, query: str, limit: int = 10) -> list[dict]:
        """Simple keyword search within today's entries."""
        query_lower = query.lower()
        return [
            e for e in self._entries
            if query_lower in e["content"].lower()
        ][:limit]

    def get_recent(self, limit: int = 10) -> list[dict]:
        return self._entries[-limit:]

    def clear(self) -> None:
        self._entries.clear()

    def is_stale(self) -> bool:
        """Check if working memory is from a previous day."""
        return datetime.now(timezone.utc).date() != self._date


class LongTermMemory:
    """User preferences and historical context. Persists across sessions.
    Never stores sensitive broker credentials.
    """

    def __init__(self) -> None:
        self._preferences: dict[str, Any] = {}
        self._facts: list[dict[str, Any]] = []

    def set_preference(self, key: str, value: Any) -> None:
        self._preferences[key] = value

    def get_preference(self, key: str, default: Any = None) -> Any:
        return self._preferences.get(key, default)

    def add_fact(self, content: str, source: str, confidence: float = 1.0) -> None:
        """Store a factual observation for future reference."""
        self._facts.append({
            "content": content,
            "source": source,
            "confidence": confidence,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })

    def search_facts(self, query: str, limit: int = 5) -> list[dict]:
        query_lower = query.lower()
        return [
            f for f in self._facts
            if query_lower in f["content"].lower()
        ][:limit]

    def get_preferences(self) -> dict[str, Any]:
        return dict(self._preferences)


class AIMemory:
    """Three-tier memory system for AI conversations.

    Short-term: current conversation
    Working: current trading day
    Long-term: user preferences and facts

    Never stores broker credentials or secrets.
    """

    def __init__(self) -> None:
        self.short_term = ShortTermMemory()
        self.working = WorkingMemory()
        self.long_term = LongTermMemory()

    def clear_session(self) -> None:
        """Clear short-term memory (new conversation)."""
        self.short_term.clear()

    def check_daily_reset(self) -> None:
        """Reset working memory if day changed."""
        if self.working.is_stale():
            self.working.clear()
            self.working._date = datetime.now(timezone.utc).date()

    def get_context(self) -> dict[str, Any]:
        """Get combined context for LLM."""
        return {
            "short_term": self.short_term.get_all(),
            "working_recent": self.working.get_recent(5),
            "preferences": self.long_term.get_preferences(),
        }


_memory: AIMemory | None = None


def get_ai_memory() -> AIMemory:
    global _memory
    if _memory is None:
        _memory = AIMemory()
    return _memory
