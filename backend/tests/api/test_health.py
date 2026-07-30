"""Tests for health check endpoints."""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_health_check(client: AsyncClient) -> None:
    """Verify the health endpoint returns healthy status."""
    response = await client.get("/api/v1/health/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "version" in data
    assert "services" in data


@pytest.mark.asyncio
async def test_readiness_check(client: AsyncClient) -> None:
    """Verify the readiness endpoint returns proper status."""
    response = await client.get("/api/v1/health/ready")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ready"
    assert "services" in data


@pytest.mark.asyncio
async def test_health_response_schema(client: AsyncClient) -> None:
    """Verify the health response matches the expected schema."""
    response = await client.get("/api/v1/health/health")
    data = response.json()
    # All required fields must be present
    required_fields = {"status", "version", "services"}
    assert required_fields.issubset(data.keys())
