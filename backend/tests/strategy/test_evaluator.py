"""Unit tests for StrategyEvaluator."""

from datetime import datetime, timezone
import pytest

from app.shared.contracts.strategy import PositionSizingConfig, StrategyItem, StrategyType
from app.strategy.evaluator import StrategyEvaluator


def test_strategy_evaluator():
    evaluator = StrategyEvaluator()

    item = StrategyItem(
        symbol="EURUSD",
        timeframe="M15",
        direction="Bullish",
        type=StrategyType.LIMIT_ENTRY,
        score=0.0,
        entry=1.1000,
        stop_loss=1.0950,
        take_profit=[1.1150],
        position_sizing=PositionSizingConfig(risk_percent=0.5),
        reason="Test Limit Strategy",
    )

    evaluated = evaluator.evaluate_strategy(
        strategy=item,
        market_context={"regime": "Trending", "active_session": "London", "volatility": "Normal"},
        scenarios=[{"probability": 0.85}],
    )

    assert evaluated.score > 70.0
    assert evaluated.score_breakdown is not None
    assert evaluated.score_breakdown.reward_risk_score == 100.0  # R:R is 3.0 (150 pips / 50 pips)
    assert evaluated.score_breakdown.fill_probability_score == 85.0
