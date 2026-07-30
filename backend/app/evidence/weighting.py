"""Evidence Weighting System — Configurable Dynamic Category Weighting.

Applies configurable category weights:
  - Market Structure: 0.25
  - Smart Money: 0.30
  - Market Context: 0.20
  - Indicators: 0.15
  - Participation: 0.10
"""

from __future__ import annotations

from app.shared.contracts.evidence import (
    EvidenceCategoryWeights,
    EvidenceItem,
)


class EvidenceWeightingEngine:
    """Calculates normalized weights for evidence items based on category config."""

    def __init__(self, weights: EvidenceCategoryWeights | None = None) -> None:
        self.weights = weights or EvidenceCategoryWeights()

    def get_category_weight(self, category: str) -> float:
        """Return raw category weight."""
        if category == "MarketStructure":
            return self.weights.market_structure
        elif category == "SmartMoney":
            return self.weights.smart_money
        elif category == "MarketContext":
            return self.weights.market_context
        elif category == "Indicators":
            return self.weights.indicators
        elif category == "Participation":
            return self.weights.participation
        return 0.10

    def normalize_item(self, item: EvidenceItem) -> EvidenceItem:
        """Return EvidenceItem with normalized weight applied."""
        cat_weight = self.get_category_weight(item.category)
        # Normalized weight combines category weight with item strength and confidence
        item_weight = round(
            cat_weight * (item.strength / 100.0) * (item.confidence / 100.0), 4
        )

        return EvidenceItem(
            id=item.id,
            category=item.category,
            name=item.name,
            direction=item.direction,
            strength=item.strength,
            confidence=item.confidence,
            weight=item_weight,
            reason=item.reason,
            timestamp=item.timestamp,
            timeframe=item.timeframe,
            active=item.active,
        )
