"""Evidence Engine — Core Orchestrator.

Aggregates deterministic outputs from upstream engines, normalizes evidence objects,
applies weighting, updates registry, records timeline, and computes composite snapshots.
"""

from __future__ import annotations

import logging
from collections.abc import Sequence

from app.evidence.composite import CompositeEvidenceCalculator
from app.evidence.extractors.context_extractor import ContextEvidenceExtractor
from app.evidence.extractors.indicator_extractor import IndicatorEvidenceExtractor
from app.evidence.extractors.smart_money_extractor import SmartMoneyEvidenceExtractor
from app.evidence.extractors.structure_extractor import StructureEvidenceExtractor
from app.evidence.registry import EvidenceRegistry
from app.evidence.timeline import EvidenceTimeline
from app.evidence.weighting import EvidenceWeightingEngine
from app.shared.contracts.context import MarketContextResponse
from app.shared.contracts.evidence import (
    EvidenceCategoryWeights,
    EvidenceItem,
    EvidenceResponse,
)
from app.shared.contracts.smart_money import SmartMoneyResponse
from app.shared.contracts.structure import StructureAnalysis

logger = logging.getLogger(__name__)


class EvidenceEngine:
    """Master Evidence Engine."""

    def __init__(self, weights: EvidenceCategoryWeights | None = None) -> None:
        self.structure_extractor = StructureEvidenceExtractor()
        self.smart_money_extractor = SmartMoneyEvidenceExtractor()
        self.context_extractor = ContextEvidenceExtractor()
        self.indicator_extractor = IndicatorEvidenceExtractor()

        self.registry = EvidenceRegistry()
        self.weighting_engine = EvidenceWeightingEngine(weights)
        self.timeline = EvidenceTimeline()
        self.composite_calculator = CompositeEvidenceCalculator()

    def process_structure(self, analysis: StructureAnalysis) -> list[EvidenceItem]:
        """Process structure analysis into normalized weighted evidence items."""
        raw_items = self.structure_extractor.extract_evidence(analysis)
        weighted = [self.weighting_engine.normalize_item(item) for item in raw_items]
        self.registry.register_evidence(analysis.symbol, analysis.timeframe, weighted)
        return weighted

    def process_smart_money(self, sm: SmartMoneyResponse) -> list[EvidenceItem]:
        """Process smart money response into normalized weighted evidence items."""
        raw_items = self.smart_money_extractor.extract_evidence(sm)
        weighted = [self.weighting_engine.normalize_item(item) for item in raw_items]
        self.registry.register_evidence(sm.symbol, sm.timeframe, weighted)
        return weighted

    def process_context(self, ctx: MarketContextResponse) -> list[EvidenceItem]:
        """Process market context response into normalized weighted evidence items."""
        raw_items = self.context_extractor.extract_evidence(ctx)
        weighted = [self.weighting_engine.normalize_item(item) for item in raw_items]
        self.registry.register_evidence(ctx.symbol, ctx.timeframe, weighted)
        return weighted

    def generate_response(
        self,
        symbol: str,
        timeframe: str,
        additional_evidence: Sequence[EvidenceItem] | None = None,
    ) -> EvidenceResponse:
        """Generate complete EvidenceResponse for symbol and timeframe."""
        active = self.registry.get_active_evidence(symbol, timeframe)
        if additional_evidence:
            norm_add = [
                self.weighting_engine.normalize_item(i) for i in additional_evidence
            ]
            active = list(active) + norm_add

        composite = self.composite_calculator.calculate_snapshot(
            symbol=symbol,
            timeframe=timeframe,
            active_evidence=active,
        )

        return EvidenceResponse(
            symbol=symbol,
            timeframe=timeframe,
            composite=composite,
            active_evidence=active,
            weights=self.weighting_engine.weights,
        )
