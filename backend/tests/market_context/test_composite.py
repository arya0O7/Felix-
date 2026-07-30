"""Tests for CompositeContextScoreCalculator."""

from app.market_context.composite import CompositeContextScoreCalculator
from app.shared.contracts.context import (
    ContextEfficiency,
    ParticipationMetrics,
    RegimeClassification,
    SessionAnalysis,
    TrendQuality,
    VolatilityMetrics,
)


class TestCompositeContextScoreCalculator:
    def test_calculate_summary(self):
        calc = CompositeContextScoreCalculator()

        regime = RegimeClassification(
            regime="Strong Trend", confidence=90, evidence=[]
        )
        session = SessionAnalysis(
            session="London Session", utc_time="10:00 UTC", expected_liquidity="High"
        )
        volatility = VolatilityMetrics(score=80, regime="High", atr_percentile=80.0)
        trend_q = TrendQuality(
            score=85, cleanliness="Good", momentum_persistence=80.0, explanation=""
        )
        eff = ContextEfficiency(
            state="Efficient", wick_body_ratio=1.0, gap_frequency=0.0, delivery_score=75
        )
        part = ParticipationMetrics(
            score=90, relative_volume=2.0, classification="Institutional Heavy"
        )

        summary = calc.calculate_summary(
            regime, session, volatility, trend_q, eff, part
        )

        assert summary.regime == "Strong Trend"
        assert summary.confidence == 90
        assert summary.session == "London Session"
        assert summary.overall_score > 0
        assert 0 <= summary.overall_score <= 100
