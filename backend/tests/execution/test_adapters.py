"""Unit tests for MT5Adapter and PaperBrokerAdapter."""

import pytest

from app.shared.contracts.execution import ExecutionOrder, ExecutionOrderStatus
from app.execution.adapters.mt5 import MT5Adapter
from app.execution.adapters.paper import PaperBrokerAdapter


@pytest.mark.asyncio
async def test_mt5_adapter_order_placement():
    adapter = MT5Adapter(account_number="MT5-TEST-100")
    assert await adapter.connect() is True

    order = ExecutionOrder(
        order_id="o-mt5-1",
        idempotency_key="key-1",
        strategy_id="s1",
        decision_id="d1",
        symbol="EURUSD",
        side="Long",
        order_type="Market",
        requested_price=1.1000,
    )

    filled_order, success = await adapter.place_order(order)
    assert success is True
    assert filled_order.status == ExecutionOrderStatus.FILLED
    assert filled_order.broker_ticket is not None

    positions = await adapter.get_positions()
    assert len(positions) == 1

    status = await adapter.get_account_status()
    assert status.account_number == "MT5-TEST-100"


@pytest.mark.asyncio
async def test_paper_adapter_order_placement():
    adapter = PaperBrokerAdapter()
    order = ExecutionOrder(
        order_id="o-paper-1",
        idempotency_key="key-2",
        strategy_id="s1",
        decision_id="d1",
        symbol="GBPUSD",
        side="Short",
        order_type="Market",
        requested_price=1.2800,
    )

    filled, ok = await adapter.place_order(order)
    assert ok is True
    assert filled.status == ExecutionOrderStatus.FILLED
