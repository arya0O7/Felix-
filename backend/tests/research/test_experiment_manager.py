"""Unit tests for ExperimentManager."""

import pytest

from app.shared.contracts.research import ExperimentStatus, ResearchPerformanceMetrics
from app.research.experiment_manager import ExperimentManager


def test_experiment_lifecycle():
    em = ExperimentManager()

    exp = em.create_experiment(
        title="Evidence Weight Optimization",
        hypothesis="Increasing Smart Money weight improves win rate",
        category="ParameterOptimization",
    )

    assert exp.status == ExperimentStatus.PROPOSED
    assert exp.title == "Evidence Weight Optimization"

    updated = em.update_experiment_status(
        experiment_id=exp.experiment_id,
        status=ExperimentStatus.COMPLETED,
        results=ResearchPerformanceMetrics(sharpe_ratio=2.4),
    )

    assert updated.status == ExperimentStatus.COMPLETED
    assert updated.results.sharpe_ratio == 2.4
    assert updated.completed_at is not None
