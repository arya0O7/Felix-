"""Confirmation Entry Strategy Planner.

Generates lower timeframe CHoCH/BOS confirmation execution plans.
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


class ConfirmationEntryPlanner(BaseStrategyPlanner):
    """Generates ConfirmationEntry strategy plans requiring LTF confirmation."""

    @property
    def planner_name(self) -> str:
        return "ConfirmationEntryPlanner"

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
            current_price * 0.995 if is_bullish else current_price * 1.005
        )
        target_price = candidate.target_price or (
            current_price * 1.014 if is_bullish else current_price * 0.986
        )

        return StrategyItem(
            candidate_id=candidate.candidate_id,
            symbol=candidate.symbol,
            timeframe=candidate.timeframe,
            direction=candidate.direction,
            type=StrategyType.CONFIRMATION,
            score=94.0,
            entry=round(current_price, 5),
            stop_loss=round(stop_loss, 5),
            take_profit=[round(target_price, 5)],
            position_sizing=PositionSizingConfig(risk_percent=0.5, scale_in=[100.0]),
            expected_duration_hours=4.0,
            execution_rules=[
                "Require M1/M5 CHoCH or BOS confirmation inside HTF POI before entry.",
                "Cancel if HTF POI is invalidated without LTF confirmation.",
                "Expire after 4 hours.",
            ],
            reason="Lower timeframe market structure confirmation minimizes drawdown and maximizes R:R.",
            created_at=clock.now(),
            updated_at=clock.now(),
        )
