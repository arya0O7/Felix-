"""Tests for MarketContextEngine."""

from datetime import datetime, timedelta, timezone

from app.market_context.engine import MarketContextEngine
from app.shared.contracts.candle import Candle


def _make_candle(ts: datetime, close: float) -> Candle:
    return Candle(
        symbol="XAUUSD",
        timeframe="M15",
        timestamp=ts,
        open=close - 1.0,
        high=close + 2.0,
        low=close - 2.0,
        close=close,
        volume=100.0,
    )


class TestMarketContextEngine:
    def test_full_analysis(self):
        engine = MarketContextEngine()
        base = datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc)

        candles = [
            _make_candle(base + timedelta(minutes=i * 15), 2000.0 + i)
            for i in range(5)
        ]

        res = engine.analyze(candles)
        assert res.symbol == "XAUUSD"
        assert res.timeframe == "M15"
        assert res.market_context.overall_score >= 0
        assert res.regime_detail.confidence >= 0

    def test_add_candle_buffer(self):
        engine = MarketContextEngine()
        base = datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc)

        c1 = _make_candle(base, 2000.0)
        c2 = _make_candle(base + timedelta(minutes=15), 2005.0)

        res1 = engine.add_candle(c1)
        assert res1.symbol == "XAUUSD"

        res2 = engine.add_candle(c2)
        assert res2.symbol == "XAUUSD"
        assert len(engine._buffers[("XAUUSD", "M15")]) == 2
