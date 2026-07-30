"""Integration tests for Research Platform REST API endpoints."""

from unittest.mock import MagicMock
import pytest
from fastapi.testclient import TestClient

from app.api.v1.endpoints.research import set_research_service
from app.core.database import get_db
from app.events.bus import EventBus
from app.main import app
from app.shared.contracts.research import PromotionStage
from app.research.service import ResearchService


async def _mock_get_db():
    yield MagicMock()


@pytest.fixture
def client():
    app.dependency_overrides[get_db] = _mock_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_research_api_flow(client):
    bus = EventBus()
    service = ResearchService(event_bus=bus)
    set_research_service(service)

    # 1. POST /api/v1/research/experiments
    resp_create = client.post(
        "/api/v1/research/experiments",
        json={"title": "API Strategy Test", "hypothesis": "Testing via API", "category": "Strategy"},
    )
    assert resp_create.status_code == 201
    exp_id = resp_create.json()["experiment_id"]

    # 2. GET /api/v1/research/experiments
    resp_list = client.get("/api/v1/research/experiments")
    assert resp_list.status_code == 200
    assert resp_list.json()["count"] >= 1

    # Complete experiment for report test
    service.engine.complete_experiment(exp_id)

    # 3. GET /api/v1/research/reports
    resp_rep = client.get("/api/v1/research/reports")
    assert resp_rep.status_code == 200
    assert len(resp_rep.json()) >= 1

    # 4. GET /api/v1/research/benchmarks
    resp_bench = client.get(f"/api/v1/research/benchmarks?experiment_id_a={exp_id}&experiment_id_b={exp_id}")
    assert resp_bench.status_code == 200
    assert "summary" in resp_bench.json()

    # 5. GET /api/v1/research/knowledge
    resp_kb = client.get("/api/v1/research/knowledge")
    assert resp_kb.status_code == 200
    assert resp_kb.json()["count"] >= 1

    # 6. POST /api/v1/research/promote
    resp_prom = client.post(
        "/api/v1/research/promote",
        json={
            "experiment_id": exp_id,
            "current_stage": "Research",
            "next_stage": "ReplayValidation",
            "approved_by": "human_reviewer",
            "comments": "Approved for replay",
        },
    )
    assert resp_prom.status_code == 200
    assert resp_prom.json()["next_stage"] == "ReplayValidation"
