"""Unit tests for SimulationClock and UTC enforcement."""

from datetime import datetime, timedelta, timezone
import pytest
from app.backtest_engine.clock import SimulationClock, LookAheadViolationError


def test_clock_init_utc_required():
    """Verify SimulationClock requires UTC-aware datetime."""
    now_utc = datetime.now(timezone.utc)
    clock = SimulationClock(now_utc)
    assert clock.now == now_utc

    naive_dt = datetime.now()
    with pytest.raises(ValueError, match="UTC-aware"):
        SimulationClock(naive_dt)


def test_clock_advance_to():
    """Verify advancing clock forward work and backward throws ValueError."""
    t0 = datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)
    t1 = t0 + timedelta(hours=1)
    clock = SimulationClock(t0)

    clock.advance_to(t1)
    assert clock.now == t1

    # Attempt backward move
    with pytest.raises(ValueError, match="cannot move backward"):
        clock.advance_to(t0)

    # Attempt naive move
    with pytest.raises(ValueError, match="UTC-aware"):
        clock.advance_to(datetime.now())
