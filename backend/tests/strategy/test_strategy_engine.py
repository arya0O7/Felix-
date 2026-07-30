"""Integration tests for StrategyEngine."""

import pytest

from app.events.bus import EventBus
from app.shared.contracts.decision import TradeCandidate
from app.shared.contracts.strategy import StrategyLifecycleStatus
from app.strategy.engine import StrategyEngine


def test_strategy_engine_generation_and_ranking():
    bus = EventBus()
    engine = StrategyEngine(event_bus=bus)

    tc = TradeCandidate(
        candidate_id="cand-1",
        symbol="EURUSD",
        timeframe="M15",
        direction="Bullish",
        scenario_title="Bullish POI Retracement",
        entry_zone="Order Block",
        invalidation_price=1.0950,
        target_price=1.1150,
    )

    plans = engine.generate_strategies(
        candidate=tc,
        market_context={"regime": "Trending", "active_session": "London"},
        scenarios=[{"probability": 0.80}],
        current_price=1.1000,
    )

    assert len(plans) == 8  # 8 planners
    assert plans[0].score >= plans[-1].score  # Ranked descending
    assert plans[0].status == StrategyLifecycleStatus.ACTIVE  # Top strategy activated

    active_id = plans[0].strategy_id
    updated = engine.update_strategy_status(active_id, StrategyLifecycleStatus.COMPLETED)
    assert updated is not None
    assert updated.status == StrategyLifecycleStatus.COMPLETED
