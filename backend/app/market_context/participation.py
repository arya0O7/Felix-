"""Participation Analyzer — Relative Volume & Activity Classification.

Estimates market participation level using relative volume (RVOL) and candle expansion.
"""

from __future__ import annotations

from collections.abc import Sequence

from app.shared.contracts.candle import Candle
from app.shared.contracts.context import ParticipationMetrics


class ParticipationAnalyzer:
    """Estimates market participation metrics and score (0-100)."""

    def analyze_participation(self, candles: Sequence[Candle]) -> ParticipationMetrics:
        """Calculate relative volume and participation score."""
        if len(candles) < 3:
            return ParticipationMetrics(
                score=50,
                relative_volume=1.0,
                classification="Moderate",
            )

        volumes = [c.volume for c in candles if c.volume > 0]
        if not volumes:
            return ParticipationMetrics(
                score=50,
                relative_volume=1.0,
                classification="Moderate",
            )

        current_vol = volumes[-1]
        avg_vol = sum(volumes) / len(volumes)
        rvol = (current_vol / avg_vol) if avg_vol > 0 else 1.0

        score = int(min(100, max(0, rvol * 50)))

        if rvol >= 1.8:
            classification = "Institutional Heavy"
            score = max(85, score)
        elif rvol <= 0.6:
            classification = "Retail Low"
            score = min(35, score)
        else:
            classification = "Moderate"

        return ParticipationMetrics(
            score=score,
            relative_volume=round(rvol, 2),
            classification=classification,  # type: ignore[arg-type]
        )
