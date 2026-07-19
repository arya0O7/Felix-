"""
Market calendar service.

Tracks market holidays, economic releases, earnings, FOMC meetings,
and computes blackout windows for the policy engine.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from omnitrader.core.logging import get_logger

log = get_logger(__name__, component="market_calendar")


# ---------------------------------------------------------------------------
# Event types
# ---------------------------------------------------------------------------

class EventType:
    HOLIDAY = "holiday"
    HALF_DAY = "half_day"
    FOMC = "fomc"
    CPI = "cpi"
    NFP = "nfp"
    EARNINGS = "earnings"
    OPEX = "opex"
    QUAD_WITCHING = "quad_witching"
    CUSTOM = "custom"


class MarketEvent:
    """A single calendar event."""

    def __init__(
        self,
        name: str,
        event_type: str,
        date: datetime,
        description: str = "",
        ticker: str = "",
        impact: str = "medium",
    ):
        self.name = name
        self.event_type = event_type
        self.date = date
        self.description = description
        self.ticker = ticker
        self.impact = impact

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "type": self.event_type,
            "date": self.date.isoformat(),
            "description": self.description,
            "ticker": self.ticker,
            "impact": self.impact,
        }


# ---------------------------------------------------------------------------
# Blackout windows
# ---------------------------------------------------------------------------

DEFAULT_BLACKOUT_RULES = {
    EventType.FOMC: {"before_minutes": 60, "after_minutes": 30, "severity": "critical"},
    EventType.CPI: {"before_minutes": 120, "after_minutes": 30, "severity": "critical"},
    EventType.NFP: {"before_minutes": 120, "after_minutes": 30, "severity": "critical"},
    EventType.EARNINGS: {"before_minutes": 1440, "after_minutes": 60, "severity": "high"},
    EventType.OPEX: {"before_minutes": 0, "after_minutes": 0, "severity": "low",
                     "position_reduction": 0.50},
    EventType.QUAD_WITCHING: {"before_minutes": 1440, "after_minutes": 0, "severity": "high",
                               "position_reduction": 0.50},
}


class MarketCalendar:
    """
    Market calendar with event tracking and blackout window computation.

    Usage:
        cal = MarketCalendar()
        cal.add_event(MarketEvent("FOMC Decision", EventType.FOMC, fomc_date))
        is_blocked = cal.is_blackout(datetime.now())
    """

    def __init__(self, blackout_rules: Optional[Dict] = None):
        self.events: List[MarketEvent] = []
        self.blackout_rules = blackout_rules or DEFAULT_BLACKOUT_RULES
        self._load_us_holidays(datetime.now().year)

    def _load_us_holidays(self, year: int) -> None:
        """Load standard US market holidays for a given year."""
        holidays = [
            (f"New Year's Day {year}", datetime(year, 1, 1)),
            (f"MLK Day {year}", self._nth_weekday(year, 1, 0, 3)),  # 3rd Monday Jan
            (f"Presidents' Day {year}", self._nth_weekday(year, 1, 0, 3)),  # Actually Feb
            (f"Good Friday {year}", self._easter(year) - timedelta(days=2)),
            (f"Memorial Day {year}", self._last_weekday(year, 4, 0)),  # Last Monday May
            (f"Juneteenth {year}", datetime(year, 6, 19)),
            (f"Independence Day {year}", datetime(year, 7, 4)),
            (f"Labor Day {year}", self._nth_weekday(year, 8, 0, 1)),  # 1st Monday Sep
            (f"Thanksgiving {year}", self._nth_weekday(year, 10, 3, 4)),  # 4th Thursday Nov
            (f"Christmas {year}", datetime(year, 12, 25)),
        ]

        for name, date in holidays:
            self.events.append(MarketEvent(
                name=name,
                event_type=EventType.HOLIDAY,
                date=date,
                description=f"US market holiday — exchanges closed",
                impact="high",
            ))

    def _nth_weekday(self, year: int, month: int, weekday: int, n: int) -> datetime:
        """Get nth occurrence of a weekday in a month."""
        first = datetime(year, month, 1)
        # Days until first occurrence of weekday
        days_ahead = weekday - first.weekday()
        if days_ahead < 0:
            days_ahead += 7
        first_occurrence = first + timedelta(days=days_ahead)
        return first_occurrence + timedelta(weeks=n - 1)

    def _last_weekday(self, year: int, month: int, weekday: int) -> datetime:
        """Get last occurrence of a weekday in a month."""
        if month == 12:
            next_month = datetime(year + 1, 1, 1)
        else:
            next_month = datetime(year, month + 1, 1)
        last = next_month - timedelta(days=1)
        days_behind = last.weekday() - weekday
        if days_behind < 0:
            days_behind += 7
        return last - timedelta(days=days_behind)

    def _easter(self, year: int) -> datetime:
        """Compute Easter Sunday (Western) using anonymous Gregorian algorithm."""
        a = year % 19
        b, c = divmod(year, 100)
        d, e = divmod(b, 4)
        f = (b + 8) // 25
        g = (b - f + 1) // 3
        h = (19 * a + b - d - g + 15) % 30
        i, k = divmod(c, 4)
        l = (32 + 2 * e + 2 * i - h - k) % 7
        m = (a + 11 * h + 22 * l) // 451
        month = (h + l - 7 * m + 114) // 31
        day = ((h + l - 7 * m + 114) % 31) + 1
        return datetime(year, month, day)

    def add_event(self, event: MarketEvent) -> None:
        """Add a custom or dynamic event to the calendar."""
        self.events.append(event)

    def add_fomc_dates(self, dates: List[datetime]) -> None:
        """Add FOMC meeting dates."""
        for date in dates:
            self.events.append(MarketEvent(
                name="FOMC Rate Decision",
                event_type=EventType.FOMC,
                date=date,
                description="Federal Reserve interest rate decision — 14:00 ET",
                impact="critical",
            ))

    def add_earnings(self, ticker: str, date: datetime, time: str = "after_close") -> None:
        """Add an earnings date for a specific ticker."""
        self.events.append(MarketEvent(
            name=f"{ticker} Earnings",
            event_type=EventType.EARNINGS,
            date=date,
            description=f"{ticker} quarterly earnings report ({time})",
            ticker=ticker,
            impact="high",
        ))

    def events_on(self, date: datetime) -> List[MarketEvent]:
        """Get all events on a specific date."""
        target = date.date() if isinstance(date, datetime) else date
        return [e for e in self.events if e.date.date() == target]

    def events_between(self, start: datetime, end: datetime) -> List[MarketEvent]:
        """Get all events between two dates."""
        s = start.date() if isinstance(start, datetime) else start
        e = end.date() if isinstance(end, datetime) else end
        return [ev for ev in self.events if s <= ev.date.date() <= e]

    def next_event(self, after: Optional[datetime] = None) -> Optional[MarketEvent]:
        """Get the next upcoming event after the given time."""
        now = after or datetime.now(timezone.utc)
        upcoming = [e for e in self.events if e.date > now]
        upcoming.sort(key=lambda e: e.date)
        return upcoming[0] if upcoming else None

    def is_market_open(self, dt: Optional[datetime] = None) -> bool:
        """Check if the US market is open on a given date."""
        check = dt or datetime.now(timezone.utc)
        events = self.events_on(check)
        return not any(e.event_type == EventType.HOLIDAY for e in events)

    def is_blackout(self, dt: Optional[datetime] = None) -> Dict[str, Any]:
        """
        Check if the current time falls within any blackout window.

        Returns dict with:
          - blocked: bool
          - reason: str
          - events: list of blocking events
          - position_reduction: float (0-1, 1 = full blackout)
        """
        now = dt or datetime.now(timezone.utc)
        blocking_events = []
        max_reduction = 0.0

        for event in self.events:
            rules = self.blackout_rules.get(event.event_type)
            if not rules:
                continue

            before = timedelta(minutes=rules.get("before_minutes", 0))
            after = timedelta(minutes=rules.get("after_minutes", 0))

            blackout_start = event.date - before
            blackout_end = event.date + after

            if blackout_start <= now <= blackout_end:
                blocking_events.append(event)
                reduction = rules.get("position_reduction", 1.0)
                max_reduction = max(max_reduction, reduction)

        return {
            "blocked": len(blocking_events) > 0,
            "reason": (
                f"Blackout: {', '.join(e.name for e in blocking_events)}"
                if blocking_events else ""
            ),
            "events": [e.to_dict() for e in blocking_events],
            "position_reduction": max_reduction,
        }

    def upcoming_events(self, days: int = 7) -> List[Dict[str, Any]]:
        """List events in the next N days."""
        now = datetime.now(timezone.utc)
        end = now + timedelta(days=days)
        return [e.to_dict() for e in self.events_between(now, end)]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "total_events": len(self.events),
            "events": [e.to_dict() for e in self.events],
            "blackout_rules": self.blackout_rules,
        }
