"""Context Efficiency Analyzer — Wick Ratios, Gap Frequency & Delivery State.

Measures context-level price delivery efficiency, wick-to-body ratios, and gap behavior.
"""

from __future__ import annotations

from collections.abc import Sequence

from app.shared.contracts.candle import Candle
from app.shared.contracts.context import ContextEfficiency


class ContextEfficiencyAnalyzer:
    """Analyzes context-level market efficiency."""

    def analyze_efficiency(self, candles: Sequence[Candle]) -> ContextEfficiency:
        """Calculate wick-to-body ratio, delivery score, and efficiency state."""
        if len(candles) < 3:
            return ContextEfficiency(
                state="Choppy",
                wick_body_ratio=1.0,
                gap_frequency=0.0,
                delivery_score=50,
            )

        total_wick = 0.0
        total_body = 0.0
        gaps = 0

        for i in range(len(candles)):
            c = candles[i]
            body = abs(c.close - c.open)
            wick = (c.high - c.low) - body
            total_body += body
            total_wick += wick

            if i > 0:
                prev = candles[i - 1]
                if c.low > prev.high or c.high < prev.low:
                    gaps += 1

        wick_body_ratio = (total_wick / total_body) if total_body > 0 else 2.0
        gap_freq = (gaps / len(candles)) * 100.0

        if wick_body_ratio < 0.8 and gap_freq < 10.0:
            state = "Directional"
            score = 85
        elif wick_body_ratio < 1.2:
            state = "Efficient"
            score = 75
        elif gap_freq > 20.0:
            state = "Inefficient"
            score = 40
        else:
            state = "Choppy"
            score = 45

        return ContextEfficiency(
            state=state,  # type: ignore[arg-type]
            wick_body_ratio=round(wick_body_ratio, 2),
            gap_frequency=round(gap_freq, 2),
            delivery_score=score,
        )
