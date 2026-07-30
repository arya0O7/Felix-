"""Tests for ScenarioEventPublisher and ScenarioEventHandler."""

from datetime import datetime, timezone

import pytest

from app.events.bus import Event, EventBus
from app.scenarios.engine import ScenarioEngine
from app.scenarios.events import ScenarioEventHandler, ScenarioEventPublisher
from app.shared.contracts.events import DomainEventType
from app.shared.contracts.evidence import (
    CompositeEvidenceSnapshot,
    EvidenceCategoryWeights,
    EvidenceItem,
    EvidenceResponse,
)


@pytest.mark.asyncio
async def test_scenario_event_handler():
    bus = EventBus()
    engine = ScenarioEngine()
    publisher = ScenarioEventPublisher(bus)
    handler = ScenarioEventHandler(engine, publisher)

    published_events = []

    async def _on_event(event: Event):
        published_events.append(event)

    bus.subscribe(DomainEventType.SCENARIO_UPDATED, _on_event)

    ts = datetime.now(timezone.utc)
    e1 = EvidenceItem(
        id="e1",
        category="MarketStructure",
        name="Confirmed Bullish Break of Structure (BOS)",
        direction="Bullish",
        strength=90,
        confidence=88,
        weight=0.25,
        reason="BOS",
        timestamp=ts,
        timeframe="M15",
    )
    composite = CompositeEvidenceSnapshot(
        symbol="XAUUSD",
        timeframe="M15",
        bullish_score=85,
        bearish_score=20,
        neutral_score=10,
        active_evidence=1,
        top_evidence=[e1],
        timestamp=ts,
    )
    ev_resp = EvidenceResponse(
        symbol="XAUUSD",
        timeframe="M15",
        composite=composite,
        active_evidence=[e1],
        weights=EvidenceCategoryWeights(),
        timestamp=ts,
    )

    event = Event(
        event_type=DomainEventType.EVIDENCE_UPDATED,
        payload=ev_resp.model_dump(mode="json"),
    )

    res = await handler.handle_evidence_updated(event)
    assert res is not None
    assert res.symbol == "XAUUSD"
    assert len(published_events) >= 1
    assert published_events[0].event_type == DomainEventType.SCENARIO_UPDATED
