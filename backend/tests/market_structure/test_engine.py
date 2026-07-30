"""Tests for MarketStructureEngine."""

from datetime import datetime, timedelta, timezone

from app.market_structure.engine import MarketStructureEngine
from app.shared.contracts.candle import Candle


def _make_series_candles(count: int = 15, trend: str = "bullish") -> list[Candle]:
    base = datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc)
    candles = []
    price = 100.0
    for i in range(count):
        if trend == "bullish":
            price += 2.0 if i % 2 == 0 else -1.0
        else:
            price -= 2.0 if i % 2 == 0 else -1.0
        candles.append(
            Candle(
                symbol="XAUUSD",
                timeframe="M15",
                timestamp=base + timedelta(minutes=15 * i),
                open=price,
                high=price + 1.5,
                low=price - 1.5,
                close=price + 0.5,
                volume=100.0,
            )
        )
    return candles


class TestMarketStructureEngine:
    def test_single_timeframe_analysis(self):
        engine = MarketStructureEngine(sensitivity=1)
        candles = _make_series_candles(15, trend="bullish")
        res = engine.analyze(candles)

        assert res.symbol == "XAUUSD"
        assert res.timeframe == "M15"
        assert 0 <= res.confidence <= 100
        assert res.trend in (
            "Strong Bullish",
            "Bullish",
            "Weak Bullish",
            "Neutral",
            "Weak Bearish",
            "Bearish",
            "Strong Bearish",
        )

    def test_multi_timeframe_analysis(self):
        engine = MarketStructureEngine(sensitivity=1)
        m15_candles = _make_series_candles(15, trend="bullish")
        h1_candles = [
            Candle(
                symbol="XAUUSD",
                timeframe="H1",
                timestamp=c.timestamp,
                open=c.open,
                high=c.high,
                low=c.low,
                close=c.close,
            )
            for c in m15_candles
        ]

        mtf = engine.analyze_multi_timeframe({"M15": m15_candles, "H1": h1_candles})
        assert mtf.symbol == "XAUUSD"
        assert "M15" in mtf.timeframes
        assert "H1" in mtf.timeframes
        assert mtf.dominant_trend is not None

    def test_add_candle_buffer(self):
        engine = MarketStructureEngine(sensitivity=1)
        candles = _make_series_candles(10, trend="bullish")
        for c in candles:
            res = engine.add_candle(c)
        assert res.symbol == "XAUUSD"
        assert res.timeframe == "M15"
