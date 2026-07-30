"""Small, thread-safe in-memory caches used by the data layer."""

from __future__ import annotations

import time
from threading import RLock
from typing import Any, Dict, Optional, Tuple


class DataCache:
    """Thread-safe TTL cache for market data.

    The lock covers both expiry checks and mutations so concurrent callers do
    not race while removing expired values or clearing the cache.
    """

    def __init__(self, ttl_seconds: int = 300):
        if ttl_seconds < 0:
            raise ValueError("ttl_seconds must be non-negative")
        self._cache: Dict[str, Tuple[float, Any]] = {}
        self._ttl = float(ttl_seconds)
        self._lock = RLock()

    def get(self, key: str) -> Optional[Any]:
        with self._lock:
            entry = self._cache.get(key)
            if entry is None:
                return None
            ts, data = entry
            if time.monotonic() - ts < self._ttl:
                return data
            self._cache.pop(key, None)
            return None

    def set(self, key: str, data: Any) -> None:
        with self._lock:
            self._cache[key] = (time.monotonic(), data)

    def invalidate(self, key: str) -> None:
        with self._lock:
            self._cache.pop(key, None)

    def clear(self) -> None:
        with self._lock:
            self._cache.clear()
