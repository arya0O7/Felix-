"""Tests for the Timeframe Aggregator."""

import pytest
from datetime import datetime, timedelta, timezone

from app.market_data.aggregator import (
    aggregate_candles,
    can_aggregate,
    get_aggregation_ratio,
)
from app.market_data.schemas import Candle


def _make_candle(
    timestamp: datetime,
    open_: float = 1.10000,
    high: float = 1.10200,
    low: float = 1.09800,
    close: float = 1.10100,
    volume: float = 100.0,
    timeframe: str = "M1",
) -> Candle:
    return Candle(
        symbol="EURUSD",
        timeframe=timeframe,
        timestamp=timestamp,
        open=open_,
        high=high,
        low=low,
        close=close,
        volume=volume,
    )


class TestCanAggregate:
    """Test aggregation path validation."""

    def test_m1_to_m5(self) -> None:
        assert can_aggregate("M1", "M5") is True

    def test_h1_to_d1(self) -> None:
        assert can_aggregate("H1", "D1") is True

    def test_invalid_m5_to_m1(self) -> None:
        assert can_aggregate("M5", "M1") is False

    def test_invalid_h4_to_m15(self) -> None:
        assert can_aggregate("H4", "M15") is False


class TestGetAggregationRatio:
    """Test ratio calculation."""

    def test_m1_to_m5(self) -> None:
        assert get_aggregation_ratio("M1", "M5") == 5

    def test_h1_to_h4(self) -> None:
        assert get_aggregation_ratio("H1", "H4") == 4

    def test_invalid_raises(self) -> None:
        with pytest.raises(ValueError, match="Cannot aggregate"):
            get_aggregation_ratio("M5", "M1")


class TestAggregateCandles:
    """Test candle aggregation."""

    def test_m1_to_m5_aggregation(self) -> None:
        base = datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc)
        candles = [
            _make_candle(
                base + timedelta(minutes=i),
                open_=1.10000 + i * 0.00010,
                high=1.10200 + i * 0.00010,
                low=1.09800 + i * 0.00010,
                close=1.10100 + i * 0.00010,
                volume=100.0 + i * 10,
            )
            for i in range(5)
        ]

        result = aggregate_candles(candles, "M5")

        assert len(result) == 1
        agg = result[0]
        assert agg.timeframe == "M5"
        assert agg.open == candles[0].open
        assert agg.close == candles[-1].close
        assert agg.high == max(c.high for c in candles)
        assert agg.low == min(c.low for c in candles)
        assert agg.volume == sum(c.volume for c in candles)

    def test_h1_to_d1_aggregation(self) -> None:
        base = datetime(2024, 1, 15, 0, 0, tzinfo=timezone.utc)
        candles = [
            _make_candle(
                base + timedelta(hours=i),
                open_=1.10000 + i * 0.00010,
                high=1.10200 + i * 0.00010,
                low=1.09800 + i * 0.00010,
                close=1.10100 + i * 0.00010,
                volume=100.0,
                timeframe="H1",
            )
            for i in range(24)
        ]

        result = aggregate_candles(candles, "D1")
        assert len(result) == 1
        assert result[0].timeframe == "D1"

    def test_empty_input(self) -> None:
        result = aggregate_candles([], "M5")
        assert result == []

    def test_partial_chunk_warning(self) -> None:
        """Incomplete chunks (not enough candles) are dropped with a warning."""
        base = datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc)
        candles = [
            _make_candle(base + timedelta(minutes=i))
            for i in range(3)  # Only 3 M1 candles, need 5 for M5
        ]
        result = aggregate_candles(candles, "M5")
        assert len(result) == 0  # Incomplete chunk is dropped
