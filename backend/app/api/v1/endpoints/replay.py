"""Simulation & Replay Platform REST API Endpoints.

Exposes endpoints for controlling playback, importing datasets, querying metrics,
journal audit logs, and managing snapshots:
  - GET /replay/status
  - POST /replay/start
  - POST /replay/pause
  - POST /replay/resume
  - POST /replay/stop
  - POST /replay/seek
  - POST /replay/speed
  - POST /replay/step
  - GET /replay/metrics
  - GET /replay/journal
  - GET /replay/snapshots
  - POST /replay/snapshots
  - POST /replay/datasets/import
  - GET /replay/datasets
"""

from __future__ import annotations

import logging
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.replay.service import ReplayService
from app.shared.contracts.replay import (
    DatasetImportRequest,
    DatasetMetadata,
    ReplayMetrics,
    ReplaySnapshot,
    ReplaySpeed,
    ReplayStartRequest,
    ReplayState,
    SimulationJournalEntry,
)

logger = logging.getLogger(__name__)

router = APIRouter()

_replay_service: ReplayService | None = None


def get_replay_service() -> ReplayService:
    """Dependency provider for ReplayService."""
    global _replay_service
    if _replay_service is None:
        from app.events.bus import event_bus
        _replay_service = ReplayService(event_bus=event_bus)
    return _replay_service


def set_replay_service(service: ReplayService) -> None:
    """Inject singleton ReplayService instance."""
    global _replay_service
    _replay_service = service


@router.get(
    "/status",
    response_model=ReplayState,
    tags=["replay"],
)
async def get_replay_status(
    service: ReplayService = Depends(get_replay_service),
) -> ReplayState:
    """Get current status and operational state of the Replay Engine."""
    return await service.get_status()


@router.post(
    "/start",
    response_model=ReplayState,
    tags=["replay"],
)
async def start_replay(
    request: ReplayStartRequest,
    service: ReplayService = Depends(get_replay_service),
    db: AsyncSession = Depends(get_db),
) -> ReplayState:
    """Start historical simulation replay run."""
    service.set_session(db)
    try:
        return await service.start_replay(request)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e


@router.post(
    "/pause",
    response_model=ReplayState,
    tags=["replay"],
)
async def pause_replay(
    service: ReplayService = Depends(get_replay_service),
) -> ReplayState:
    """Pause replay playback."""
    return await service.pause_replay()


@router.post(
    "/resume",
    response_model=ReplayState,
    tags=["replay"],
)
async def resume_replay(
    service: ReplayService = Depends(get_replay_service),
) -> ReplayState:
    """Resume replay playback."""
    return await service.resume_replay()


@router.post(
    "/stop",
    response_model=ReplayState,
    tags=["replay"],
)
async def stop_replay(
    service: ReplayService = Depends(get_replay_service),
) -> ReplayState:
    """Stop replay playback."""
    return await service.stop_replay()


@router.post(
    "/seek",
    response_model=ReplayState,
    tags=["replay"],
)
async def seek_replay(
    timestamp: datetime = Query(..., description="Target ISO timestamp to seek"),
    service: ReplayService = Depends(get_replay_service),
) -> ReplayState:
    """Seek to a specific timestamp in dataset."""
    try:
        return await service.seek_replay(timestamp)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e


@router.post(
    "/speed",
    response_model=ReplayState,
    tags=["replay"],
)
async def set_replay_speed(
    speed: ReplaySpeed = Query(..., description="Playback speed multiplier"),
    service: ReplayService = Depends(get_replay_service),
) -> ReplayState:
    """Set playback speed multiplier."""
    return await service.set_speed(speed)


@router.post(
    "/step",
    response_model=ReplayState,
    tags=["replay"],
)
async def step_replay(
    service: ReplayService = Depends(get_replay_service),
) -> ReplayState:
    """Execute exactly one candle step."""
    return await service.step_replay()


@router.get(
    "/metrics",
    response_model=ReplayMetrics,
    tags=["replay"],
)
async def get_replay_metrics(
    service: ReplayService = Depends(get_replay_service),
) -> ReplayMetrics:
    """Get aggregated metrics for current/latest simulation run."""
    return service.get_metrics()


@router.get(
    "/journal",
    response_model=list[SimulationJournalEntry],
    tags=["replay"],
)
async def get_replay_journal(
    replay_id: str | None = Query(None, description="Optional replay ID filter"),
    limit: int = Query(200, ge=1, le=1000),
    service: ReplayService = Depends(get_replay_service),
    db: AsyncSession = Depends(get_db),
) -> list[SimulationJournalEntry]:
    """Get simulation audit log entries."""
    service.set_session(db)
    return await service.get_journal_entries(replay_id=replay_id, limit=limit)


@router.get(
    "/snapshots",
    response_model=list[ReplaySnapshot],
    tags=["replay"],
)
async def list_replay_snapshots(
    replay_id: str | None = Query(None, description="Optional replay ID filter"),
    service: ReplayService = Depends(get_replay_service),
    db: AsyncSession = Depends(get_db),
) -> list[ReplaySnapshot]:
    """List snapshots for a replay session."""
    service.set_session(db)
    return await service.list_snapshots(replay_id)


@router.post(
    "/snapshots",
    response_model=ReplaySnapshot,
    tags=["replay"],
)
async def create_replay_snapshot(
    reason: str = Query("manual", description="Snapshot trigger reason"),
    service: ReplayService = Depends(get_replay_service),
    db: AsyncSession = Depends(get_db),
) -> ReplaySnapshot:
    """Create a manual checkpoint snapshot at the current replay point."""
    service.set_session(db)
    try:
        return await service.create_snapshot(trigger_reason=reason)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e


@router.post(
    "/datasets/import",
    response_model=DatasetMetadata,
    tags=["replay"],
)
async def import_dataset(
    request: DatasetImportRequest,
    service: ReplayService = Depends(get_replay_service),
    db: AsyncSession = Depends(get_db),
) -> DatasetMetadata:
    """Import a historical dataset from CSV or candle array."""
    service.set_session(db)
    try:
        return await service.import_dataset(request)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e


@router.get(
    "/datasets",
    response_model=list[DatasetMetadata],
    tags=["replay"],
)
async def list_datasets(
    service: ReplayService = Depends(get_replay_service),
    db: AsyncSession = Depends(get_db),
) -> list[DatasetMetadata]:
    """List all available datasets for replay."""
    service.set_session(db)
    return await service.list_datasets()
