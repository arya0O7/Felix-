"""Market Data Event Publisher — publishes events for downstream engines.

Architectural decision: Market data events are the primary integration
point between the market data engine and all downstream engines
(indicators, strategies, AI agents). We define specific event types
rather than a generic "data_event" to enable precise subscription:

  - NEW_CANDLE: Fired when a new candle is received from any source
    (historical download or live stream). Downstream engines subscribe
    to this event to trigger their processing.

  - SYMBOL_LIST_UPDATED: Fired when the symbol cache is refreshed.

  - PROVIDER_STATUS_CHANGED: Fired when a provider connects/disconnects.

Events are published through the global EventBus. In later phases, this
will be replaced with Redis Pub/Sub for cross-service distribution.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from app.events.bus import Event, EventBus

logger = logging.getLogger(__name__)


class MarketDataEventType:
    """Constants for market data event types."""

    NEW_CANDLE = "market_data.new_candle"
    SYMBOL_LIST_UPDATED = "market_data.symbol_list_updated"
    PROVIDER_STATUS_CHANGED = "market_data.provider_status_changed"
    DOWNLOAD_COMPLETED = "market_data.download_completed"


@dataclass(frozen=True)
class NewCandleEvent(Event):
    """Emitted when a new candle is available for processing.

    This is the primary event consumed by the indicator engine,
    strategy engine, and AI agent engine.
    """

    event_type: str = MarketDataEventType.NEW_CANDLE


class MarketDataEventPublisher:
    """Publishes market data events to the event bus.

    Acts as a facade over the generic EventBus, providing type-safe
    methods for publishing market-data-specific events.

    Usage:
        publisher = MarketDataEventPublisher(event_bus)
        await publisher.publish_new_candle(candle)
    """

    def __init__(self, event_bus: EventBus) -> None:
        self._event_bus = event_bus

    async def publish_new_candle(
        self,
        symbol: str,
        timeframe: str,
        timestamp: datetime,
        open_price: float,
        high: float,
        low: float,
        close: float,
        volume: float,
        provider: str,
    ) -> None:
        """Publish a NEW_CANDLE event.

        This event triggers indicator calculation, strategy evaluation,
        and AI analysis for the given candle.
        """
        event = NewCandleEvent(
            event_type=MarketDataEventType.NEW_CANDLE,
            payload={
                "symbol": symbol,
                "timeframe": timeframe,
                "timestamp": timestamp.isoformat(),
                "open": open_price,
                "high": high,
                "low": low,
                "close": close,
                "volume": volume,
                "provider": provider,
            },
        )
        await self._event_bus.publish(event)
        logger.debug(
            "Published NEW_CANDLE: %s %s %s",
            symbol,
            timeframe,
            timestamp.isoformat(),
        )

    async def publish_symbol_list_updated(
        self, symbol_count: int, provider: str
    ) -> None:
        """Publish a SYMBOL_LIST_UPDATED event."""
        event = Event(
            event_type=MarketDataEventType.SYMBOL_LIST_UPDATED,
            payload={
                "symbol_count": symbol_count,
                "provider": provider,
            },
        )
        await self._event_bus.publish(event)
        logger.debug(
            "Published SYMBOL_LIST_UPDATED: %d symbols from %s",
            symbol_count,
            provider,
        )

    async def publish_provider_status_changed(
        self,
        provider: str,
        connected: bool,
        error: str | None = None,
    ) -> None:
        """Publish a PROVIDER_STATUS_CHANGED event."""
        event = Event(
            event_type=MarketDataEventType.PROVIDER_STATUS_CHANGED,
            payload={
                "provider": provider,
                "connected": connected,
                "error": error,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            },
        )
        await self._event_bus.publish(event)
        logger.info(
            "Provider '%s' status changed: connected=%s",
            provider,
            connected,
        )

    async def publish_download_completed(
        self,
        symbol: str,
        timeframe: str,
        candles_count: int,
        provider: str,
    ) -> None:
        """Publish a DOWNLOAD_COMPLETED event."""
        event = Event(
            event_type=MarketDataEventType.DOWNLOAD_COMPLETED,
            payload={
                "symbol": symbol,
                "timeframe": timeframe,
                "candles_count": candles_count,
                "provider": provider,
            },
        )
        await self._event_bus.publish(event)
        logger.info(
            "Download completed: %s %s — %d candles",
            symbol,
            timeframe,
            candles_count,
        )
