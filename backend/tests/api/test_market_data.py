"""Tests for Market Data REST API endpoints.

Test strategy:
  - All endpoints are tested via httpx's AsyncClient with ASGITransport.
  - The MarketDataService is mocked to isolate API-layer logic.
  - Database dependency (get_db) is overridden with a no-op to avoid
    needing a real database for endpoint tests.
  - Tests verify HTTP status codes, response shapes, and error paths.
"""

from __future__ import annotations

from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from app.api.v1.endpoints.market_data import (
    set_market_data_service,
)
from app.core.database import get_db
from app.main import app
from app.market_data.schemas import (
    Candle,
    DownloadResult,
    ProviderStatus,
    SymbolInfo,
)
from app.market_data.service import MarketDataService

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest_asyncio.fixture
async def mock_service():
    """Create a mocked MarketDataService and inject it into the API."""
    service = MagicMock(spec=MarketDataService)
    # Default async return values
    service.get_symbols = AsyncMock(return_value=[])
    service.get_symbol = AsyncMock(return_value=None)
    service.search_symbols = AsyncMock(return_value=[])
    service.get_candles = AsyncMock(return_value=[])
    service.get_latest_candle = AsyncMock(return_value=None)
    service.get_candle_count = AsyncMock(return_value=0)
    service.download_history = AsyncMock()
    service.start_live_stream = AsyncMock()
    service.stop_live_stream = AsyncMock()
    service.get_all_provider_status = AsyncMock(return_value=[])
    service.get_provider_status = AsyncMock()
    service.subscribe_live = MagicMock(return_value="EURUSD:M15:mock")
    service.unsubscribe_live = MagicMock()
    service.set_repository = MagicMock()

    set_market_data_service(service)
    yield service
    # Reset to None after test
    set_market_data_service(None)  # type: ignore[arg-type]


async def _mock_get_db():
    """No-op database dependency override for endpoint tests."""
    yield MagicMock()


@pytest_asyncio.fixture
async def api_client(mock_service, auth_headers):
    """Provide an async HTTP client with mocked dependencies."""
    # Override the DB dependency so endpoints don't need a real database
    app.dependency_overrides[get_db] = _mock_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(
        transport=transport, base_url="http://test", headers=auth_headers
    ) as ac:
        yield ac
    app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# Sample data factories
# ---------------------------------------------------------------------------


def _sample_symbol() -> SymbolInfo:
    return SymbolInfo(
        name="EURUSD",
        description="Euro / US Dollar",
        category="Forex",
        digits=5,
    )


def _sample_candle() -> Candle:
    return Candle(
        symbol="EURUSD",
        timeframe="M15",
        timestamp=datetime(2024, 1, 15, 10, 0, tzinfo=UTC),
        open=1.1000,
        high=1.1020,
        low=1.0980,
        close=1.1010,
        volume=1500.0,
        provider="mock",
    )


def _sample_download_result() -> DownloadResult:
    return DownloadResult(
        symbol="EURUSD",
        timeframe="M15",
        candles_downloaded=100,
        candles_stored=100,
        gaps_found=0,
        start=datetime(2024, 1, 1, tzinfo=UTC),
        end=datetime(2024, 1, 15, tzinfo=UTC),
        provider="mock",
    )


def _sample_provider_status() -> ProviderStatus:
    return ProviderStatus(
        provider="mock",
        connected=True,
        symbols_available=42,
    )


# ===================================================================
# Symbol Endpoint Tests
# ===================================================================


class TestListSymbols:
    """Tests for GET /api/v1/market-data/symbols."""

    @pytest.mark.asyncio
    async def test_returns_empty_list(
        self, api_client: AsyncClient, mock_service: MagicMock
    ) -> None:
        response = await api_client.get("/api/v1/market-data/symbols")
        assert response.status_code == 200
        data = response.json()
        assert data["symbols"] == []
        assert data["count"] == 0

    @pytest.mark.asyncio
    async def test_returns_symbols(
        self, api_client: AsyncClient, mock_service: MagicMock
    ) -> None:
        mock_service.get_symbols.return_value = [_sample_symbol()]
        response = await api_client.get("/api/v1/market-data/symbols")
        assert response.status_code == 200
        data = response.json()
        assert data["count"] == 1
        assert data["symbols"][0]["name"] == "EURUSD"

    @pytest.mark.asyncio
    async def test_filters_by_provider(
        self, api_client: AsyncClient, mock_service: MagicMock
    ) -> None:
        response = await api_client.get(
            "/api/v1/market-data/symbols", params={"provider": "mock"}
        )
        assert response.status_code == 200
        mock_service.get_symbols.assert_awaited_once_with(provider_name="mock")


