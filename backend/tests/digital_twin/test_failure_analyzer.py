"""Tests for FailureAnalyzer."""


from app.digital_twin.failure_analyzer import FailureAnalyzer
from app.shared.contracts.digital_twin import TwinMetrics
from app.shared.contracts.strategy import (
    PositionSizingConfig,
    StrategyItem,
    StrategyType,
)


def test_failure_analyzer_warnings():
    fa = FailureAnalyzer()

    strategy = StrategyItem(
        symbol="EURUSD",
        timeframe="M15",
        direction="Bullish",
        type=StrategyType.LIMIT_ENTRY,
        score=70.0,
        entry=1.1000,
        stop_loss=1.0950,
        take_profit=[1.1100],
        position_sizing=PositionSizingConfig(),
        reason="FA test plan",
    )

    metrics = TwinMetrics(
        expected_return=0.2,
        expected_drawdown=1.5,
        worst_drawdown=2.5,
        expected_win_rate=40.0,
        profit_factor=0.8,
        maximum_drawdown=2.0,
        average_drawdown=1.2,
        expected_reward_risk=2.0,
        avg_holding_time_hours=4.0,
        max_adverse_excursion_pips=25.0,
        max_favorable_excursion_pips=10.0,
        robustness_score=45.0,
    )

    outcomes = [
        {"mode": "SlippageSimulation", "win": False, "stopped_out": True},
        {"mode": "SlippageSimulation", "win": False, "stopped_out": True},
        {"mode": "LatencySimulation", "win": False, "stopped_out": True},
        {"mode": "HistoricalReplay", "win": True, "stopped_out": False},
    ]

    analysis = fa.analyze(strategy=strategy, outcomes=outcomes, metrics=metrics)

    assert analysis.frequent_stop_outs is True
    assert analysis.poor_robustness is True
    assert len(analysis.warnings) >= 2
