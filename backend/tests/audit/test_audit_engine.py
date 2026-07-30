"""Integration tests for AuditEngine."""

import pytest

from app.events.bus import EventBus
from app.audit.engine import AuditEngine


def test_audit_engine_create_record():
    bus = EventBus()
    engine = AuditEngine(event_bus=bus)

    record = engine.create_audit_record(
        decision_id="dec-audit-1",
        symbol="EURUSD",
        timeframe="M15",
        direction="Bullish",
        candidate_id="cand-1",
    )

    assert record is not None
    assert record.decision_id == "dec-audit-1"
    assert record.trace_complete is True
    assert record.reproducible is True
    assert record.engine_versions.structure == "2.1.0"
    assert record.configuration_version == "2026.07"
    assert len(record.decision_story) > 50
