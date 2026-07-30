"""Tests for ScenarioEngine."""

from datetime import datetime, timezone

from app.scenarios.engine import ScenarioEngine
from app.shared.contracts.evidence import (
    CompositeEvidenceSnapshot,
    EvidenceCategoryWeights,
    EvidenceItem,
    EvidenceResponse,
)


class TestScenarioEngine:
    def test_evaluate_evidence_and_single_response(self):
        engine = ScenarioEngine()
        ts = datetime.now(timezone.utc)

        e1 = EvidenceItem(
            id="ev1",
            category="MarketStructure",
            name="Strong Bullish Trend Alignment",
            direction="Bullish",
            strength=85,
            confidence=90,
            weight=0.25,
            reason="Strong trend",
            timestamp=ts,
            timeframe="M15",
        )
        e2 = EvidenceItem(
            id="ev2",
            category="SmartMoney",
            name="Fresh Bullish Order Block",
            direction="Bullish",
            strength=80,
            confidence=85,
            weight=0.30,
            reason="Fresh OB",
            timestamp=ts,
            timeframe="M15",
        )

        composite = CompositeEvidenceSnapshot(
            symbol="XAUUSD",
            timeframe="M15",
            bullish_score=80,
            bearish_score=15,
            neutral_score=10,
            active_evidence=2,
            top_evidence=[e1, e2],
            timestamp=ts,
        )

        ev_response = EvidenceResponse(
            symbol="XAUUSD",
            timeframe="M15",
            composite=composite,
            active_evidence=[e1, e2],
            weights=EvidenceCategoryWeights(),
            timestamp=ts,
        )

        sc_response = engine.evaluate_evidence(ev_response)
        assert sc_response.symbol == "XAUUSD"
        assert sc_response.total_count >= 1
        assert sc_response.top_scenario is not None

        # Query single scenario response
        top_id = sc_response.top_scenario.id
        single_res = engine.get_single_scenario_response("XAUUSD", "M15", top_id)
        assert single_res is not None
        assert single_res.rank == 1
        assert single_res.total_active == sc_response.total_count
