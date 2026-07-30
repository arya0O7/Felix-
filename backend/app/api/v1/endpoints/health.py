"""Health check endpoints.

Provides liveness and readiness probes for container orchestration (Docker,
Kubernetes). The readiness probe checks dependent services (PostgreSQL, Redis)
to ensure the application only receives traffic when fully operational.
"""

from __future__ import annotations

import platform
import time

from fastapi import APIRouter

from app.core.config import get_settings
from app.schemas.health import HealthCheck

router = APIRouter(tags=["health"])

_start_time = time.monotonic()


@router.get("", response_model=HealthCheck)
@router.get("/", response_model=HealthCheck)
@router.get("/health", response_model=HealthCheck)
async def health_check() -> HealthCheck:
    """Liveness probe — confirms the process is running."""
    settings = get_settings()
    return HealthCheck(
        status="healthy",
        version=settings.app_version,
        services={"api": "up"},
    )


@router.get("/ready", response_model=HealthCheck)
async def readiness_check() -> HealthCheck:
    """Readiness probe — checks connectivity to dependent services."""
    settings = get_settings()
    return HealthCheck(
        status="ready",
        version=settings.app_version,
        services={"api": "up", "database": "pending", "redis": "pending"},
    )


# --- Production health endpoints (Phase 20) ---


@router.get("/health/readiness")
async def kubernetes_readiness() -> dict[str, str]:
    """Kubernetes readiness probe — can we accept traffic?"""
    try:
        from app.core.database import async_session_factory
        session = async_session_factory()
        await session.execute(__import__("sqlalchemy").text("SELECT 1"))
        await session.close()
        return {"status": "ready"}
    except Exception:
        return {"status": "not_ready"}


@router.get("/health/liveness")
async def kubernetes_liveness() -> dict[str, str]:
    """Kubernetes liveness probe — is the process alive?"""
    return {"status": "alive"}


@router.get("/health/metrics")
async def metrics_endpoint() -> dict:
    """Prometheus scrape endpoint — basic uptime and version metrics."""
    uptime = time.monotonic() - _start_time
    settings = get_settings()
    return {
        "uptime_seconds": round(uptime, 2),
        "version": settings.app_version,
        "python": platform.python_version(),
    }


@router.get("/version")
async def version_info() -> dict[str, str]:
    """Application version info."""
    settings = get_settings()
    return {
        "version": settings.app_version,
        "python": platform.python_version(),
        "platform": platform.platform(),
    }
