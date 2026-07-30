"""Tests for MissionControlRepository."""

import pytest

from app.shared.contracts.mission_control import AlertSeverity, SystemAlert
from app.mission_control.repository import MissionControlRepository


@pytest.mark.asyncio
async def test_mission_control_repository_memory_fallback():
    repo = MissionControlRepository(session=None)

    alert = SystemAlert(
        alert_id="a100",
        severity=AlertSeverity.INFO,
        title="Repo Test Alert",
        message="Testing repo",
        engine="TestEngine",
    )

    await repo.save_alert(alert)
    assert "a100" in repo._memory_alerts
