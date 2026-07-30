"""Evidence Timeline — Historical Lifecycle Logger.

Records evidence lifecycle state transitions (CREATED, UPDATED, EXPIRED, INVALIDATED).
"""

from __future__ import annotations

from datetime import datetime
from typing import NamedTuple


class TimelineEntry(NamedTuple):
    """Immutable evidence timeline log entry."""

    evidence_id: str
    symbol: str
    timeframe: str
    event_type: str  # CREATED, UPDATED, EXPIRED, INVALIDATED
    reason: str
    timestamp: datetime


class EvidenceTimeline:
    """Timeline log tracker for evidence lifecycle events."""

    def __init__(self) -> None:
        self._entries: list[TimelineEntry] = []

    def record_event(
        self,
        evidence_id: str,
        symbol: str,
        timeframe: str,
        event_type: str,
        reason: str,
        timestamp: datetime,
    ) -> TimelineEntry:
        """Record timeline event."""
        entry = TimelineEntry(
            evidence_id=evidence_id,
            symbol=symbol,
            timeframe=timeframe,
            event_type=event_type,
            reason=reason,
            timestamp=timestamp,
        )
        self._entries.append(entry)
        return entry

    def get_timeline(self, symbol: str, timeframe: str) -> list[TimelineEntry]:
        """Return timeline entries for symbol and timeframe."""
        return [
            e for e in self._entries if e.symbol == symbol and e.timeframe == timeframe
        ]
