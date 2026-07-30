"""Tests for DecisionEventPublisher and DecisionEventHandler."""

from datetime import datetime, timezone

import pytest

from app.decision.engine import DecisionEngine
from app.decision.events import DecisionEventHandler, DecisionEventPublisher
from app.events.bus import Event, EventBus
from app.shared.contracts.events import DomainEventType
from app.shared.contracts.scenario import (
    ScenarioItem,
    ScenarioListResponse,
    ScenarioStatus,
    ScenarioType,
)


@pytest.mark.asyncio
async def test_decision_event_handler():
    bus = EventBus()
    engine = DecisionEngine()
    publisher = DecisionEventPublisher(bus)
    handler = DecisionEventHandler(engine, publisher)

    published_events = []

    async def _on_event(event: Event):
        published_events.append(event)

    bus.subscribe(DomainEventType.DECISION_CREATED, _on_event)

    ts = datetime.now(timezone.utc)
    scenario = ScenarioItem(
        id="s1",
        symbol="XAUUSD",
        timeframe="M15",
        title="Bullish Breakout",
        type=ScenarioType.BREAKOUT,
        status=ScenarioStatus.ACTIVE,
        probability=0.85,
        confidence=90,
        expected_move_percent=2.0,
        expected_duration="2 hours",
        timestamp=ts,
    )
    sc_resp = ScenarioListResponse(
        symbol="XAUUSD",
        timeframe="M15",
        total_count=1,
        top_scenario=scenario,
        scenarios=[scenario],
        timestamp=ts,
    )

    event = Event(
        event_type=DomainEventType.SCENARIO_UPDATED,
        payload=sc_resp.model_dump(mode="json"),
    )

    decision = await handler.handle_scenario_updated(event)
    assert decision is not None
    assert decision.symbol == "XAUUSD"
    assert len(published_events) == 1
    assert published_events[0].event_type == DomainEventType.DECISION_CREATED
