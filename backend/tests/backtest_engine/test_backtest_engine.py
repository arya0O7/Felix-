"""Integration tests for Phase 3 Backtest Engine & Event-Loop Orchestrator."""

from datetime import datetime, timedelta, timezone
from decimal import Decimal
import pytest

from app.shared.contracts.candle import Candle
from app.backtest_engine.clock import SimulationClock, LookAheadViolationError
from app.backtest_engine.data.provider import HistoricalDataProvider, PointInTimeQuery
from app.backtest_engine.strategy.phase2_adapter import Phase2ConfluenceStrategy
from app.backtest_engine.execution.costs import CostModel
from app.backtest_engine.execution.simulator import ExecutionSimulator
from app.backtest_engine.portfolio.positions import PortfolioTracker
from app.backtest_engine.engine import BacktestEngine
from app.backtest_engine.service import BacktestService


def test_portfolio_tracker_decimal_precision():
    """Verify PortfolioTracker calculates cash and position accounting using Decimal precision."""
    tracker = PortfolioTracker(initial_cash=Decimal("100000.00"))
    assert tracker.cash == Decimal("100000.00")
    assert tracker.get_position("XAUUSD") == Decimal("0.0")


def test_cost_model_quadratic_impact():
    """Verify CostModel calculates half-spread and volume impact slippage."""
    costs = CostModel(spread_pct=0.0002, market_impact_gamma=0.1)
    fill_p, comm, slip = costs.calculate_costs(side="BUY", price=2400.0, quantity=10.0, bar_volume=100.0)

    assert fill_p > 2400.0
    assert comm >= 0.0
    assert slip > 0.0


def test_full_backtest_service_run():
    """Integration test running complete backtest over a fixed dataset."""
    t0 = datetime(2026, 7, 1, 12, 0, tzinfo=timezone.utc)
    candles = []
    for i in range(50):
        ts = t0 + timedelta(minutes=15 * i)
        p = 2400.0 + (i * 0.5)
        candles.append(
            Candle(
                symbol="XAUUSD", timeframe="M15", timestamp=ts,
                open=p, high=p + 2.0, low=p - 1.0, close=p + 1.0, volume=1000
            )
        )

    service = BacktestService()
    report = service.run_backtest(candles, initial_cash=100000.0)

    assert report.run_id.startswith("bt_")
    assert report.initial_capital == 100000.0
    assert report.deflated_sharpe_report is not None
    assert report.deflated_sharpe_report.trials_count >= 1
