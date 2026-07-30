"""Tests for MarketContextEventPublisher and Handlers."""

from datetime import datetime, timezone

import pytest

from app.events.bus import Event, EventBus
from app.market_context.engine import MarketContextEngine
from app.market_context.events import (
    MarketContextEventHandler,
    MarketContextEventPublisher,
)
from app.shared.contracts.events import DomainEventType


@pytest.mark.asyncio
async def test_market_context_event_handler():
    bus = EventBus()
    engine = MarketContextEngine()
    publisher = MarketContextEventPublisher(bus)
    handler = MarketContextEventHandler(engine, publisher)

    published_events = []

    async def _on_event(event: Event):
        published_events.append(event)

    bus.subscribe(DomainEventType.MARKET_CONTEXT_UPDATED, _on_event)

    candle_payload = {
        "symbol": "XAUUSD",
        "timeframe": "M15",
        "timestamp": datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc).isoformat(),
        "open": "2000.0",
        "high": "2005.0",
        "low": "1995.0",
        "close": "2002.0",
        "volume": "100.0",
        "provider": "mt5",
    }

    event = Event(
        event_type=DomainEventType.NEW_CANDLE,
        payload=candle_payload,
    )

    res = await handler.handle_new_candle(event)
    assert res is not None
    assert res.symbol == "XAUUSD"
    assert len(published_events) == 1
    assert published_events[0].event_type == DomainEventType.MARKET_CONTEXT_UPDATED
