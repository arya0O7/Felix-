"""Market Entry Strategy Planner.

Generates immediate execution plans at current market prices.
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


class MarketEntryPlanner(BaseStrategyPlanner):
    """Generates immediate MarketEntry strategy plans."""

    @property
    def planner_name(self) -> str:
        return "MarketEntryPlanner"

    def plan(
        self,
        candidate: TradeCandidate,
        market_context: dict[str, Any] | None = None,
        scenarios: list[dict[str, Any]] | None = None,
        evidence: dict[str, Any] | None = None,
        current_price: float | None = None,
    ) -> StrategyItem | None:
        if current_price is None or current_price <= 0:
            logger.warning("MarketEntryPlanner requires a valid current_price.")
            return None

        is_bullish = candidate.direction.lower() == "bullish"
        stop_loss = candidate.invalidation_price
        target_price = candidate.target_price

        if stop_loss is None:
            offset = current_price * 0.005  # 0.5% default stop distance
            stop_loss = current_price - offset if is_bullish else current_price + offset

        if target_price is None:
            distance = abs(current_price - stop_loss)
            target_price = current_price + (distance * 2.0) if is_bullish else current_price - (distance * 2.0)

        tps = [target_price, round(target_price * 1.005 if is_bullish else target_price * 0.995, 5)]

        return StrategyItem(
            candidate_id=candidate.candidate_id,
            symbol=candidate.symbol,
            timeframe=candidate.timeframe,
            direction=candidate.direction,
            type=StrategyType.MARKET_ENTRY,
            score=80.0,
            entry=round(current_price, 5),
            stop_loss=round(stop_loss, 5),
            take_profit=[round(tp, 5) for tp in tps],
            position_sizing=PositionSizingConfig(risk_percent=0.5, scale_in=[100.0]),
            expected_duration_hours=2.0,
            execution_rules=[
                "Execute market order immediately.",
                "Cancel if scenario invalidates prior to entry execution.",
                "Expire after 2 hours if unfilled.",
            ],
            reason="High momentum market environment warrants immediate market execution.",
            created_at=clock.now(),
            updated_at=clock.now(),
        )
