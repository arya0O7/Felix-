"""Tests for Market Context REST API Endpoints."""

from datetime import UTC, datetime
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

from app.api.v1.endpoints.market_context import set_market_context_service
from app.main import app
from app.market_context.service import MarketContextService
from app.shared.contracts.context import (
    ContextEfficiency,
    MarketContextResponse,
    MarketContextSummary,
    ParticipationMetrics,
    RegimeClassification,
    SessionAnalysis,
    TrendQuality,
    VolatilityMetrics,
)


@pytest.fixture
def client(auth_headers):
    return TestClient(app, headers=auth_headers)


@pytest.fixture
def sample_context():
    ts = datetime(2024, 1, 15, 10, 0, tzinfo=UTC)
    summary = MarketContextSummary(
        regime="Strong Trend",
        confidence=90,
        session="London Session",
        volatility="Normal",
        trend_quality=85,
        efficiency=80,
        participation=88,
        overall_score=87,
    )
    return MarketContextResponse(
        symbol="XAUUSD",
        timeframe="M15",
        market_context=summary,
        regime_detail=RegimeClassification(
            regime="Strong Trend", confidence=90, evidence=[]
        ),
        session_detail=SessionAnalysis(
            session="London Session", utc_time="10:00 UTC", expected_liquidity="High"
        ),
        volatility_detail=VolatilityMetrics(
            score=70, regime="Normal", atr_percentile=70.0
        ),
        trend_quality_detail=TrendQuality(
            score=85, cleanliness="Good", momentum_persistence=80.0, explanation=""
        ),
        efficiency_detail=ContextEfficiency(
            state="Efficient", wick_body_ratio=1.0, gap_frequency=0.0, delivery_score=80
        ),
        participation_detail=ParticipationMetrics(
            score=88, relative_volume=1.5, classification="Moderate"
        ),
        timestamp=ts,
    )


def test_get_latest_market_context_endpoint(client, sample_context):
    service = MarketContextService()
    service.get_latest_context = AsyncMock(return_value=sample_context)
    set_market_context_service(service)

    response = client.get("/api/v1/market-context/latest?symbol=XAUUSD&timeframe=M15")
    assert response.status_code == 200
    data = response.json()
    assert data["symbol"] == "XAUUSD"
    assert data["market_context"]["regime"] == "Strong Trend"
    assert data["market_context"]["overall_score"] == 87


def test_get_market_regime_endpoint(client, sample_context):
    service = MarketContextService()
    service.get_latest_context = AsyncMock(return_value=sample_context)
    set_market_context_service(service)

    response = client.get("/api/v1/market-context/regime?symbol=XAUUSD&timeframe=M15")
    assert response.status_code == 200
    data = response.json()
    assert data["regime"] == "Strong Trend"
    assert data["confidence"] == 90


def test_get_market_session_endpoint(client, sample_context):
    service = MarketContextService()
    service.get_latest_context = AsyncMock(return_value=sample_context)
    set_market_context_service(service)

    response = client.get("/api/v1/market-context/session?symbol=XAUUSD&timeframe=M15")
    assert response.status_code == 200
    data = response.json()
    assert data["session"] == "London Session"


def test_get_market_volatility_endpoint(client, sample_context):
    service = MarketContextService()
    service.get_latest_context = AsyncMock(return_value=sample_context)
    set_market_context_service(service)

    response = client.get("/api/v1/market-context/volatility?symbol=XAUUSD&timeframe=M15")
    assert response.status_code == 200
    data = response.json()
    assert data["score"] == 70
    assert data["regime"] == "Normal"
