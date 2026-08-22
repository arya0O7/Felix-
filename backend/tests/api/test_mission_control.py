"""Integration tests for Mission Control REST API endpoints."""

from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.api.v1.endpoints.mission_control import set_mc_service
from app.core.database import get_db
from app.events.bus import EventBus
from app.main import app
from app.mission_control.service import MissionControlService
from app.shared.contracts.mission_control import AlertSeverity


async def _mock_get_db():
    yield MagicMock()


@pytest.fixture
def client(auth_headers):
    app.dependency_overrides[get_db] = _mock_get_db
    yield TestClient(app, headers=auth_headers)
    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_mission_control_api_flow(client):
    bus = EventBus()
    service = MissionControlService(event_bus=bus)
    set_mc_service(service)

    # Raise alert
    alert = await service.raise_alert(AlertSeverity.WARNING, "API Test Alert", "Testing API", "APIEngine")

    # 1. GET /api/v1/system/health
    resp_health = client.get("/api/v1/system/health")
    assert resp_health.status_code == 200
    assert resp_health.json()["status"] == "Healthy"

    # 2. GET /api/v1/system/metrics
    resp_metrics = client.get("/api/v1/system/metrics")
    assert resp_metrics.status_code == 200
    assert "cpu_usage_pct" in resp_metrics.json()

    # 3. GET /api/v1/system/alerts
    resp_alerts = client.get("/api/v1/system/alerts")
    assert resp_alerts.status_code == 200
    assert resp_alerts.json()["count"] >= 1

    # 4. POST /api/v1/system/alerts/{alert_id}/acknowledge
    resp_ack = client.post(f"/api/v1/system/alerts/{alert.alert_id}/acknowledge?operator_name=admin")
    assert resp_ack.status_code == 200
    assert resp_ack.json()["acknowledged"] is True

    # 5. GET /api/v1/system/dashboard
    resp_dash = client.get("/api/v1/system/dashboard")
    assert resp_dash.status_code == 200
    assert resp_dash.json()["system_status"] == "Healthy"

    # 6. GET /api/v1/system/reports
    resp_rep = client.get("/api/v1/system/reports")
    assert resp_rep.status_code == 200

    # 7. POST /api/v1/system/reports/generate
    resp_gen = client.post("/api/v1/system/reports/generate?report_type=Daily")
    assert resp_gen.status_code == 200
    assert resp_gen.json()["report_type"] == "Daily"

    # 8. POST /api/v1/system/configuration
    resp_cfg = client.post(
        "/api/v1/system/configuration",
        json={"scope": "RiskPolicy", "parameters": {"max_drawdown_pct": 4.0}, "author": "admin"},
    )
    assert resp_cfg.status_code == 200
    assert resp_cfg.json()["version_number"] == 2

    # 9. POST /api/v1/system/configuration/rollback
    resp_roll = client.post("/api/v1/system/configuration/rollback?scope=RiskPolicy&version_number=1")
    assert resp_roll.status_code == 200
    assert resp_roll.json()["version_number"] == 3

    # 10. GET /api/v1/system/users
    resp_users = client.get("/api/v1/system/users")
    assert resp_users.status_code == 200
    assert resp_users.json()["count"] >= 4
