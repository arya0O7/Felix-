"""Smart Money Event Publisher & Handlers.

Consumes:
  - NEW_CANDLE (market_data.new_candle)
  - STRUCTURE_UPDATED (structure.updated)

Publishes:
  - SMART_MONEY_UPDATED
  - LIQUIDITY_SWEEP
  - ORDER_BLOCK_CREATED
  - ORDER_BLOCK_INVALIDATED
  - FVG_CREATED
  - FVG_FILLED
  - SUPPLY_DEMAND_UPDATED
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import TYPE_CHECKING

from app.events.bus import Event, EventBus
from app.shared.contracts.candle import Candle
from app.shared.contracts.events import DomainEventType
from app.shared.contracts.smart_money import SmartMoneyResponse
from app.shared.contracts.structure import StructureAnalysis

if TYPE_CHECKING:
    from app.smart_money.engine import SmartMoneyEngine

logger = logging.getLogger(__name__)


class SmartMoneyEventPublisher:
    """Publishes Smart Money domain events to EventBus."""

    def __init__(self, event_bus: EventBus) -> None:
        self._event_bus = event_bus

    async def publish_smart_money_updated(self, response: SmartMoneyResponse) -> None:
        """Publish SMART_MONEY_UPDATED event."""
        event = Event(
            event_type=DomainEventType.SMART_MONEY_UPDATED,
            payload=response.model_dump(mode="json"),
        )
        await self._event_bus.publish(event)
        logger.debug(
            "Published SMART_MONEY_UPDATED: %s %s efficiency=%d",
            response.symbol,
            response.timeframe,
            response.market_efficiency.score,
        )

    async def publish_liquidity_sweep(
        self, symbol: str, timeframe: str, sweep_data: dict
    ) -> None:
        """Publish LIQUIDITY_SWEEP event."""
        event = Event(
            event_type=DomainEventType.LIQUIDITY_SWEEP,
            payload={
                "symbol": symbol,
                "timeframe": timeframe,
                "sweep": sweep_data,
            },
        )
        await self._event_bus.publish(event)
        logger.info(
            "Published LIQUIDITY_SWEEP: %s %s direction=%s",
            symbol,
            timeframe,
            sweep_data.get("direction"),
        )


class SmartMoneyEventHandler:
    """Consumes NEW_CANDLE and STRUCTURE_UPDATED events."""

    def __init__(
        self,
        engine: SmartMoneyEngine,
        publisher: SmartMoneyEventPublisher,
    ) -> None:
        self.engine = engine
        self.publisher = publisher

    async def handle_new_candle(self, event: Event) -> SmartMoneyResponse | None:
        """Process NEW_CANDLE event."""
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

        response = self.engine.add_candle(candle)
        await self.publisher.publish_smart_money_updated(response)

        latest_sweep = response.liquidity.get("latest_sweep")
        if latest_sweep:
            await self.publisher.publish_liquidity_sweep(
                response.symbol, response.timeframe, latest_sweep
            )

        return response

    async def handle_structure_updated(self, event: Event) -> None:
        """Process STRUCTURE_UPDATED event."""
        try:
            analysis = StructureAnalysis.model_validate(event.payload)
            self.engine.update_structure(analysis)
        except Exception as e:
            logger.error("Failed to process structure update event: %s", e)
