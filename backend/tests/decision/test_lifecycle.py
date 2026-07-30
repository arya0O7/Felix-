"""Tests for DecisionLifecycleManager."""

from datetime import datetime, timezone

from app.decision.lifecycle import DecisionLifecycleManager
from app.shared.contracts.decision import (
    DecisionItem,
    DecisionLifecycleStatus,
    DecisionState,
)


class TestDecisionLifecycleManager:
    def test_valid_transitions(self):
        mgr = DecisionLifecycleManager()
        ts = datetime.now(timezone.utc)

        item = DecisionItem(
            decision_id="d1",
            symbol="XAUUSD",
            timeframe="M15",
            status=DecisionState.TRADE_CANDIDATE,
            lifecycle_status=DecisionLifecycleStatus.CREATED,
            opportunity_score=85.0,
            decision_confidence=90,
            summary="Candidate created",
            timestamp=ts,
        )

        updated = mgr.transition(item, DecisionLifecycleStatus.UPDATED, "Score updated")
        assert updated.lifecycle_status == DecisionLifecycleStatus.UPDATED

        escalated = mgr.transition(
            updated, DecisionLifecycleStatus.ESCALATED, "Escalating for review"
        )
        assert escalated.lifecycle_status == DecisionLifecycleStatus.ESCALATED

        archived = mgr.transition(
            escalated, DecisionLifecycleStatus.ARCHIVED, "Archiving decision"
        )
        assert archived.lifecycle_status == DecisionLifecycleStatus.ARCHIVED
