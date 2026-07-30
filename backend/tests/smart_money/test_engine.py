"""Tests for SmartMoneyEngine."""

from datetime import datetime, timedelta, timezone

from app.shared.contracts.candle import Candle
from app.smart_money.engine import SmartMoneyEngine


def _make_candles(count: int = 10) -> list[Candle]:
    base = datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc)
    return [
        Candle(
            symbol="XAUUSD",
            timeframe="M15",
            timestamp=base + timedelta(minutes=15 * i),
            open=2000.0 + i,
            high=2005.0 + i,
            low=1995.0 + i,
            close=2002.0 + i,
            volume=100.0,
        )
        for i in range(count)
    ]


class TestSmartMoneyEngine:
    def test_full_analysis(self):
        engine = SmartMoneyEngine()
        candles = _make_candles(10)
        res = engine.analyze(candles)

        assert res.symbol == "XAUUSD"
        assert res.timeframe == "M15"
        assert "buy_side" in res.liquidity
        assert "sell_side" in res.liquidity
        assert res.premium_discount is not None
        assert res.market_efficiency is not None

    def test_add_candle_buffer(self):
        engine = SmartMoneyEngine()
        candles = _make_candles(5)
        for c in candles:
            res = engine.add_candle(c)

        assert res.symbol == "XAUUSD"
        assert res.timeframe == "M15"
