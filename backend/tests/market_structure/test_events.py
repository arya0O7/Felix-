"""Tests for MarketStructure Event Publisher & Handler."""

from datetime import datetime, timezone

import pytest

from app.events.bus import Event, EventBus
from app.market_structure.engine import MarketStructureEngine
from app.market_structure.events import (
    MarketStructureEventHandler,
    MarketStructureEventPublisher,
)
from app.shared.contracts.events import DomainEventType


@pytest.mark.asyncio
async def test_event_handler_publishes_on_new_candle():
    bus = EventBus()
    publisher = MarketStructureEventPublisher(bus)
    engine = MarketStructureEngine(sensitivity=1)
    handler = MarketStructureEventHandler(engine, publisher)

    published_events = []

    async def _on_event(evt: Event):
        published_events.append(evt)

    bus.subscribe(DomainEventType.STRUCTURE_UPDATED, _on_event)

    candle_event = Event(
        event_type=DomainEventType.NEW_CANDLE,
        payload={
            "symbol": "XAUUSD",
            "timeframe": "M15",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "open": 2000.0,
            "high": 2010.0,
            "low": 1995.0,
            "close": 2005.0,
            "volume": 500.0,
            "provider": "mock",
        },
    )

    analysis = await handler.handle_new_candle(candle_event)
    assert analysis is not None
    assert len(published_events) == 1
    assert published_events[0].event_type == DomainEventType.STRUCTURE_UPDATED
