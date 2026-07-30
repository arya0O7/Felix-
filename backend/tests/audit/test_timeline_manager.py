"""Tests for TimelineManager."""

import pytest

from app.audit.timeline_manager import TimelineManager


def test_timeline_manager_recording():
    mgr = TimelineManager()

    event1 = mgr.record_event(engine="MarketData", event_type="candle.closed", duration_ms=5.0)
    event2 = mgr.record_event(engine="RiskCommittee", event_type="risk.trade_approved", duration_ms=15.0)

    assert event1.engine == "MarketData"
    assert event2.engine == "RiskCommittee"

    timeline = mgr.get_timeline()
    assert len(timeline) == 2
