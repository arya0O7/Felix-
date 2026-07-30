"""Tests for the MockProvider."""

import pytest
from datetime import datetime, timedelta, timezone

from app.market_data.providers.mock import MockProvider


@pytest.fixture
async def connected_provider() -> MockProvider:
    """Provide a connected MockProvider."""
    provider = MockProvider(base_price=1.1000, amplitude=0.0050)
    await provider.connect()
    return provider


class TestMockProviderConnection:
    """Test provider connection lifecycle."""

    @pytest.mark.asyncio
    async def test_connect_disconnect(self) -> None:
        provider = MockProvider()
        assert await provider.is_connected() is False

        await provider.connect()
        assert await provider.is_connected() is True

        await provider.disconnect()
        assert await provider.is_connected() is False

    @pytest.mark.asyncio
    async def test_name(self) -> None:
        provider = MockProvider()
        assert provider.name == "mock"


class TestMockProviderSymbols:
    """Test symbol operations."""

    @pytest.mark.asyncio
    async def test_get_symbols_connected(self, connected_provider: MockProvider) -> None:
        symbols = await connected_provider.get_symbols()
        assert len(symbols) > 0
        names = [s.name for s in symbols]
        assert "EURUSD" in names

    @pytest.mark.asyncio
    async def test_get_symbols_disconnected(self) -> None:
        provider = MockProvider()
        symbols = await provider.get_symbols()
        assert symbols == []

    @pytest.mark.asyncio
    async def test_get_symbol_info(self, connected_provider: MockProvider) -> None:
        info = await connected_provider.get_symbol_info("EURUSD")
        assert info is not None
        assert info.name == "EURUSD"

    @pytest.mark.asyncio
    async def test_get_symbol_info_not_found(self, connected_provider: MockProvider) -> None:
        info = await connected_provider.get_symbol_info("NONEXISTENT")
        assert info is None


class TestMockProviderCandles:
    """Test candle data generation."""

    @pytest.mark.asyncio
    async def test_get_historical_candles(self, connected_provider: MockProvider) -> None:
        start = datetime(2024, 1, 1, tzinfo=timezone.utc)
        end = datetime(2024, 1, 1, 1, 0, tzinfo=timezone.utc)

        candles = await connected_provider.get_historical_candles(
            "EURUSD", "M15", start, end
        )
        assert len(candles) > 0
        for c in candles:
            assert c.symbol == "EURUSD"
            assert c.timeframe == "M15"
            assert c.is_valid_ohlc()

    @pytest.mark.asyncio
    async def test_candles_sorted_ascending(self, connected_provider: MockProvider) -> None:
        start = datetime(2024, 1, 1, tzinfo=timezone.utc)
        end = datetime(2024, 1, 2, tzinfo=timezone.utc)

        candles = await connected_provider.get_historical_candles(
            "EURUSD", "M15", start, end
        )
        for i in range(1, len(candles)):
            assert candles[i].timestamp >= candles[i - 1].timestamp

    @pytest.mark.asyncio
    async def test_get_latest_candle(self, connected_provider: MockProvider) -> None:
        candle = await connected_provider.get_latest_candle("EURUSD", "M15")
        assert candle is not None
        assert candle.symbol == "EURUSD"

    @pytest.mark.asyncio
    async def test_get_latest_candle_disconnected(self) -> None:
        provider = MockProvider()
        candle = await provider.get_latest_candle("EURUSD", "M15")
        assert candle is None

    @pytest.mark.asyncio
    async def test_different_timeframes(self, connected_provider: MockProvider) -> None:
        start = datetime(2024, 1, 1, tzinfo=timezone.utc)
        end = datetime(2024, 1, 1, 2, 0, tzinfo=timezone.utc)

        for tf in ["M1", "M5", "M15", "M30", "H1"]:
            candles = await connected_provider.get_historical_candles(
                "EURUSD", tf, start, end
            )
            assert len(candles) > 0
            assert all(c.timeframe == tf for c in candles)
