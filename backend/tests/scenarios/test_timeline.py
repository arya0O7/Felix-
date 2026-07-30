"""Tests for ScenarioTimeline."""

from app.scenarios.timeline import ScenarioTimeline


class TestScenarioTimeline:
    def test_record_and_query_timeline(self):
        timeline = ScenarioTimeline()
        entry = timeline.record_event(
            scenario_id="s1",
            symbol="XAUUSD",
            timeframe="M15",
            event_type="CREATED",
            new_status="Active",
            new_probability=0.75,
            reason="Initial activation",
        )

        assert entry.scenario_id == "s1"
        assert entry.new_status == "Active"

        history = timeline.get_timeline("XAUUSD", "M15")
        assert len(history) == 1
        assert history[0].scenario_id == "s1"
