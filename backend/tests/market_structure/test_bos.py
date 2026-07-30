"""Tests for BOSDetector."""

from datetime import datetime, timedelta, timezone

from app.market_structure.bos import BOSDetector
from app.shared.contracts.candle import Candle
from app.shared.contracts.structure import SwingPoint


def _make_candle(ts: datetime, close: float) -> Candle:
    return Candle(
        symbol="XAUUSD",
        timeframe="M15",
        timestamp=ts,
        open=close - 1,
        high=close + 2,
        low=close - 2,
        close=close,
        volume=100.0,
    )


class TestBOSDetector:
    def test_bullish_bos(self):
        detector = BOSDetector()
        t1 = datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc)
        t2 = t1 + timedelta(minutes=15)

        swing = SwingPoint(
            id="sh1",
            symbol="XAUUSD",
            timeframe="M15",
            swing_type="HIGH",
            price=100.0,
            timestamp=t1,
        )
        candle = _make_candle(t2, close=105.0)

        res = detector.detect_bos([candle], [swing])
        assert res.detected is True
        assert res.direction == "Bullish"
        assert res.price == 105.0
        assert res.broken_swing_id == "sh1"

    def test_bearish_bos(self):
        detector = BOSDetector()
        t1 = datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc)
        t2 = t1 + timedelta(minutes=15)

        swing = SwingPoint(
            id="sl1",
            symbol="XAUUSD",
            timeframe="M15",
            swing_type="LOW",
            price=50.0,
            timestamp=t1,
        )
        candle = _make_candle(t2, close=45.0)

        res = detector.detect_bos([candle], [swing])
        assert res.detected is True
        assert res.direction == "Bearish"
        assert res.price == 45.0
        assert res.broken_swing_id == "sl1"
