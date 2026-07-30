"""Trend Quality Analyzer — Cleanliness, Momentum Persistence & Score.

Evaluates structural trend cleanliness to generate a 0-100 quality score.
"""

from __future__ import annotations

from app.shared.contracts.context import TrendQuality
from app.shared.contracts.structure import StructureAnalysis


class TrendQualityAnalyzer:
    """Evaluates trend quality score (0-100) and cleanliness."""

    def analyze_trend_quality(
        self, structure: StructureAnalysis | None = None
    ) -> TrendQuality:
        """Calculate trend quality score and explanation from structure analysis."""
        if structure is None or structure.trend == "Neutral":
            return TrendQuality(
                score=50,
                cleanliness="Moderate",
                momentum_persistence=50.0,
                explanation="No clear directional structure trend identified",
            )

        trend = structure.trend
        conf = structure.confidence
        hh_hl = structure.major_structure.hh and structure.major_structure.hl
        lh_ll = structure.major_structure.lh and structure.major_structure.ll

        if "Strong" in trend:
            score = min(100, conf + 10)
            cleanliness = "Pristine" if conf >= 85 else "Good"
            persistence = 90.0
            exp = f"Strong structural alignment ({trend}) with high confidence"
        elif hh_hl or lh_ll:
            score = max(60, conf)
            cleanliness = "Good"
            persistence = 75.0
            exp = f"Consistent sequence of structural highs and lows ({trend})"
        else:
            score = max(30, conf - 15)
            cleanliness = "Degraded"
            persistence = 40.0
            exp = f"Weak or conflicting structural progression ({trend})"

        return TrendQuality(
            score=score,
            cleanliness=cleanliness,  # type: ignore[arg-type]
            momentum_persistence=persistence,
            explanation=exp,
        )
