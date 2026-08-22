"""Tests for PaperTradingRepository."""

import pytest

from app.paper.repository import PaperTradingRepository
from app.shared.contracts.paper import OrderStatus, OrderType, PaperOrder, PositionSide


@pytest.mark.asyncio
async def test_paper_repository_memory_fallback():
    repo = PaperTradingRepository(session=None)

    order = PaperOrder(
        order_id="o300",
        strategy_id="s1",
        decision_id="d1",
        symbol="EURUSD",
        order_type=OrderType.MARKET,
        side=PositionSide.LONG,
        requested_price=1.1000,
        status=OrderStatus.PENDING,
    )

    await repo.save_order(order)
    orders = await repo.list_orders()

    assert len(orders) == 1
    assert orders[0].order_id == "o300"
