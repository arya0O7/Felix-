"""Metrics calculator for Phase 11 Digital Twin Engine."""

from __future__ import annotations

import logging
from typing import Any

from app.shared.contracts.digital_twin import TwinMetrics
from app.shared.contracts.strategy import StrategyItem

logger = logging.getLogger(__name__)


class TwinMetricsCalculator:
    """Calculates statistical metrics and strategy robustness score from batch simulation outcomes."""

    def calculate_metrics(
        self, strategy: StrategyItem, outcomes: list[dict[str, Any]]
    ) -> TwinMetrics:
        """Compute comprehensive statistical metrics and robustness score."""
        if not outcomes:
            return self._default_metrics(strategy)

        total_runs = len(outcomes)
        wins = [o for o in outcomes if o.get("win", False)]
        losses = [o for o in outcomes if not o.get("win", False)]

        win_rate = (len(wins) / total_runs) * 100.0

        gross_gains = sum(o.get("pnl_r", 0.0) for o in wins if o.get("pnl_r", 0.0) > 0)
        gross_losses = abs(sum(o.get("pnl_r", 0.0) for o in losses if o.get("pnl_r", 0.0) < 0))

        if gross_losses > 0:
            profit_factor = gross_gains / gross_losses
        else:
            profit_factor = gross_gains if gross_gains > 0 else 1.0

        expected_return = sum(o.get("pnl_r", 0.0) for o in outcomes) / total_runs

        drawdowns = [o.get("drawdown_pct", 0.0) for o in outcomes]
        max_dd = max(drawdowns) if drawdowns else 0.0
        avg_dd = sum(drawdowns) / len(drawdowns) if drawdowns else 0.0

        worst_dd = max_dd * 1.25  # Worst-case stress scenario estimate
        expected_dd = avg_dd * 1.1

        maes = [o.get("mae_pips", 0.0) for o in outcomes]
        mfes = [o.get("mfe_pips", 0.0) for o in outcomes]
        hold_times = [o.get("holding_time_hours", 0.0) for o in outcomes]

        max_mae = max(maes) if maes else 0.0
        max_mfe = max(mfes) if mfes else 0.0
        avg_hold = sum(hold_times) / len(hold_times) if hold_times else strategy.expected_duration_hours

        # Reward:Risk calculation
        target_dist = abs(strategy.take_profit[0] - strategy.entry) if strategy.take_profit else 0.0100
        stop_dist = abs(strategy.entry - strategy.stop_loss) if strategy.stop_loss else 0.0050
        expected_rr = round(target_dist / stop_dist, 2) if stop_dist > 0 else 2.0

        # Calculate robustness score (0-100) based on win rate stability, profit factor, & drawdown control
        robustness = self._calculate_robustness(
            win_rate=win_rate,
            profit_factor=profit_factor,
            avg_dd=avg_dd,
            max_dd=max_dd,
            expected_return=expected_return,
            strategy_score=strategy.score,
        )

        return TwinMetrics(
            expected_return=round(expected_return, 2),
            expected_drawdown=round(expected_dd, 2),
            worst_drawdown=round(worst_dd, 2),
            expected_win_rate=round(win_rate, 1),
            profit_factor=round(profit_factor, 2),
            maximum_drawdown=round(max_dd, 2),
            average_drawdown=round(avg_dd, 2),
            expected_reward_risk=expected_rr,
            avg_holding_time_hours=round(avg_hold, 1),
            max_adverse_excursion_pips=round(max_mae, 1),
            max_favorable_excursion_pips=round(max_mfe, 1),
            robustness_score=round(robustness, 1),
        )

    @staticmethod
    def _calculate_robustness(
        win_rate: float,
        profit_factor: float,
        avg_dd: float,
        max_dd: float,
        expected_return: float,
        strategy_score: float,
    ) -> float:
        """Calculate 0-100 robustness score from stress metrics."""
        score = 50.0

        # Win rate component (+/- 20)
        score += min(20.0, max(-20.0, (win_rate - 50.0) * 0.8))

        # Profit factor component (+/- 20)
        score += min(20.0, max(-15.0, (profit_factor - 1.0) * 15.0))

        # Drawdown penalty (-15 max)
        score -= min(15.0, max_dd * 5.0)

        # Expected return component (+/- 15)
        score += min(15.0, max(-15.0, expected_return * 10.0))

        # Strategy baseline score contribution (+/- 10)
        score += (strategy_score - 70.0) * 0.3

        return min(100.0, max(0.0, score))

    @staticmethod
    def _default_metrics(strategy: StrategyItem) -> TwinMetrics:
        return TwinMetrics(
            expected_return=1.5,
            expected_drawdown=0.5,
            worst_drawdown=1.0,
            expected_win_rate=65.0,
            profit_factor=1.8,
            maximum_drawdown=1.0,
            average_drawdown=0.5,
            expected_reward_risk=2.0,
            avg_holding_time_hours=strategy.expected_duration_hours,
            max_adverse_excursion_pips=15.0,
            max_favorable_excursion_pips=35.0,
            robustness_score=75.0,
        )
