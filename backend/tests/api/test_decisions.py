"""Tests for Decision REST API Endpoints."""

from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

from app.api.v1.endpoints.decisions import set_decision_service
from app.decision.service import DecisionService
from app.main import app
from app.shared.contracts.decision import (
    DecisionItem,
    DecisionLifecycleStatus,
    DecisionState,
    TradeCandidate,
)


@pytest.fixture
def client(auth_headers):
    return TestClient(app, headers=auth_headers)


@pytest.fixture
def sample_decision():
    ts = datetime.now(UTC)
    candidate = TradeCandidate(
        candidate_id="c1",
        symbol="XAUUSD",
        timeframe="M15",
        direction="Bullish",
        scenario_title="Bullish Breakout",
        entry_zone="Discount Order Block",
        timestamp=ts,
    )
    return DecisionItem(
        decision_id="d1",
        symbol="XAUUSD",
        timeframe="M15",
        status=DecisionState.TRADE_CANDIDATE,
        lifecycle_status=DecisionLifecycleStatus.CREATED,
        selected_scenario="Bullish Breakout",
        opportunity_score=85.0,
        decision_confidence=90,
        summary="Trade Candidate Created",
        explanation=["Bullish BOS"],
        trade_candidate=candidate,
        timestamp=ts,
    )


def test_decisions_api_endpoints(client, sample_decision):
    service = DecisionService()
    scope = ("XAUUSD", "M15")
    service.engine._decisions[scope].append(sample_decision)
    service.engine._trade_candidates[scope].append(sample_decision.trade_candidate)
    set_decision_service(service)

    # 1. GET /decisions/latest
    resp = client.get("/api/v1/decisions/latest?symbol=XAUUSD&timeframe=M15")
    assert resp.status_code == 200
    data = resp.json()
    assert data["decision"]["decision_id"] == "d1"
    assert data["decision"]["opportunity_score"] == 85.0

    # 2. GET /decisions/active
    resp_active = client.get("/api/v1/decisions/active?symbol=XAUUSD&timeframe=M15")
    assert resp_active.status_code == 200
    data_active = resp_active.json()
    assert data_active["total_count"] == 1

    # 3. GET /decisions/trade-candidates
    resp_candidates = client.get("/api/v1/decisions/trade-candidates?symbol=XAUUSD&timeframe=M15")
    assert resp_candidates.status_code == 200
    data_cand = resp_candidates.json()
    assert len(data_cand) == 1
    assert data_cand[0]["candidate_id"] == "c1"
