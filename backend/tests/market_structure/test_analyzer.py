"""Tests for StructureAnalyzer."""

from datetime import datetime, timezone

from app.market_structure.analyzer import StructureAnalyzer
from app.shared.contracts.structure import SwingPoint


def _make_swing(swing_id: str, type_: str, price: float, ts: datetime) -> SwingPoint:
    return SwingPoint(
        id=swing_id,
        symbol="XAUUSD",
        timeframe="M15",
        swing_type=type_,  # type: ignore[arg-type]
        price=price,
        timestamp=ts,
    )


class TestStructureAnalyzer:
    def test_higher_high_and_higher_low(self):
        analyzer = StructureAnalyzer()
        base = datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc)
        swings = [
            _make_swing("1", "HIGH", 100.0, base),
            _make_swing("2", "LOW", 50.0, base),
            _make_swing("3", "HIGH", 110.0, base),
            _make_swing("4", "LOW", 60.0, base),
        ]

        flags = analyzer.analyze_structure(swings)
        assert flags.hh is True
        assert flags.lh is False
        assert flags.hl is True
        assert flags.ll is False

    def test_lower_high_and_lower_low(self):
        analyzer = StructureAnalyzer()
        base = datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc)
        swings = [
            _make_swing("1", "HIGH", 110.0, base),
            _make_swing("2", "LOW", 60.0, base),
            _make_swing("3", "HIGH", 100.0, base),
            _make_swing("4", "LOW", 50.0, base),
        ]

        flags = analyzer.analyze_structure(swings)
        assert flags.hh is False
        assert flags.lh is True
        assert flags.hl is False
        assert flags.ll is True
