"""Tests for the Data Validator."""

from datetime import datetime, timedelta, timezone

from app.market_data.schemas import Candle
from app.market_data.validator import (
    detect_gaps,
    validate_candle,
    validate_candles,
)


def _make_candle(
    timestamp: datetime,
    open_: float = 1.10000,
    high: float = 1.10200,
    low: float = 1.09800,
    close: float = 1.10100,
    volume: float = 1500.0,
) -> Candle:
    return Candle(
        symbol="EURUSD",
        timeframe="M15",
        timestamp=timestamp,
        open=open_,
        high=high,
        low=low,
        close=close,
        volume=volume,
    )


class TestValidateCandle:
    """Test single candle validation."""

    def test_valid_candle(self, sample_candle: Candle) -> None:
        result = validate_candle(sample_candle)
        assert result.is_valid is True
        assert result.candles_valid == 1
        assert result.candles_invalid == 0

    def test_invalid_high_too_low(self) -> None:
        candle = _make_candle(
            datetime.now(timezone.utc),
            open_=1.10000,
            high=1.09900,  # Below open
            close=1.10100,
        )
        result = validate_candle(candle)
        assert result.is_valid is False
        assert len(result.errors) > 0

    def test_invalid_low_too_high(self) -> None:
        candle = _make_candle(
            datetime.now(timezone.utc),
            open_=1.10000,
            low=1.10050,  # Above open
            close=1.10100,
        )
        result = validate_candle(candle)
        assert result.is_valid is False

    def test_invalid_high_less_than_low(self) -> None:
        candle = _make_candle(
            datetime.now(timezone.utc),
            high=1.09500,
            low=1.10500,
        )
        result = validate_candle(candle)
        assert result.is_valid is False

    def test_negative_price(self) -> None:
        candle = _make_candle(
            datetime.now(timezone.utc),
            open_=-1.0,
        )
        result = validate_candle(candle)
        assert result.is_valid is False

    def test_zero_candle(self) -> None:
        candle = _make_candle(
            datetime.now(timezone.utc),
            open_=0.0,
            high=0.0,
            low=0.0,
            close=0.0,
        )
        result = validate_candle(candle)
        assert result.is_valid is False


class TestValidateCandles:
    """Test batch candle validation."""

    def test_valid_batch(self, sample_candles: list[Candle]) -> None:
        result = validate_candles(sample_candles)
        assert result.is_valid is True
        assert result.candles_checked == len(sample_candles)

    def test_empty_batch(self) -> None:
        result = validate_candles([])
        assert result.is_valid is True  # empty is valid
        assert "Empty candle list" in result.warnings

    def test_duplicate_timestamps(self) -> None:
        ts = datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc)
        candles = [
            _make_candle(ts),
            _make_candle(ts),  # Duplicate
        ]
        result = validate_candles(candles)
        assert result.is_valid is False

    def test_multiple_symbols_in_batch(self) -> None:
        ts = datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc)
        c1 = Candle(
            symbol="EURUSD", timeframe="M15", timestamp=ts,
            open=1.1, high=1.2, low=1.0, close=1.15,
        )
        c2 = Candle(
            symbol="GBPUSD", timeframe="M15", timestamp=ts + timedelta(minutes=15),
            open=1.3, high=1.4, low=1.2, close=1.35,
        )
        result = validate_candles([c1, c2])
        assert result.is_valid is False


class TestDetectGaps:
    """Test gap detection."""

    def test_no_gaps(self) -> None:
        base = datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc)
        candles = [
            _make_candle(base + timedelta(minutes=15 * i))
            for i in range(10)
        ]
        gaps = detect_gaps(candles, expected_interval_seconds=900)
        assert len(gaps) == 0

    def test_detects_gap(self) -> None:
        base = datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc)
        candles = [
            _make_candle(base),                              # 10:00
            _make_candle(base + timedelta(minutes=15)),      # 10:15
            _make_candle(base + timedelta(hours=1)),         # 11:00 — gap!
        ]
        gaps = detect_gaps(candles, expected_interval_seconds=900)
        assert len(gaps) == 1

    def test_empty_list(self) -> None:
        gaps = detect_gaps([], 900)
        assert gaps == []
