"""Tests for CHoCHDetector."""

from datetime import datetime, timedelta, timezone

from app.market_structure.choch import CHoCHDetector
from app.shared.contracts.candle import Candle
from app.shared.contracts.structure import SwingPoint


def _make_candle(ts: datetime, close: float) -> Candle:
    return Candle(
        symbol="XAUUSD",
        timeframe="M15",
        timestamp=ts,
        open=close,
        high=close + 1,
        low=close - 1,
        close=close,
    )


class TestCHoCHDetector:
    def test_bullish_to_bearish_choch(self):
        detector = CHoCHDetector()
        t1 = datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc)
        t2 = t1 + timedelta(minutes=15)
        t3 = t2 + timedelta(minutes=15)

        swings = [
            SwingPoint(
                id="sh1",
                symbol="XAUUSD",
                timeframe="M15",
                swing_type="HIGH",
                price=100.0,
                timestamp=t1,
            ),
            SwingPoint(
                id="sl1",
                symbol="XAUUSD",
                timeframe="M15",
                swing_type="LOW",
                price=80.0,
                timestamp=t2,
            ),
        ]
        candle = _make_candle(t3, close=75.0)

        res = detector.detect_choch([candle], swings, current_trend="Bullish")
        assert res.detected is True
        assert res.direction == "Bearish"
        assert res.previous_trend == "Bullish"
        assert res.new_trend == "Bearish"
        assert res.broken_swing_id == "sl1"
