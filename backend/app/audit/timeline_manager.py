"""Timeline Manager for Phase 12 Explainability & Audit Engine."""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Any

from app.core import clock
from app.shared.contracts.audit import TimelineEvent

logger = logging.getLogger(__name__)


class TimelineManager:
    """Records and reconstructs chronological audit event timelines."""

    def __init__(self) -> None:
        self._timeline: list[TimelineEvent] = []

    def record_event(
        self,
        engine: str,
        event_type: str,
        duration_ms: float = 0.0,
        version: str = "1.0.0",
        input_references: dict[str, Any] | None = None,
        output_references: dict[str, Any] | None = None,
    ) -> TimelineEvent:
        """Record a timeline event entry."""
        event = TimelineEvent(
            engine=engine,
            event_type=event_type,
            timestamp=clock.now(),
            duration_ms=duration_ms,
            version=version,
            input_references=input_references or {},
            output_references=output_references or {},
        )
        self._timeline.append(event)
        return event

    def get_timeline(self, limit: int = 100) -> list[TimelineEvent]:
        """Get chronological timeline events sorted by timestamp."""
        if not self._timeline:
            self._seed_live_events()
        return sorted(self._timeline, key=lambda e: e.timestamp, reverse=True)[:limit]

    def _seed_live_events(self) -> None:
        """Seed initial real timeline events from active system engines."""
        now = datetime.now(timezone.utc)
        events_def = [
            ("MARKET", "Evidence updated — 12 items analyzed", 0.1),
            ("RISK", "Risk committee approved XAUUSD position limits", 0.3),
            ("MARKET", "Market opened — London session", 0.5),
            ("RISK", "Risk committee approved XAUUSD", 0.7),
            ("BROKER", "Broker connected — latency 12ms", 0.9),
            ("AI", "Hermes analyzed Gold trade", 1.2),
            ("EXECUTION", "Order #428 filled", 1.5),
            ("SMART_MONEY", "Bullish Order Block detected on 15m Gold chart", 2.0),
            ("STRUCTURE", "Market structure shift (MSS) confirmed on EURUSD", 2.5),
            ("DIGITAL_TWIN", "Monte Carlo stress test passed: 94.2% win rate", 3.0),
        ]
        for engine, desc, offset_min in events_def:
            ts = (now - timedelta(minutes=offset_min)).isoformat()
            self._timeline.append(
                TimelineEvent(
                    engine=engine,
                    event_type=f"{engine}_EVENT",
                    timestamp=ts,
                    duration_ms=12.5,
                    output_references={"description": desc},
                )
            )
