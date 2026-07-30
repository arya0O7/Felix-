"""Tests for DecisionConflictResolver."""

from datetime import datetime, timezone

from app.decision.conflict import DecisionConflictResolver
from app.shared.contracts.evidence import EvidenceItem
from app.shared.contracts.scenario import ScenarioItem, ScenarioStatus, ScenarioType


class TestDecisionConflictResolver:
    def test_evidence_alignment(self):
        resolver = DecisionConflictResolver()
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
        e2 = EvidenceItem(
            id="e2",
            category="MarketStructure",
            name="Bearish CHoCH",
            direction="Bearish",
            strength=70,
            confidence=80,
            weight=0.25,
            reason="CHoCH",
            timestamp=ts,
            timeframe="M15",
        )

        supp, conf, expl = resolver.analyze_evidence_alignment(scenario, [e1, e2])
        assert supp == 1
        assert conf == 1
        assert len(expl) == 2
