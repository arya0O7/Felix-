"""Tests for EvidenceEngine."""

from datetime import datetime, timezone

from app.evidence.engine import EvidenceEngine
from app.shared.contracts.structure import (
    BOSResult,
    CHoCHResult,
    MajorStructureFlags,
    StructureAnalysis,
)


class TestEvidenceEngine:
    def test_process_structure_and_generate_response(self):
        engine = EvidenceEngine()
        ts = datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc)

        bos = BOSResult(detected=True, direction="Bullish", price=1990.0, timestamp=ts)
        struct = StructureAnalysis(
            symbol="XAUUSD",
            timeframe="M15",
            trend="Strong Bullish",
            confidence=90,
            swings=[],
            major_structure=MajorStructureFlags(hh=True, hl=True),
            bos=bos,
            choch=CHoCHResult(detected=False),
            timestamp=ts,
        )

        items = engine.process_structure(struct)
        assert len(items) == 2

        response = engine.generate_response("XAUUSD", "M15")
        assert response.symbol == "XAUUSD"
        assert response.composite.bullish_score > 0
        assert len(response.active_evidence) == 2
