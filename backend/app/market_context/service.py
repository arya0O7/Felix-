"""Market Context Service — Facade Service Layer.

Provides high-level facade methods for API query handlers and integrates
MarketContextEngine, MarketContextRepository, and EventBus subscribers.
"""

from __future__ import annotations

import logging
from collections.abc import Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from app.events.bus import EventBus
from app.market_context.engine import MarketContextEngine
from app.market_context.events import (
    MarketContextEventHandler,
    MarketContextEventPublisher,
)
from app.market_context.repository import MarketContextRepository
from app.shared.contracts.candle import Candle
from app.shared.contracts.context import MarketContextResponse
from app.shared.contracts.events import DomainEventType

logger = logging.getLogger(__name__)


class MarketContextService:
    """Facade service for Market Context Engine management and query access."""

    def __init__(
        self,
        engine: MarketContextEngine | None = None,
        event_bus: EventBus | None = None,
        repository_factory=None,
    ) -> None:
        self.engine = engine or MarketContextEngine()
        self.event_bus = event_bus
        self.repository_factory = repository_factory

        if self.event_bus:
            self.publisher = MarketContextEventPublisher(self.event_bus)
            self.handler = MarketContextEventHandler(self.engine, self.publisher)
            self._register_subscribers()

    def _register_subscribers(self) -> None:
        if not self.event_bus:
            return
        self.event_bus.subscribe(
            DomainEventType.NEW_CANDLE, self.handler.handle_new_candle
        )
        self.event_bus.subscribe(
            DomainEventType.STRUCTURE_UPDATED, self.handler.handle_structure_updated
        )
        self.event_bus.subscribe(
            DomainEventType.SMART_MONEY_UPDATED,
            self.handler.handle_smart_money_updated,
        )

    def analyze_candles(
        self, candles: Sequence[Candle]
    ) -> MarketContextResponse:
        """Run immediate Market Context analysis on a candle sequence."""
        return self.engine.analyze(candles)

    async def get_latest_context(
        self,
        symbol: str,
        timeframe: str,
        db_session: AsyncSession | None = None,
    ) -> MarketContextResponse | None:
        """Get latest Market Context from memory buffer or DB repository."""
        key = (symbol, timeframe)
        buf = self.engine._buffers.get(key)
        if buf:
            return self.engine.analyze(buf)

        if db_session:
            repo = MarketContextRepository(db_session)
            return await repo.get_latest_snapshot(symbol, timeframe)

        return None
