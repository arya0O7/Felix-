"""Scale-In Strategy Planner.

Generates multi-stage staged entry plans (e.g. 40%, 35%, 25%).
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


class ScaleInPlanner(BaseStrategyPlanner):
    """Generates ScaleIn multi-stage position building plans."""

    @property
    def planner_name(self) -> str:
        return "ScaleInPlanner"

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
            current_price * 0.992 if is_bullish else current_price * 1.008
        )
        target_price = candidate.target_price or (
            current_price * 1.015 if is_bullish else current_price * 0.985
        )

        return StrategyItem(
            candidate_id=candidate.candidate_id,
            symbol=candidate.symbol,
            timeframe=candidate.timeframe,
            direction=candidate.direction,
            type=StrategyType.SCALE_IN,
            score=88.0,
            entry=round(current_price, 5),
            stop_loss=round(stop_loss, 5),
            take_profit=[round(target_price, 5)],
            position_sizing=PositionSizingConfig(
                risk_percent=0.75,
                scale_in=[40.0, 35.0, 25.0],
            ),
            expected_duration_hours=8.0,
            execution_rules=[
                "Stage 1 (40%): Market entry at current price.",
                "Stage 2 (35%): Limit entry at primary POI retracement.",
                "Stage 3 (25%): Limit entry at deep POI / discount extreme.",
                "Cancel unexecuted limit stages if target 1 is hit.",
            ],
            reason="Layered scaling mitigates entry timing risk while maximizing position size at discount.",
            created_at=clock.now(),
            updated_at=clock.now(),
        )
