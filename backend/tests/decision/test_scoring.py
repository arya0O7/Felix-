"""Tests for OpportunityScorer."""

from datetime import datetime, timezone

from app.decision.scoring import OpportunityScorer
from app.shared.contracts.evidence import EvidenceItem
from app.shared.contracts.scenario import ScenarioItem, ScenarioStatus, ScenarioType


class TestOpportunityScorer:
    def test_calculate_score(self):
        scorer = OpportunityScorer()
        ts = datetime.now(timezone.utc)

        scenario = ScenarioItem(
            id="s1",
            symbol="XAUUSD",
            timeframe="M15",
            title="Bullish Breakout",
            type=ScenarioType.BREAKOUT,
            status=ScenarioStatus.ACTIVE,
            probability=0.80,
            confidence=90,
            expected_move_percent=2.0,
            expected_duration="2 hours",
            timestamp=ts,
        )

        e1 = EvidenceItem(
            id="e1",
            category="MarketStructure",
            name="Strong Bullish Trend Alignment",
            direction="Bullish",
            strength=85,
            confidence=90,
            weight=0.25,
            reason="Trend",
            timestamp=ts,
            timeframe="M15",
        )

        breakdown = scorer.calculate_score(scenario, [e1])
        assert breakdown.total_score > 60.0
        assert breakdown.evidence_quality_score > 70.0
        assert breakdown.scenario_probability_score == 80.0