class TestGetSymbol:
    """Tests for GET /api/v1/market-data/symbols/{symbol_name}."""

    @pytest.mark.asyncio
    async def test_returns_symbol(
        self, api_client: AsyncClient, mock_service: MagicMock
    ) -> None:
        mock_service.get_symbol.return_value = _sample_symbol()
        response = await api_client.get("/api/v1/market-data/symbols/EURUSD")
        assert response.status_code == 200
        assert response.json()["name"] == "EURUSD"

    @pytest.mark.asyncio
    async def test_returns_404_when_not_found(
        self, api_client: AsyncClient, mock_service: MagicMock
    ) -> None:
        mock_service.get_symbol.return_value = None
        response = await api_client.get("/api/v1/market-data/symbols/INVALID")
        assert response.status_code == 404


# ===================================================================
# Candle Endpoint Tests
# ===================================================================


class TestListCandles:
    """Tests for GET /api/v1/market-data/candles."""

    @pytest.mark.asyncio
    async def test_returns_candles(
        self, api_client: AsyncClient, mock_service: MagicMock
    ) -> None:
        mock_service.get_candles.return_value = [_sample_candle()]
        response = await api_client.get(
            "/api/v1/market-data/candles",
            params={"symbol": "EURUSD", "timeframe": "M15"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["count"] == 1
        assert data["symbol"] == "EURUSD"
        assert data["timeframe"] == "M15"

    @pytest.mark.asyncio
    async def test_requires_symbol_and_timeframe(
        self, api_client: AsyncClient, mock_service: MagicMock
    ) -> None:
        response = await api_client.get("/api/v1/market-data/candles")
        assert response.status_code == 422  # Validation error


class TestGetLatestCandle:
    """Tests for GET /api/v1/market-data/candles/latest."""

    @pytest.mark.asyncio
    async def test_returns_latest(
        self, api_client: AsyncClient, mock_service: MagicMock
    ) -> None:
        mock_service.get_latest_candle.return_value = _sample_candle()
        response = await api_client.get(
            "/api/v1/market-data/candles/latest",
            params={"symbol": "EURUSD", "timeframe": "M15"},
        )
        assert response.status_code == 200
        assert response.json()["symbol"] == "EURUSD"

    @pytest.mark.asyncio
    async def test_returns_404_when_none(
        self, api_client: AsyncClient, mock_service: MagicMock
    ) -> None:
        mock_service.get_latest_candle.return_value = None
        response = await api_client.get(
            "/api/v1/market-data/candles/latest",
            params={"symbol": "XAUUSD", "timeframe": "H1"},
        )
        assert response.status_code == 404


class TestGetCandleCount:
    """Tests for GET /api/v1/market-data/candles/count."""

    @pytest.mark.asyncio
    async def test_returns_count(
        self, api_client: AsyncClient, mock_service: MagicMock
    ) -> None:
        mock_service.get_candle_count.return_value = 42
        response = await api_client.get(
            "/api/v1/market-data/candles/count",
            params={"symbol": "EURUSD", "timeframe": "M15"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["count"] == 42
        assert data["symbol"] == "EURUSD"


# ===================================================================
# Download Endpoint Tests
# ===================================================================


class TestDownloadCandles:
    """Tests for POST /api/v1/market-data/download."""

    @pytest.mark.asyncio
    async def test_successful_download(
        self, api_client: AsyncClient, mock_service: MagicMock
    ) -> None:
        mock_service.download_history.return_value = _sample_download_result()
        response = await api_client.post(
            "/api/v1/market-data/download",
            json={
                "symbol": "EURUSD",
                "timeframe": "M15",
                "start": "2024-01-01T00:00:00Z",
                "end": "2024-01-15T00:00:00Z",
                "provider": "mock",
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data["candles_downloaded"] == 100
        assert data["candles_stored"] == 100

    @pytest.mark.asyncio
    async def test_download_failure_returns_500(
        self, api_client: AsyncClient, mock_service: MagicMock
    ) -> None:
        mock_service.download_history.side_effect = RuntimeError("Provider timeout")
        response = await api_client.post(
            "/api/v1/market-data/download",
            json={
                "symbol": "EURUSD",
                "timeframe": "M15",
                "start": "2024-01-01T00:00:00Z",
                "end": "2024-01-15T00:00:00Z",
            },
        )
        assert response.status_code == 500
        assert "Provider timeout" in response.json()["detail"]


# ===================================================================
# Stream Endpoint Tests
# ===================================================================


class TestStreamSubscribe:
    """Tests for POST /api/v1/market-data/stream/subscribe."""

    @pytest.mark.asyncio
    async def test_subscribe_success(
        self, api_client: AsyncClient, mock_service: MagicMock
    ) -> None:
        response = await api_client.post(
            "/api/v1/market-data/stream/subscribe",
            params={"symbol": "EURUSD", "timeframe": "M15"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "active"
        assert data["symbol"] == "EURUSD"

    @pytest.mark.asyncio
    async def test_subscribe_failure_returns_400(
        self, api_client: AsyncClient, mock_service: MagicMock
    ) -> None:
        mock_service.subscribe_live.side_effect = KeyError("No provider")
        response = await api_client.post(
            "/api/v1/market-data/stream/subscribe",
            params={"symbol": "EURUSD", "timeframe": "M15"},
        )
        assert response.status_code == 400


class TestStreamUnsubscribe:
    """Tests for POST /api/v1/market-data/stream/unsubscribe."""

    @pytest.mark.asyncio
    async def test_unsubscribe_success(
        self, api_client: AsyncClient, mock_service: MagicMock
    ) -> None:
        response = await api_client.post(
            "/api/v1/market-data/stream/unsubscribe",
            params={"symbol": "EURUSD", "timeframe": "M15"},
        )
        assert response.status_code == 200
        assert response.json()["status"] == "unsubscribed"


class TestStreamStartStop:
    """Tests for POST /api/v1/market-data/stream/start and stop."""

    @pytest.mark.asyncio
    async def test_start_stream(
        self, api_client: AsyncClient, mock_service: MagicMock
    ) -> None:
        response = await api_client.post("/api/v1/market-data/stream/start")
        assert response.status_code == 200
        assert response.json()["status"] == "started"

    @pytest.mark.asyncio
    async def test_stop_stream(
        self, api_client: AsyncClient, mock_service: MagicMock
    ) -> None:
        response = await api_client.post("/api/v1/market-data/stream/stop")
        assert response.status_code == 200
        assert response.json()["status"] == "stopped"


# ===================================================================
# Provider Endpoint Tests
# ===================================================================


class TestListProviders:
    """Tests for GET /api/v1/market-data/providers."""

    @pytest.mark.asyncio
    async def test_returns_providers(
        self, api_client: AsyncClient, mock_service: MagicMock
    ) -> None:
        mock_service.get_all_provider_status.return_value = [
            _sample_provider_status()
        ]
        response = await api_client.get("/api/v1/market-data/providers")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["provider"] == "mock"
        assert data[0]["connected"] is True


class TestGetProviderStatus:
    """Tests for GET /api/v1/market-data/providers/{provider_name}."""

    @pytest.mark.asyncio
    async def test_returns_provider_status(
        self, api_client: AsyncClient, mock_service: MagicMock
    ) -> None:
        mock_service.get_provider_status.return_value = _sample_provider_status()
        response = await api_client.get("/api/v1/market-data/providers/mock")
        assert response.status_code == 200
        data = response.json()
        assert data["provider"] == "mock"
        assert data["connected"] is True
