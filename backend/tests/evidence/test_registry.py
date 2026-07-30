"""Tests for EvidenceRegistry."""

from datetime import datetime, timezone

from app.evidence.registry import EvidenceRegistry
from app.shared.contracts.evidence import EvidenceItem


def _make_item(ev_id: str, name: str) -> EvidenceItem:
    return EvidenceItem(
        id=ev_id,
        category="SmartMoney",
        name=name,
        direction="Bullish",
        strength=85,
        confidence=90,
        weight=0.30,
        reason="Test evidence reason",
        timestamp=datetime.now(timezone.utc),
        timeframe="M15",
    )


class TestEvidenceRegistry:
    def test_register_and_get_active(self):
        registry = EvidenceRegistry()
        item1 = _make_item("e1", "Bullish OB")
        item2 = _make_item("e2", "FVG Fill")

        created, updated = registry.register_evidence("XAUUSD", "M15", [item1, item2])
        assert len(created) == 2
        assert len(updated) == 0

        active = registry.get_active_evidence("XAUUSD", "M15")
        assert len(active) == 2

    def test_invalidate_evidence(self):
        registry = EvidenceRegistry()
        item1 = _make_item("e1", "Bullish OB")
        registry.register_evidence("XAUUSD", "M15", [item1])

        invalidated = registry.invalidate("XAUUSD", "M15", "e1")
        assert invalidated is not None
        assert len(registry.get_active_evidence("XAUUSD", "M15")) == 0
