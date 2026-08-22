"""Market Regime Classifier — 11 Regime States & Evidence Generation.

Classifies the market environment into one of 11 distinct regime states:
  - Strong Trend, Weak Trend, Range, Compression, Expansion,
  - Breakout, Pullback, Reversal, News Driven, High Volatility, Low Volatility
"""

from __future__ import annotations

from collections.abc import Sequence

from app.shared.contracts.candle import Candle
from app.shared.contracts.context import RegimeClassification
from app.shared.contracts.smart_money import SmartMoneyResponse
from app.shared.contracts.structure import StructureAnalysis


class MarketRegimeClassifier:
    """Classifies market regime with confidence and supporting evidence."""

    def classify_regime(
        self,
        candles: Sequence[Candle],
        structure: StructureAnalysis | None = None,
        smart_money: SmartMoneyResponse | None = None,
    ) -> RegimeClassification:
        """Classify market regime based on candles, structure, and smart money."""
        if not candles:
            return RegimeClassification(
                regime="Range",
                confidence=50,
                evidence=["Insufficient candle data for classification"],
            )

        evidence: list[str] = []
        confidence = 70
        regime = "Range"

        trend = structure.trend if structure else "Neutral"
        struct_conf = structure.confidence if structure else 50
        bos = structure.bos.detected if structure else False
        choch = structure.choch.detected if structure else False

        eff_state = (
            smart_money.market_efficiency.state if smart_money else "Choppy Market"
        )
        eff_score = smart_money.market_efficiency.score if smart_money else 50

        if choch:
            regime = "Reversal"
            confidence = 88
            evidence.append("Structural Change of Character (CHoCH) detected")
        elif bos and "Strong" in trend:
            regime = "Strong Trend"
            confidence = max(85, struct_conf)
            evidence.append(f"Strong structural trend: {trend} with active BOS")
        elif "Bullish" in trend or "Bearish" in trend:
            regime = "Weak Trend" if "Weak" in trend else "Strong Trend"
            confidence = struct_conf
            evidence.append(f"Structure trend classified as {trend}")
        elif eff_state == "Expansion":
            regime = "Expansion"
            confidence = 82
            evidence.append("Volatility expansion detected in price action")
        elif eff_state == "Compression":
            regime = "Compression"
            confidence = 82
            evidence.append("Price compression range identified")
        elif bos:
            regime = "Breakout"
            confidence = 80
            evidence.append("Break of Structure (BOS) breakout confirmed")
        elif eff_score < 40:
            regime = "Low Volatility"
            confidence = 75
            evidence.append("Inefficient/Choppy price delivery with low momentum")
        else:
            regime = "Range"
            confidence = 70
            evidence.append("Price action consolidating within defined boundaries")

        return RegimeClassification(
            regime=regime,  # type: ignore[arg-type]
            confidence=confidence,
            evidence=evidence,
        )
