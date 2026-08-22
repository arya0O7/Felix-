"""Evidence REST API Endpoints.

Exposes endpoints for latest evidence, active items, composite scores, and history:
  - GET /evidence/latest
  - GET /evidence/active
  - GET /evidence/composite
  - GET /evidence/history
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.evidence.repository import EvidenceRepository
from app.evidence.service import EvidenceService
from app.shared.contracts.evidence import EvidenceItem, EvidenceResponse

logger = logging.getLogger(__name__)

router = APIRouter()

_evidence_service: EvidenceService | None = None


def get_evidence_service() -> EvidenceService:
    """Dependency provider for EvidenceService."""
    global _evidence_service
    if _evidence_service is None:
        _evidence_service = EvidenceService()
    return _evidence_service


def set_evidence_service(service: EvidenceService) -> None:
    """Inject an EvidenceService instance."""
    global _evidence_service
    _evidence_service = service


@router.get(
    "/snapshot/{symbol}",
    response_model=EvidenceResponse,
    tags=["evidence"],
)
@router.get(
    "/latest",
    response_model=EvidenceResponse,
    tags=["evidence"],
)
async def get_latest_evidence(
    symbol: str = "XAUUSD",
    timeframe: str = Query("M15", description="Candle timeframe"),
    service: EvidenceService | None = Depends(get_evidence_service),
    db: AsyncSession = Depends(get_db),
) -> EvidenceResponse:
    """Get latest complete EvidenceResponse including composite scores."""
    if not isinstance(service, EvidenceService):
        service = get_evidence_service()
    return await service.get_latest_evidence_async(symbol, timeframe, db)


@router.get(
    "/active",
    response_model=list[EvidenceItem],
    tags=["evidence"],
)
async def get_active_evidence(
    symbol: str = Query(..., description="Trading symbol"),
    timeframe: str = Query("M15", description="Timeframe"),
    service: EvidenceService = Depends(get_evidence_service),
    db: AsyncSession = Depends(get_db),
) -> list[EvidenceItem]:
    """Get list of active evidence items."""
    res = await service.get_latest_evidence_async(symbol, timeframe, db)
    return res.active_evidence


@router.get(
    "/composite",
    tags=["evidence"],
)
async def get_composite_evidence(
    symbol: str = Query(..., description="Trading symbol"),
    timeframe: str = Query("M15", description="Timeframe"),
    service: EvidenceService = Depends(get_evidence_service),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Get composite evidence directional scores (bullish, bearish, neutral)."""
    res = await service.get_latest_evidence_async(symbol, timeframe, db)
    return res.composite.model_dump(mode="json")


@router.get(
    "/history",
    tags=["evidence"],
)
async def get_evidence_history(
    symbol: str = Query(..., description="Trading symbol"),
    timeframe: str = Query("M15", description="Timeframe"),
    limit: int = Query(50, ge=1, le=500),
    db: AsyncSession = Depends(get_db),
) -> list[dict]:
    """Get historical active evidence items."""
    repo = EvidenceRepository(db)
    items = await repo.get_active_evidence(symbol, timeframe)
    return [item.model_dump(mode="json") for item in items[:limit]]


# Registered last, on purpose. Starlette resolves routes in registration order,
# so a "/{symbol}" route declared above would shadow every literal sub-path in
# this module — /active, /composite and /history would all be served as
# get_latest_evidence(symbol="active").
router.add_api_route(
    "/{symbol}",
    get_latest_evidence,
    methods=["GET"],
    response_model=EvidenceResponse,
    tags=["evidence"],
)
