"""Tests for Virtual Clock."""

from datetime import datetime, timezone

from app.core import clock


def test_virtual_time_override():
    # Initial state — uses real system time or None
    assert clock.get_virtual_time() is None

    test_dt = datetime(2024, 6, 1, 12, 0, 0, tzinfo=timezone.utc)
    clock.set_virtual_time(test_dt)

    assert clock.get_virtual_time() == test_dt
    assert clock.now() == test_dt
    assert clock.utcnow() == test_dt

    # Reset
    clock.set_virtual_time(None)
    assert clock.get_virtual_time() is None
