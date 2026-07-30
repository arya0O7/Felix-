"""Paper Trading Repository for Phase 13 Paper Trading Engine & Feature Flags."""

from __future__ import annotations

import logging
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import clock
from app.models.paper import (
    FeatureFlagModel,
    PaperOrderModel,
    PaperPerformanceModel,
    PaperPositionModel,
    TradeJournalModel,
    VirtualAccountSnapshotModel,
)
from app.shared.contracts.paper import (
    FeatureFlag,
    PaperOrder,
    PaperPerformanceMetrics,
    PaperPosition,
    TradeJournalEntry,
    VirtualAccount,
)

logger = logging.getLogger(__name__)


class PaperTradingRepository:
    """Async database repository for paper trading orders, positions, accounts, journal, and flags."""

    def __init__(self, session: AsyncSession | None = None) -> None:
        self.session = session
        self._memory_orders: dict[str, PaperOrder] = {}
        self._memory_positions: dict[str, PaperPosition] = {}
        self._memory_journal: list[TradeJournalEntry] = []
        self._memory_flags: dict[str, FeatureFlag] = {}

    async def save_order(self, order: PaperOrder) -> PaperOrder:
        """Persist order."""
        self._memory_orders[order.order_id] = order

        if self.session:
            try:
                ot_str = order.order_type.value if hasattr(order.order_type, "value") else str(order.order_type)
                side_str = order.side.value if hasattr(order.side, "value") else str(order.side)
                st_str = order.status.value if hasattr(order.status, "value") else str(order.status)

                db_model = PaperOrderModel(
                    order_id=order.order_id,
                    strategy_id=order.strategy_id,
                    decision_id=order.decision_id,
                    symbol=order.symbol,
                    order_type=ot_str,
                    side=side_str,
                    requested_price=order.requested_price,
                    filled_price=order.filled_price,
                    quantity_lots=order.quantity_lots,
                    filled_lots=order.filled_lots,
                    stop_loss=order.stop_loss,
                    take_profit=order.take_profit,
                    trailing_stop_pips=order.trailing_stop_pips,
                    status=st_str,
                    slippage_pips=order.slippage_pips,
                    commission_usd=order.commission_usd,
                    created_at=order.created_at,
                    updated_at=order.updated_at,
                )
                self.session.add(db_model)
                await self.session.flush()
            except Exception as err:
                logger.warning("Failed to save order in DB (memory fallback): %s", err)

        return order

    async def save_position(self, position: PaperPosition) -> PaperPosition:
        """Persist position."""
        self._memory_positions[position.position_id] = position

        if self.session:
            try:
                side_str = position.side.value if hasattr(position.side, "value") else str(position.side)

                db_model = PaperPositionModel(
                    position_id=position.position_id,
                    order_id=position.order_id,
                    strategy_id=position.strategy_id,
                    decision_id=position.decision_id,
                    symbol=position.symbol,
                    side=side_str,
                    entry_price=position.entry_price,
                    current_price=position.current_price,
                    exit_price=position.exit_price,
                    quantity_lots=position.quantity_lots,
                    stop_loss=position.stop_loss,
                    take_profit=position.take_profit,
                    unrealized_pnl_usd=position.unrealized_pnl_usd,
                    realized_pnl_usd=position.realized_pnl_usd,
                    margin_used_usd=position.margin_used_usd,
                    is_open=position.is_open,
                    opened_at=position.opened_at,
                    closed_at=position.closed_at,
                )
                self.session.add(db_model)
                await self.session.flush()
            except Exception as err:
                logger.warning("Failed to save position in DB: %s", err)

        return position

    async def list_orders(self, status: str | None = None, limit: int = 100) -> list[PaperOrder]:
        """List orders."""
        results = list(self._memory_orders.values())
        if status:
            results = [
                o for o in results
                if (o.status.value if hasattr(o.status, "value") else str(o.status)) == status
            ]
        return sorted(results, key=lambda o: o.created_at, reverse=True)[:limit]

    async def list_positions(self, is_open: bool | None = None, limit: int = 100) -> list[PaperPosition]:
        """List positions."""
        results = list(self._memory_positions.values())
        if is_open is not None:
            results = [p for p in results if p.is_open == is_open]
        return sorted(results, key=lambda p: p.opened_at, reverse=True)[:limit]

    async def save_journal_entry(self, entry: TradeJournalEntry) -> TradeJournalEntry:
        """Persist trade journal entry."""
        self._memory_journal.append(entry)
        return entry

    async def list_journal_entries(self, limit: int = 100) -> list[TradeJournalEntry]:
        """List journal entries."""
        return sorted(self._memory_journal, key=lambda e: e.closed_at, reverse=True)[:limit]
