"""Tests for the Data Normalizer."""

from datetime import datetime, timezone

from app.market_data.normalizer import (
    normalize_candle,
    normalize_candles,
    normalize_symbol_info,
)
from app.market_data.schemas import Candle, SymbolInfo


class TestNormalizeCandle:
    """Test candle normalization."""

    def test_normalize_preserves_valid_candle(self) -> None:
        candle = Candle(
            symbol="eurusd",
            timeframe="m15",
            timestamp=datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc),
            open=1.10000,
            high=1.10200,
            low=1.09800,
            close=1.10100,
            volume=1500.0,
            provider="Mock",
        )
        result = normalize_candle(candle)
        assert result.symbol == "EURUSD"
        assert result.timeframe == "M15"
        assert result.provider == "mock"

    def test_normalize_rounds_prices(self) -> None:
        candle = Candle(
            symbol="EURUSD",
            timeframe="M15",
            timestamp=datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc),
            open=1.100001,
            high=1.102002,
            low=1.098003,
            close=1.101004,
        )
        result = normalize_candle(candle, digits=5)
        assert result.open == 1.10000
        assert result.high == 1.10200

    def test_normalize_fixes_naive_timestamp(self) -> None:
        candle = Candle(
            symbol="EURUSD",
            timeframe="M15",
            timestamp=datetime(2024, 1, 15, 10, 0),  # No timezone
            open=1.10000,
            high=1.10200,
            low=1.09800,
            close=1.10100,
        )
        result = normalize_candle(candle)
        assert result.timestamp.tzinfo is not None

    def test_normalize_negative_volume_clamped(self) -> None:
        candle = Candle(
            symbol="EURUSD",
            timeframe="M15",
            timestamp=datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc),
            open=1.10000,
            high=1.10200,
            low=1.09800,
            close=1.10100,
            volume=-100.0,
        )
        result = normalize_candle(candle)
        assert result.volume >= 0.0


class TestNormalizeCandles:
    """Test batch normalization."""

    def test_batch_normalization_sorted(self, sample_candles: list[Candle]) -> None:
        # Reverse the sample candles to make them out of order
        reversed_candles = list(reversed(sample_candles))
        result = normalize_candles(reversed_candles)
        for i in range(1, len(result)):
            assert result[i].timestamp >= result[i - 1].timestamp

    def test_empty_batch(self) -> None:
        result = normalize_candles([])
        assert result == []


class TestNormalizeSymbolInfo:
    """Test symbol info normalization."""

    def test_normalize_symbol_name_uppercase(self) -> None:
        info = SymbolInfo(name="eurusd", category="forex")
        result = normalize_symbol_info(info)
        assert result.name == "EURUSD"
        assert result.category == "Forex"

    def test_normalize_symbol_digits_clamped(self) -> None:
        info = SymbolInfo(name="EURUSD", digits=15)
        result = normalize_symbol_info(info)
        assert result.digits <= 10
