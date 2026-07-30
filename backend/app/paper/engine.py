"""Phase 13 Paper Trading Engine Core.

Orchestrates simulated order routing, fill simulation, position management,
virtual account tracking, trade journaling, performance analytics, and event publishing.
"""

from __future__ import annotations

import asyncio
import logging
import uuid
from typing import Any

from app.events.bus import Event, EventBus
from app.shared.contracts.events import DomainEventType
from app.shared.contracts.paper import (
    OrderStatus,
    OrderType,
    PaperOrder,
    PaperPerformanceMetrics,
    PaperPosition,
    PositionSide,
    TradeJournalEntry,
    VirtualAccount,
)
from app.shared.contracts.strategy import StrategyItem
from app.paper.fill_simulator import ExecutionQualityProfile, FillSimulator
from app.paper.flags import FeatureFlagManager
from app.paper.journal import TradeJournal
from app.paper.performance import PaperPerformanceAnalytics
from app.paper.position_manager import PositionManager
from app.paper.virtual_account import VirtualAccountManager

logger = logging.getLogger(__name__)


class PaperTradingEngine:
    """Core Paper Trading Engine for simulated market order execution and account management."""

    def __init__(self, event_bus: EventBus | None = None) -> None:
        self.event_bus = event_bus
        self.fill_simulator = FillSimulator(profile=ExecutionQualityProfile.NORMAL)
        self.position_manager = PositionManager()
        self.account_manager = VirtualAccountManager(starting_balance=100000.0)
        self.journal = TradeJournal()
        self.analytics = PaperPerformanceAnalytics()
        self.flags = FeatureFlagManager()
        self._pending_orders: dict[str, PaperOrder] = {}

    def submit_strategy_order(self, strategy: StrategyItem) -> PaperOrder:
        """Create a paper order from an approved strategy."""
        ot = (
            OrderType.MARKET
            if str(strategy.type) in ("MarketEntry", "StrategyType.MARKET_ENTRY")
            else OrderType.BUY_LIMIT if strategy.direction == "Bullish" else OrderType.SELL_LIMIT
        )
        side = PositionSide.LONG if strategy.direction == "Bullish" else PositionSide.SHORT
        tp = strategy.take_profit[0] if strategy.take_profit else None

        order = PaperOrder(
            order_id=str(uuid.uuid4()),
            strategy_id=strategy.strategy_id,
            decision_id=strategy.decision_id or "dec-paper",
            symbol=strategy.symbol,
            order_type=ot,
            side=side,
            requested_price=strategy.entry,
            quantity_lots=strategy.position_sizing.risk_percent,
            stop_loss=strategy.stop_loss,
            take_profit=tp,
            status=OrderStatus.PENDING,
        )

        self._pending_orders[order.order_id] = order
        self._publish_event(DomainEventType.PAPER_ORDER_CREATED, {"order_id": order.order_id, "symbol": order.symbol})
        logger.info("Submitted PaperOrder %s for %s (%s @ %.5f)", order.order_id, order.symbol, order.order_type, order.requested_price)
        return order

    def process_price_update(
        self, symbol: str, current_bid: float, current_ask: float
    ) -> list[PaperPosition]:
        """Process tick price update: attempt order fills and update open position stops/TPs."""
        # 1. Process pending order fills
        for order_id, order in list(self._pending_orders.items()):
            if order.symbol != symbol:
                continue

            filled_order, is_filled = self.fill_simulator.simulate_fill(
                order=order, current_bid=current_bid, current_ask=current_ask
            )

            if is_filled:
                self._pending_orders.pop(order_id)
                self._publish_event(DomainEventType.PAPER_ORDER_FILLED, {"order_id": filled_order.order_id, "filled_price": filled_order.filled_price})

                pos = self.position_manager.open_position_from_order(order=filled_order)
                self._publish_event(DomainEventType.PAPER_POSITION_OPENED, {"position_id": pos.position_id, "symbol": pos.symbol})

        # 2. Update live position stops/TPs & unrealized P/L
        closed_positions = self.position_manager.update_positions_on_tick(
            symbol=symbol, current_bid=current_bid, current_ask=current_ask
        )

        for pos in closed_positions:
            self.account_manager.apply_realized_pnl(pos.realized_pnl_usd)
            entry = self.journal.record_closed_position(pos)
            self._publish_event(DomainEventType.PAPER_POSITION_CLOSED, {"position_id": pos.position_id, "pnl_usd": pos.realized_pnl_usd})

        return closed_positions

    def get_account_state(self) -> VirtualAccount:
        """Get current virtual account state."""
        return self.account_manager.update_account(list(self.position_manager.open_positions.values()))

    def get_performance_metrics(self) -> PaperPerformanceMetrics:
        """Get paper trading performance metrics."""
        return self.analytics.calculate_performance(self.journal.get_entries())

    def reset(self) -> VirtualAccount:
        """Reset paper trading engine state."""
        self._pending_orders.clear()
        self.position_manager.open_positions.clear()
        self.position_manager.closed_positions.clear()
        return self.account_manager.reset_account()

    def _publish_event(self, event_type: DomainEventType | str, payload: dict[str, Any]) -> None:
        if not self.event_bus:
            return
        event = Event(event_type=event_type, payload=payload)
        try:
            loop = asyncio.get_running_loop()
            loop.create_task(self.event_bus.publish(event))
        except RuntimeError:
            pass
