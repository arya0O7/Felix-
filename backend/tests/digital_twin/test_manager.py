"""Tests for SimulationManager."""

import pytest

from app.digital_twin.manager import SimulationManager
from app.shared.contracts.digital_twin import DigitalTwinRunConfig
from app.shared.contracts.strategy import (
    PositionSizingConfig,
    StrategyItem,
    StrategyType,
)


@pytest.fixture
def strategy():
    return StrategyItem(
        strategy_id="strat-mgr-1",
        symbol="EURUSD",
        timeframe="M15",
        direction="Bullish",
        type=StrategyType.MARKET_ENTRY,
        score=82.0,
        entry=1.1000,
        stop_loss=1.0950,
        take_profit=[1.1100],
        position_sizing=PositionSizingConfig(),
        reason="Manager test plan",
    )


@pytest.mark.parametrize("num_sims", [25, 100, 250])
def test_simulation_manager_batch_sizes(strategy, num_sims):
    mgr = SimulationManager()
    cfg = DigitalTwinRunConfig(simulations=num_sims)

    results = mgr.run_batch(strategy=strategy, config=cfg)

    assert len(results) == num_sims
    modes = {r["mode"] for r in results}
    assert len(modes) >= 4  # Ran across multiple modes
