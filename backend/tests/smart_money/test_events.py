"""Tests for SmartMoney Event Publisher & Handlers."""

from datetime import datetime, timezone

import pytest

from app.events.bus import Event, EventBus
from app.shared.contracts.events import DomainEventType
from app.smart_money.engine import SmartMoneyEngine
from app.smart_money.events import (
    SmartMoneyEventHandler,
    SmartMoneyEventPublisher,
)


@pytest.mark.asyncio
async def test_smart_money_event_handler():
    bus = EventBus()
    publisher = SmartMoneyEventPublisher(bus)
    engine = SmartMoneyEngine()
    handler = SmartMoneyEventHandler(engine, publisher)

    published_events = []

    async def _on_event(evt: Event):
        published_events.append(evt)

    bus.subscribe(DomainEventType.SMART_MONEY_UPDATED, _on_event)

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

    res = await handler.handle_new_candle(candle_event)
    assert res is not None
    assert len(published_events) == 1
    assert published_events[0].event_type == DomainEventType.SMART_MONEY_UPDATED
