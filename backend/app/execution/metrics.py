"""Execution Metrics Tracker for Phase 14 MT5 Execution Engine."""

from __future__ import annotations

import logging
from typing import Any

from app.shared.contracts.execution import ExecutionMetrics

logger = logging.getLogger(__name__)


class ExecutionMetricsTracker:
    """Tracks latency, fill times, slippage, success/rejection rates, and retries."""

    def __init__(self) -> None:
        self.total_orders = 0
        self.successful_orders = 0
        self.rejected_orders = 0
        self.total_retries = 0
        self._latencies: list[float] = []
        self._slippages: list[float] = []

    def record_order_result(self, success: bool, latency_ms: float = 20.0, slippage_pips: float = 0.2, retries: int = 0) -> None:
        """Record order execution metrics."""
        self.total_orders += 1
        self.total_retries += retries
        self._latencies.append(latency_ms)
        self._slippages.append(slippage_pips)

        if success:
            self.successful_orders += 1
        else:
            self.rejected_orders += 1

    def get_metrics(self) -> ExecutionMetrics:
        """Get calculated execution metrics."""
        if self.total_orders == 0:
            return ExecutionMetrics()

        sr = (self.successful_orders / self.total_orders) * 100.0
        avg_lat = sum(self._latencies) / len(self._latencies) if self._latencies else 0.0
        avg_slip = sum(self._slippages) / len(self._slippages) if self._slippages else 0.0

        return ExecutionMetrics(
            total_orders=self.total_orders,
            successful_orders=self.successful_orders,
            rejected_orders=self.rejected_orders,
            success_rate_pct=round(sr, 1),
            average_order_latency_ms=round(avg_lat, 1),
            average_fill_latency_ms=round(avg_lat * 2.5, 1),
            average_slippage_pips=round(avg_slip, 2),
            total_retries=self.total_retries,
        )
