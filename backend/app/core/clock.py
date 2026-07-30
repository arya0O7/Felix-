"""Centralized Virtual Clock Utility.

Allows switching between system time and simulated virtual time for determinism
in backtesting, historical replay, and scenario simulation.
"""

from __future__ import annotations

from datetime import datetime, timezone

_virtual_time: datetime | None = None


def set_virtual_time(dt: datetime | None) -> None:
    """Set the simulated virtual time. Set to None to resume system clock."""
    global _virtual_time
    _virtual_time = dt


def get_virtual_time() -> datetime | None:
    """Get the currently active virtual time, or None if system clock is active."""
    return _virtual_time


def now() -> datetime:
    """Get current timestamp (virtual simulated time or system UTC time)."""
    if _virtual_time is not None:
        return _virtual_time
    return datetime.now(timezone.utc)


def utcnow() -> datetime:
    """Get current timestamp (virtual simulated time or system UTC time)."""
    if _virtual_time is not None:
        return _virtual_time
    return datetime.now(timezone.utc)
