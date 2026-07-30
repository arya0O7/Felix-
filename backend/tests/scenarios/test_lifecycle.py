"""Tests for ScenarioLifecycleManager."""

from datetime import datetime, timezone

from app.scenarios.lifecycle import ScenarioLifecycleManager
from app.shared.contracts.scenario import ScenarioItem, ScenarioStatus, ScenarioType


class TestScenarioLifecycleManager:
    def test_valid_transitions(self):
        mgr = ScenarioLifecycleManager()
        item = ScenarioItem(
            id="s1",
            symbol="XAUUSD",
            timeframe="M15",
            title="Bullish Breakout",
            type=ScenarioType.BREAKOUT,
            status=ScenarioStatus.CREATED,
            probability=0.70,
            confidence=80,
            expected_move_percent=1.5,
            expected_duration="2 hours",
            timestamp=datetime.now(timezone.utc),
        )

        active = mgr.transition(item, ScenarioStatus.ACTIVE, "Activated by engine")
        assert active.status == ScenarioStatus.ACTIVE

        confirmed = mgr.transition(
            active, ScenarioStatus.CONFIRMED, "Trigger conditions met"
        )
        assert confirmed.status == ScenarioStatus.CONFIRMED

        archived = mgr.transition(
            confirmed, ScenarioStatus.ARCHIVED, "Archiving complete scenario"
        )
        assert archived.status == ScenarioStatus.ARCHIVED
