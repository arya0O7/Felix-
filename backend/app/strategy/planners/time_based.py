"""Time-Based Entry Strategy Planner.

Generates session window constrained execution plans.
"""

from __future__ import annotations

import logging
from typing import Any

from app.core import clock
from app.shared.contracts.decision import TradeCandidate
from app.shared.contracts.strategy import (
    PositionSizingConfig,
    StrategyItem,
    StrategyType,
)
from app.strategy.planners.base import BaseStrategyPlanner

logger = logging.getLogger(__name__)


class TimeBasedEntryPlanner(BaseStrategyPlanner):
    """Generates TimeBasedEntry execution plans."""

    @property
    def planner_name(self) -> str:
        return "TimeBasedEntryPlanner"

    def plan(
        self,
        candidate: TradeCandidate,
        market_context: dict[str, Any] | None = None,
        scenarios: list[dict[str, Any]] | None = None,
        evidence: dict[str, Any] | None = None,
        current_price: float | None = None,
    ) -> StrategyItem | None:
        if current_price is None or current_price <= 0:
            return None

        is_bullish = candidate.direction.lower() == "bullish"
        stop_loss = candidate.invalidation_price or (
            current_price * 0.994 if is_bullish else current_price * 1.006
        )
        target_price = candidate.target_price or (
            current_price * 1.012 if is_bullish else current_price * 0.988
        )

        return StrategyItem(
            candidate_id=candidate.candidate_id,
            symbol=candidate.symbol,
            timeframe=candidate.timeframe,
            direction=candidate.direction,
            type=StrategyType.TIME_BASED,
            score=82.0,
            entry=round(current_price, 5),
            stop_loss=round(stop_loss, 5),
            take_profit=[round(target_price, 5)],
            position_sizing=PositionSizingConfig(risk_percent=0.5, scale_in=[100.0]),
            expected_duration_hours=3.0,
            execution_rules=[
                "Restrict execution window to active London/New York session overlap.",
                "Cancel if entry is not triggered within allowed session hours.",
                "Expire after session close.",
            ],
            reason="Time-gated entry ensures high liquidity and institutional participation windows.",
            created_at=clock.now(),
            updated_at=clock.now(),
        )
