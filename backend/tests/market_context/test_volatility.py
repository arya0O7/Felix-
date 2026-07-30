"""Tests for VolatilityAnalyzer."""

from datetime import datetime, timedelta, timezone

from app.market_context.volatility import VolatilityAnalyzer
from app.shared.contracts.candle import Candle


def _make_candle(ts: datetime, high: float, low: float) -> Candle:
    return Candle(
        symbol="XAUUSD",
        timeframe="M15",
        timestamp=ts,
        open=low + 1.0,
        high=high,
        low=low,
        close=high - 1.0,
    )


class TestVolatilityAnalyzer:
    def test_high_volatility_expansion(self):
        analyzer = VolatilityAnalyzer()
        base = datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc)

        # Baseline candles with range ~5.0
        candles = [
            _make_candle(base + timedelta(minutes=i * 15), high=2005.0, low=2000.0)
            for i in range(10)
        ]
        # Current candle with large range 20.0
        candles.append(
            _make_candle(base + timedelta(minutes=150), high=2020.0, low=2000.0)
        )

        res = analyzer.analyze_volatility(candles)
        assert res.score >= 80
        assert res.is_expanding is True
        assert res.regime in ("High", "Extreme")
