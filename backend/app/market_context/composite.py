"""Composite Context Score Calculator.

Synthesizes outputs from all market context analyzers into a single composite summary.
"""

from __future__ import annotations

from app.shared.contracts.context import (
    ContextEfficiency,
    MarketContextSummary,
    ParticipationMetrics,
    RegimeClassification,
    SessionAnalysis,
    TrendQuality,
    VolatilityMetrics,
)


class CompositeContextScoreCalculator:
    """Calculates composite overall market context score (0-100)."""

    def calculate_summary(
        self,
        regime: RegimeClassification,
        session: SessionAnalysis,
        volatility: VolatilityMetrics,
        trend_quality: TrendQuality,
        efficiency: ContextEfficiency,
        participation: ParticipationMetrics,
    ) -> MarketContextSummary:
        """Combine all individual metric scores into a weighted overall score.

        Weighted overall score formula:
        Regime Conf (25%) + Volatility Score (15%) + Trend Quality (25%) +
        Efficiency (15%) + Participation (20%)
        """
        overall = int(
            (regime.confidence * 0.25)
            + (volatility.score * 0.15)
            + (trend_quality.score * 0.25)
            + (efficiency.delivery_score * 0.15)
            + (participation.score * 0.20)
        )
        overall = max(0, min(100, overall))

        return MarketContextSummary(
            regime=regime.regime,
            confidence=regime.confidence,
            session=session.session,
            volatility=volatility.regime,
            trend_quality=trend_quality.score,
            efficiency=efficiency.delivery_score,
            participation=participation.score,
            overall_score=overall,
        )
