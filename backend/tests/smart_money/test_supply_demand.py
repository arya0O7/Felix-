"""Tests for SupplyDemandDetector."""

from datetime import datetime, timedelta, timezone

from app.shared.contracts.candle import Candle
from app.smart_money.supply_demand import SupplyDemandDetector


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


class TestSupplyDemandDetector:
    def test_detect_demand_zone(self):
        detector = SupplyDemandDetector()
        base = datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc)
        t1 = base + timedelta(minutes=15)
        t2 = base + timedelta(minutes=30)

        candles = [
            _make_candle(base, open_=2000.0, close=2001.0, high=2002.0, low=1999.0),
            _make_candle(t1, open_=2000.0, close=2000.5, high=2001.0, low=1999.5),
            _make_candle(t2, open_=2001.0, close=2020.0, high=2022.0, low=2000.0),
        ]

        zones = detector.detect_zones(candles)
        assert len(zones) == 1
        assert zones[0].zone_type == "Demand"
        assert zones[0].freshness == "Fresh"
