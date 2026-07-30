"""Market Structure Event Publisher & Subscriber.

Publishes domain events for downstream consumers:
  - STRUCTURE_UPDATED
  - BOS_DETECTED
  - CHOCH_DETECTED
  - TREND_CHANGED

Consumes:
  - NEW_CANDLE (market_data.new_candle)
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import TYPE_CHECKING

from app.events.bus import Event, EventBus
from app.shared.contracts.candle import Candle
from app.shared.contracts.events import DomainEventType
from app.shared.contracts.structure import StructureAnalysis

if TYPE_CHECKING:
    from app.market_structure.engine import MarketStructureEngine

logger = logging.getLogger(__name__)


class MarketStructureEventPublisher:
    """Publishes market structure domain events to the EventBus."""

    def __init__(self, event_bus: EventBus) -> None:
        self._event_bus = event_bus

    async def publish_structure_updated(self, analysis: StructureAnalysis) -> None:
        """Publish STRUCTURE_UPDATED event."""
        event = Event(
            event_type=DomainEventType.STRUCTURE_UPDATED,
            payload=analysis.model_dump(mode="json"),
        )
        await self._event_bus.publish(event)
        logger.debug(
            "Published STRUCTURE_UPDATED: %s %s trend=%s confidence=%d",
            analysis.symbol,
            analysis.timeframe,
            analysis.trend,
            analysis.confidence,
        )

    async def publish_bos_detected(self, analysis: StructureAnalysis) -> None:
        """Publish BOS_DETECTED event when BOS is present."""
        if not analysis.bos.detected:
            return

        event = Event(
            event_type=DomainEventType.BOS_DETECTED,
            payload={
                "symbol": analysis.symbol,
                "timeframe": analysis.timeframe,
                "direction": analysis.bos.direction,
                "price": analysis.bos.price,
                "timestamp": analysis.bos.timestamp.isoformat()
                if analysis.bos.timestamp
                else None,
                "broken_swing_id": analysis.bos.broken_swing_id,
            },
        )
        await self._event_bus.publish(event)
        logger.info(
            "Published BOS_DETECTED: %s %s %s @ %s",
            analysis.symbol,
            analysis.timeframe,
            analysis.bos.direction,
            analysis.bos.price,
        )

    async def publish_choch_detected(self, analysis: StructureAnalysis) -> None:
        """Publish CHOCH_DETECTED event when CHoCH is present."""
        if not analysis.choch.detected:
            return

        conf_ts = (
            analysis.choch.confirmation_timestamp.isoformat()
            if analysis.choch.confirmation_timestamp
            else None
        )
        event = Event(
            event_type=DomainEventType.CHOCH_DETECTED,
            payload={
                "symbol": analysis.symbol,
                "timeframe": analysis.timeframe,
                "direction": analysis.choch.direction,
                "previous_trend": analysis.choch.previous_trend,
                "new_trend": analysis.choch.new_trend,
                "confirmation_timestamp": conf_ts,
            },
        )
        await self._event_bus.publish(event)
        logger.info(
            "Published CHOCH_DETECTED: %s %s %s -> %s",
            analysis.symbol,
            analysis.timeframe,
            analysis.choch.previous_trend,
            analysis.choch.new_trend,
        )

    async def publish_trend_changed(
        self,
        symbol: str,
        timeframe: str,
        previous_trend: str,
        new_trend: str,
        timestamp: datetime,
    ) -> None:
        """Publish TREND_CHANGED event when trend state transitions."""
        event = Event(
            event_type=DomainEventType.TREND_CHANGED,
            payload={
                "symbol": symbol,
                "timeframe": timeframe,
                "previous_trend": previous_trend,
                "new_trend": new_trend,
                "timestamp": timestamp.isoformat(),
            },
        )
        await self._event_bus.publish(event)
        logger.info(
            "Published TREND_CHANGED: %s %s from %s to %s",
            symbol,
            timeframe,
            previous_trend,
            new_trend,
        )


class MarketStructureEventHandler:
    """Consumes NEW_CANDLE events and triggers Market Structure engine analysis."""

    def __init__(
        self,
        engine: MarketStructureEngine,
        publisher: MarketStructureEventPublisher,
    ) -> None:
        self.engine = engine
        self.publisher = publisher
        self._previous_trends: dict[tuple[str, str], str] = {}

    async def handle_new_candle(self, event: Event) -> StructureAnalysis | None:
        """Handler for market_data.new_candle event.

        Args:
            event: Event object containing candle payload.

        Returns:
            StructureAnalysis or None if payload is invalid.
        """
        payload = event.payload
        try:
            candle = Candle(
                symbol=payload["symbol"],
                timeframe=payload["timeframe"],
                timestamp=datetime.fromisoformat(payload["timestamp"])
                if isinstance(payload["timestamp"], str)
                else payload["timestamp"],
                open=float(payload["open"]),
                high=float(payload["high"]),
                low=float(payload["low"]),
                close=float(payload["close"]),
                volume=float(payload.get("volume", 0.0)),
                provider=payload.get("provider", "mt5"),
            )
        except (KeyError, ValueError, TypeError) as e:
            logger.error("Failed to parse candle payload: %s", e)
            return None

        # Process candle in engine
        analysis = self.engine.add_candle(candle)

        # Publish STRUCTURE_UPDATED
        await self.publisher.publish_structure_updated(analysis)

        # Check BOS
        if analysis.bos.detected:
            await self.publisher.publish_bos_detected(analysis)

        # Check CHoCH
        if analysis.choch.detected:
            await self.publisher.publish_choch_detected(analysis)

        # Check Trend Changed
        key = (analysis.symbol, analysis.timeframe)
        prev_trend = self._previous_trends.get(key)
        if prev_trend is not None and prev_trend != analysis.trend:
            await self.publisher.publish_trend_changed(
                symbol=analysis.symbol,
                timeframe=analysis.timeframe,
                previous_trend=prev_trend,
                new_trend=analysis.trend,
                timestamp=analysis.timestamp,
            )
        self._previous_trends[key] = analysis.trend

        return analysis
