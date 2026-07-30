"""Phase 16 Mission Control REST API Endpoints.

Exposes system health, alerts, dashboard, operational reporting, configuration versioning, and user management endpoints:
  - GET /system/health
  - GET /system/metrics
  - GET /alerts
  - POST /alerts/{alert_id}/acknowledge
  - GET /dashboard
  - GET /reports
  - POST /reports/generate
  - POST /configuration
  - POST /configuration/{version_id}/rollback
  - GET /users
"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.shared.contracts.mission_control import (
    ConfigVersionItem,
    DashboardOverview,
    ReportItem,
    ReportListResponse,
    SystemAlert,
    SystemAlertListResponse,
    SystemHealthStatus,
    UserListResponse,
)
from app.mission_control.service import MissionControlService

logger = logging.getLogger(__name__)

router = APIRouter()

_mc_service: MissionControlService | None = None


def get_mc_service() -> MissionControlService:
    """Dependency provider for MissionControlService."""
    global _mc_service
    if _mc_service is None:
        from app.events.bus import event_bus
        _mc_service = MissionControlService(event_bus=event_bus)
    return _mc_service


def set_mc_service(service: MissionControlService) -> None:
    """Inject singleton MissionControlService instance."""
    global _mc_service
    _mc_service = service


class ConfigUpdateRequest(BaseModel):
    scope: str
    parameters: dict[str, Any]
    author: str = "admin"
    description: str = ""


@router.get(
    "/health",
    response_model=SystemHealthStatus,
    tags=["system"],
)
async def get_system_health(
    service: MissionControlService = Depends(get_mc_service),
    db: AsyncSession = Depends(get_db),
) -> SystemHealthStatus:
    """Get system health and engine status."""
    service.set_session(db)
    return await service.get_health()


@router.get(
    "/metrics",
    response_model=dict[str, Any],
    tags=["system"],
)
async def get_system_metrics(
    service: MissionControlService = Depends(get_mc_service),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Get system processing metrics, queue sizes, and throughput."""
    service.set_session(db)
    health = await service.get_health()
    return {
        "cpu_usage_pct": health.cpu_usage_pct,
        "memory_usage_mb": health.memory_usage_mb,
        "event_queue_size": health.event_queue_size,
        "event_throughput_per_sec": health.event_throughput_per_sec,
        "processing_latency_ms": health.processing_latency_ms,
    }


@router.get(
    "/alerts",
    response_model=SystemAlertListResponse,
    tags=["alerts"],
)
async def list_alerts(
    severity: str | None = Query(None, description="Filter by severity (Critical, Warning, Info)"),
    acknowledged: bool | None = Query(None, description="Filter by acknowledgement state"),
    limit: int = Query(100, ge=1, le=1000),
    service: MissionControlService = Depends(get_mc_service),
    db: AsyncSession = Depends(get_db),
) -> SystemAlertListResponse:
    """List system alerts."""
    service.set_session(db)
    alerts = await service.list_alerts(severity=severity, acknowledged=acknowledged, limit=limit)
    return SystemAlertListResponse(count=len(alerts), alerts=alerts)


@router.post(
    "/alerts/{alert_id}/acknowledge",
    response_model=SystemAlert,
    tags=["alerts"],
)
async def acknowledge_alert(
    alert_id: str,
    operator_name: str = Query("operator"),
    service: MissionControlService = Depends(get_mc_service),
    db: AsyncSession = Depends(get_db),
) -> SystemAlert:
    """Acknowledge a system alert."""
    service.set_session(db)
    alert = await service.acknowledge_alert(alert_id=alert_id, operator_name=operator_name)
    if not alert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Alert with ID '{alert_id}' not found.",
        )
    return alert


@router.get(
    "/dashboard",
    response_model=DashboardOverview,
    tags=["dashboard"],
)
async def get_dashboard_overview(
    service: MissionControlService = Depends(get_mc_service),
    db: AsyncSession = Depends(get_db),
) -> DashboardOverview:
    """Get consolidated dashboard metrics overview."""
    service.set_session(db)
    return await service.get_dashboard()


@router.get(
    "/reports",
    response_model=ReportListResponse,
    tags=["reports"],
)
async def list_reports(
    service: MissionControlService = Depends(get_mc_service),
    db: AsyncSession = Depends(get_db),
) -> ReportListResponse:
    """List generated operational reports."""
    service.set_session(db)
    reports = await service.list_reports()
    return ReportListResponse(count=len(reports), reports=reports)


@router.post(
    "/reports/generate",
    response_model=ReportItem,
    tags=["reports"],
)
async def generate_report(
    report_type: str = Query("Daily"),
    date_range: str = Query("2026-07-20"),
    service: MissionControlService = Depends(get_mc_service),
    db: AsyncSession = Depends(get_db),
) -> ReportItem:
    """Generate an operational report."""
    service.set_session(db)
    return await service.generate_report(report_type=report_type, date_range=date_range)


@router.post(
    "/configuration",
    response_model=ConfigVersionItem,
    tags=["configuration"],
)
async def update_configuration(
    req: ConfigUpdateRequest,
    service: MissionControlService = Depends(get_mc_service),
    db: AsyncSession = Depends(get_db),
) -> ConfigVersionItem:
    """Save a new versioned configuration entry."""
    service.set_session(db)
    return await service.save_configuration(
        scope=req.scope,
        parameters=req.parameters,
        author=req.author,
        description=req.description,
    )


@router.post(
    "/configuration/rollback",
    response_model=ConfigVersionItem,
    tags=["configuration"],
)
async def rollback_configuration(
    scope: str = Query(...),
    version_number: int = Query(...),
    author: str = Query("admin"),
    service: MissionControlService = Depends(get_mc_service),
    db: AsyncSession = Depends(get_db),
) -> ConfigVersionItem:
    """Rollback configuration for a scope to a historical version number."""
    service.set_session(db)
    config_item = await service.rollback_configuration(scope=scope, target_version_number=version_number, author=author)
    if not config_item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Configuration for scope '{scope}' version {version_number} not found.",
        )
    return config_item


@router.get(
    "/users",
    response_model=UserListResponse,
    tags=["users"],
)
async def list_users(
    service: MissionControlService = Depends(get_mc_service),
    db: AsyncSession = Depends(get_db),
) -> UserListResponse:
    """List system users and RBAC roles."""
    service.set_session(db)
    users = await service.list_users()
    return UserListResponse(count=len(users), users=users)
