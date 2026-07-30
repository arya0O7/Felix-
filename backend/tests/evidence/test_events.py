"""Tests for EvidenceEventPublisher and Handlers."""

from datetime import datetime, timezone

import pytest

from app.events.bus import Event, EventBus
from app.evidence.engine import EvidenceEngine
from app.evidence.events import EvidenceEventHandler, EvidenceEventPublisher
from app.shared.contracts.events import DomainEventType
from app.shared.contracts.structure import (
    BOSResult,
    CHoCHResult,
    MajorStructureFlags,
    StructureAnalysis,
)


@pytest.mark.asyncio
async def test_evidence_event_handler():
    bus = EventBus()
    engine = EvidenceEngine()
    publisher = EvidenceEventPublisher(bus)
    handler = EvidenceEventHandler(engine, publisher)

    published_events = []

    async def _on_event(event: Event):
        published_events.append(event)

    bus.subscribe(DomainEventType.EVIDENCE_UPDATED, _on_event)

    ts = datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc)
    bos = BOSResult(detected=True, direction="Bullish", price=1990.0, timestamp=ts)
    struct = StructureAnalysis(
        symbol="XAUUSD",
        timeframe="M15",
        trend="Strong Bullish",
        confidence=90,
        swings=[],
        major_structure=MajorStructureFlags(hh=True, hl=True),
        bos=bos,
        choch=CHoCHResult(detected=False),
        timestamp=ts,
    )

    event = Event(
        event_type=DomainEventType.STRUCTURE_UPDATED,
        payload=struct.model_dump(mode="json"),
    )

    res = await handler.handle_structure_updated(event)
    assert res is not None
    assert res.symbol == "XAUUSD"
    assert len(published_events) == 1
    assert published_events[0].event_type == DomainEventType.EVIDENCE_UPDATED
