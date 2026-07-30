"""Tests for Market Intelligence API endpoints."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from app.api.v1.endpoints.market_intelligence import set_market_intelligence_service


@pytest.fixture(autouse=True)
def mock_svc():
    svc = MagicMock()
    svc.get_economic_events = AsyncMock(return_value=[])
    svc.get_upcoming_high_impact = AsyncMock(return_value=[])
    svc.get_market_status = AsyncMock(return_value=[])
    svc.get_sources = AsyncMock(return_value=[])
    svc.get_health = AsyncMock(return_value=[])
    svc.fetch_source = AsyncMock(return_value=5)
    svc.fetch_all = AsyncMock(return_value={"test": 5})
    svc.get_stats = AsyncMock(return_value={
        "economic_events": 42, "active_sources": 3, "connectors": 3,
    })
    svc.get_volatility = AsyncMock(return_value=[])
    svc.register_connector = AsyncMock(return_value=None)
    set_market_intelligence_service(svc)
    yield svc


class TestEvents:
    async def test_list_events(self, client, mock_svc):
        resp = await client.get("/api/v1/intelligence/events")
        assert resp.status_code == 200
        assert resp.json() == []

    async def test_list_events_filtered(self, client, mock_svc):
        resp = await client.get("/api/v1/intelligence/events?currency=USD&impact=high")
        assert resp.status_code == 200


class TestCalendar:
    async def test_get_calendar(self, client, mock_svc):
        resp = await client.get("/api/v1/intelligence/calendar")
        assert resp.status_code == 200


class TestMarketStatus:
    async def test_market_status(self, client, mock_svc):
        resp = await client.get("/api/v1/intelligence/market-status")
        assert resp.status_code == 200

    async def test_market_status_filtered(self, client, mock_svc):
        resp = await client.get("/api/v1/intelligence/market-status?exchange=CME")
        assert resp.status_code == 200


class TestSources:
    async def test_list_sources(self, client, mock_svc):
        resp = await client.get("/api/v1/intelligence/sources")
        assert resp.status_code == 200

    async def test_health(self, client, mock_svc):
        resp = await client.get("/api/v1/intelligence/health")
        assert resp.status_code == 200


class TestFetch:
    async def test_fetch_source(self, client, mock_svc):
        resp = await client.post("/api/v1/intelligence/fetch/test_source")
        assert resp.status_code == 200
        data = resp.json()
        assert data["records_fetched"] == 5

    async def test_fetch_source_not_found(self, client, mock_svc):
        mock_svc.fetch_source = AsyncMock(side_effect=ValueError("Unknown"))
        resp = await client.post("/api/v1/intelligence/fetch/unknown")
        assert resp.status_code == 404

    async def test_fetch_all(self, client, mock_svc):
        resp = await client.post("/api/v1/intelligence/fetch-all")
        assert resp.status_code == 200


class TestStats:
    async def test_get_stats(self, client, mock_svc):
        resp = await client.get("/api/v1/intelligence/stats")
        assert resp.status_code == 200
        data = resp.json()
        assert data["economic_events"] == 42


class TestVolatility:
    async def test_list_volatility(self, client, mock_svc):
        resp = await client.get("/api/v1/intelligence/volatility")
        assert resp.status_code == 200


class TestRegisterSource:
    async def test_register(self, client, mock_svc):
        resp = await client.post(
            "/api/v1/intelligence/sources/register",
            params={"source_id": "new_source", "name": "Test", "source_type": "economic_calendar"},
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "registered"
