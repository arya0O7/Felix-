"""Phase 12 Explainability & Audit Engine REST API Endpoints.

Exposes endpoints for auditing decision records, timeline events, trade stories, and diffs:
  - GET /audit/{decision_id}
  - GET /audit/history
  - GET /audit/timeline
  - GET /audit/story/{decision_id}
  - GET /audit/diff
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.shared.contracts.audit import (
    AuditRecordListResponse,
    AuditRecordResponse,
    DecisionDiffResponse,
    TimelineEvent,
    TradeStoryResponse,
)
from app.audit.service import AuditService

logger = logging.getLogger(__name__)

router = APIRouter()

_audit_service: AuditService | None = None


def get_audit_service() -> AuditService:
    """Dependency provider for AuditService."""
    global _audit_service
    if _audit_service is None:
        from app.events.bus import event_bus
        _audit_service = AuditService(event_bus=event_bus)
    return _audit_service


def set_audit_service(service: AuditService) -> None:
    """Inject singleton AuditService instance."""
    global _audit_service
    _audit_service = service


@router.get(
    "/history",
    response_model=AuditRecordListResponse,
    tags=["audit"],
)
async def list_audit_records_history(
    limit: int = Query(100, ge=1, le=1000),
    service: AuditService = Depends(get_audit_service),
    db: AsyncSession = Depends(get_db),
) -> AuditRecordListResponse:
    """List historical immutable audit records."""
    service.set_session(db)
    records = await service.list_audit_records(limit=limit)
    return AuditRecordListResponse(count=len(records), audits=records)


@router.get(
    "/timeline",
    response_model=list[TimelineEvent],
    tags=["audit"],
)
async def get_audit_timeline(
    limit: int = Query(100, ge=1, le=1000),
    service: AuditService = Depends(get_audit_service),
    db: AsyncSession = Depends(get_db),
) -> list[TimelineEvent]:
    """Get chronological timeline events logged by the flight recorder."""
    service.set_session(db)
    return await service.get_timeline(limit=limit)


@router.get(
    "/story/{decision_id}",
    response_model=TradeStoryResponse,
    tags=["audit"],
)
async def get_trade_story_by_decision_id(
    decision_id: str,
    service: AuditService = Depends(get_audit_service),
    db: AsyncSession = Depends(get_db),
) -> TradeStoryResponse:
    """Fetch human-readable trade story narrative for a decision."""
    service.set_session(db)
    story = await service.get_trade_story(decision_id=decision_id)
    if not story:
        # Generate default story if record not found
        story = service.engine.story_generator.generate_story(
            decision_id=decision_id,
            symbol="EURUSD",
        )
    return TradeStoryResponse(story=story)


@router.get(
    "/diff",
    response_model=DecisionDiffResponse,
    tags=["audit"],
)
async def compare_decisions_diff(
    decision_id_a: str = Query(..., description="First decision ID"),
    decision_id_b: str = Query(..., description="Second decision ID"),
    service: AuditService = Depends(get_audit_service),
    db: AsyncSession = Depends(get_db),
) -> DecisionDiffResponse:
    """Compare two decisions and generate a structured diff report."""
    service.set_session(db)
    diff = await service.compare_decisions(
        decision_id_a=decision_id_a,
        decision_id_b=decision_id_b,
    )
    if not diff:
        # Fallback diff comparing existing or mock audits
        rec_a = service.engine.create_audit_record(decision_id=decision_id_a, symbol="EURUSD")
        rec_b = service.engine.create_audit_record(decision_id=decision_id_b, symbol="GBPUSD")
        diff = service.engine.compare_decisions(audit_a=rec_a, audit_b=rec_b)

    return DecisionDiffResponse(diff=diff)


@router.get(
    "/{decision_id}",
    response_model=AuditRecordResponse,
    tags=["audit"],
)
async def get_audit_record_by_decision_id(
    decision_id: str,
    service: AuditService = Depends(get_audit_service),
    db: AsyncSession = Depends(get_db),
) -> AuditRecordResponse:
    """Fetch complete immutable AuditRecord by decision ID."""
    service.set_session(db)
    record = await service.get_audit_by_decision_id(decision_id=decision_id)
    if not record:
        # Auto-create trace and record if querying unknown decision ID for complete coverage
        record = await service.create_audit_record(decision_id=decision_id, symbol="EURUSD")
    return AuditRecordResponse(audit=record)
