"""Tests for ScenarioConflictResolver."""

from datetime import datetime, timezone

from app.scenarios.conflict import ScenarioConflictResolver
from app.shared.contracts.scenario import ScenarioItem, ScenarioStatus, ScenarioType


class TestScenarioConflictResolver:
    def test_conflict_detection(self):
        resolver = ScenarioConflictResolver()
        ts = datetime.now(timezone.utc)

        bullish_s = ScenarioItem(
            id="s1",
            symbol="XAUUSD",
            timeframe="M15",
            title="Bullish Trend Continuation on M15",
            type=ScenarioType.TREND_CONTINUATION,
            status=ScenarioStatus.ACTIVE,
            probability=0.75,
            confidence=85,
            expected_move_percent=1.5,
            expected_duration="2 hours",
            supporting_evidence=["Bullish OB"],
            timestamp=ts,
        )

        bearish_s = ScenarioItem(
            id="s2",
            symbol="XAUUSD",
            timeframe="M15",
            title="Bearish Pullback",
            type=ScenarioType.PULLBACK,
            status=ScenarioStatus.ACTIVE,
            probability=0.45,
            confidence=65,
            expected_move_percent=1.0,
            expected_duration="2 hours",
            supporting_evidence=["Premium POI"],
            timestamp=ts,
        )

        conflicts = resolver.resolve_conflicts([bullish_s, bearish_s])
        assert len(conflicts) == 1
        assert conflicts[0].preferred_scenario_id == "s1"
        assert conflicts[0].competing_scenario_id == "s2"
        assert "preferred over" in conflicts[0].preference_rationale
