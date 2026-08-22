"""Tests for Evidence REST API Endpoints."""

from datetime import UTC, datetime
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

from app.api.v1.endpoints.evidence import set_evidence_service
from app.evidence.service import EvidenceService
from app.main import app
from app.shared.contracts.evidence import (
    CompositeEvidenceSnapshot,
    EvidenceCategoryWeights,
    EvidenceItem,
    EvidenceResponse,
)


@pytest.fixture
def client(auth_headers):
    return TestClient(app, headers=auth_headers)


@pytest.fixture
def sample_evidence_response():
    ts = datetime(2024, 1, 15, 10, 0, tzinfo=UTC)
    item = EvidenceItem(
        id="e1",
        category="SmartMoney",
        name="Fresh Bullish OB",
        direction="Bullish",
        strength=85,
        confidence=90,
        weight=0.30,
        reason="Fresh OB",
        timestamp=ts,
        timeframe="M15",
    )
    composite = CompositeEvidenceSnapshot(
        symbol="XAUUSD",
        timeframe="M15",
        bullish_score=82,
        bearish_score=37,
        neutral_score=14,
        active_evidence=1,
        top_evidence=[item],
        timestamp=ts,
    )
    return EvidenceResponse(
        symbol="XAUUSD",
        timeframe="M15",
        composite=composite,
        active_evidence=[item],
        weights=EvidenceCategoryWeights(),
        timestamp=ts,
    )


def test_get_latest_evidence_endpoint(client, sample_evidence_response):
    service = EvidenceService()
    service.get_latest_evidence_async = AsyncMock(return_value=sample_evidence_response)
    set_evidence_service(service)

    response = client.get("/api/v1/evidence/latest?symbol=XAUUSD&timeframe=M15")
    assert response.status_code == 200
    data = response.json()
    assert data["symbol"] == "XAUUSD"
    assert data["composite"]["bullish_score"] == 82
    assert len(data["active_evidence"]) == 1


def test_get_active_evidence_endpoint(client, sample_evidence_response):
    service = EvidenceService()
    service.get_latest_evidence_async = AsyncMock(return_value=sample_evidence_response)
    set_evidence_service(service)

    response = client.get("/api/v1/evidence/active?symbol=XAUUSD&timeframe=M15")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["id"] == "e1"


def test_get_composite_evidence_endpoint(client, sample_evidence_response):
    service = EvidenceService()
    service.get_latest_evidence_async = AsyncMock(return_value=sample_evidence_response)
    set_evidence_service(service)

    response = client.get("/api/v1/evidence/composite?symbol=XAUUSD&timeframe=M15")
    assert response.status_code == 200
    data = response.json()
    assert data["bullish_score"] == 82
    assert data["bearish_score"] == 37
