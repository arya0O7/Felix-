"""Tests for BreakerBlockDetector."""

from datetime import datetime, timedelta, timezone

from app.shared.contracts.candle import Candle
from app.shared.contracts.smart_money import OrderBlock
from app.smart_money.breaker import BreakerBlockDetector


class TestBreakerBlockDetector:
    def test_detect_bullish_breaker(self):
        detector = BreakerBlockDetector()
        base = datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc)

        ob = OrderBlock(
            id="ob1",
            symbol="XAUUSD",
            timeframe="M15",
            type="Bearish",
            price_top=2000.0,
            price_bottom=1990.0,
            creation_timestamp=base,
        )

        # Candle closes above OB price top (2005.0 > 2000.0) -> Bullish Breaker
        candle = Candle(
            symbol="XAUUSD",
            timeframe="M15",
            timestamp=base + timedelta(minutes=15),
            open=1995.0,
            high=2010.0,
            low=1990.0,
            close=2005.0,
        )

        breakers = detector.detect_breakers([candle], [ob])
        assert len(breakers) == 1
        assert breakers[0].type == "Bullish"
