"""Tests for Research Lab Engine."""

from unittest.mock import AsyncMock, MagicMock

import pytest

from app.research_lab.engine import ResearchLabEngine


@pytest.fixture
def mock_sf():
    mock_session = AsyncMock()
    mock_session.execute = AsyncMock(return_value=MagicMock(scalar_one_or_none=lambda: None, scalar_one=lambda: 0, scalars=lambda: MagicMock(all=lambda: [])))
    mock_session.commit = AsyncMock()
    mock_session.close = AsyncMock()
    return MagicMock(return_value=mock_session)


@pytest.fixture
def engine(mock_sf):
    return ResearchLabEngine(mock_sf)


class TestExperimentCreation:
    async def test_create_experiment(self, engine):
        result = await engine.create_experiment("Test Experiment", "Testing", "Hypothesis")
        assert result["name"] == "Test Experiment"


class TestStrategyComparison:
    async def test_compare_strategies(self, engine):
        result = await engine.compare_strategies("Strategy A", "Strategy B")
        assert "strategy_a" in result
        assert "strategy_b" in result
        assert "metrics_a" in result
        assert "metrics_b" in result
        assert "winner" in result
        assert "summary" in result


class TestAnalytics:
    async def test_get_analytics(self, engine):
        result = await engine.get_analytics()
        assert "total_experiments" in result
        assert "active_experiments" in result
        assert "completed_experiments" in result
        assert "success_rate" in result


class TestRunExperiment:
    async def test_run_experiment_not_found(self, engine):
        with pytest.raises(ValueError, match="not found"):
            await engine.run_experiment("nonexistent")


class TestExperimentRuns:
    async def test_get_runs_empty(self, engine):
        runs = await engine.get_runs("exp1")
        assert isinstance(runs, list)
        assert len(runs) == 0


class TestDatasets:
    async def test_list_datasets_empty(self, engine):
        datasets = await engine.list_datasets()
        assert isinstance(datasets, list)
