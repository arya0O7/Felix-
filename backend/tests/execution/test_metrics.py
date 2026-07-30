"""Unit tests for ExecutionMetricsTracker."""

import pytest

from app.execution.metrics import ExecutionMetricsTracker


def test_metrics_tracker():
    tracker = ExecutionMetricsTracker()

    tracker.record_order_result(success=True, latency_ms=10.0, slippage_pips=0.1)
    tracker.record_order_result(success=True, latency_ms=20.0, slippage_pips=0.3)
    tracker.record_order_result(success=False, latency_ms=30.0, slippage_pips=0.5)

    metrics = tracker.get_metrics()
    assert metrics.total_orders == 3
    assert metrics.successful_orders == 2
    assert metrics.rejected_orders == 1
    assert metrics.success_rate_pct == 66.7
    assert metrics.average_order_latency_ms == 20.0
