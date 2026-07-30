"""Tests for the Market Data Service orchestrator."""

import pytest
from datetime import datetime, timezone

from app.events.bus import EventBus
from app.market_data.events import MarketDataEventPublisher
from app.market_data.providers.mock import MockProvider
from app.market_data.schemas import CandleQuery
from app.market_data.service import MarketDataService


@pytest.fixture
async def service() -> MarketDataService:
    """Provide a MarketDataService with mock provider."""
    event_bus = EventBus()
    svc = MarketDataService(event_bus=event_bus)
    provider = MockProvider(base_price=1.1000, amplitude=0.0050)
    svc.register_provider(provider)
    await provider.connect()
    return svc


class TestMarketDataServiceSymbols:
    """Test symbol operations through the service."""

    @pytest.mark.asyncio
    async def test_get_symbols(self, service: MarketDataService) -> None:
        symbols = await service.get_symbols()
        assert len(symbols) > 0
        assert any(s.name == "EURUSD" for s in symbols)

    @pytest.mark.asyncio
    async def test_get_symbol(self, service: MarketDataService) -> None:
        symbol = await service.get_symbol("EURUSD")
        assert symbol is not None
        assert symbol.name == "EURUSD"

    @pytest.mark.asyncio
    async def test_search_symbols(self, service: MarketDataService) -> None:
        results = await service.search_symbols("Gold")
        assert len(results) >= 1

    @pytest.mark.asyncio
    async def test_provider_names(self, service: MarketDataService) -> None:
        assert "mock" in service.provider_names


class TestMarketDataServiceStatus:
    """Test provider status operations."""

    @pytest.mark.asyncio
    async def test_provider_status(self, service: MarketDataService) -> None:
        status = await service.get_provider_status()
        assert status.connected is True

    @pytest.mark.asyncio
    async def test_all_provider_status(self, service: MarketDataService) -> None:
        statuses = await service.get_all_provider_status()
        assert len(statuses) == 1


class TestMarketDataServiceLiveStream:
    """Test live streaming operations."""

    def test_subscribe_live(self, service: MarketDataService) -> None:
        key = service.subscribe_live("EURUSD", "M15")
        assert key is not None

    def test_unsubscribe_live(self, service: MarketDataService) -> None:
        service.subscribe_live("EURUSD", "M15")
        service.unsubscribe_live("EURUSD", "M15")

    @pytest.mark.asyncio
    async def test_start_stop_live_stream(self, service: MarketDataService) -> None:
        service.subscribe_live("EURUSD", "M15")
        await service.start_live_stream()
        await service.stop_live_stream()
