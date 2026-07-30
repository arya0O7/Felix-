"""Tests for TrendQualityAnalyzer."""

from datetime import datetime, timezone

from app.market_context.trend_quality import TrendQualityAnalyzer
from app.shared.contracts.structure import (
    BOSResult,
    CHoCHResult,
    MajorStructureFlags,
    StructureAnalysis,
)


class TestTrendQualityAnalyzer:
    def test_pristine_trend_quality(self):
        analyzer = TrendQualityAnalyzer()
        ts = datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc)

        bos = BOSResult(
            detected=True, type="Bullish", broken_level=1990.0, timestamp=ts
        )
        struct = StructureAnalysis(
            symbol="XAUUSD",
            timeframe="M15",
            trend="Strong Bullish",
            confidence=90,
            swings=[],
            major_structure=MajorStructureFlags(hh=True, hl=True),
            bos=bos,
            choch=CHoCHResult(detected=False),
            timestamp=ts,
        )

        res = analyzer.analyze_trend_quality(struct)
        assert res.score == 100
        assert res.cleanliness == "Pristine"
        assert res.momentum_persistence == 90.0
