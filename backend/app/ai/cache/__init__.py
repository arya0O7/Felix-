"""AI Response Cache — caches repeated queries for cost savings."""

from __future__ import annotations

import hashlib
import logging
import time
from typing import Any

logger = logging.getLogger(__name__)


class AICache:
    """In-memory response cache with TTL.

    Caches LLM responses keyed by normalized prompt hash.
    Prevents repeated identical queries from consuming tokens.
    """

    def __init__(self, ttl_seconds: int = 300, max_size: int = 1000) -> None:
        self._cache: dict[str, dict[str, Any]] = {}
        self._ttl = ttl_seconds
        self._max_size = max_size
        self._hits = 0
        self._misses = 0

    def _key(self, prompt: str, model: str = "") -> str:
        normalized = f"{model}:{prompt}".lower().strip()
        return hashlib.sha256(normalized.encode()).hexdigest()[:16]

    def get(self, prompt: str, model: str = "") -> str | None:
        key = self._key(prompt, model)
        entry = self._cache.get(key)
        if entry and time.time() - entry["time"] < self._ttl:
            self._hits += 1
            return entry["response"]
        self._misses += 1
        return None

    def set(self, prompt: str, response: str, model: str = "") -> None:
        if len(self._cache) >= self._max_size:
            # Evict oldest
            oldest = min(self._cache, key=lambda k: self._cache[k]["time"])
            del self._cache[oldest]

        key = self._key(prompt, model)
        self._cache[key] = {"response": response, "time": time.time()}

    def hit_rate(self) -> float:
        total = self._hits + self._misses
        return self._hits / total if total > 0 else 0.0

    def stats(self) -> dict[str, Any]:
        return {
            "size": len(self._cache),
            "hits": self._hits,
            "misses": self._misses,
            "hit_rate": self.hit_rate(),
        }

    def clear(self) -> None:
        self._cache.clear()
        self._hits = 0
        self._misses = 0


_cache: AICache | None = None


def get_ai_cache() -> AICache:
    global _cache
    if _cache is None:
        _cache = AICache()
    return _cache
