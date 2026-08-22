"""Integration tests for Execution Engine REST API endpoints."""

from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.api.v1.endpoints.execution import set_execution_service
from app.core.database import get_db
from app.events.bus import EventBus
from app.execution.service import ExecutionService
from app.main import app


async def _mock_get_db():
    yield MagicMock()


@pytest.fixture
def client(auth_headers):
    app.dependency_overrides[get_db] = _mock_get_db
    yield TestClient(app, headers=auth_headers)
    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_execution_api_flow(client):
    bus = EventBus()
    service = ExecutionService(event_bus=bus)
    set_execution_service(service)

    # Execute plan
    await service.execute_plan(
        strategy_id="strat-api-exec-1",
        decision_id="dec-api-exec-1",
        symbol="EURUSD",
        side="Long",
        order_type="Market",
        requested_price=1.1000,
        idempotency_key="key-api-exec-1",
    )

    # 1. GET /api/v1/execution/orders
    resp_orders = client.get("/api/v1/execution/orders")
    assert resp_orders.status_code == 200
    assert resp_orders.json()["count"] >= 1

    # 2. GET /api/v1/execution/positions
    resp_pos = client.get("/api/v1/execution/positions")
    assert resp_pos.status_code == 200

    # 3. GET /api/v1/execution/status
    resp_status = client.get("/api/v1/execution/status")
    assert resp_status.status_code == 200
    assert resp_status.json()["connected"] is True

    # 4. GET /api/v1/execution/metrics
    resp_metrics = client.get("/api/v1/execution/metrics")
    assert resp_metrics.status_code == 200
    assert resp_metrics.json()["total_orders"] >= 1

    # 5. POST /api/v1/execution/resync
    resp_resync = client.post("/api/v1/execution/resync")
    assert resp_resync.status_code == 200
    assert "status" in resp_resync.json()
