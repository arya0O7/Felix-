"""Tests for Broker API endpoints."""

from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, timezone

import pytest
from app.broker.contracts.broker import (
    BrokerAccountInfo,
    BrokerHealth,
    BrokerMetrics,
    BrokerOrderResult,
    ConnectionState,
)
from app.broker.service import set_broker_service


@pytest.fixture(autouse=True)
def mock_svc():
    svc = MagicMock()
    svc.get_health = MagicMock(return_value=BrokerHealth(
        state=ConnectionState.CONNECTED,
        uptime_seconds=3600.0, reconnect_count=0,
        symbols_available=45, last_error=None,
        connected_at=datetime.now(timezone.utc),
    ))
    svc.get_account = AsyncMock(return_value=BrokerAccountInfo(
        login=12345, balance=100000.0, equity=100000.0, margin=0.0,
        margin_free=100000.0, margin_level=0.0, profit=0.0,
        currency="USD", leverage=100, server="XMServer",
        is_demo=True, name="Demo Account",
    ))
    svc.get_symbols = AsyncMock(return_value=[])
    svc.get_positions = AsyncMock(return_value=[])
    svc.get_metrics = MagicMock(return_value=BrokerMetrics(
        connection_state="connected", uptime_hours=1.0, reconnect_count=0,
        total_orders=10, successful_orders=9, failed_orders=1,
        tick_count=100, last_tick_at=datetime.now(timezone.utc),
    ))
    svc.connect = AsyncMock(return_value=True)
    svc.disconnect = AsyncMock(return_value=True)
    svc.resync = AsyncMock(return_value={
        "account_synced": True, "symbols_count": 45, "positions_count": 0,
    })
    svc.place_order = AsyncMock(return_value=BrokerOrderResult(
        ticket=1234567, order_id="mt5_1234567", symbol="EURUSD",
        order_type="buy", volume=0.1, price=1.10500,
        stop_loss=None, take_profit=None, status="filled",
        timestamp=datetime.now(timezone.utc),
    ))
    svc.cancel_order = AsyncMock(return_value=True)
    set_broker_service(svc)
    yield svc


class TestStatus:
    async def test_get_status(self, client, mock_svc):
        resp = await client.get("/api/v1/broker/status")
        assert resp.status_code == 200
        data = resp.json()
        assert data["state"] == "connected"
        assert data["symbols_available"] == 45


class TestAccount:
    async def test_get_account(self, client, mock_svc):
        resp = await client.get("/api/v1/broker/account")
        assert resp.status_code == 200
        data = resp.json()
        assert data["balance"] == 100000.0


class TestSymbols:
    async def test_get_symbols(self, client, mock_svc):
        resp = await client.get("/api/v1/broker/symbols")
        assert resp.status_code == 200


class TestPositions:
    async def test_get_positions(self, client, mock_svc):
        resp = await client.get("/api/v1/broker/positions")
        assert resp.status_code == 200


class TestMetrics:
    async def test_get_metrics(self, client, mock_svc):
        resp = await client.get("/api/v1/broker/metrics")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total_orders"] == 10


class TestReconnect:
    async def test_reconnect(self, client, mock_svc):
        resp = await client.post("/api/v1/broker/reconnect")
        assert resp.status_code == 200


class TestResync:
    async def test_resync(self, client, mock_svc):
        resp = await client.post("/api/v1/broker/resync")
        assert resp.status_code == 200
        data = resp.json()
        assert data["symbols_count"] == 45


class TestPlaceOrder:
    async def test_place_order(self, client, mock_svc):
        resp = await client.post(
            "/api/v1/broker/orders",
            json={"symbol": "EURUSD", "order_type": "buy", "volume": 0.1},
        )
        assert resp.status_code == 200


class TestCancelOrder:
    async def test_cancel_order(self, client, mock_svc):
        resp = await client.delete("/api/v1/broker/orders/12345")
        assert resp.status_code == 200
