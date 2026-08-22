"""Scale-Out Strategy Planner.

Generates partial profit taking plans across multiple target levels.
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


class ScaleOutPlanner(BaseStrategyPlanner):
    """Generates ScaleOut partial profit taking strategy plans."""

    @property
    def planner_name(self) -> str:
        return "ScaleOutPlanner"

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
            current_price * 0.993 if is_bullish else current_price * 1.007
        )

        primary_tp = candidate.target_price or (
            current_price * 1.012 if is_bullish else current_price * 0.988
        )

        # 3 partial profit levels
        tp1 = current_price + (primary_tp - current_price) * 0.5 if is_bullish else current_price - (current_price - primary_tp) * 0.5
        tp2 = primary_tp
        tp3 = primary_tp + (primary_tp - current_price) * 0.5 if is_bullish else primary_tp - (current_price - primary_tp) * 0.5

        return StrategyItem(
            candidate_id=candidate.candidate_id,
            symbol=candidate.symbol,
            timeframe=candidate.timeframe,
            direction=candidate.direction,
            type=StrategyType.SCALE_OUT,
            score=90.0,
            entry=round(current_price, 5),
            stop_loss=round(stop_loss, 5),
            take_profit=[round(tp1, 5), round(tp2, 5), round(tp3, 5)],
            position_sizing=PositionSizingConfig(risk_percent=0.5, scale_in=[100.0]),
            expected_duration_hours=6.0,
            execution_rules=[
                "TP1 (50% position): Move stop-loss to breakeven upon fill.",
                "TP2 (30% position): Secure primary scenario target profit.",
                "TP3 (20% runner): Trail stop-loss along market structure swings.",
            ],
            reason="Partial profit taking locks in gains early while maintaining runner exposure.",
            created_at=clock.now(),
            updated_at=clock.now(),
        )
