"""Tests for EvidenceTimeline."""

from datetime import datetime, timezone

from app.evidence.timeline import EvidenceTimeline


class TestEvidenceTimeline:
    def test_record_and_get_timeline(self):
        timeline = EvidenceTimeline()
        ts = datetime.now(timezone.utc)

        entry = timeline.record_event(
            evidence_id="e1",
            symbol="XAUUSD",
            timeframe="M15",
            event_type="CREATED",
            reason="Created fresh bullish OB evidence",
            timestamp=ts,
        )

        assert entry.evidence_id == "e1"
        assert entry.event_type == "CREATED"

        history = timeline.get_timeline("XAUUSD", "M15")
        assert len(history) == 1
        assert history[0].evidence_id == "e1"
