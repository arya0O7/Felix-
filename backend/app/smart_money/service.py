"""Smart Money Service — Facade Service Layer.

Provides high-level facade methods for API query handlers and integrates
SmartMoneyEngine, SmartMoneyRepository, and EventBus subscribers.
"""

from __future__ import annotations

import contextvars
import logging
from collections.abc import Sequence

from app.events.bus import EventBus
from app.shared.contracts.candle import Candle
from app.shared.contracts.smart_money import (
    FairValueGap,
    OrderBlock,
    PremiumDiscountZone,
    SmartMoneyResponse,
    SupplyDemandZone,
)
from app.smart_money.engine import SmartMoneyEngine
from app.smart_money.events import (
    SmartMoneyEventHandler,
    SmartMoneyEventPublisher,
)
from app.smart_money.repository import SmartMoneyRepository

logger = logging.getLogger(__name__)

_repository_var: contextvars.ContextVar[SmartMoneyRepository | None] = (
    contextvars.ContextVar("smart_money_repository", default=None)
)


class SmartMoneyService:
    """Facade service layer for Smart Money operations."""

    def __init__(self, event_bus: EventBus) -> None:
        self._event_bus = event_bus
        self._engine = SmartMoneyEngine()
        self._publisher = SmartMoneyEventPublisher(event_bus)
        self._handler = SmartMoneyEventHandler(self._engine, self._publisher)

        # Subscribe handlers
        self._event_bus.subscribe(
            "market_data.new_candle", self._handler.handle_new_candle
        )
        self._event_bus.subscribe(
            "structure.updated", self._handler.handle_structure_updated
        )

    @property
    def repository(self) -> SmartMoneyRepository | None:
        """Get request-scoped repository."""
        return _repository_var.get()

    def set_repository(self, repository: SmartMoneyRepository) -> None:
        """Set request-scoped repository."""
        _repository_var.set(repository)

    def analyze_candles(self, candles: Sequence[Candle]) -> SmartMoneyResponse:
        """Analyze candles via engine."""
        return self._engine.analyze(candles)

    async def get_latest_smart_money(
        self, symbol: str, timeframe: str
    ) -> SmartMoneyResponse | None:
        """Get latest Smart Money analysis."""
        key = (symbol, timeframe)
        buf = self._engine._buffers.get(key)
        if buf:
            return self._engine.analyze(buf)
        return None

    async def get_liquidity(self, symbol: str, timeframe: str) -> dict:
        """Get liquidity levels and sweeps."""
        latest = await self.get_latest_smart_money(symbol, timeframe)
        if latest:
            return latest.liquidity
        return {"buy_side": [], "sell_side": [], "latest_sweep": None}

    async def get_order_blocks(
        self, symbol: str, timeframe: str
    ) -> list[OrderBlock]:
        """Get active order blocks."""
        if self.repository is not None:
            db_obs = await self.repository.get_order_blocks(symbol, timeframe)
            if db_obs:
                return db_obs
        latest = await self.get_latest_smart_money(symbol, timeframe)
        return latest.order_blocks if latest else []

    async def get_fvgs(
        self, symbol: str, timeframe: str
    ) -> list[FairValueGap]:
        """Get Fair Value Gaps."""
        if self.repository is not None:
            db_fvgs = await self.repository.get_fvgs(symbol, timeframe)
            if db_fvgs:
                return db_fvgs
        latest = await self.get_latest_smart_money(symbol, timeframe)
        return latest.fair_value_gaps if latest else []

    async def get_supply_demand(
        self, symbol: str, timeframe: str
    ) -> list[SupplyDemandZone]:
        """Get Supply and Demand zones."""
        latest = await self.get_latest_smart_money(symbol, timeframe)
        return latest.supply_demand if latest else []

    async def get_premium_discount(
        self, symbol: str, timeframe: str
    ) -> PremiumDiscountZone | None:
        """Get Premium / Discount zone analysis."""
        latest = await self.get_latest_smart_money(symbol, timeframe)
        return latest.premium_discount if latest else None
