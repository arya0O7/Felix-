"""Tests for SimulationJournal."""

import pytest

from app.events.bus import Event, EventBus
from app.replay.journal import SimulationJournal
from app.shared.contracts.events import DomainEventType


@pytest.mark.asyncio
async def test_journal_record_and_metrics():
    bus = EventBus()
    journal = SimulationJournal(event_bus=bus)
    journal.set_replay_id("replay-test-123")

    # Record entries
    journal.record_event(DomainEventType.NEW_CANDLE, "Market Data Engine", {"close": 1.1000})
    journal.record_event(DomainEventType.STRUCTURE_UPDATED, "Market Structure Engine", {"trend": "Bullish"})
    journal.record_event(DomainEventType.DECISION_CREATED, "Decision Engine", {"state": "TRADE_CANDIDATE"})
    journal.record_event(DomainEventType.TRADE_APPROVED, "Institutional Risk Committee", {"approved": True})

    entries = await journal.get_entries("replay-test-123")
    assert len(entries) == 4

    metrics = journal.compute_metrics()
    assert metrics.replay_id == "replay-test-123"
    assert metrics.total_candles_processed == 1
    assert metrics.total_events_processed == 4
    assert metrics.decisions_count == 1
    assert metrics.approved_trades_count == 1
