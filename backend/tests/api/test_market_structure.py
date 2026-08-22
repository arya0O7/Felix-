"""Tests for Market Structure REST API endpoints."""

from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from app.api.v1.endpoints.market_structure import set_market_structure_service
from app.core.database import get_db
from app.main import app
from app.market_structure.service import MarketStructureService
from app.shared.contracts.structure import (
    BOSResult,
    CHoCHResult,
    MajorStructureFlags,
    StructureAnalysis,
)


@pytest_asyncio.fixture
async def mock_structure_service():
    service = MagicMock(spec=MarketStructureService)

    sample_analysis = StructureAnalysis(
        symbol="XAUUSD",
        timeframe="M15",
        trend="Bullish",
        confidence=91,
        major_structure=MajorStructureFlags(hh=True, hl=True),
        bos=BOSResult(detected=True, direction="Bullish", price=3352.40),
        choch=CHoCHResult(detected=False),
        latest_swing_high=3358.10,
        latest_swing_low=3344.70,
        timestamp=datetime.now(UTC),
    )

    service.get_latest_structure = AsyncMock(return_value=sample_analysis)
    service.get_structure_history = AsyncMock(return_value=[sample_analysis])
    service.get_symbol_structure = AsyncMock(return_value=None)
    service.get_symbol_trend = AsyncMock(
        return_value={
            "symbol": "XAUUSD",
            "dominant_trend": "Bullish",
            "overall_confidence": 91,
            "timeframes": {"M15": "Bullish"},
        }
    )
    service.set_repository = MagicMock()

    set_market_structure_service(service)
    yield service
    set_market_structure_service(None)  # type: ignore[arg-type]


async def _mock_get_db():
    yield MagicMock()


@pytest_asyncio.fixture
async def api_client(mock_structure_service, auth_headers):
    app.dependency_overrides[get_db] = _mock_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(
        transport=transport, base_url="http://test", headers=auth_headers
    ) as ac:
        yield ac
    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_get_latest_structure_endpoint(api_client: AsyncClient):
    response = await api_client.get(
        "/api/v1/market-structure/latest", params={"symbol": "XAUUSD", "timeframe": "M15"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["symbol"] == "XAUUSD"
    assert data["trend"] == "Bullish"
    assert data["confidence"] == 91
    assert data["bos"]["detected"] is True


@pytest.mark.asyncio
async def test_get_structure_history_endpoint(api_client: AsyncClient):
    response = await api_client.get(
        "/api/v1/market-structure/history", params={"symbol": "XAUUSD", "timeframe": "M15"}
    )
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["symbol"] == "XAUUSD"


@pytest.mark.asyncio
async def test_get_symbol_trend_endpoint(api_client: AsyncClient):
    response = await api_client.get("/api/v1/market-structure/trend/XAUUSD")
    assert response.status_code == 200
    data = response.json()
    assert data["symbol"] == "XAUUSD"
    assert data["dominant_trend"] == "Bullish"
