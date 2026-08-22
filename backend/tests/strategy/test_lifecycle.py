"""Unit tests for StrategyLifecycleManager."""

import pytest

from app.shared.contracts.strategy import (
    PositionSizingConfig,
    StrategyItem,
    StrategyLifecycleStatus,
    StrategyType,
)
from app.strategy.lifecycle import StrategyLifecycleManager


def test_valid_lifecycle_transitions():
    mgr = StrategyLifecycleManager()

    item = StrategyItem(
        symbol="EURUSD",
        timeframe="M15",
        direction="Bullish",
        type=StrategyType.LIMIT_ENTRY,
        score=90.0,
        entry=1.1000,
        stop_loss=1.0950,
        take_profit=[1.1100],
        position_sizing=PositionSizingConfig(),
        reason="Test",
    )

    assert item.status == StrategyLifecycleStatus.PLANNED

    active = mgr.transition(item, StrategyLifecycleStatus.ACTIVE, reason="Activation")
    assert active.status == StrategyLifecycleStatus.ACTIVE

    completed = mgr.transition(active, StrategyLifecycleStatus.COMPLETED, reason="Take profit hit")
    assert completed.status == StrategyLifecycleStatus.COMPLETED


def test_invalid_lifecycle_transition():
    mgr = StrategyLifecycleManager()

    item = StrategyItem(
        symbol="EURUSD",
        timeframe="M15",
        direction="Bullish",
        type=StrategyType.LIMIT_ENTRY,
        score=90.0,
        status=StrategyLifecycleStatus.COMPLETED,
        entry=1.1000,
        stop_loss=1.0950,
        take_profit=[1.1100],
        position_sizing=PositionSizingConfig(),
        reason="Test",
    )

    with pytest.raises(ValueError, match="Invalid strategy lifecycle transition"):
        mgr.transition(item, StrategyLifecycleStatus.ACTIVE)
