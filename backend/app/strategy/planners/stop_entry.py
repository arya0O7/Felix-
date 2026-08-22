"""Stop Entry Strategy Planner.

Generates breakout confirmation stop-entry plans.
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


class StopEntryPlanner(BaseStrategyPlanner):
    """Generates StopEntry breakout strategy plans."""

    @property
    def planner_name(self) -> str:
        return "StopEntryPlanner"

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

        # Breakout stop entry beyond current price (e.g. 0.2% breakout cushion)
        breakout_offset = current_price * 0.002
        entry_price = current_price + breakout_offset if is_bullish else current_price - breakout_offset

        stop_loss = candidate.invalidation_price
        if stop_loss is None:
            stop_loss = current_price - (current_price * 0.004) if is_bullish else current_price + (current_price * 0.004)

        target_price = candidate.target_price
        if target_price is None:
            r_dist = abs(entry_price - stop_loss)
            target_price = entry_price + (r_dist * 2.2) if is_bullish else entry_price - (r_dist * 2.2)

        return StrategyItem(
            candidate_id=candidate.candidate_id,
            symbol=candidate.symbol,
            timeframe=candidate.timeframe,
            direction=candidate.direction,
            type=StrategyType.STOP_ENTRY,
            score=85.0,
            entry=round(entry_price, 5),
            stop_loss=round(stop_loss, 5),
            take_profit=[round(target_price, 5)],
            position_sizing=PositionSizingConfig(risk_percent=0.5, scale_in=[100.0]),
            expected_duration_hours=4.0,
            execution_rules=[
                "Place buy-stop / sell-stop order above/below key swing boundary.",
                "Cancel if market turns into deep retracement before trigger.",
                "Expire after 4 hours.",
            ],
            reason="Breakout momentum confirmation required before taking position.",
            created_at=clock.now(),
            updated_at=clock.now(),
        )
