"""Unit tests for all 8 Strategy Planners."""

from datetime import datetime, timezone
import pytest

from app.shared.contracts.decision import TradeCandidate
from app.shared.contracts.strategy import StrategyType
from app.strategy.planners import (
    ConfirmationEntryPlanner,
    LimitEntryPlanner,
    MarketEntryPlanner,
    ScaleInPlanner,
    ScaleOutPlanner,
    StopEntryPlanner,
    TimeBasedEntryPlanner,
    VolatilityBasedEntryPlanner,
)


@pytest.fixture
def candidate():
    return TradeCandidate(
        candidate_id="c100",
        symbol="EURUSD",
        timeframe="M15",
        direction="Bullish",
        scenario_title="Bullish Order Block Pullback",
        entry_zone="Bullish Order Block @ 1.1000",
        invalidation_price=1.0950,
        target_price=1.1100,
    )


def test_market_entry_planner(candidate):
    planner = MarketEntryPlanner()
    plan = planner.plan(candidate=candidate, current_price=1.1000)

    assert plan is not None
    assert plan.type == StrategyType.MARKET_ENTRY
    assert plan.entry == 1.1000
    assert plan.stop_loss == 1.0950
    assert plan.take_profit[0] == 1.1100
    assert len(plan.execution_rules) >= 1


def test_limit_entry_planner(candidate):
    planner = LimitEntryPlanner()
    plan = planner.plan(candidate=candidate, current_price=1.1000)

    assert plan is not None
    assert plan.type == StrategyType.LIMIT_ENTRY
    assert plan.entry < 1.1000  # Discount limit entry
    assert plan.stop_loss == 1.0950
    assert plan.take_profit[0] == 1.1100


def test_stop_entry_planner(candidate):
    planner = StopEntryPlanner()
    plan = planner.plan(candidate=candidate, current_price=1.1000)

    assert plan is not None
    assert plan.type == StrategyType.STOP_ENTRY
    assert plan.entry > 1.1000  # Breakout buy-stop entry


def test_scale_in_planner(candidate):
    planner = ScaleInPlanner()
    plan = planner.plan(candidate=candidate, current_price=1.1000)

    assert plan is not None
    assert plan.type == StrategyType.SCALE_IN
    assert plan.position_sizing.scale_in == [40.0, 35.0, 25.0]


def test_scale_out_planner(candidate):
    planner = ScaleOutPlanner()
    plan = planner.plan(candidate=candidate, current_price=1.1000)

    assert plan is not None
    assert plan.type == StrategyType.SCALE_OUT
    assert len(plan.take_profit) == 3


def test_time_based_planner(candidate):
    planner = TimeBasedEntryPlanner()
    plan = planner.plan(candidate=candidate, current_price=1.1000)

    assert plan is not None
    assert plan.type == StrategyType.TIME_BASED


def test_volatility_based_planner(candidate):
    planner = VolatilityBasedEntryPlanner()
    plan = planner.plan(candidate=candidate, current_price=1.1000)

    assert plan is not None
    assert plan.type == StrategyType.VOLATILITY_BASED


def test_confirmation_planner(candidate):
    planner = ConfirmationEntryPlanner()
    plan = planner.plan(candidate=candidate, current_price=1.1000)

    assert plan is not None
    assert plan.type == StrategyType.CONFIRMATION
