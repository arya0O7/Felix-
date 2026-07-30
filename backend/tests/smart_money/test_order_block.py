"""Tests for OrderBlockDetector."""

from datetime import datetime, timedelta, timezone

from app.shared.contracts.candle import Candle
from app.smart_money.order_block import OrderBlockDetector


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


class TestOrderBlockDetector:
    def test_detect_bullish_order_block(self):
        detector = OrderBlockDetector()
        base = datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc)
        t1 = base + timedelta(minutes=15)
        t2 = base + timedelta(minutes=30)

        candles = [
            _make_candle(base, open_=2000.0, close=2002.0, high=2003.0, low=1999.0),
            _make_candle(t1, open_=2002.0, close=1995.0, high=2003.0, low=1994.0),
            _make_candle(t2, open_=1995.0, close=2015.0, high=2016.0, low=1994.0),
        ]

        obs = detector.detect_order_blocks(candles)
        assert len(obs) == 1
        assert obs[0].type == "Bullish"
        assert obs[0].price_top == 2003.0
        assert obs[0].price_bottom == 1994.0
