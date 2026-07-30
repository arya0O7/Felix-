"""Tests for PremiumDiscountAnalyzer."""

from datetime import datetime, timedelta, timezone

from app.shared.contracts.candle import Candle
from app.smart_money.premium_discount import PremiumDiscountAnalyzer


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


class TestPremiumDiscountAnalyzer:
    def test_discount_zone(self):
        analyzer = PremiumDiscountAnalyzer()
        base = datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc)
        t1 = base + timedelta(minutes=15)

        candles = [
            _make_candle(base, open_=1500.0, close=2000.0, high=2000.0, low=1000.0),
            _make_candle(t1, open_=2000.0, close=1200.0, high=2000.0, low=1000.0),
        ]

        res = analyzer.analyze(candles)
        assert res.zone == "Discount"
        assert res.percentage == 20.0
        assert res.equilibrium == 1500.0
