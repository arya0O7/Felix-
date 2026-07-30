"""Tests for SwingDetector."""

from datetime import datetime, timedelta, timezone

import pytest

from app.market_structure.detector import SwingDetector
from app.shared.contracts.candle import Candle


def _make_candle(
    timestamp: datetime,
    high: float,
    low: float,
    open_: float = 1.0,
    close: float = 1.0,
) -> Candle:
    return Candle(
        symbol="XAUUSD",
        timeframe="M15",
        timestamp=timestamp,
        open=open_,
        high=high,
        low=low,
        close=close,
        volume=100.0,
        provider="mock",
    )


class TestSwingDetector:
    def test_invalid_bars(self):
        with pytest.raises(ValueError):
            SwingDetector(left_bars=0)

    def test_detect_swing_high_and_low(self):
        detector = SwingDetector(left_bars=2, right_bars=2)
        base = datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc)

        # 5 candles: Peak at index 2 (high=10.0), Valley at index 2 (low=1.0)
        candles = [
            _make_candle(base + timedelta(minutes=15 * 0), high=5.0, low=4.0),
            _make_candle(base + timedelta(minutes=15 * 1), high=6.0, low=3.0),
            _make_candle(base + timedelta(minutes=15 * 2), high=10.0, low=1.0),
            _make_candle(base + timedelta(minutes=15 * 3), high=6.0, low=3.0),
            _make_candle(base + timedelta(minutes=15 * 4), high=5.0, low=4.0),
        ]

        swings = detector.detect_swings(candles)
        assert len(swings) == 2

        high_swings = [s for s in swings if s.swing_type == "HIGH"]
        low_swings = [s for s in swings if s.swing_type == "LOW"]

        assert len(high_swings) == 1
        assert high_swings[0].price == 10.0
        assert high_swings[0].index == 2

        assert len(low_swings) == 1
        assert low_swings[0].price == 1.0
        assert low_swings[0].index == 2

    def test_insufficient_candles(self):
        detector = SwingDetector(left_bars=2, right_bars=2)
        candles = [_make_candle(datetime.now(timezone.utc), high=5.0, low=4.0)] * 4
        assert detector.detect_swings(candles) == []
