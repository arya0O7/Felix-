"""Tests for StrategyRepository."""

import pytest

from app.shared.contracts.strategy import (
    PositionSizingConfig,
    StrategyItem,
    StrategyLifecycleStatus,
    StrategyType,
)
from app.strategy.repository import StrategyRepository


@pytest.mark.asyncio
async def test_strategy_repository_memory_fallback():
    repo = StrategyRepository(session=None)

    item = StrategyItem(
        strategy_id="s101",
        symbol="EURUSD",
        timeframe="M15",
        direction="Bullish",
        type=StrategyType.LIMIT_ENTRY,
        score=92.0,
        status=StrategyLifecycleStatus.ACTIVE,
        entry=1.1000,
        stop_loss=1.0950,
        take_profit=[1.1100],
        position_sizing=PositionSizingConfig(),
        reason="Repository test plan",
    )

    await repo.save_strategy(item)

    fetched = await repo.get_strategy("s101")
    assert fetched is not None
    assert fetched.symbol == "EURUSD"
    assert fetched.score == 92.0

    listed = await repo.list_strategies(symbol="EURUSD", status=StrategyLifecycleStatus.ACTIVE)
    assert len(listed) == 1
    assert listed[0].strategy_id == "s101"
