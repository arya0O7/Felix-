"""Evidence Registry — Active Evidence Lifecycle & Expiration Manager.

Maintains registry of active evidence items with lifecycle support:
  - Add
  - Update
  - Expire
  - Invalidate
"""

from __future__ import annotations

import logging
from collections import defaultdict
from datetime import datetime, timedelta, timezone

from app.shared.contracts.evidence import EvidenceItem

logger = logging.getLogger(__name__)


class EvidenceRegistry:
    """Registry maintaining active evidence state and lifecycle transitions."""

    def __init__(self) -> None:
        self._active_registry: dict[tuple[str, str], dict[str, EvidenceItem]] = (
            defaultdict(dict)
        )

    def register_evidence(
        self, symbol: str, timeframe: str, items: list[EvidenceItem]
    ) -> tuple[list[EvidenceItem], list[EvidenceItem]]:
        """Register evidence items for a specific symbol and timeframe."""
        scope_key = (symbol, timeframe)
        created: list[EvidenceItem] = []
        updated: list[EvidenceItem] = []

        for item in items:
            existing = self._active_registry[scope_key].get(item.id)
            if existing is None:
                self._active_registry[scope_key][item.id] = item
                created.append(item)
            else:
                self._active_registry[scope_key][item.id] = item
                updated.append(item)

        return created, updated

    def invalidate(
        self, symbol: str, timeframe: str, evidence_id: str
    ) -> EvidenceItem | None:
        """Invalidate an active evidence item."""
        scope_key = (symbol, timeframe)
        return self._active_registry[scope_key].pop(evidence_id, None)

    def expire_stale(
        self,
        symbol: str,
        timeframe: str,
        current_time: datetime,
        max_age_hours: int = 24,
    ) -> list[EvidenceItem]:
        """Expire stale evidence items older than max_age_hours."""
        scope_key = (symbol, timeframe)
        items = list(self._active_registry[scope_key].values())
        expired: list[EvidenceItem] = []

        cutoff = current_time - timedelta(hours=max_age_hours)

        for item in items:
            item_ts = item.timestamp
            if item_ts.tzinfo is None:
                item_ts = item_ts.replace(tzinfo=timezone.utc)

            if item_ts < cutoff:
                self._active_registry[scope_key].pop(item.id, None)
                expired.append(item)

        return expired

    def get_active_evidence(self, symbol: str, timeframe: str) -> list[EvidenceItem]:
        """Return list of active evidence items for symbol and timeframe."""
        scope_key = (symbol, timeframe)
        return list(self._active_registry[scope_key].values())
