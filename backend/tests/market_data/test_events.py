"""Tests for Market Data Event Publisher."""

import pytest
from datetime import datetime, timezone

from app.events.bus import Event, EventBus
from app.market_data.events import (
    MarketDataEventPublisher,
    MarketDataEventType,
)


@pytest.fixture
def event_bus() -> EventBus:
    return EventBus()


@pytest.fixture
def publisher(event_bus: EventBus) -> MarketDataEventPublisher:
    return MarketDataEventPublisher(event_bus)


class TestMarketDataEventPublisher:
    """Test event publishing."""

    @pytest.mark.asyncio
    async def test_publish_new_candle(self, event_bus: EventBus, publisher: MarketDataEventPublisher) -> None:
        received_events: list[Event] = []

        async def handler(event: Event) -> None:
            received_events.append(event)

        event_bus.subscribe(MarketDataEventType.NEW_CANDLE, handler)

        await publisher.publish_new_candle(
            symbol="EURUSD",
            timeframe="M15",
            timestamp=datetime.now(timezone.utc),
            open_price=1.10000,
            high=1.10200,
            low=1.09800,
            close=1.10100,
            volume=1500.0,
            provider="mt5",
        )

        assert len(received_events) == 1
        assert received_events[0].event_type == MarketDataEventType.NEW_CANDLE
        assert received_events[0].payload["symbol"] == "EURUSD"

    @pytest.mark.asyncio
    async def test_publish_symbol_list_updated(self, event_bus: EventBus, publisher: MarketDataEventPublisher) -> None:
        received_events: list[Event] = []

        async def handler(event: Event) -> None:
            received_events.append(event)

        event_bus.subscribe(MarketDataEventType.SYMBOL_LIST_UPDATED, handler)

        await publisher.publish_symbol_list_updated(symbol_count=100, provider="mt5")
        assert len(received_events) == 1
        assert received_events[0].payload["symbol_count"] == 100

    @pytest.mark.asyncio
    async def test_publish_provider_status_changed(self, event_bus: EventBus, publisher: MarketDataEventPublisher) -> None:
        received_events: list[Event] = []

        async def handler(event: Event) -> None:
            received_events.append(event)

        event_bus.subscribe(MarketDataEventType.PROVIDER_STATUS_CHANGED, handler)

        await publisher.publish_provider_status_changed(
            provider="mt5", connected=True
        )
        assert len(received_events) == 1
        assert received_events[0].payload["connected"] is True

    @pytest.mark.asyncio
    async def test_publish_download_completed(self, event_bus: EventBus, publisher: MarketDataEventPublisher) -> None:
        received_events: list[Event] = []

        async def handler(event: Event) -> None:
            received_events.append(event)

        event_bus.subscribe(MarketDataEventType.DOWNLOAD_COMPLETED, handler)

        await publisher.publish_download_completed(
            symbol="EURUSD",
            timeframe="M15",
            candles_count=500,
            provider="mt5",
        )
        assert len(received_events) == 1
        assert received_events[0].payload["candles_count"] == 500
