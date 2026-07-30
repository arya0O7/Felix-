from datetime import datetime, timezone

from app.market_structure.confidence import ConfidenceCalculator
from app.shared.contracts.structure import (
    BOSResult,
    CHoCHResult,
    MajorStructureFlags,
    SwingPoint,
)


class TestConfidenceCalculator:
    def test_high_confidence(self):
        calc = ConfidenceCalculator()
        flags = MajorStructureFlags(hh=True, hl=True)
        now = datetime.now(timezone.utc)
        swings = [
            SwingPoint(
                id=str(i),
                symbol="XAUUSD",
                timeframe="M15",
                swing_type="HIGH" if i % 2 == 0 else "LOW",
                price=100.0 + i,
                timestamp=now,
            )
            for i in range(6)
        ]
        bos = BOSResult(detected=True, direction="Bullish")
        choch = CHoCHResult(detected=False)

        score = calc.calculate_confidence(flags, swings, bos, choch, "Strong Bullish")
        assert 80 <= score <= 100
