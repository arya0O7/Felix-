"""Phase 11 Digital Twin Engine REST API Endpoints.

Exposes endpoints for running stress simulations and inspecting twin reports:
  - GET /digital-twin/latest
  - GET /digital-twin/history
  - POST /digital-twin/run
  - GET /digital-twin/report/{id}
"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.shared.contracts.digital_twin import (
    DigitalTwinRunConfig,
    TwinReport,
    TwinReportListResponse,
    TwinReportResponse,
)
from app.shared.contracts.strategy import PositionSizingConfig, StrategyItem
from app.digital_twin.service import DigitalTwinService

logger = logging.getLogger(__name__)

router = APIRouter()

_digital_twin_service: DigitalTwinService | None = None


def get_digital_twin_service() -> DigitalTwinService:
    """Dependency provider for DigitalTwinService."""
    global _digital_twin_service
    if _digital_twin_service is None:
        from app.events.bus import event_bus
        _digital_twin_service = DigitalTwinService(event_bus=event_bus)
    return _digital_twin_service


def set_digital_twin_service(service: DigitalTwinService) -> None:
    """Inject singleton DigitalTwinService instance."""
    global _digital_twin_service
    _digital_twin_service = service


class RunTwinSimulationRequest(BaseModel):
    """Request contract for manually running a Digital Twin simulation."""

    strategy: StrategyItem
    config: DigitalTwinRunConfig | None = Field(default=None, description="Optional simulation configuration")


@router.get(
    "/latest",
    response_model=TwinReportResponse,
    tags=["digital-twin"],
)
async def get_latest_twin_report(
    strategy_id: str | None = Query(None, description="Optional filter by strategy ID"),
    service: DigitalTwinService = Depends(get_digital_twin_service),
    db: AsyncSession = Depends(get_db),
) -> TwinReportResponse:
    """Get the most recent Digital Twin simulation report."""
    service.set_session(db)
    report = await service.get_latest_report(strategy_id=strategy_id)
    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No Digital Twin simulation report found.",
        )
    return TwinReportResponse(report=report)


@router.get(
    "/history",
    response_model=TwinReportListResponse,
    tags=["digital-twin"],
)
async def list_twin_reports_history(
    strategy_id: str | None = Query(None, description="Filter by strategy ID"),
    recommendation: str | None = Query(None, description="Filter by recommendation (PASS, WARN, FAIL)"),
    limit: int = Query(100, ge=1, le=1000),
    service: DigitalTwinService = Depends(get_digital_twin_service),
    db: AsyncSession = Depends(get_db),
) -> TwinReportListResponse:
    """List historical Digital Twin simulation reports."""
    service.set_session(db)
    reports = await service.list_reports(
        strategy_id=strategy_id,
        recommendation=recommendation,
        limit=limit,
    )
    return TwinReportListResponse(count=len(reports), reports=reports)


@router.post(
    "/run",
    response_model=TwinReportResponse,
    tags=["digital-twin"],
)
async def run_twin_simulation(
    request: RunTwinSimulationRequest,
    service: DigitalTwinService = Depends(get_digital_twin_service),
    db: AsyncSession = Depends(get_db),
) -> TwinReportResponse:
    """Run batch stress simulations and generate a Digital Twin report for a strategy."""
    service.set_session(db)
    report = await service.run_twin_simulation_for_strategy(
        strategy=request.strategy,
        config=request.config,
    )
    return TwinReportResponse(report=report)


@router.get(
    "/report/{report_id}",
    response_model=TwinReportResponse,
    tags=["digital-twin"],
)
async def get_twin_report_by_id(
    report_id: str,
    service: DigitalTwinService = Depends(get_digital_twin_service),
    db: AsyncSession = Depends(get_db),
) -> TwinReportResponse:
    """Fetch a specific Digital Twin report by ID."""
    service.set_session(db)
    report = await service.get_report(report_id=report_id)
    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Digital Twin report with ID '{report_id}' not found.",
        )
    return TwinReportResponse(report=report)
