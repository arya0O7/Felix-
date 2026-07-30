"""Tests for ContextEfficiencyAnalyzer."""

from datetime import datetime, timedelta, timezone

from app.market_context.efficiency import ContextEfficiencyAnalyzer
from app.shared.contracts.candle import Candle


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


class TestContextEfficiencyAnalyzer:
    def test_directional_efficiency(self):
        analyzer = ContextEfficiencyAnalyzer()
        base = datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc)
        t1 = base + timedelta(minutes=15)
        t2 = base + timedelta(minutes=30)

        candles = [
            _make_candle(base, open_=2000.0, close=2010.0, high=2010.5, low=1999.5),
            _make_candle(t1, open_=2010.0, close=2020.0, high=2020.5, low=2009.5),
            _make_candle(t2, open_=2020.0, close=2030.0, high=2030.5, low=2019.5),
        ]

        res = analyzer.analyze_efficiency(candles)
        assert res.state == "Directional"
        assert res.delivery_score >= 80
