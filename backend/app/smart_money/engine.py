"""Smart Money Engine — Unified Institutional Price Action Orchestrator.

Combines all 8 institutional concepts into a single cohesive engine:
  1. Liquidity Analyzer
  2. Order Block Detector
  3. Fair Value Gap Detector
  4. Supply & Demand Detector
  5. Imbalance Analyzer
  6. Premium / Discount Analyzer
  7. Breaker Block Detector
  8. Market Efficiency Analyzer
"""

from __future__ import annotations

import logging
from collections import defaultdict
from collections.abc import Sequence

from app.shared.contracts.candle import Candle
from app.shared.contracts.smart_money import SmartMoneyResponse
from app.shared.contracts.structure import StructureAnalysis
from app.smart_money.breaker import BreakerBlockDetector
from app.smart_money.efficiency import MarketEfficiencyAnalyzer
from app.smart_money.fvg import FairValueGapDetector
from app.smart_money.imbalance import ImbalanceAnalyzer
from app.smart_money.liquidity import LiquidityAnalyzer
from app.smart_money.order_block import OrderBlockDetector
from app.smart_money.premium_discount import PremiumDiscountAnalyzer
from app.smart_money.supply_demand import SupplyDemandDetector

logger = logging.getLogger(__name__)


class SmartMoneyEngine:
    """Unified Smart Money Engine."""

    def __init__(self, max_buffer_size: int = 500) -> None:
        self.liquidity_analyzer = LiquidityAnalyzer()
        self.ob_detector = OrderBlockDetector()
        self.fvg_detector = FairValueGapDetector()
        self.sd_detector = SupplyDemandDetector()
        self.imbalance_analyzer = ImbalanceAnalyzer()
        self.pd_analyzer = PremiumDiscountAnalyzer()
        self.breaker_detector = BreakerBlockDetector()
        self.efficiency_analyzer = MarketEfficiencyAnalyzer()
        self.max_buffer_size = max_buffer_size

        self._buffers: dict[tuple[str, str], list[Candle]] = defaultdict(list)
        self._latest_structure: dict[tuple[str, str], StructureAnalysis] = {}

    def update_structure(self, analysis: StructureAnalysis) -> None:
        """Cache latest market structure update for reference."""
        key = (analysis.symbol, analysis.timeframe)
        self._latest_structure[key] = analysis

    def add_candle(self, candle: Candle) -> SmartMoneyResponse:
        """Process incoming candle and return updated SmartMoneyResponse."""
        key = (candle.symbol, candle.timeframe)
        buf = self._buffers[key]

        if buf and buf[-1].timestamp == candle.timestamp:
            buf[-1] = candle
        else:
            buf.append(candle)

        if len(buf) > self.max_buffer_size:
            self._buffers[key] = buf[-self.max_buffer_size :]

        return self.analyze(self._buffers[key])

    def analyze(self, candles: Sequence[Candle]) -> SmartMoneyResponse:
        """Analyze sequence of candles across all smart money concepts."""
        if not candles:
            raise ValueError("Candle sequence cannot be empty")

        symbol = candles[0].symbol
        timeframe = candles[0].timeframe

        from app.market_structure.detector import SwingDetector

        swings = SwingDetector(left_bars=2, right_bars=2).detect_swings(
            list(candles)
        )

        # 1. Liquidity
        bsl, ssl = self.liquidity_analyzer.detect_liquidity_levels(candles, swings)
        latest_sweep = self.liquidity_analyzer.detect_latest_sweep(
            candles, bsl, ssl
        )

        # 2. Order Blocks
        obs = self.ob_detector.detect_order_blocks(candles)

        # 3. Fair Value Gaps
        fvgs = self.fvg_detector.detect_fvgs(candles)

        # 4. Supply & Demand
        sd_zones = self.sd_detector.detect_zones(candles)

        # 5. Imbalances
        self.imbalance_analyzer.analyze_imbalances(candles)

        # 6. Premium / Discount
        pd_zone = self.pd_analyzer.analyze(candles)

        # 7. Breakers
        self.breaker_detector.detect_breakers(candles, obs)

        # 8. Market Efficiency
        efficiency = self.efficiency_analyzer.analyze(candles)

        sweep_payload = (
            latest_sweep.model_dump(mode="json") if latest_sweep else None
        )
        liquidity_payload = {
            "buy_side": [b.model_dump(mode="json") for b in bsl],
            "sell_side": [s.model_dump(mode="json") for s in ssl],
            "latest_sweep": sweep_payload,
        }

        return SmartMoneyResponse(
            symbol=symbol,
            timeframe=timeframe,
            liquidity=liquidity_payload,
            order_blocks=obs,
            fair_value_gaps=fvgs,
            supply_demand=sd_zones,
            premium_discount=pd_zone,
            market_efficiency=efficiency,
            timestamp=candles[-1].timestamp,
        )
