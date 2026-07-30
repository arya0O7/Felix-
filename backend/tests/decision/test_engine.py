"""Tests for DecisionEngine."""

from datetime import datetime, timezone

from app.decision.engine import DecisionEngine
from app.shared.contracts.decision import DecisionState
from app.shared.contracts.evidence import (
    CompositeEvidenceSnapshot,
    EvidenceCategoryWeights,
    EvidenceItem,
    EvidenceResponse,
)
from app.shared.contracts.scenario import (
    ScenarioItem,
    ScenarioListResponse,
    ScenarioStatus,
    ScenarioType,
)


class TestDecisionEngine:
    def test_evaluate_facts_and_query_active(self):
        engine = DecisionEngine()
        ts = datetime.now(timezone.utc)

        scenario = ScenarioItem(
            id="s1",
            symbol="XAUUSD",
            timeframe="M15",
            title="Bullish Breakout Expansion",
            type=ScenarioType.BREAKOUT,
            status=ScenarioStatus.ACTIVE,
            probability=0.85,
            confidence=90,
            expected_move_percent=2.0,
            expected_duration="2 hours",
            timestamp=ts,
        )
        sc_resp = ScenarioListResponse(
            symbol="XAUUSD",
            timeframe="M15",
            total_count=1,
            top_scenario=scenario,
            scenarios=[scenario],
            timestamp=ts,
        )

        e1 = EvidenceItem(
            id="e1",
            category="MarketStructure",
            name="Confirmed Bullish Break of Structure (BOS)",
            direction="Bullish",
            strength=90,
            confidence=90,
            weight=0.25,
            reason="BOS",
            timestamp=ts,
            timeframe="M15",
        )
        composite = CompositeEvidenceSnapshot(
            symbol="XAUUSD",
            timeframe="M15",
            bullish_score=85,
            bearish_score=15,
            neutral_score=10,
            active_evidence=1,
            top_evidence=[e1],
            timestamp=ts,
        )
        ev_resp = EvidenceResponse(
            symbol="XAUUSD",
            timeframe="M15",
            composite=composite,
            active_evidence=[e1],
            weights=EvidenceCategoryWeights(),
            timestamp=ts,
        )

        decision = engine.evaluate_facts(
            symbol="XAUUSD",
            timeframe="M15",
            scenarios_resp=sc_resp,
            evidence_resp=ev_resp,
        )

        assert decision.status == DecisionState.TRADE_CANDIDATE
        assert decision.trade_candidate is not None

        latest = engine.get_latest_decision("XAUUSD", "M15")
        assert latest is not None
        assert latest.decision_id == decision.decision_id

        active = engine.get_active_decisions("XAUUSD", "M15")
        assert len(active) == 1

        candidates = engine.get_trade_candidates("XAUUSD", "M15")
        assert len(candidates) == 1
        assert candidates[0].symbol == "XAUUSD"
