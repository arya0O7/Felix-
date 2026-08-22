"""Tests for Smart Money REST API endpoints."""

from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from app.api.v1.endpoints.smart_money import set_smart_money_service
from app.core.database import get_db
from app.main import app
from app.shared.contracts.smart_money import (
    MarketEfficiency,
    PremiumDiscountZone,
    SmartMoneyResponse,
)
from app.smart_money.service import SmartMoneyService


@pytest_asyncio.fixture
async def mock_sm_service():
    service = MagicMock(spec=SmartMoneyService)

    sample_pd = PremiumDiscountZone(
        symbol="XAUUSD",
        timeframe="M15",
        range_high=2000.0,
        range_low=1000.0,
        equilibrium=1500.0,
        zone="Discount",
        percentage=27.0,
    )
    sample_eff = MarketEfficiency(
        symbol="XAUUSD",
        timeframe="M15",
        score=81,
        state="Clean Trend",
    )

    sample_sm = SmartMoneyResponse(
        symbol="XAUUSD",
        timeframe="M15",
        liquidity={"buy_side": [], "sell_side": [], "latest_sweep": None},
        order_blocks=[],
        fair_value_gaps=[],
        supply_demand=[],
        premium_discount=sample_pd,
        market_efficiency=sample_eff,
        timestamp=datetime.now(UTC),
    )

    empty_liq = {"buy_side": [], "sell_side": [], "latest_sweep": None}
    service.get_latest_smart_money = AsyncMock(return_value=sample_sm)
    service.get_liquidity = AsyncMock(return_value=empty_liq)
    service.get_order_blocks = AsyncMock(return_value=[])
    service.get_fvgs = AsyncMock(return_value=[])
    service.get_supply_demand = AsyncMock(return_value=[])
    service.get_premium_discount = AsyncMock(return_value=sample_pd)
    service.set_repository = MagicMock()

    set_smart_money_service(service)
    yield service
    set_smart_money_service(None)  # type: ignore[arg-type]


async def _mock_get_db():
    yield MagicMock()


@pytest_asyncio.fixture
async def api_client(mock_sm_service, auth_headers):
    app.dependency_overrides[get_db] = _mock_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(
        transport=transport, base_url="http://test", headers=auth_headers
    ) as ac:
        yield ac
    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_get_latest_smart_money_endpoint(api_client: AsyncClient):
    response = await api_client.get(
        "/api/v1/smart-money/latest", params={"symbol": "XAUUSD", "timeframe": "M15"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["symbol"] == "XAUUSD"
    assert data["premium_discount"]["zone"] == "Discount"
    assert data["market_efficiency"]["score"] == 81


@pytest.mark.asyncio
async def test_get_liquidity_endpoint(api_client: AsyncClient):
    response = await api_client.get(
        "/api/v1/smart-money/liquidity", params={"symbol": "XAUUSD", "timeframe": "M15"}
    )
    assert response.status_code == 200
    data = response.json()
    assert "buy_side" in data
    assert "sell_side" in data


@pytest.mark.asyncio
async def test_get_order_blocks_endpoint(api_client: AsyncClient):
    response = await api_client.get(
        "/api/v1/smart-money/order-blocks", params={"symbol": "XAUUSD", "timeframe": "M15"}
    )
    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.asyncio
async def test_get_fvg_endpoint(api_client: AsyncClient):
    response = await api_client.get(
        "/api/v1/smart-money/fvg", params={"symbol": "XAUUSD", "timeframe": "M15"}
    )
    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.asyncio
async def test_get_supply_demand_endpoint(api_client: AsyncClient):
    response = await api_client.get(
        "/api/v1/smart-money/supply-demand", params={"symbol": "XAUUSD", "timeframe": "M15"}
    )
    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.asyncio
async def test_get_premium_discount_endpoint(api_client: AsyncClient):
    response = await api_client.get(
        "/api/v1/smart-money/premium-discount", params={"symbol": "XAUUSD", "timeframe": "M15"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["zone"] == "Discount"
    assert data["percentage"] == 27.0
