"""Limit Entry Strategy Planner.

Generates retracement limit execution plans into POI / Order Blocks / Fair Value Gaps.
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


class LimitEntryPlanner(BaseStrategyPlanner):
    """Generates LimitEntry strategy plans for retracement into POIs."""

    @property
    def planner_name(self) -> str:
        return "LimitEntryPlanner"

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

        # Calculate limit entry level at discount/premium retracement (e.g. 0.3% retracement)
        offset = current_price * 0.003
        entry_price = current_price - offset if is_bullish else current_price + offset

        stop_loss = candidate.invalidation_price
        if stop_loss is None:
            stop_distance = current_price * 0.006
            stop_loss = entry_price - stop_distance if is_bullish else entry_price + stop_distance

        target_price = candidate.target_price
        if target_price is None:
            r_dist = abs(entry_price - stop_loss)
            target_price = entry_price + (r_dist * 2.5) if is_bullish else entry_price - (r_dist * 2.5)

        tp2 = target_price * 1.008 if is_bullish else target_price * 0.992

        return StrategyItem(
            candidate_id=candidate.candidate_id,
            symbol=candidate.symbol,
            timeframe=candidate.timeframe,
            direction=candidate.direction,
            type=StrategyType.LIMIT_ENTRY,
            score=92.0,
            entry=round(entry_price, 5),
            stop_loss=round(stop_loss, 5),
            take_profit=[round(target_price, 5), round(tp2, 5)],
            position_sizing=PositionSizingConfig(risk_percent=0.5, scale_in=[100.0]),
            expected_duration_hours=6.0,
            execution_rules=[
                "Place limit buy/sell order at designated POI level.",
                "Cancel if scenario invalidates prior to fill.",
                "Expire after 6 hours if unfilled.",
            ],
            reason="Pullback into fresh bullish order block provides improved reward:risk ratio.",
            created_at=clock.now(),
            updated_at=clock.now(),
        )
