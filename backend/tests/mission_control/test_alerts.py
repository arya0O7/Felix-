"""Unit tests for AlertCenter."""

import pytest

from app.shared.contracts.mission_control import AlertSeverity
from app.mission_control.alerts import AlertCenter


def test_alert_raising_and_acknowledgement():
    ac = AlertCenter()

    alert = ac.raise_alert(
        severity=AlertSeverity.CRITICAL,
        title="Broker Disconnected",
        message="MT5 connection lost",
        engine="ExecutionEngine",
    )

    assert alert.acknowledged is False
    assert alert.severity == AlertSeverity.CRITICAL

    unacked = ac.list_alerts(acknowledged=False)
    assert len(unacked) >= 1

    acked_alert = ac.acknowledge_alert(alert.alert_id, operator_name="admin")
    assert acked_alert.acknowledged is True
    assert acked_alert.acknowledged_by == "admin"
