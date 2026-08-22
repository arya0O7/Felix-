"""Tests for ExecutionRepository."""

import pytest

from app.execution.repository import ExecutionRepository
from app.shared.contracts.execution import ExecutionOrder, ExecutionOrderStatus


@pytest.mark.asyncio
async def test_execution_repository_memory_fallback():
    repo = ExecutionRepository(session=None)

    order = ExecutionOrder(
        order_id="o-repo-1",
        idempotency_key="key-repo-1",
        strategy_id="s1",
        decision_id="d1",
        symbol="EURUSD",
        side="Long",
        order_type="Market",
        requested_price=1.1000,
        status=ExecutionOrderStatus.SUBMITTED,
    )

    await repo.save_order(order)
    orders = await repo.list_orders()

    assert len(orders) == 1
    assert orders[0].order_id == "o-repo-1"
