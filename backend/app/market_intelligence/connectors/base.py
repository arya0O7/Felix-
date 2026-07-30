"""Base intelligence connector interface."""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Any


class BaseIntelligenceConnector(ABC):
    """Abstract base for all intelligence source connectors.

    Subclasses implement fetch() to pull data from external sources.
    """

    def __init__(self, source_id: str, name: str, config: dict[str, Any] | None = None) -> None:
        self.source_id = source_id
        self.name = name
        self.config = config or {}
        self._last_fetch: datetime | None = None
        self._error_count: int = 0

    @abstractmethod
    async def fetch(self) -> list[dict[str, Any]]:
        """Fetch intelligence data from the external source.

        Returns a list of raw data dicts. Each dict should have a 'type' key
        indicating the record type (economic_event, market_status, volatility, cot, bond_yield).
        """
        ...

    @abstractmethod
    def get_source_type(self) -> str:
        """Return the connector type identifier."""
        ...

    async def health_check(self) -> str:
        """Check connector health. Returns 'healthy', 'degraded', or 'down'."""
        try:
            data = await self.fetch()
            if data is not None:
                return "healthy"
            return "degraded"
        except Exception:
            return "down"

    def record_success(self) -> None:
        self._last_fetch = datetime.now(timezone.utc)
        self._error_count = 0

    def record_error(self) -> None:
        self._error_count += 1
