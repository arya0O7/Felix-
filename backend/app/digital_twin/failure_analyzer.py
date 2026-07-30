"""Failure analyzer for Phase 11 Digital Twin Engine."""

from __future__ import annotations

import logging
from typing import Any

from app.shared.contracts.digital_twin import FailureAnalysis, TwinMetrics
from app.shared.contracts.strategy import StrategyItem

logger = logging.getLogger(__name__)


class FailureAnalyzer:
    """Diagnoses structural failure risks and generates warnings from simulation outcomes."""

    def analyze(
        self,
        strategy: StrategyItem,
        outcomes: list[dict[str, Any]],
        metrics: TwinMetrics,
    ) -> FailureAnalysis:
        """Analyze simulation outcomes for vulnerability indicators."""
        warnings: list[str] = []

        total_runs = max(1, len(outcomes))
        stopped_outs = sum(1 for o in outcomes if o.get("stopped_out", False))
        stop_out_rate = (stopped_outs / total_runs) * 100.0

        frequent_stop_outs = stop_out_rate > 45.0
        if frequent_stop_outs:
            warnings.append(
                f"Frequent stop-outs detected: {stop_out_rate:.1f}% of stress simulations hit stop-loss."
            )

        # Slippage sensitivity check
        slippage_runs = [o for o in outcomes if o.get("mode") == "SlippageSimulation"]
        if slippage_runs:
            slippage_wins = sum(1 for o in slippage_runs if o.get("win", False))
            slippage_win_rate = (slippage_wins / len(slippage_runs)) * 100.0
            excessive_slippage_sensitivity = slippage_win_rate < (metrics.expected_win_rate - 15.0)
        else:
            excessive_slippage_sensitivity = False

        if excessive_slippage_sensitivity:
            warnings.append("Sensitive to spreads and execution slippage above configured threshold.")

        # Latency sensitivity check
        latency_runs = [o for o in outcomes if o.get("mode") == "LatencySimulation"]
        if latency_runs:
            latency_wins = sum(1 for o in latency_runs if o.get("win", False))
            latency_win_rate = (latency_wins / len(latency_runs)) * 100.0
            excessive_latency_sensitivity = latency_win_rate < (metrics.expected_win_rate - 15.0)
        else:
            excessive_latency_sensitivity = False

        if excessive_latency_sensitivity:
            warnings.append("High sensitivity to execution delays and network/broker latency.")

        # Perfect fills dependency check
        replay_runs = [o for o in outcomes if o.get("mode") == "HistoricalReplay"]
        stress_runs = [o for o in outcomes if o.get("mode") != "HistoricalReplay"]
        if replay_runs and stress_runs:
            replay_wr = (sum(1 for o in replay_runs if o.get("win")) / len(replay_runs)) * 100.0
            stress_wr = (sum(1 for o in stress_runs if o.get("win")) / len(stress_runs)) * 100.0
            high_dependency_on_perfect_fills = (replay_wr - stress_wr) > 20.0
        else:
            high_dependency_on_perfect_fills = False

        if high_dependency_on_perfect_fills:
            warnings.append("High dependency on perfect fill prices; performance degrades under stress.")

        # Robustness check
        poor_robustness = metrics.robustness_score < 60.0
        if poor_robustness:
            warnings.append(
                f"Strategy robustness score ({metrics.robustness_score:.1f}) is below approval threshold (60.0)."
            )

        return FailureAnalysis(
            frequent_stop_outs=frequent_stop_outs,
            excessive_slippage_sensitivity=excessive_slippage_sensitivity,
            poor_robustness=poor_robustness,
            high_dependency_on_perfect_fills=high_dependency_on_perfect_fills,
            excessive_latency_sensitivity=excessive_latency_sensitivity,
            warnings=warnings,
        )
