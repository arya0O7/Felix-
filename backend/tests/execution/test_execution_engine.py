"""Integration tests for ExecutionEngine."""

import pytest

from app.events.bus import EventBus
from app.execution.adapters.mt5 import MT5Adapter
from app.execution.engine import ExecutionEngine
from app.shared.contracts.execution import ExecutionOrderStatus


@pytest.mark.asyncio
async def test_execution_engine_full_flow():
    bus = EventBus()
    adapter = MT5Adapter()
    engine = ExecutionEngine(event_bus=bus, adapter=adapter)

    order = await engine.execute_plan(
        strategy_id="s100",
        decision_id="d100",
        symbol="EURUSD",
        side="Long",
        order_type="Market",
        requested_price=1.1000,
        idempotency_key="key-exec-test-1",
    )

    assert order.status == ExecutionOrderStatus.FILLED
    assert order.broker_ticket is not None

    # Duplicate execution should raise ValueError
    with pytest.raises(ValueError, match="Duplicate execution request rejected"):
        await engine.execute_plan(
            strategy_id="s100",
            decision_id="d100",
            symbol="EURUSD",
            side="Long",
            order_type="Market",
            requested_price=1.1000,
            idempotency_key="key-exec-test-1",
        )

    metrics = engine.get_metrics()
    assert metrics.total_orders == 1
    assert metrics.success_rate_pct == 100.0

    status = await engine.get_account_status()
    assert status.connected is True
