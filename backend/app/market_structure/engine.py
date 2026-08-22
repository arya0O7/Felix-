"""Market Structure Engine — Core Analysis Orchestrator.

Combines SwingDetector, StructureAnalyzer, BOSDetector, CHoCHDetector,
TrendClassifier, and ConfidenceCalculator to produce deterministic
market structure analysis.
"""

from __future__ import annotations

import logging
from collections import defaultdict
from collections.abc import Sequence

from app.market_structure.analyzer import StructureAnalyzer
from app.market_structure.bos import BOSDetector
from app.market_structure.choch import CHoCHDetector
from app.market_structure.confidence import ConfidenceCalculator
from app.market_structure.detector import SwingDetector
from app.market_structure.trend import TrendClassifier
from app.shared.contracts.candle import Candle
from app.shared.contracts.structure import (
    MultiTimeframeStructure,
    StructureAnalysis,
)

logger = logging.getLogger(__name__)

SUPPORTED_TIMEFRAMES = ("M1", "M5", "M15", "M30", "H1", "H4", "D1", "W1")


class MarketStructureEngine:
    """Core Market Structure Engine.

    Usage:
        engine = MarketStructureEngine(sensitivity=2)
        analysis = engine.analyze(candles)
    """

    def __init__(self, sensitivity: int = 2, max_buffer_size: int = 500) -> None:
        self.detector = SwingDetector(left_bars=sensitivity, right_bars=sensitivity)
        self.analyzer = StructureAnalyzer()
        self.bos_detector = BOSDetector()
        self.choch_detector = CHoCHDetector()
        self.trend_classifier = TrendClassifier()
        self.confidence_calculator = ConfidenceCalculator()
        self.max_buffer_size = max_buffer_size

        # Candle buffer keyed by (symbol, timeframe)
        self._buffers: dict[tuple[str, str], list[Candle]] = defaultdict(list)

    def add_candle(self, candle: Candle) -> StructureAnalysis:
        """Process a new incoming candle and return updated structure analysis.

        Args:
            candle: Incoming normalized Candle.

        Returns:
            Updated StructureAnalysis schema.
        """
        key = (candle.symbol, candle.timeframe)
        buf = self._buffers[key]

        # Deduplicate or append
        if buf and buf[-1].timestamp == candle.timestamp:
            buf[-1] = candle
        else:
            buf.append(candle)

        # Maintain buffer limit
        if len(buf) > self.max_buffer_size:
            self._buffers[key] = buf[-self.max_buffer_size :]

        return self.analyze(self._buffers[key])

    def analyze(self, candles: Sequence[Candle]) -> StructureAnalysis:
        """Perform comprehensive market structure analysis on a sequence of candles.

        Args:
            candles: Sequence of OHLCV candles ordered chronologically.

        Returns:
            StructureAnalysis contract object.
        """
        if not candles:
            raise ValueError("Cannot analyze empty candle sequence")

        symbol = candles[0].symbol
        timeframe = candles[0].timeframe

        # 1. Detect Swings
        swings = self.detector.detect_swings(list(candles))

        # 2. Analyze Structural Flags (HH, HL, LH, LL)
        flags = self.analyzer.analyze_structure(swings)
        latest_high, latest_low = self.analyzer.get_latest_swings(swings)

        # 3. Detect BOS
        bos = self.bos_detector.detect_bos(list(candles), swings)

        # 4. Classify Trend
        trend = self.trend_classifier.classify_trend(flags, swings, bos)

        # 5. Detect CHoCH
        choch = self.choch_detector.detect_choch(list(candles), swings, trend)

        # 6. Calculate Confidence
        confidence = self.confidence_calculator.calculate_confidence(
            flags, swings, bos, choch, trend
        )

        return StructureAnalysis(
            symbol=symbol,
            timeframe=timeframe,
            trend=trend,
            confidence=confidence,
            major_structure=flags,
            bos=bos,
            choch=choch,
            latest_swing_high=latest_high.price if latest_high else None,
            latest_swing_low=latest_low.price if latest_low else None,
            timestamp=candles[-1].timestamp,
        )

    def analyze_multi_timeframe(
        self, candles_by_tf: dict[str, Sequence[Candle]]
    ) -> MultiTimeframeStructure:
        """Perform multi-timeframe structure analysis for a single symbol.

        Args:
            candles_by_tf: Mapping of timeframe name (e.g. "M15") to candles.

        Returns:
            MultiTimeframeStructure object.
        """
        if not candles_by_tf:
            raise ValueError("No timeframe data provided")

        first_key = next(iter(candles_by_tf))
        symbol = candles_by_tf[first_key][0].symbol

        analyses: dict[str, StructureAnalysis] = {}
        total_conf = 0
        trends: list[str] = []

        for tf, candles in candles_by_tf.items():
            if candles:
                analysis = self.analyze(candles)
                analyses[tf] = analysis
                total_conf += analysis.confidence
                trends.append(analysis.trend)

        avg_conf = total_conf // len(analyses) if analyses else 0

        # Determine dominant trend by voting / highest weight
        from collections import Counter
        trend_counts = Counter(trends)
        dominant_trend = trend_counts.most_common(1)[0][0] if trends else "Neutral"

        return MultiTimeframeStructure(
            symbol=symbol,
            timeframes=analyses,
            dominant_trend=dominant_trend,
            overall_confidence=avg_conf,
        )
