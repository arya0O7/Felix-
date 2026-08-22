"""Strategy Evaluator & Objective Scorer.

Evaluates candidate execution strategies across 7 criteria:
  1. Expected Reward:Risk ratio
  2. Fill probability
  3. Scenario alignment
  4. Market context compatibility
  5. Execution complexity
  6. Slippage risk
  7. Liquidity conditions
"""

from __future__ import annotations

import logging
from typing import Any

from app.shared.contracts.strategy import (
    StrategyItem,
    StrategyScoreBreakdown,
    StrategyType,
)

logger = logging.getLogger(__name__)


class StrategyEvaluator:
    """Evaluates and scores execution strategies using objective multi-factor scoring."""

    def evaluate_strategy(
        self,
        strategy: StrategyItem,
        market_context: dict[str, Any] | None = None,
        scenarios: list[dict[str, Any]] | None = None,
        evidence: dict[str, Any] | None = None,
    ) -> StrategyItem:
        """Score a strategy item and attach score breakdown."""
        # 1. Reward:Risk Score
        rr_score = self._score_reward_risk(strategy.entry, strategy.stop_loss, strategy.take_profit)

        # 2. Fill Probability Score
        fill_score = self._score_fill_probability(strategy.type)

        # 3. Scenario Alignment Score
        align_score = self._score_scenario_alignment(strategy, scenarios)

        # 4. Market Context Score
        context_score = self._score_market_context(market_context)

        # 5. Execution Complexity Score
        complexity_score = self._score_execution_complexity(strategy.type)

        # 6. Slippage Risk Score
        slippage_score = self._score_slippage_risk(market_context)

        # 7. Liquidity Score
        liquidity_score = self._score_liquidity(market_context)

        # Weighted total score calculation
        total_score = round(
            (rr_score * 0.25)
            + (fill_score * 0.15)
            + (align_score * 0.20)
            + (context_score * 0.15)
            + (complexity_score * 0.10)
            + (slippage_score * 0.08)
            + (liquidity_score * 0.07),
            2,
        )

        breakdown = StrategyScoreBreakdown(
            reward_risk_score=rr_score,
            fill_probability_score=fill_score,
            scenario_alignment_score=align_score,
            market_context_score=context_score,
            execution_complexity_score=complexity_score,
            slippage_risk_score=slippage_score,
            liquidity_score=liquidity_score,
            total_score=total_score,
        )

        # Update strategy score and breakdown
        data = strategy.model_dump()
        data["score"] = total_score
        data["score_breakdown"] = breakdown

        return StrategyItem(**data)

    @staticmethod
    def _score_reward_risk(entry: float, stop_loss: float, take_profits: list[float]) -> float:
        risk_dist = abs(entry - stop_loss)
        if risk_dist <= 0 or not take_profits:
            return 50.0

        target = take_profits[0]
        reward_dist = abs(target - entry)
        rr_ratio = round(reward_dist / risk_dist, 4)

        if rr_ratio >= 3.0:
            return 100.0
        if rr_ratio >= 2.5:
            return 90.0
        if rr_ratio >= 2.0:
            return 80.0
        if rr_ratio >= 1.5:
            return 70.0
        if rr_ratio >= 1.0:
            return 55.0
        return 40.0

    @staticmethod
    def _score_fill_probability(strategy_type: StrategyType | str) -> float:
        st = strategy_type.value if hasattr(strategy_type, "value") else str(strategy_type)
        if st in (StrategyType.MARKET_ENTRY.value, "MarketEntry"):
            return 100.0
        if st in (StrategyType.CONFIRMATION.value, "ConfirmationEntry"):
            return 92.0
        if st in (StrategyType.LIMIT_ENTRY.value, "LimitEntry"):
            return 85.0
        if st in (StrategyType.SCALE_IN.value, "ScaleIn"):
            return 88.0
        if st in (StrategyType.SCALE_OUT.value, "ScaleOut"):
            return 90.0
        if st in (StrategyType.VOLATILITY_BASED.value, "VolatilityBasedEntry"):
            return 82.0
        if st in (StrategyType.TIME_BASED.value, "TimeBasedEntry"):
            return 80.0
        if st in (StrategyType.STOP_ENTRY.value, "StopEntry"):
            return 75.0
        return 80.0

    @staticmethod
    def _score_scenario_alignment(strategy: StrategyItem, scenarios: list[dict[str, Any]] | None) -> float:
        if not scenarios:
            return 80.0
        top_prob = max((s.get("probability", 0.6) for s in scenarios), default=0.7)
        return min(100.0, top_prob * 100.0)

    @staticmethod
    def _score_market_context(market_context: dict[str, Any] | None) -> float:
        if not market_context:
            return 85.0
        regime = str(market_context.get("regime", "Trending")).lower()
        if "trending" in regime:
            return 95.0
        if "expanding" in regime:
            return 90.0
        if "ranging" in regime:
            return 75.0
        return 80.0

    @staticmethod
    def _score_execution_complexity(strategy_type: StrategyType | str) -> float:
        st = strategy_type.value if hasattr(strategy_type, "value") else str(strategy_type)
        if st in (StrategyType.MARKET_ENTRY.value, "MarketEntry"):
            return 95.0
        if st in (StrategyType.LIMIT_ENTRY.value, "LimitEntry"):
            return 90.0
        if st in (StrategyType.SCALE_OUT.value, "ScaleOut"):
            return 85.0
        if st in (StrategyType.SCALE_IN.value, "ScaleIn"):
            return 80.0
        return 85.0

    @staticmethod
    def _score_slippage_risk(market_context: dict[str, Any] | None) -> float:
        if not market_context:
            return 90.0
        volatility = str(market_context.get("volatility", "Normal")).lower()
        if "extreme" in volatility or "high" in volatility:
            return 70.0
        return 90.0

    @staticmethod
    def _score_liquidity(market_context: dict[str, Any] | None) -> float:
        if not market_context:
            return 88.0
        session = str(market_context.get("active_session", "London")).lower()
        if "london" in session or "new_york" in session or "ny" in session:
            return 95.0
        if "asian" in session:
            return 75.0
        return 85.0
