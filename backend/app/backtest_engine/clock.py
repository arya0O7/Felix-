"""Simulation Clock and Anti-Look-Ahead Guards for Hermes X Backtesting Engine."""

from datetime import datetime, timezone
from typing import Protocol


class LookAheadViolationError(Exception):
    """Raised whenever a query or decision attempts to access future state (timestamp > clock.now)."""

    pass


class ReadOnlyClock(Protocol):
    """Read-only clock interface exposed to strategies, indicators, and external components."""

    @property
    def now(self) -> datetime:
        """Current simulation timestamp (UTC-aware)."""
        ...


class SimulationClock:
    """Internal mutable clock owned exclusively by BacktestEngine orchestrator."""

    def __init__(self, start_time: datetime) -> None:
        if start_time.tzinfo is None or start_time.tzinfo.utcoffset(start_time) != timezone.utc.utcoffset(start_time):
            raise ValueError("SimulationClock start_time must be UTC-aware datetime")
        self._current_time: datetime = start_time

    @property
    def now(self) -> datetime:
        """Get current UTC simulation timestamp."""
        return self._current_time

    def advance_to(self, new_time: datetime) -> None:
        """Advance simulation clock to a future UTC timestamp.

        Raises:
            ValueError: If new_time is naive or earlier than current simulation time.
        """
        if new_time.tzinfo is None or new_time.tzinfo.utcoffset(new_time) != timezone.utc.utcoffset(new_time):
            raise ValueError("new_time must be UTC-aware datetime")
        if new_time < self._current_time:
            raise ValueError(f"Clock cannot move backward: {new_time} < {self._current_time}")
        self._current_time = new_time
