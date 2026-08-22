"""Integration tests for Paper Trading REST API endpoints."""

from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.api.v1.endpoints.paper import set_paper_service
from app.core.database import get_db
from app.events.bus import EventBus
from app.main import app
from app.paper.service import PaperTradingService
from app.shared.contracts.strategy import (
    PositionSizingConfig,
    StrategyItem,
    StrategyType,
)


async def _mock_get_db():
    yield MagicMock()


@pytest.fixture
def client(auth_headers):
    app.dependency_overrides[get_db] = _mock_get_db
    yield TestClient(app, headers=auth_headers)
    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_paper_trading_api_flow(client):
    bus = EventBus()
    service = PaperTradingService(event_bus=bus)
    set_paper_service(service)

    strategy = StrategyItem(
        strategy_id="strat-api-paper-1",
        symbol="EURUSD",
        timeframe="M15",
        direction="Bullish",
        type=StrategyType.LIMIT_ENTRY,
        score=85.0,
        entry=1.1000,
        stop_loss=1.0950,
        take_profit=[1.1100],
        position_sizing=PositionSizingConfig(),
        reason="API Paper Test Strategy",
    )

    # Submit strategy order
    await service.submit_strategy_order(strategy)

    # 1. GET /api/v1/paper/orders
    resp_orders = client.get("/api/v1/paper/orders")
    assert resp_orders.status_code == 200
    assert resp_orders.json()["count"] >= 1

    # 2. GET /api/v1/paper/account
    resp_acc = client.get("/api/v1/paper/account")
    assert resp_acc.status_code == 200
    assert resp_acc.json()["starting_balance"] == 100000.0

    # 3. GET /api/v1/paper/positions
    resp_pos = client.get("/api/v1/paper/positions")
    assert resp_pos.status_code == 200

    # 4. GET /api/v1/paper/performance
    resp_perf = client.get("/api/v1/paper/performance")
    assert resp_perf.status_code == 200

    # 5. GET /api/v1/paper/journal
    resp_j = client.get("/api/v1/paper/journal")
    assert resp_j.status_code == 200

    # 6. GET /api/v1/paper/flags
    resp_flags = client.get("/api/v1/paper/flags")
    assert resp_flags.status_code == 200
    assert resp_flags.json()["count"] >= 1

    # 7. POST /api/v1/paper/flags/{name}/toggle
    resp_toggle = client.post("/api/v1/paper/flags/smart_money_v2/toggle?enabled=false")
    assert resp_toggle.status_code == 200
    assert resp_toggle.json()["enabled"] is False

    # 8. POST /api/v1/paper/reset
    resp_reset = client.post("/api/v1/paper/reset")
    assert resp_reset.status_code == 200
    assert resp_reset.json()["balance"] == 100000.0
