"""Tests for Replay REST API endpoints."""

import pytest
from fastapi.testclient import TestClient

from app.api.v1.endpoints.replay import set_replay_service
from app.events.bus import EventBus
from app.main import app
from app.replay.service import ReplayService
from app.shared.contracts.replay import DatasetImportRequest, ReplayMode, ReplaySpeed

from unittest.mock import MagicMock
from app.core.database import get_db

SAMPLE_CSV = """timestamp,open,high,low,close,volume
2024-01-15T10:00:00Z,1.1000,1.1020,1.0980,1.1010,1000
2024-01-15T10:15:00Z,1.1010,1.1030,1.1000,1.1025,1200
"""


async def _mock_get_db():
    yield MagicMock()


@pytest.fixture
def client():
    app.dependency_overrides[get_db] = _mock_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_replay_api_flow(client):
    bus = EventBus()
    service = ReplayService(event_bus=bus)
    set_replay_service(service)

    # 1. GET /replay/status
    resp = client.get("/api/v1/replay/status")
    assert resp.status_code == 200
    assert resp.json()["status"] == "IDLE"

    # 2. POST /replay/datasets/import
    import_req = {
        "name": "API Test Dataset",
        "symbol": "EURUSD",
        "timeframe": "M15",
        "source": "CSV",
        "csv_content": SAMPLE_CSV,
    }
    resp_imp = client.post("/api/v1/replay/datasets/import", json=import_req)
    assert resp_imp.status_code == 200
    ds_data = resp_imp.json()
    dataset_id = ds_data["dataset_id"]

    # 3. GET /replay/datasets
    resp_ds = client.get("/api/v1/replay/datasets")
    assert resp_ds.status_code == 200
    assert len(resp_ds.json()) >= 1

    # 4. POST /replay/start
    start_req = {
        "dataset_id": dataset_id,
        "mode": "FULL",
        "speed": 100.0,
    }
    resp_start = client.post("/api/v1/replay/start", json=start_req)
    assert resp_start.status_code == 200
    assert resp_start.json()["status"] == "PLAYING"

    # 5. POST /replay/pause
    resp_pause = client.post("/api/v1/replay/pause")
    assert resp_pause.status_code == 200
    assert resp_pause.json()["status"] == "PAUSED"

    # 6. POST /replay/step
    resp_step = client.post("/api/v1/replay/step")
    assert resp_step.status_code == 200
    assert resp_step.json()["processed_candles"] >= 1

    # 7. GET /replay/metrics
    resp_metrics = client.get("/api/v1/replay/metrics")
    assert resp_metrics.status_code == 200
    assert resp_metrics.json()["total_events_processed"] >= 1

    # 8. POST /replay/stop
    resp_stop = client.post("/api/v1/replay/stop")
    assert resp_stop.status_code == 200
    assert resp_stop.json()["status"] == "STOPPED"
