"""Volatility Analyzer — Volatility Score, Percentile & Regime.

Measures ATR percentile, expansion/contraction, and abnormal volatility.
"""

from __future__ import annotations

from collections.abc import Sequence

from app.shared.contracts.candle import Candle
from app.shared.contracts.context import VolatilityMetrics


class VolatilityAnalyzer:
    """Measures volatility metrics and returns 0-100 score."""

    def analyze_volatility(self, candles: Sequence[Candle]) -> VolatilityMetrics:
        """Calculate ATR percentile, score (0-100), and regime."""
        if len(candles) < 2:
            return VolatilityMetrics(
                score=50,
                regime="Normal",
                atr_percentile=50.0,
                is_expanding=False,
                abnormal_volatility=False,
            )

        ranges = [c.high - c.low for c in candles]
        current_range = ranges[-1]
        avg_range = sum(ranges) / len(ranges)

        # Percentile rank of current candle range against candle window
        smaller_count = sum(1 for r in ranges if r <= current_range)
        percentile = (smaller_count / len(ranges)) * 100.0

        score = int(min(100, max(0, percentile)))
        is_expanding = current_range > avg_range * 1.3
        abnormal = current_range > avg_range * 2.5

        if percentile >= 85:
            regime = "Extreme" if abnormal else "High"
        elif percentile <= 20:
            regime = "Low"
        else:
            regime = "Normal"

        return VolatilityMetrics(
            score=score,
            regime=regime,  # type: ignore[arg-type]
            atr_percentile=round(percentile, 2),
            is_expanding=is_expanding,
            abnormal_volatility=abnormal,
        )
