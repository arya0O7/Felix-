"""Decision Timeline Logger.

Records historical audit log records for decisions, opportunity score changes,
state transitions, and candidate withdrawals.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

logger = logging.getLogger(__name__)


from app.core import clock


class DecisionTimelineEntry(BaseModel):
    """Event entry tracking decision state transition or opportunity score update."""

    model_config = ConfigDict(frozen=True)

    decision_id: str
    symbol: str
    timeframe: str
    event_type: str
    old_status: str | None = None
    new_status: str
    old_score: float | None = None
    new_score: float
    reason: str
    timestamp: datetime = Field(
        default_factory=clock.now
    )


class DecisionTimeline:
    """Historical timeline event recorder for decisions."""

    def __init__(self) -> None:
        self._timeline_logs: list[DecisionTimelineEntry] = []

    def record_event(
        self,
        decision_id: str,
        symbol: str,
        timeframe: str,
        event_type: str,
        new_status: str,
        new_score: float,
        reason: str,
        old_status: str | None = None,
        old_score: float | None = None,
        timestamp: datetime | None = None,
    ) -> DecisionTimelineEntry:
        """Record a timeline log event."""
        entry = DecisionTimelineEntry(
            decision_id=decision_id,
            symbol=symbol,
            timeframe=timeframe,
            event_type=event_type,
            old_status=old_status,
            new_status=new_status,
            old_score=old_score,
            new_score=new_score,
            reason=reason,
            timestamp=timestamp or clock.now(),
        )
        self._timeline_logs.append(entry)
        logger.debug(
            "Recorded decision timeline event [%s] %s: %s (score: %.1f)",
            event_type,
            decision_id,
            new_status,
            new_score,
        )
        return entry

    def get_timeline(
        self, symbol: str | None = None, timeframe: str | None = None
    ) -> list[DecisionTimelineEntry]:
        """Fetch recorded timeline logs filtered by symbol and timeframe."""
        logs = self._timeline_logs
        if symbol:
            logs = [entry for entry in logs if entry.symbol == symbol]
        if timeframe:
            logs = [entry for entry in logs if entry.timeframe == timeframe]
        return sorted(logs, key=lambda item: item.timestamp, reverse=True)
