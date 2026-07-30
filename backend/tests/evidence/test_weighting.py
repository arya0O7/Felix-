"""Tests for EvidenceWeightingEngine."""

from datetime import datetime, timezone

from app.evidence.weighting import EvidenceWeightingEngine
from app.shared.contracts.evidence import EvidenceItem


class TestEvidenceWeightingEngine:
    def test_item_normalization(self):
        engine = EvidenceWeightingEngine()
        ts = datetime.now(timezone.utc)

        raw_item = EvidenceItem(
            id="e1",
            category="SmartMoney",
            name="Bullish OB",
            direction="Bullish",
            strength=80,
            confidence=90,
            weight=1.0,
            reason="Test",
            timestamp=ts,
            timeframe="M15",
        )

        normalized = engine.normalize_item(raw_item)
        # Expected weight: cat_weight(0.30) * (80/100) * (90/100) = 0.216
        assert normalized.weight == 0.216
