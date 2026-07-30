"""Tests for MarketEfficiencyAnalyzer."""

from datetime import datetime, timedelta, timezone

from app.shared.contracts.candle import Candle
from app.smart_money.efficiency import MarketEfficiencyAnalyzer


class TestMarketEfficiencyAnalyzer:
    def test_clean_trend_efficiency(self):
        analyzer = MarketEfficiencyAnalyzer()
        base = datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc)

        # Straight linear trend (efficiency ratio = 1.0 -> 100%)
        candles = [
            Candle(
                symbol="XAUUSD",
                timeframe="M15",
                timestamp=base + timedelta(minutes=15 * i),
                open=100.0 + i * 2,
                high=101.0 + i * 2,
                low=99.0 + i * 2,
                close=100.0 + (i + 1) * 2,
            )
            for i in range(10)
        ]

        res = analyzer.analyze(candles)
        assert res.score >= 70
        assert res.state == "Clean Trend"
