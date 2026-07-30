"""Unit tests for BenchmarkFramework."""

import pytest

from app.shared.contracts.research import ResearchExperiment, ResearchPerformanceMetrics
from app.research.benchmark import BenchmarkFramework


def test_benchmark_comparison():
    bf = BenchmarkFramework()

    exp_a = ResearchExperiment(
        title="Strategy A",
        hypothesis="Baseline",
        category="Strategy",
        results=ResearchPerformanceMetrics(sharpe_ratio=1.6, win_rate_pct=60.0),
    )
    exp_b = ResearchExperiment(
        title="Strategy B",
        hypothesis="Enhanced",
        category="Strategy",
        results=ResearchPerformanceMetrics(sharpe_ratio=2.2, win_rate_pct=68.0),
    )

    comp = bf.compare_experiments(exp_a, exp_b)
    assert comp.sharpe_diff == 0.6
    assert comp.win_rate_diff_pct == 8.0
    assert comp.winner_experiment_id == exp_b.experiment_id
    assert comp.statistically_significant is True
