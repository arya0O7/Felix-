"""Unit tests for PositionReconciler."""

import pytest

from app.shared.contracts.execution import ExecutionOrder
from app.execution.adapters.mt5 import MT5Adapter
from app.execution.position_reconciler import PositionReconciler


@pytest.mark.asyncio
async def test_position_reconciler_sync():
    adapter = MT5Adapter()
    await adapter.connect()

    order = ExecutionOrder(
        order_id="o-rec-1",
        idempotency_key="key-rec-1",
        strategy_id="s1",
        decision_id="d1",
        symbol="EURUSD",
        side="Long",
        order_type="Market",
        requested_price=1.1000,
    )

    await adapter.place_order(order)

    reconciler = PositionReconciler()
    resync = await reconciler.reconcile(adapter)

    assert resync.broker_positions_count == 1
    assert resync.status == "ReconciledMismatches"  # Local was 0, now 1 synced
