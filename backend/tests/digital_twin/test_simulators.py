"""Unit tests for stress simulation modes."""

import pytest

from app.digital_twin.modes import (
    GapSimulator,
    HistoricalReplaySimulator,
    LatencySimulator,
    MonteCarloSimulator,
    SlippageSimulator,
    VolatilityStressSimulator,
)
from app.shared.contracts.digital_twin import DigitalTwinRunConfig
from app.shared.contracts.strategy import (
    PositionSizingConfig,
    StrategyItem,
    StrategyType,
)


@pytest.fixture
def strategy():
    return StrategyItem(
        strategy_id="strat-sim-1",
        symbol="EURUSD",
        timeframe="M15",
        direction="Bullish",
        type=StrategyType.LIMIT_ENTRY,
        score=85.0,
        entry=1.1000,
        stop_loss=1.0950,
        take_profit=[1.1150],
        position_sizing=PositionSizingConfig(),
        reason="Simulator test plan",
    )


@pytest.fixture
def config():
    return DigitalTwinRunConfig(simulations=50)


def test_historical_replay_simulator(strategy, config):
    sim = HistoricalReplaySimulator()
    res = sim.simulate(strategy=strategy, config=config, seed=1)

    assert res["mode"] == "HistoricalReplay"
    assert "win" in res
    assert "pnl_r" in res
    assert "mae_pips" in res
    assert "mfe_pips" in res


def test_monte_carlo_simulator(strategy, config):
    sim = MonteCarloSimulator()
    res = sim.simulate(strategy=strategy, config=config, seed=2)

    assert res["mode"] == "MonteCarlo"
    assert "win" in res
    assert res["slippage_pips"] >= 0.0


def test_slippage_simulator(strategy, config):
    sim = SlippageSimulator()
    res = sim.simulate(strategy=strategy, config=config, seed=3)

    assert res["mode"] == "SlippageSimulation"
    assert res["slippage_pips"] > 0.0


def test_latency_simulator(strategy, config):
    sim = LatencySimulator()
    res = sim.simulate(strategy=strategy, config=config, seed=4)

    assert res["mode"] == "LatencySimulation"
    assert res["latency_ms"] > 0.0


def test_gap_simulator(strategy, config):
    sim = GapSimulator()
    res = sim.simulate(strategy=strategy, config=config, seed=5)

    assert res["mode"] == "GapSimulation"
    assert "gap_event" in res


def test_volatility_stress_simulator(strategy, config):
    sim = VolatilityStressSimulator()
    res = sim.simulate(strategy=strategy, config=config, seed=6)

    assert res["mode"] == "VolatilityStress"
    assert res["volatility_multiplier"] > 0.0
