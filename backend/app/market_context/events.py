"""Market Context Event Publisher & Handlers.

Consumes:
  - STRUCTURE_UPDATED (structure.updated)
  - SMART_MONEY_UPDATED (smart_money.updated)
  - NEW_CANDLE (market_data.new_candle)

Publishes:
  - MARKET_CONTEXT_UPDATED
  - REGIME_CHANGED
  - SESSION_CHANGED
  - VOLATILITY_CHANGED
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import TYPE_CHECKING

from app.events.bus import Event, EventBus
from app.shared.contracts.candle import Candle
from app.shared.contracts.context import MarketContextResponse
from app.shared.contracts.events import DomainEventType
from app.shared.contracts.smart_money import SmartMoneyResponse
from app.shared.contracts.structure import StructureAnalysis

if TYPE_CHECKING:
    from app.market_context.engine import MarketContextEngine

logger = logging.getLogger(__name__)


class MarketContextEventPublisher:
    """Publishes Market Context domain events."""

    def __init__(self, event_bus: EventBus) -> None:
        self._event_bus = event_bus

    async def publish_context_updated(self, response: MarketContextResponse) -> None:
        """Publish MARKET_CONTEXT_UPDATED event."""
        event = Event(
            event_type=DomainEventType.MARKET_CONTEXT_UPDATED,
            payload=response.model_dump(mode="json"),
        )
        await self._event_bus.publish(event)
        logger.debug(
            "Published MARKET_CONTEXT_UPDATED: %s %s regime=%s score=%d",
            response.symbol,
            response.timeframe,
            response.market_context.regime,
            response.market_context.overall_score,
        )

    async def publish_regime_changed(
        self,
        symbol: str,
        timeframe: str,
        previous_regime: str,
        new_regime: str,
        timestamp: datetime,
    ) -> None:
        """Publish REGIME_CHANGED event."""
        event = Event(
            event_type=DomainEventType.REGIME_CHANGED,
            payload={
                "symbol": symbol,
                "timeframe": timeframe,
                "previous_regime": previous_regime,
                "new_regime": new_regime,
                "timestamp": timestamp.isoformat(),
            },
        )
        await self._event_bus.publish(event)
        logger.info(
            "Published REGIME_CHANGED: %s %s from %s to %s",
            symbol,
            timeframe,
            previous_regime,
            new_regime,
        )

    async def publish_session_changed(
        self,
        symbol: str,
        timeframe: str,
        previous_session: str,
        new_session: str,
        timestamp: datetime,
    ) -> None:
        """Publish SESSION_CHANGED event."""
        event = Event(
            event_type=DomainEventType.SESSION_CHANGED,
            payload={
                "symbol": symbol,
                "timeframe": timeframe,
                "previous_session": previous_session,
                "new_session": new_session,
                "timestamp": timestamp.isoformat(),
            },
        )
        await self._event_bus.publish(event)
        logger.info(
            "Published SESSION_CHANGED: %s %s to %s",
            symbol,
            timeframe,
            new_session,
        )

    async def publish_volatility_changed(
        self,
        symbol: str,
        timeframe: str,
        previous_volatility: str,
        new_volatility: str,
        timestamp: datetime,
    ) -> None:
        """Publish VOLATILITY_CHANGED event."""
        event = Event(
            event_type=DomainEventType.VOLATILITY_CHANGED,
            payload={
                "symbol": symbol,
                "timeframe": timeframe,
                "previous_volatility": previous_volatility,
                "new_volatility": new_volatility,
                "timestamp": timestamp.isoformat(),
            },
        )
        await self._event_bus.publish(event)
        logger.info(
            "Published VOLATILITY_CHANGED: %s %s to %s",
            symbol,
            timeframe,
            new_volatility,
        )


class MarketContextEventHandler:
    """Consumes STRUCTURE_UPDATED, SMART_MONEY_UPDATED, and NEW_CANDLE events."""

    def __init__(
        self,
        engine: MarketContextEngine,
        publisher: MarketContextEventPublisher,
    ) -> None:
        self.engine = engine
        self.publisher = publisher

        self._previous_regimes: dict[tuple[str, str], str] = {}
        self._previous_sessions: dict[tuple[str, str], str] = {}
        self._previous_volatilities: dict[tuple[str, str], str] = {}

    async def handle_new_candle(self, event: Event) -> MarketContextResponse | None:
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
        await self.publisher.publish_context_updated(response)

        key = (response.symbol, response.timeframe)

        # Check regime transition
        prev_regime = self._previous_regimes.get(key)
        if prev_regime is not None and prev_regime != response.market_context.regime:
            await self.publisher.publish_regime_changed(
                symbol=response.symbol,
                timeframe=response.timeframe,
                previous_regime=prev_regime,
                new_regime=response.market_context.regime,
                timestamp=response.timestamp,
            )
        self._previous_regimes[key] = response.market_context.regime

        # Check session transition
        prev_session = self._previous_sessions.get(key)
        if prev_session is not None and prev_session != response.market_context.session:
            await self.publisher.publish_session_changed(
                symbol=response.symbol,
                timeframe=response.timeframe,
                previous_session=prev_session,
                new_session=response.market_context.session,
                timestamp=response.timestamp,
            )
        self._previous_sessions[key] = response.market_context.session

        # Check volatility transition
        prev_vol = self._previous_volatilities.get(key)
        if prev_vol is not None and prev_vol != response.market_context.volatility:
            await self.publisher.publish_volatility_changed(
                symbol=response.symbol,
                timeframe=response.timeframe,
                previous_volatility=prev_vol,
                new_volatility=response.market_context.volatility,
                timestamp=response.timestamp,
            )
        self._previous_volatilities[key] = response.market_context.volatility

        return response

    async def handle_structure_updated(self, event: Event) -> None:
        """Process STRUCTURE_UPDATED event."""
        try:
            analysis = StructureAnalysis.model_validate(event.payload)
            self.engine.update_structure(analysis)
        except Exception as e:
            logger.error("Failed structure update in context handler: %s", e)

    async def handle_smart_money_updated(self, event: Event) -> None:
        """Process SMART_MONEY_UPDATED event."""
        try:
            sm_response = SmartMoneyResponse.model_validate(event.payload)
            self.engine.update_smart_money(sm_response)
        except Exception as e:
            logger.error("Failed smart money update in context handler: %s", e)
