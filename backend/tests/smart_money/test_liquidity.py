"""Tests for LiquidityAnalyzer."""

from datetime import datetime, timedelta, timezone

from app.shared.contracts.candle import Candle
from app.shared.contracts.structure import SwingPoint
from app.smart_money.liquidity import LiquidityAnalyzer


def _make_candle(ts: datetime, high: float, low: float, close: float) -> Candle:
    return Candle(
        symbol="XAUUSD",
        timeframe="M15",
        timestamp=ts,
        open=close,
        high=high,
        low=low,
        close=close,
        volume=100.0,
    )


class TestLiquidityAnalyzer:
    def test_detect_eqh_and_eql(self):
        analyzer = LiquidityAnalyzer(tolerance_pct=0.01)
        base = datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc)
        t2 = base + timedelta(minutes=15)

        swings = [
            SwingPoint(
                id="s1",
                symbol="XAUUSD",
                timeframe="M15",
                swing_type="HIGH",
                price=2000.0,
                timestamp=base,
            ),
            SwingPoint(
                id="s2",
                symbol="XAUUSD",
                timeframe="M15",
                swing_type="HIGH",
                price=2000.5,
                timestamp=t2,
            ),
            SwingPoint(
                id="s3",
                symbol="XAUUSD",
                timeframe="M15",
                swing_type="LOW",
                price=1900.0,
                timestamp=base,
            ),
            SwingPoint(
                id="s4",
                symbol="XAUUSD",
                timeframe="M15",
                swing_type="LOW",
                price=1900.2,
                timestamp=t2,
            ),
        ]

        bsl, ssl = analyzer.detect_liquidity_levels([], swings)

        assert any(lvl.type == "EQH" for lvl in bsl)
        assert any(lvl.type == "EQL" for lvl in ssl)

    def test_detect_buy_side_sweep(self):
        analyzer = LiquidityAnalyzer()
        base = datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc)

        swings = [
            SwingPoint(
                id="s1",
                symbol="XAUUSD",
                timeframe="M15",
                swing_type="HIGH",
                price=2000.0,
                timestamp=base,
            ),
        ]
        bsl, ssl = analyzer.detect_liquidity_levels([], swings)

        # Candle wicks up to 2005.0 but closes at 1995.0 (sweep)
        sweep_candle = _make_candle(
            base + timedelta(minutes=30), high=2005.0, low=1990.0, close=1995.0
        )

        sweep = analyzer.detect_latest_sweep([sweep_candle], bsl, ssl)
        assert sweep is not None
        assert sweep.direction == "Buy-side Sweep"
        assert sweep.price == 2005.0
