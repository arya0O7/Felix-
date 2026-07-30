"""Integration tests for MissionControlEngine."""

import pytest

from app.events.bus import EventBus
from app.shared.contracts.mission_control import AlertSeverity
from app.mission_control.engine import MissionControlEngine


def test_mission_control_engine_flow():
    bus = EventBus()
    engine = MissionControlEngine(event_bus=bus)

    health = engine.get_health()
    assert health.status == "Healthy"

    alert = engine.raise_alert(AlertSeverity.WARNING, "High Latency", "Queue build-up", "MarketData")
    assert alert.acknowledged is False

    acked = engine.acknowledge_alert(alert.alert_id, operator_name="admin")
    assert acked.acknowledged is True

    dash = engine.get_dashboard()
    assert dash.system_status == "Healthy"

    report = engine.generate_report(report_type="Daily")
    assert report.report_type == "Daily"
