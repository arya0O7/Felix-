"""Market Intelligence REST API Endpoints (Phase 19)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query

from app.market_intelligence.connectors.economic_calendar import (
    EconomicCalendarConnector,
)
from app.market_intelligence.service import MarketIntelligenceService

router = APIRouter()

# Global service instance
_service: MarketIntelligenceService | None = None


def set_market_intelligence_service(svc: MarketIntelligenceService) -> None:
    global _service
    _service = svc


def _get_service() -> MarketIntelligenceService:
    if _service is None:
        raise HTTPException(503, "Market Intelligence service not initialized")
    return _service


@router.get("/events", response_model=list[dict])
async def list_events(
    currency: str | None = Query(None, description="Filter by currency code"),
    impact: str | None = Query(None, description="Filter by impact level"),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    svc: MarketIntelligenceService = Depends(_get_service),
) -> list[dict]:
    """List economic calendar events with optional filters."""
    try:
        from_date = None
        return await svc.get_economic_events(
            limit=limit, offset=offset,
            currency=currency, impact=impact,
            from_date=from_date,
        )
    except Exception as e:
        raise HTTPException(500, f"Failed to fetch events: {e}") from e


@router.get("/calendar", response_model=list[dict])
async def get_calendar(
    svc: MarketIntelligenceService = Depends(_get_service),
) -> list[dict]:
    """Get upcoming high-impact economic calendar events."""
    try:
        return await svc.get_upcoming_high_impact(limit=50)
    except Exception as e:
        raise HTTPException(500, f"Failed to fetch calendar: {e}") from e


@router.get("/market-status", response_model=list[dict])
async def get_market_status(
    exchange: str | None = Query(None, description="Filter by exchange"),
    svc: MarketIntelligenceService = Depends(_get_service),
) -> list[dict]:
    """Get current market status for exchanges."""
    try:
        return await svc.get_market_status(exchange=exchange)
    except Exception as e:
        raise HTTPException(500, f"Failed to fetch market status: {e}") from e


@router.get("/sources", response_model=list[dict])
async def list_sources(
    svc: MarketIntelligenceService = Depends(_get_service),
) -> list[dict]:
    """List all registered intelligence sources."""
    try:
        return await svc.get_sources()
    except Exception as e:
        raise HTTPException(500, f"Failed to fetch sources: {e}") from e


@router.get("/health", response_model=list[dict])
async def get_health(
    svc: MarketIntelligenceService = Depends(_get_service),
) -> list[dict]:
    """Get health status of all intelligence connectors."""
    try:
        return await svc.get_health()
    except Exception as e:
        raise HTTPException(500, f"Failed to fetch health: {e}") from e


@router.post("/fetch/{source_id}", response_model=dict)
async def fetch_source(
    source_id: str,
    svc: MarketIntelligenceService = Depends(_get_service),
) -> dict:
    """Trigger a fetch from a specific intelligence source."""
    try:
        count = await svc.fetch_source(source_id)
        return {"source_id": source_id, "records_fetched": count, "status": "ok"}
    except ValueError as e:
        raise HTTPException(404, str(e)) from e
    except Exception as e:
        raise HTTPException(500, f"Fetch failed: {e}") from e


@router.post("/fetch-all", response_model=dict)
async def fetch_all(
    svc: MarketIntelligenceService = Depends(_get_service),
) -> dict:
    """Trigger fetch from all intelligence sources."""
    try:
        results = await svc.fetch_all()
        return {"results": results, "status": "ok"}
    except Exception as e:
        raise HTTPException(500, f"Fetch all failed: {e}") from e


@router.get("/stats", response_model=dict)
async def get_stats(
    svc: MarketIntelligenceService = Depends(_get_service),
) -> dict:
    """Get market intelligence statistics."""
    try:
        return await svc.get_stats()
    except Exception as e:
        raise HTTPException(500, f"Failed to fetch stats: {e}") from e


@router.get("/volatility", response_model=list[dict])
async def get_volatility(
    symbol: str | None = Query(None, description="Filter by symbol like VIX"),
    limit: int = Query(100, ge=1, le=500),
    svc: MarketIntelligenceService = Depends(_get_service),
) -> list[dict]:
    """Get volatility index data."""
    try:
        return await svc.get_volatility(symbol=symbol, limit=limit)
    except Exception as e:
        raise HTTPException(500, f"Failed to fetch volatility: {e}") from e


@router.post("/sources/register", response_model=dict)
async def register_source(
    source_id: str, name: str, source_type: str,
    svc: MarketIntelligenceService = Depends(_get_service),
) -> dict:
    """Register a new intelligence source."""
    try:
        connector = EconomicCalendarConnector(source_id=source_id, name=name)
        await svc.register_connector(connector)
        return {"source_id": source_id, "status": "registered", "name": name}
    except Exception as e:
        raise HTTPException(500, f"Failed to register source: {e}") from e
