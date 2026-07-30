"""Tests for DecisionTimeline."""

from app.decision.timeline import DecisionTimeline


class TestDecisionTimeline:
    def test_record_and_query_timeline(self):
        timeline = DecisionTimeline()
        entry = timeline.record_event(
            decision_id="d1",
            symbol="XAUUSD",
            timeframe="M15",
            event_type="CREATED",
            new_status="TRADE_CANDIDATE",
            new_score=85.0,
            reason="Candidate evaluated",
        )

        assert entry.decision_id == "d1"
        assert entry.new_status == "TRADE_CANDIDATE"

        history = timeline.get_timeline("XAUUSD", "M15")
        assert len(history) == 1
        assert history[0].decision_id == "d1"
