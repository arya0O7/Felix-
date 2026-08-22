"""Market Context Engine — Core Orchestrator.

Integrates all context analyzers to produce complete MarketContextResponse outputs.
"""

from __future__ import annotations

import logging
from collections import defaultdict
from collections.abc import Sequence

from app.market_context.composite import CompositeContextScoreCalculator
from app.market_context.efficiency import ContextEfficiencyAnalyzer
from app.market_context.participation import ParticipationAnalyzer
from app.market_context.regime import MarketRegimeClassifier
from app.market_context.session import SessionAnalyzer
from app.market_context.trend_quality import TrendQualityAnalyzer
from app.market_context.volatility import VolatilityAnalyzer
from app.shared.contracts.candle import Candle
from app.shared.contracts.context import MarketContextResponse
from app.shared.contracts.smart_money import SmartMoneyResponse
from app.shared.contracts.structure import StructureAnalysis

logger = logging.getLogger(__name__)


class MarketContextEngine:
    """Master Market Context Engine."""

    def __init__(self, max_buffer_size: int = 500) -> None:
        self.regime_classifier = MarketRegimeClassifier()
        self.session_analyzer = SessionAnalyzer()
        self.volatility_analyzer = VolatilityAnalyzer()
        self.trend_quality_analyzer = TrendQualityAnalyzer()
        self.efficiency_analyzer = ContextEfficiencyAnalyzer()
        self.participation_analyzer = ParticipationAnalyzer()
        self.composite_calculator = CompositeContextScoreCalculator()
        self.max_buffer_size = max_buffer_size

        self._buffers: dict[tuple[str, str], list[Candle]] = defaultdict(list)
        self._latest_structure: dict[tuple[str, str], StructureAnalysis] = {}
        self._latest_smart_money: dict[tuple[str, str], SmartMoneyResponse] = {}

    def update_structure(self, analysis: StructureAnalysis) -> None:
        """Cache latest market structure update."""
        key = (analysis.symbol, analysis.timeframe)
        self._latest_structure[key] = analysis

    def update_smart_money(self, response: SmartMoneyResponse) -> None:
        """Cache latest smart money update."""
        key = (response.symbol, response.timeframe)
        self._latest_smart_money[key] = response

    def add_candle(self, candle: Candle) -> MarketContextResponse:
        """Process incoming candle and return updated MarketContextResponse."""
        key = (candle.symbol, candle.timeframe)
        buf = self._buffers[key]

        if buf and buf[-1].timestamp == candle.timestamp:
            buf[-1] = candle
        else:
            buf.append(candle)

        if len(buf) > self.max_buffer_size:
            self._buffers[key] = buf[-self.max_buffer_size :]

        return self.analyze(self._buffers[key])

    def analyze(self, candles: Sequence[Candle]) -> MarketContextResponse:
        """Analyze sequence of candles and return complete MarketContextResponse."""
        if not candles:
            raise ValueError("Candle sequence cannot be empty")

        symbol = candles[0].symbol
        timeframe = candles[0].timeframe
        key = (symbol, timeframe)

        structure = self._latest_structure.get(key)
        smart_money = self._latest_smart_money.get(key)
        latest_timestamp = candles[-1].timestamp

        # Run individual analyzers
        regime = self.regime_classifier.classify_regime(
            candles, structure=structure, smart_money=smart_money
        )
        session = self.session_analyzer.analyze_session(latest_timestamp)
        volatility = self.volatility_analyzer.analyze_volatility(candles)
        trend_quality = self.trend_quality_analyzer.analyze_trend_quality(structure)
        efficiency = self.efficiency_analyzer.analyze_efficiency(candles)
        participation = self.participation_analyzer.analyze_participation(candles)

        # Calculate composite summary
        summary = self.composite_calculator.calculate_summary(
            regime=regime,
            session=session,
            volatility=volatility,
            trend_quality=trend_quality,
            efficiency=efficiency,
            participation=participation,
        )

        return MarketContextResponse(
            symbol=symbol,
            timeframe=timeframe,
            market_context=summary,
            regime_detail=regime,
            session_detail=session,
            volatility_detail=volatility,
            trend_quality_detail=trend_quality,
            efficiency_detail=efficiency,
            participation_detail=participation,
            timestamp=latest_timestamp,
        )
