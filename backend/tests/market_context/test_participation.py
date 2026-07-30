"""Tests for ParticipationAnalyzer."""

from datetime import datetime, timedelta, timezone

from app.market_context.participation import ParticipationAnalyzer
from app.shared.contracts.candle import Candle


def _make_candle(ts: datetime, volume: float) -> Candle:
    return Candle(
        symbol="XAUUSD",
        timeframe="M15",
        timestamp=ts,
        open=2000.0,
        high=2005.0,
        low=1995.0,
        close=2002.0,
        volume=volume,
    )


class TestParticipationAnalyzer:
    def test_institutional_heavy_participation(self):
        analyzer = ParticipationAnalyzer()
        base = datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc)

        candles = [
            _make_candle(base, volume=100.0),
            _make_candle(base + timedelta(minutes=15), volume=100.0),
            _make_candle(base + timedelta(minutes=30), volume=300.0),
        ]

        res = analyzer.analyze_participation(candles)
        assert res.classification == "Institutional Heavy"
        assert res.relative_volume >= 1.8
        assert res.score >= 85
