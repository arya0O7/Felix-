"""Tests for market data Pydantic schemas."""

from datetime import datetime, timezone

import pytest

from app.market_data.schemas import (
    Candle,
    CandleQuery,
    DownloadRequest,
    DownloadResult,
    ProviderStatus,
    StreamSubscription,
    SymbolInfo,
)


class TestCandle:
    """Test Candle schema validation and methods."""

    def test_valid_candle(self, sample_candle: Candle) -> None:
        assert sample_candle.symbol == "EURUSD"
        assert sample_candle.is_valid_ohlc() is True

    def test_candle_frozen(self, sample_candle: Candle) -> None:
        with pytest.raises(Exception):
            sample_candle.symbol = "GBPUSD"  # type: ignore[misc]

    def test_invalid_ohlc_high_too_low(self) -> None:
        candle = Candle(
            symbol="EURUSD",
            timeframe="M15",
            timestamp=datetime.now(timezone.utc),
            open=1.10000,
            high=1.09900,  # Less than open
            low=1.09800,
            close=1.10100,
        )
        assert candle.is_valid_ohlc() is False

    def test_invalid_ohlc_low_too_high(self) -> None:
        candle = Candle(
            symbol="EURUSD",
            timeframe="M15",
            timestamp=datetime.now(timezone.utc),
            open=1.10000,
            high=1.10200,
            low=1.10050,  # Greater than open
            close=1.10100,
        )
        assert candle.is_valid_ohlc() is False

    def test_valid_ohlc_equal_prices(self) -> None:
        candle = Candle(
            symbol="EURUSD",
            timeframe="M15",
            timestamp=datetime.now(timezone.utc),
            open=1.10000,
            high=1.10000,
            low=1.10000,
            close=1.10000,
        )
        assert candle.is_valid_ohlc() is True

    def test_candle_defaults(self) -> None:
        candle = Candle(
            symbol="EURUSD",
            timeframe="M15",
            timestamp=datetime.now(timezone.utc),
            open=1.10000,
            high=1.10200,
            low=1.09800,
            close=1.10100,
        )
        assert candle.volume == 0.0
        assert candle.provider == "mt5"


class TestSymbolInfo:
    """Test SymbolInfo schema."""

    def test_valid_symbol_info(self) -> None:
        info = SymbolInfo(name="EURUSD", digits=5, point=0.00001)
        assert info.name == "EURUSD"
        assert info.digits == 5

    def test_symbol_info_defaults(self) -> None:
        info = SymbolInfo(name="GBPUSD")
        assert info.description == ""
        assert info.category == ""
        assert info.digits == 5
        assert info.contract_size == 100000.0


class TestDownloadRequest:
    """Test DownloadRequest schema."""

    def test_valid_download_request(self) -> None:
        req = DownloadRequest(
            symbol="EURUSD",
            timeframe="M15",
            start=datetime(2024, 1, 1, tzinfo=timezone.utc),
            end=datetime(2024, 1, 2, tzinfo=timezone.utc),
        )
        assert req.symbol == "EURUSD"
        assert req.provider == "mt5"


class TestCandleQuery:
    """Test CandleQuery schema."""

    def test_default_values(self) -> None:
        query = CandleQuery(symbol="EURUSD", timeframe="H1")
        assert query.limit == 1000
        assert query.order == "desc"
        assert query.start is None
        assert query.end is None


class TestProviderStatus:
    """Test ProviderStatus schema."""

    def test_connected_provider(self) -> None:
        status = ProviderStatus(
            provider="mt5",
            connected=True,
            symbols_available=100,
        )
        assert status.connected is True
        assert status.error is None
