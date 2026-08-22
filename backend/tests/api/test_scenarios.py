"""Tests for Scenario REST API Endpoints."""

from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

from app.api.v1.endpoints.scenarios import set_scenario_service
from app.main import app
from app.scenarios.service import ScenarioService
from app.shared.contracts.scenario import ScenarioItem, ScenarioStatus, ScenarioType


@pytest.fixture
def client(auth_headers):
    return TestClient(app, headers=auth_headers)


@pytest.fixture
def sample_scenario():
    return ScenarioItem(
        id="s1",
        symbol="XAUUSD",
        timeframe="M15",
        title="Bullish Breakout",
        type=ScenarioType.BREAKOUT,
        status=ScenarioStatus.ACTIVE,
        probability=0.75,
        confidence=85,
        expected_move_percent=1.8,
        expected_duration="2 hours",
        trigger_conditions=["Close above high"],
        invalidation_conditions=["Close below low"],
        supporting_evidence=["BOS"],
        risk_level="Medium",
        timestamp=datetime.now(UTC),
    )


def test_scenarios_api_endpoints(client, sample_scenario):
    service = ScenarioService()
    service.engine.manager.add_scenarios("XAUUSD", "M15", [sample_scenario])
    set_scenario_service(service)

    # 1. GET /scenarios
    resp = client.get("/api/v1/scenarios?symbol=XAUUSD&timeframe=M15")
    assert resp.status_code == 200
    data = resp.json()
    assert data["symbol"] == "XAUUSD"
    assert data["total_count"] == 1
    assert data["top_scenario"]["id"] == "s1"

    # 2. GET /scenarios/active
    resp_active = client.get("/api/v1/scenarios/active?symbol=XAUUSD&timeframe=M15")
    assert resp_active.status_code == 200
    data_active = resp_active.json()
    assert len(data_active) == 1
    assert data_active[0]["id"] == "s1"

    # 3. GET /scenarios/top
    resp_top = client.get("/api/v1/scenarios/top?symbol=XAUUSD&timeframe=M15")
    assert resp_top.status_code == 200
    data_top = resp_top.json()
    assert data_top["id"] == "s1"

    # 4. GET /scenarios/{id}
    resp_id = client.get("/api/v1/scenarios/s1?symbol=XAUUSD&timeframe=M15")
    assert resp_id.status_code == 200
    data_id = resp_id.json()
    assert data_id["scenario"]["id"] == "s1"
    assert data_id["rank"] == 1
