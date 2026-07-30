"""Tests for DecisionPipeline."""

from datetime import datetime, timezone

from app.decision.pipeline import DecisionPipeline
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


class TestDecisionPipeline:
    def test_run_pipeline_trade_candidate(self):
        pipeline = DecisionPipeline()
        ts = datetime.now(timezone.utc)

        scenario = ScenarioItem(
            id="s1",
            symbol="XAUUSD",
            timeframe="M15",
            title="Bullish Breakout Expansion",
            type=ScenarioType.BREAKOUT,
            status=ScenarioStatus.ACTIVE,
            probability=0.82,
            confidence=90,
            expected_move_percent=2.2,
            expected_duration="2 hours",
            supporting_evidence=["BOS", "Fresh OB"],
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

        decision = pipeline.run_pipeline(
            symbol="XAUUSD",
            timeframe="M15",
            scenarios_resp=sc_resp,
            evidence_resp=ev_resp,
        )

        assert decision.status == DecisionState.TRADE_CANDIDATE
        assert decision.trade_candidate is not None
        assert decision.trade_candidate.symbol == "XAUUSD"
        assert decision.trade_candidate.direction == "Bullish"
        assert decision.opportunity_score >= 75.0
