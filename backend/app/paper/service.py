"""Paper Trading Service — Facade for Phase 13 Paper Trading Engine & Feature Flags.

Unifies PaperTradingEngine, PaperTradingRepository, and EventBus.
"""

from __future__ import annotations

import logging
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.events.bus import EventBus
from app.shared.contracts.paper import (
    FeatureFlag,
    PaperOrder,
    PaperPerformanceMetrics,
    PaperPosition,
    TradeJournalEntry,
    VirtualAccount,
)
from app.shared.contracts.strategy import StrategyItem
from app.paper.engine import PaperTradingEngine
from app.paper.repository import PaperTradingRepository

logger = logging.getLogger(__name__)


class PaperTradingService:
    """Service facade managing paper trading execution, virtual accounts, and feature flags."""

    def __init__(
        self,
        event_bus: EventBus,
        session: AsyncSession | None = None,
    ) -> None:
        self.event_bus = event_bus
        self.session = session
        self.engine = PaperTradingEngine(event_bus=event_bus)
        self.repository = PaperTradingRepository(session=session)

    def set_session(self, session: AsyncSession) -> None:
        """Inject request-scoped database session."""
        self.session = session
        self.repository.session = session

    async def submit_strategy_order(self, strategy: StrategyItem) -> PaperOrder:
        """Submit order for an approved strategy."""
        order = self.engine.submit_strategy_order(strategy)
        await self.repository.save_order(order)
        return order

    async def process_tick(self, symbol: str, current_bid: float, current_ask: float) -> list[PaperPosition]:
        """Process price update against active orders and positions."""
        closed_positions = self.engine.process_price_update(symbol=symbol, current_bid=current_bid, current_ask=current_ask)

        for pos in closed_positions:
            await self.repository.save_position(pos)
            entry = self.engine.journal.get_entries()[0] if self.engine.journal.get_entries() else None
            if entry:
                await self.repository.save_journal_entry(entry)

        return closed_positions

    async def get_account_state(self) -> VirtualAccount:
        """Get virtual account state."""
        return self.engine.get_account_state()

    async def get_performance(self) -> PaperPerformanceMetrics:
        """Get performance metrics."""
        return self.engine.get_performance_metrics()

    async def list_orders(self, status: str | None = None, limit: int = 100) -> list[PaperOrder]:
        """List orders."""
        return await self.repository.list_orders(status=status, limit=limit)

    async def list_positions(self, is_open: bool | None = None, limit: int = 100) -> list[PaperPosition]:
        """List positions."""
        return await self.repository.list_positions(is_open=is_open, limit=limit)

    async def list_journal(self, limit: int = 100) -> list[TradeJournalEntry]:
        """List trade journal."""
        memory_entries = self.engine.journal.get_entries(limit=limit)
        if memory_entries:
            return memory_entries
        return await self.repository.list_journal_entries(limit=limit)

    async def reset_paper_trading(self) -> VirtualAccount:
        """Reset paper trading state."""
        return self.engine.reset()

    async def list_feature_flags(self) -> list[FeatureFlag]:
        """List feature flags."""
        return self.engine.flags.list_flags()

    async def toggle_feature_flag(self, flag_name: str, enabled: bool | None = None) -> FeatureFlag | None:
        """Toggle feature flag."""
        return self.engine.flags.toggle_flag(flag_name=flag_name, enabled=enabled)
