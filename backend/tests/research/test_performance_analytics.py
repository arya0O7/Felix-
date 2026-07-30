"""Unit tests for ResearchPerformanceAnalytics."""

import pytest

from app.research.performance_analytics import ResearchPerformanceAnalytics


def test_research_performance_analytics():
    pa = ResearchPerformanceAnalytics()

    metrics = pa.compute_metrics(cagr_pct=25.0, sharpe=2.2, max_drawdown_pct=5.0)
    assert metrics.cagr_pct == 25.0
    assert metrics.sharpe_ratio == 2.2
    assert metrics.calmar_ratio == 5.0
    assert metrics.recovery_factor == 5.0
