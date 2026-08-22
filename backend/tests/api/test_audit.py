"""Integration tests for Explainability & Audit Engine REST API endpoints."""

from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.api.v1.endpoints.audit import set_audit_service
from app.audit.service import AuditService
from app.core.database import get_db
from app.events.bus import EventBus
from app.main import app


async def _mock_get_db():
    yield MagicMock()


@pytest.fixture
def client(auth_headers):
    app.dependency_overrides[get_db] = _mock_get_db
    yield TestClient(app, headers=auth_headers)
    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_audit_api_flow(client):
    bus = EventBus()
    service = AuditService(event_bus=bus)
    set_audit_service(service)

    # 1. Create an audit record
    record = await service.create_audit_record(
        decision_id="dec-api-1",
        symbol="EURUSD",
        timeframe="M15",
        direction="Bullish",
    )
    assert record.decision_id == "dec-api-1"

    # 2. GET /api/v1/audit/{decision_id}
    resp_id = client.get("/api/v1/audit/dec-api-1")
    assert resp_id.status_code == 200
    audit_data = resp_id.json()["audit"]
    assert audit_data["decision_id"] == "dec-api-1"
    assert audit_data["trace_complete"] is True
    assert audit_data["reproducible"] is True
    assert "structure" in audit_data["engine_versions"]

    # 3. GET /api/v1/audit/history
    resp_hist = client.get("/api/v1/audit/history")
    assert resp_hist.status_code == 200
    assert resp_hist.json()["count"] >= 1

    # 4. GET /api/v1/audit/timeline
    resp_timeline = client.get("/api/v1/audit/timeline")
    assert resp_timeline.status_code == 200
    assert isinstance(resp_timeline.json(), list)

    # 5. GET /api/v1/audit/story/{decision_id}
    resp_story = client.get("/api/v1/audit/story/dec-api-1")
    assert resp_story.status_code == 200
    assert "story" in resp_story.json()

    # 6. GET /api/v1/audit/diff
    resp_diff = client.get("/api/v1/audit/diff?decision_id_a=dec-api-1&decision_id_b=dec-api-2")
    assert resp_diff.status_code == 200
    assert "diff" in resp_diff.json()
