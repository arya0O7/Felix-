"""Tests for MarketRegimeClassifier."""

from datetime import datetime, timezone

from app.market_context.regime import MarketRegimeClassifier
from app.shared.contracts.candle import Candle
from app.shared.contracts.structure import (
    BOSResult,
    CHoCHResult,
    MajorStructureFlags,
    StructureAnalysis,
)


def _make_candle(ts: datetime, close: float) -> Candle:
    return Candle(
        symbol="XAUUSD",
        timeframe="M15",
        timestamp=ts,
        open=close - 1.0,
        high=close + 2.0,
        low=close - 2.0,
        close=close,
    )


class TestMarketRegimeClassifier:
    def test_classify_strong_trend(self):
        classifier = MarketRegimeClassifier()
        ts = datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc)
        candles = [_make_candle(ts, 2000.0)]

        bos = BOSResult(
            detected=True, type="Bullish", broken_level=1990.0, timestamp=ts
        )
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

        res = classifier.classify_regime(candles, structure=struct)
        assert res.regime == "Strong Trend"
        assert res.confidence >= 85
        assert len(res.evidence) > 0

    def test_classify_reversal(self):
        classifier = MarketRegimeClassifier()
        ts = datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc)
        candles = [_make_candle(ts, 2000.0)]

        choch = CHoCHResult(
            detected=True, from_trend="Bullish", to_trend="Bearish", timestamp=ts
        )
        struct = StructureAnalysis(
            symbol="XAUUSD",
            timeframe="M15",
            trend="Neutral",
            confidence=80,
            swings=[],
            major_structure=MajorStructureFlags(),
            bos=BOSResult(detected=False),
            choch=choch,
            timestamp=ts,
        )

        res = classifier.classify_regime(candles, structure=struct)
        assert res.regime == "Reversal"
        assert res.confidence == 88
