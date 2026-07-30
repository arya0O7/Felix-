"""Tests for ImbalanceAnalyzer."""

from datetime import datetime, timedelta, timezone

from app.shared.contracts.candle import Candle
from app.smart_money.imbalance import ImbalanceAnalyzer


def _make_candle(
    ts: datetime,
    open_: float,
    close: float,
    high: float,
    low: float,
    volume: float = 100.0,
) -> Candle:
    return Candle(
        symbol="XAUUSD",
        timeframe="M15",
        timestamp=ts,
        open=open_,
        high=high,
        low=low,
        close=close,
        volume=volume,
    )


class TestImbalanceAnalyzer:
    def test_volume_imbalance(self):
        analyzer = ImbalanceAnalyzer()
        base = datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc)
        t1 = base + timedelta(minutes=15)

        c1 = _make_candle(
            base, open_=2000.0, close=2001.0, high=2002.0, low=1999.0, volume=100.0
        )
        c2 = _make_candle(
            t1, open_=2001.0, close=2005.0, high=2006.0, low=2000.0, volume=500.0
        )
        candles = [c1, c2]

        imbalances = analyzer.analyze_imbalances(candles)
        assert any(i.type == "Volume Imbalance" for i in imbalances)
