"""Volatility-Based Entry Strategy Planner.

Generates volatility condition gated execution plans (e.g. ATR expansion requirement).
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


class VolatilityBasedEntryPlanner(BaseStrategyPlanner):
    """Generates VolatilityBasedEntry strategy plans."""

    @property
    def planner_name(self) -> str:
        return "VolatilityBasedEntryPlanner"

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
            current_price * 0.991 if is_bullish else current_price * 1.009
        )
        target_price = candidate.target_price or (
            current_price * 1.018 if is_bullish else current_price * 0.982
        )

        return StrategyItem(
            candidate_id=candidate.candidate_id,
            symbol=candidate.symbol,
            timeframe=candidate.timeframe,
            direction=candidate.direction,
            type=StrategyType.VOLATILITY_BASED,
            score=84.0,
            entry=round(current_price, 5),
            stop_loss=round(stop_loss, 5),
            take_profit=[round(target_price, 5)],
            position_sizing=PositionSizingConfig(risk_percent=0.5, scale_in=[100.0]),
            expected_duration_hours=5.0,
            execution_rules=[
                "Delay entry execution until ATR expands above 20-period moving average.",
                "Cancel if market compresses into tight squeeze regime.",
                "Expire after 5 hours.",
            ],
            reason="Volatility expansion condition ensures sufficient momentum to reach profit targets.",
            created_at=clock.now(),
            updated_at=clock.now(),
        )
