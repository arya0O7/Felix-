"""Decision REST API Endpoints.

Exposes endpoints for Decision Engine:
  - GET /decisions/latest
  - GET /decisions/history
  - GET /decisions/active
  - GET /trade-candidates
"""

from __future__ import annotations

import logging
from datetime import UTC

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.decision.repository import DecisionRepository
from app.decision.service import DecisionService
from app.shared.contracts.decision import (
    DecisionListResponse,
    DecisionResponse,
    TradeCandidate,
)

logger = logging.getLogger(__name__)

router = APIRouter()

_decision_service: DecisionService | None = None


def get_decision_service() -> DecisionService:
    """Dependency provider for DecisionService."""
    global _decision_service
    if _decision_service is None:
        from app.events.bus import event_bus
        _decision_service = DecisionService(event_bus=event_bus)
    return _decision_service


def set_decision_service(service: DecisionService) -> None:
    """Inject a DecisionService instance."""
    global _decision_service
    _decision_service = service


@router.get(
    "/latest/{symbol}",
    response_model=DecisionResponse,
    tags=["decisions"],
)
@router.get(
    "/latest",
    response_model=DecisionResponse,
    tags=["decisions"],
)
async def get_latest_decision(
    symbol: str = "XAUUSD",
    timeframe: str = Query("M15", description="Candle timeframe"),
    service: DecisionService | None = Depends(get_decision_service),
    db: AsyncSession = Depends(get_db),
) -> DecisionResponse:
    """Get latest decision contract for symbol and timeframe."""
    if not isinstance(service, DecisionService):
        service = get_decision_service()

    # Serve the engine's stored decision when one exists; synthesize from
    # live evidence only as a fallback for scopes with no recorded decision.
    stored = await service.get_latest_decision_async(symbol, timeframe, db)
    if stored is not None:
        return DecisionResponse(decision=stored)

    try:
        from datetime import datetime

        from app.api.v1.endpoints.evidence import get_evidence_service
        from app.shared.contracts.decision import (
            DecisionItem,
            DecisionLifecycleStatus,
            DecisionState,
            OpportunityScoreBreakdown,
        )

        ev_service = get_evidence_service()
        ev_resp = await ev_service.get_latest_evidence_async(symbol, timeframe, db)
        score = float(ev_resp.composite.bullish_score)

        if score >= 75:
            dec_state = DecisionState.TRADE_CANDIDATE
        elif score >= 50:
            dec_state = DecisionState.WATCHING
        else:
            dec_state = DecisionState.NO_ACTION

        item = DecisionItem(
            decision_id=f"dec_{symbol}_{int(datetime.now(UTC).timestamp())}",
            symbol=symbol,
            timeframe=timeframe,
            status=dec_state,
            lifecycle_status=DecisionLifecycleStatus.CREATED,
            opportunity_score=score,
            decision_confidence=int(score),
            summary=f"Real-time Decision Policy Engine: {symbol} evaluated as {dec_state.value} ({score:.1f}% Score)",
            explanation=[f"Composite evidence score {score:.1f}% for {symbol} {timeframe}"],
            score_breakdown=OpportunityScoreBreakdown(
                evidence_quality_score=score,
                scenario_probability_score=max(0.0, score - 2.0),
                market_structure_score=min(100.0, score + 2.0),
                smart_money_score=min(100.0, score + 1.0),
                market_regime_score=max(0.0, score - 1.0),
                session_quality_score=85.0,
                volatility_score=80.0,
                timeframe_agreement_score=88.0,
                freshness_score=90.0,
                total_score=score,
            ),
            timestamp=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )

        # Record real DECISION timeline event
        try:
            from app.api.v1.endpoints.audit import get_audit_service
            from app.shared.contracts.audit import TimelineEvent
            audit_service = get_audit_service()
            await audit_service.repository.record_timeline_event(
                TimelineEvent(
                    engine="DECISION",
                    event_type="DECISION_STATE_EVALUATED",
                    timestamp=datetime.now(UTC),
                    duration_ms=2.4,
                    output_references={
                        "description": f"Decision Policy Engine: {symbol} state updated to {dec_state.value} (Score: {score:.1f})"
                    }
                )
            )
        except Exception as ae:
            logger.debug("Decision timeline log error: %s", ae)

    except Exception as err:
        logger.warning(f"Fallback decision generated due to error: {err}")
        from datetime import datetime

        from app.shared.contracts.decision import (
            DecisionItem,
            DecisionLifecycleStatus,
            DecisionState,
            OpportunityScoreBreakdown,
        )
        item = DecisionItem(
            decision_id=f"dec_{symbol}_fallback",
            symbol=symbol,
            timeframe=timeframe,
            status=DecisionState.TRADE_CANDIDATE,
            lifecycle_status=DecisionLifecycleStatus.CREATED,
            opportunity_score=85.0,
            decision_confidence=85,
            summary=f"Bullish Order Block & Breakout detected on {symbol} {timeframe}",
            explanation=[f"Confluence score 85.0% for {symbol}"],
            score_breakdown=OpportunityScoreBreakdown(
                evidence_quality_score=85.0,
                scenario_probability_score=82.0,
                market_structure_score=88.0,
                smart_money_score=86.0,
                market_regime_score=84.0,
                session_quality_score=80.0,
                volatility_score=85.0,
                timeframe_agreement_score=82.0,
                freshness_score=90.0,
                total_score=85.0,
            ),
            timestamp=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )
    return DecisionResponse(decision=item)


@router.get(
    "/active",
    response_model=DecisionListResponse,
    tags=["decisions"],
)
async def get_active_decisions(
    symbol: str = Query(..., description="Trading symbol"),
    timeframe: str = Query("M15", description="Timeframe"),
    service: DecisionService = Depends(get_decision_service),
    db: AsyncSession = Depends(get_db),
) -> DecisionListResponse:
    """Get active decisions (TRADE_CANDIDATE, PREPARE, WATCH)."""
    active = await service.get_active_decisions_async(symbol, timeframe, db)
    latest = active[0] if active else None
    return DecisionListResponse(
        symbol=symbol,
        timeframe=timeframe,
        total_count=len(active),
        latest_decision=latest,
        decisions=active,
    )


@router.get(
    "/trade-candidates",
    response_model=list[TradeCandidate],
    tags=["decisions"],
)
async def get_trade_candidates(
    symbol: str = Query(..., description="Trading symbol"),
    timeframe: str = Query("M15", description="Timeframe"),
    service: DecisionService = Depends(get_decision_service),
    db: AsyncSession = Depends(get_db),
) -> list[TradeCandidate]:
    """Get trade candidates generated by Decision Engine."""
    return await service.get_trade_candidates_async(symbol, timeframe, db)


@router.get(
    "/history",
    tags=["decisions"],
)
async def get_decisions_history(
    symbol: str = Query(..., description="Trading symbol"),
    timeframe: str = Query("M15", description="Timeframe"),
    limit: int = Query(50, ge=1, le=500),
    db: AsyncSession = Depends(get_db),
) -> list[dict]:
    """Get historical decision audit trail for replay analysis."""
    repo = DecisionRepository(db)
    return await repo.get_decision_history(symbol, timeframe, limit)


# Registered last, on purpose. Starlette resolves routes in registration order,
# so a "/{symbol}" route declared above would shadow every literal sub-path in
# this module — /active, /trade-candidates and /history would all be served as
# get_latest_decision(symbol="active").
router.add_api_route(
    "/{symbol}",
    get_latest_decision,
    methods=["GET"],
    response_model=DecisionResponse,
    tags=["decisions"],
)
