"""Unit tests for FillSimulator."""

import pytest

from app.paper.fill_simulator import ExecutionQualityProfile, FillSimulator
from app.shared.contracts.paper import OrderStatus, OrderType, PaperOrder, PositionSide


@pytest.fixture
def market_buy_order():
    return PaperOrder(
        order_id="o100",
        strategy_id="s1",
        decision_id="d1",
        symbol="EURUSD",
        order_type=OrderType.MARKET,
        side=PositionSide.LONG,
        requested_price=1.1000,
        quantity_lots=1.0,
    )


@pytest.fixture
def limit_buy_order():
    return PaperOrder(
        order_id="o101",
        strategy_id="s1",
        decision_id="d1",
        symbol="EURUSD",
        order_type=OrderType.BUY_LIMIT,
        side=PositionSide.LONG,
        requested_price=1.1000,
        quantity_lots=1.0,
    )


def test_market_order_fill(market_buy_order):
    sim = FillSimulator(profile=ExecutionQualityProfile.NORMAL)
    filled_order, is_filled = sim.simulate_fill(
        order=market_buy_order, current_bid=1.1000, current_ask=1.1002
    )

    assert is_filled is True
    assert filled_order.status == OrderStatus.FILLED
    assert filled_order.filled_price >= 1.1002
    assert filled_order.commission_usd > 0.0


def test_limit_order_pending_and_fill(limit_buy_order):
    sim = FillSimulator(profile=ExecutionQualityProfile.NORMAL)

    # 1. Ask is above limit -> Not filled
    _o1, filled1 = sim.simulate_fill(order=limit_buy_order, current_bid=1.1004, current_ask=1.1006)
    assert filled1 is False

    # 2. Ask drops to or below limit -> Filled
    o2, filled2 = sim.simulate_fill(order=limit_buy_order, current_bid=1.0998, current_ask=1.1000)
    assert filled2 is True
    assert o2.status == OrderStatus.FILLED
