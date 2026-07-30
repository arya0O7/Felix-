"""Scenario Timeline Logger.

Records historical log entries for scenario creation, status transitions,
probability updates, invalidations, and confirmations.
"""

from __future__ import annotations

from datetime import datetime, timezone
import logging

from pydantic import BaseModel, ConfigDict, Field

logger = logging.getLogger(__name__)


from app.core import clock


class ScenarioTimelineEntry(BaseModel):
    """Event entry tracking scenario lifecycle transition or probability update."""

    model_config = ConfigDict(frozen=True)

    scenario_id: str
    symbol: str
    timeframe: str
    event_type: str
    old_status: str | None = None
    new_status: str
    old_probability: float | None = None
    new_probability: float
    reason: str
    timestamp: datetime = Field(
        default_factory=clock.now
    )


class ScenarioTimeline:
    """Historical timeline event recorder for scenarios."""

    def __init__(self) -> None:
        self._timeline_logs: list[ScenarioTimelineEntry] = []

    def record_event(
        self,
        scenario_id: str,
        symbol: str,
        timeframe: str,
        event_type: str,
        new_status: str,
        new_probability: float,
        reason: str,
        old_status: str | None = None,
        old_probability: float | None = None,
        timestamp: datetime | None = None,
    ) -> ScenarioTimelineEntry:
        """Record a timeline log event."""
        entry = ScenarioTimelineEntry(
            scenario_id=scenario_id,
            symbol=symbol,
            timeframe=timeframe,
            event_type=event_type,
            old_status=old_status,
            new_status=new_status,
            old_probability=old_probability,
            new_probability=new_probability,
            reason=reason,
            timestamp=timestamp or clock.now(),
        )
        self._timeline_logs.append(entry)
        logger.debug(
            "Recorded scenario timeline event [%s] %s: %s (prob: %s)",
            event_type,
            scenario_id,
            new_status,
            new_probability,
        )
        return entry

    def get_timeline(
        self, symbol: str | None = None, timeframe: str | None = None
    ) -> list[ScenarioTimelineEntry]:
        """Fetch recorded timeline logs filtered by symbol and timeframe."""
        logs = self._timeline_logs
        if symbol:
            logs = [entry for entry in logs if entry.symbol == symbol]
        if timeframe:
            logs = [entry for entry in logs if entry.timeframe == timeframe]
        return sorted(logs, key=lambda item: item.timestamp, reverse=True)
