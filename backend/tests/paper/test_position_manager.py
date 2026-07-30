"""Unit tests for PositionManager."""

import pytest

from app.shared.contracts.paper import OrderStatus, OrderType, PaperOrder, PositionSide
from app.paper.position_manager import PositionManager


def test_position_lifecycle_and_stop_loss():
    pm = PositionManager()

    order = PaperOrder(
        order_id="o200",
        strategy_id="s1",
        decision_id="d1",
        symbol="EURUSD",
        order_type=OrderType.MARKET,
        side=PositionSide.LONG,
        requested_price=1.1000,
        filled_price=1.1000,
        quantity_lots=1.0,
        stop_loss=1.0950,
        take_profit=1.1100,
        status=OrderStatus.FILLED,
    )

    pos = pm.open_position_from_order(order)
    assert pos.position_id in pm.open_positions
    assert pos.margin_used_usd > 0.0

    # Tick 1: Price goes up -> Unrealized P/L positive
    pm.update_positions_on_tick(symbol="EURUSD", current_bid=1.1050, current_ask=1.1052)
    updated = pm.open_positions[pos.position_id]
    assert updated.unrealized_pnl_usd == 500.0

    # Tick 2: Price hits stop loss -> Position closed
    closed = pm.update_positions_on_tick(symbol="EURUSD", current_bid=1.0948, current_ask=1.0950)
    assert len(closed) == 1
    assert closed[0].is_open is False
    assert closed[0].realized_pnl_usd == -500.0
    assert pos.position_id not in pm.open_positions
