"""
Market calendar API routes.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from omnitrader.calendar.market_calendar import MarketCalendar, MarketEvent, EventType
from omnitrader.core.logging import get_logger

log = get_logger(__name__, component="calendar_routes")

router = APIRouter(prefix="/api/calendar", tags=["calendar"])

_calendar: Optional[MarketCalendar] = None


def init_calendar_routes(calendar: MarketCalendar):
    global _calendar
    _calendar = calendar


class AddEventRequest(BaseModel):
    name: str
    event_type: str = EventType.CUSTOM
    date: str  # ISO format
    description: str = ""
    ticker: str = ""
    impact: str = "medium"


class AddFomcRequest(BaseModel):
    dates: List[str]  # ISO format dates


class AddEarningsRequest(BaseModel):
    ticker: str
    date: str  # ISO format
    time: str = "after_close"


@router.get("/events")
def get_events(days: int = 30) -> Dict[str, Any]:
    """Get upcoming events for the next N days."""
    if _calendar is None:
        raise HTTPException(status_code=503, detail="Calendar not initialized")
    return {"events": _calendar.upcoming_events(days=days)}


@router.get("/events/today")
def get_today_events() -> Dict[str, Any]:
    """Get events for today."""
    if _calendar is None:
        raise HTTPException(status_code=503, detail="Calendar not initialized")
    now = datetime.now(timezone.utc)
    events = _calendar.events_on(now)
    return {"date": now.date().isoformat(), "events": [e.to_dict() for e in events]}


@router.get("/blackout")
def check_blackout() -> Dict[str, Any]:
    """Check if we are currently in a blackout window."""
    if _calendar is None:
        raise HTTPException(status_code=503, detail="Calendar not initialized")
    return _calendar.is_blackout()


@router.get("/is-open")
def is_market_open() -> Dict[str, Any]:
    """Check if the US market is open today."""
    if _calendar is None:
        raise HTTPException(status_code=503, detail="Calendar not initialized")
    now = datetime.now(timezone.utc)
    return {"open": _calendar.is_market_open(now), "date": now.date().isoformat()}


@router.post("/events")
def add_event(request: AddEventRequest) -> Dict[str, Any]:
    """Add a custom event to the calendar."""
    if _calendar is None:
        raise HTTPException(status_code=503, detail="Calendar not initialized")
    try:
        event = MarketEvent(
            name=request.name,
            event_type=request.event_type,
            date=datetime.fromisoformat(request.date),
            description=request.description,
            ticker=request.ticker,
            impact=request.impact,
        )
        _calendar.add_event(event)
        return {"added": event.to_dict()}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/fomc")
def add_fomc_dates(request: AddFomcRequest) -> Dict[str, Any]:
    """Add FOMC meeting dates."""
    if _calendar is None:
        raise HTTPException(status_code=503, detail="Calendar not initialized")
    try:
        dates = [datetime.fromisoformat(d) for d in request.dates]
        _calendar.add_fomc_dates(dates)
        return {"added": len(dates), "dates": [d.isoformat() for d in dates]}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/earnings")
def add_earnings(request: AddEarningsRequest) -> Dict[str, Any]:
    """Add an earnings date for a ticker."""
    if _calendar is None:
        raise HTTPException(status_code=503, detail="Calendar not initialized")
    try:
        date = datetime.fromisoformat(request.date)
        _calendar.add_earnings(request.ticker, date, request.time)
        return {"added": True, "ticker": request.ticker, "date": date.isoformat()}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
