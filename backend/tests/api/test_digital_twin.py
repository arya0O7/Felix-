"""Integration tests for Digital Twin Engine REST API endpoints."""

from unittest.mock import MagicMock
import pytest
from fastapi.testclient import TestClient

from app.api.v1.endpoints.digital_twin import set_digital_twin_service
from app.core.database import get_db
from app.events.bus import EventBus
from app.main import app
from app.shared.contracts.digital_twin import DigitalTwinRunConfig
from app.shared.contracts.strategy import PositionSizingConfig, StrategyItem, StrategyType
from app.digital_twin.service import DigitalTwinService


async def _mock_get_db():
    yield MagicMock()


@pytest.fixture
def client():
    app.dependency_overrides[get_db] = _mock_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_digital_twin_api_flow(client):
    bus = EventBus()
    service = DigitalTwinService(event_bus=bus)
    set_digital_twin_service(service)

    strategy = StrategyItem(
        strategy_id="strat-api-twin-1",
        symbol="EURUSD",
        timeframe="M15",
        direction="Bullish",
        type=StrategyType.LIMIT_ENTRY,
        score=85.0,
        entry=1.1000,
        stop_loss=1.0950,
        take_profit=[1.1150],
        position_sizing=PositionSizingConfig(),
        reason="API Digital Twin Test Strategy",
    )

    # 1. POST /api/v1/digital-twin/run
    payload = {
        "strategy": strategy.model_dump(mode="json"),
        "config": {"simulations": 30},
    }
    resp_run = client.post("/api/v1/digital-twin/run", json=payload)
    assert resp_run.status_code == 200
    report_data = resp_run.json()["report"]
    report_id = report_data["report_id"]
    assert report_data["simulations"] == 30

    # 2. GET /api/v1/digital-twin/latest
    resp_latest = client.get("/api/v1/digital-twin/latest")
    assert resp_latest.status_code == 200
    assert resp_latest.json()["report"]["report_id"] == report_id

    # 3. GET /api/v1/digital-twin/history
    resp_hist = client.get("/api/v1/digital-twin/history")
    assert resp_hist.status_code == 200
    assert resp_hist.json()["count"] >= 1

    # 4. GET /api/v1/digital-twin/report/{id}
    resp_id = client.get(f"/api/v1/digital-twin/report/{report_id}")
    assert resp_id.status_code == 200
    assert resp_id.json()["report"]["strategy_id"] == "strat-api-twin-1"
