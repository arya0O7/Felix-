"""Integration tests for Strategy Engine REST API endpoints."""

from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.api.v1.endpoints.strategies import set_strategy_service
from app.core.database import get_db
from app.events.bus import EventBus
from app.main import app
from app.shared.contracts.decision import TradeCandidate
from app.strategy.service import StrategyService


async def _mock_get_db():
    yield MagicMock()


@pytest.fixture
def client(auth_headers):
    app.dependency_overrides[get_db] = _mock_get_db
    yield TestClient(app, headers=auth_headers)
    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_strategies_api_flow(client):
    bus = EventBus()
    service = StrategyService(event_bus=bus)
    set_strategy_service(service)

    # 1. Generate strategies for a candidate
    tc = TradeCandidate(
        candidate_id="cand-api-1",
        symbol="EURUSD",
        timeframe="M15",
        direction="Bullish",
        scenario_title="API Test Scenario",
        entry_zone="Order Block",
        invalidation_price=1.0950,
        target_price=1.1150,
    )
    plans = await service.generate_strategies_for_candidate(candidate=tc, current_price=1.1000)
    assert len(plans) == 8
    strategy_id = plans[0].strategy_id

    # 2. GET /strategies
    resp_list = client.get("/api/v1/strategies")
    assert resp_list.status_code == 200
    assert resp_list.json()["count"] >= 1

    # 3. GET /strategies/active
    resp_active = client.get("/api/v1/strategies/active")
    assert resp_active.status_code == 200
    assert resp_active.json()["count"] >= 1

    # 4. GET /strategies/{id}
    resp_id = client.get(f"/api/v1/strategies/{strategy_id}")
    assert resp_id.status_code == 200
    assert resp_id.json()["strategy"]["strategy_id"] == strategy_id
    assert resp_id.json()["strategy"]["score"] >= 70.0

    # 5. POST /strategies/{id}/cancel
    resp_cancel = client.post(f"/api/v1/strategies/{strategy_id}/cancel")
    assert resp_cancel.status_code == 200
    assert resp_cancel.json()["strategy"]["status"] == "Cancelled"

    # 6. GET /strategies/history
    resp_hist = client.get("/api/v1/strategies/history")
    assert resp_hist.status_code == 200
    assert resp_hist.json()["count"] >= 1
