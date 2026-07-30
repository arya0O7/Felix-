"""Unit tests for ExecutionOrderManager."""

import pytest

from app.shared.contracts.execution import ExecutionOrder
from app.execution.order_manager import ExecutionOrderManager


def test_idempotency_and_duplicate_prevention():
    om = ExecutionOrderManager()

    order = ExecutionOrder(
        order_id="o-idem-1",
        idempotency_key="key-unique-123",
        strategy_id="s1",
        decision_id="d1",
        symbol="EURUSD",
        side="Long",
        order_type="Market",
        requested_price=1.1000,
    )

    assert om.is_duplicate("key-unique-123") is False
    om.register_order(order)
    assert om.is_duplicate("key-unique-123") is True
    assert om.get_order("o-idem-1") is not None
