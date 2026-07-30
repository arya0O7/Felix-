"""Tests for CompositeEvidenceCalculator."""

from datetime import datetime, timezone

from app.evidence.composite import CompositeEvidenceCalculator
from app.shared.contracts.evidence import EvidenceItem


class TestCompositeEvidenceCalculator:
    def test_composite_scores(self):
        calc = CompositeEvidenceCalculator()
        ts = datetime.now(timezone.utc)

        bullish_item = EvidenceItem(
            id="e1",
            category="SmartMoney",
            name="Bullish OB",
            direction="Bullish",
            strength=90,
            confidence=90,
            weight=0.30,
            reason="Bullish OB",
            timestamp=ts,
            timeframe="M15",
        )
        bearish_item = EvidenceItem(
            id="e2",
            category="MarketStructure",
            name="Bearish Trend",
            direction="Bearish",
            strength=40,
            confidence=70,
            weight=0.25,
            reason="Bearish Trend",
            timestamp=ts,
            timeframe="M15",
        )
        active = [bullish_item, bearish_item]
        snapshot = calc.calculate_snapshot("XAUUSD", "M15", active)
        assert snapshot.bullish_score > snapshot.bearish_score
        assert snapshot.active_evidence == 2
        assert len(snapshot.top_evidence) == 2
