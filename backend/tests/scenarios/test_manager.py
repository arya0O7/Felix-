"""Tests for ScenarioManager."""

from datetime import datetime, timezone

from app.scenarios.manager import ScenarioManager
from app.shared.contracts.scenario import ScenarioItem, ScenarioStatus, ScenarioType


def _make_scenario(s_id: str, title: str, prob: float) -> ScenarioItem:
    return ScenarioItem(
        id=s_id,
        symbol="XAUUSD",
        timeframe="M15",
        title=title,
        type=ScenarioType.BREAKOUT,
        status=ScenarioStatus.ACTIVE,
        probability=prob,
        confidence=80,
        expected_move_percent=1.5,
        expected_duration="2 hours",
        supporting_evidence=["BOS"],
        timestamp=datetime.now(timezone.utc),
    )


class TestScenarioManager:
    def test_add_and_deduplicate(self):
        manager = ScenarioManager()
        s1 = _make_scenario("s1", "Bullish Breakout", 0.65)
        s2 = _make_scenario("s2", "Bullish Breakout", 0.80)

        created, updated = manager.add_scenarios("XAUUSD", "M15", [s1])
        assert len(created) == 1
        assert len(updated) == 0

        created2, updated2 = manager.add_scenarios("XAUUSD", "M15", [s2])
        assert len(created2) == 0
        assert len(updated2) == 1

        active = manager.get_active_scenarios("XAUUSD", "M15")
        assert len(active) == 1
        assert active[0].probability == 0.80

    def test_update_status(self):
        manager = ScenarioManager()
        s1 = _make_scenario("s1", "Bullish Breakout", 0.65)
        manager.add_scenarios("XAUUSD", "M15", [s1])

        updated = manager.update_status(
            "XAUUSD", "M15", "s1", ScenarioStatus.CONFIRMED, "Target level hit"
        )
        assert updated is not None
        assert updated.status == ScenarioStatus.CONFIRMED
