"""Tests for FairValueGapDetector."""

from datetime import datetime, timedelta, timezone

from app.shared.contracts.candle import Candle
from app.smart_money.fvg import FairValueGapDetector


def _make_candle(
    ts: datetime, open_: float, close: float, high: float, low: float
) -> Candle:
    return Candle(
        symbol="XAUUSD",
        timeframe="M15",
        timestamp=ts,
        open=open_,
        high=high,
        low=low,
        close=close,
    )


class TestFairValueGapDetector:
    def test_detect_bullish_fvg(self):
        detector = FairValueGapDetector()
        base = datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc)
        t1 = base + timedelta(minutes=15)
        t2 = base + timedelta(minutes=30)

        # Candle 1: High=2000.0, Candle 3: Low=2005.0 -> Gap=5.0
        candles = [
            _make_candle(base, open_=1990.0, close=1998.0, high=2000.0, low=1988.0),
            _make_candle(t1, open_=2000.0, close=2010.0, high=2012.0, low=1999.0),
            _make_candle(t2, open_=2010.0, close=2020.0, high=2022.0, low=2005.0),
        ]

        fvgs = detector.detect_fvgs(candles)
        assert len(fvgs) == 1
        assert fvgs[0].type == "Bullish"
        assert fvgs[0].gap_size == 5.0
        assert fvgs[0].status == "Open"
