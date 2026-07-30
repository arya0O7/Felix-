"""Tests for TrendClassifier."""

from app.market_structure.trend import TrendClassifier
from app.shared.contracts.structure import BOSResult, MajorStructureFlags


class TestTrendClassifier:
    def test_strong_bullish(self):
        classifier = TrendClassifier()
        flags = MajorStructureFlags(hh=True, hl=True)
        bos = BOSResult(detected=True, direction="Bullish")
        assert classifier.classify_trend(flags, [], bos) == "Strong Bullish"

    def test_bullish(self):
        classifier = TrendClassifier()
        flags = MajorStructureFlags(hh=True, hl=True)
        bos = BOSResult(detected=False)
        assert classifier.classify_trend(flags, [], bos) == "Bullish"

    def test_neutral(self):
        classifier = TrendClassifier()
        flags = MajorStructureFlags()
        bos = BOSResult(detected=False)
        assert classifier.classify_trend(flags, [], bos) == "Neutral"
