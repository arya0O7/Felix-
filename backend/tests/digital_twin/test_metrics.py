"""Tests for TwinMetricsCalculator."""


from app.digital_twin.metrics import TwinMetricsCalculator
from app.shared.contracts.strategy import (
    PositionSizingConfig,
    StrategyItem,
    StrategyType,
)


def test_twin_metrics_calculator():
    calc = TwinMetricsCalculator()

    strategy = StrategyItem(
        symbol="EURUSD",
        timeframe="M15",
        direction="Bullish",
        type=StrategyType.LIMIT_ENTRY,
        score=85.0,
        entry=1.1000,
        stop_loss=1.0950,
        take_profit=[1.1100],
        position_sizing=PositionSizingConfig(),
        reason="Metrics test plan",
    )

    outcomes = [
        {"win": True, "pnl_r": 2.0, "drawdown_pct": 0.2, "holding_time_hours": 3.0, "mae_pips": 5.0, "mfe_pips": 20.0},
        {"win": True, "pnl_r": 1.8, "drawdown_pct": 0.3, "holding_time_hours": 4.0, "mae_pips": 8.0, "mfe_pips": 18.0},
        {"win": False, "pnl_r": -1.0, "drawdown_pct": 0.8, "holding_time_hours": 2.0, "mae_pips": 12.0, "mfe_pips": 4.0, "stopped_out": True},
        {"win": True, "pnl_r": 2.1, "drawdown_pct": 0.1, "holding_time_hours": 3.5, "mae_pips": 4.0, "mfe_pips": 21.0},
    ]

    metrics = calc.calculate_metrics(strategy=strategy, outcomes=outcomes)

    assert metrics.expected_win_rate == 75.0
    assert metrics.profit_factor > 3.0
    assert metrics.expected_return > 1.0
    assert metrics.robustness_score > 60.0
