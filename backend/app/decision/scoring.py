"""Opportunity Scorer — 9-Factor Quality Scoring Framework.

Calculates composite Opportunity Score (0-100) and itemized breakdown across 9 factors:
  1. Evidence quality
  2. Scenario probability
  3. Market structure quality
  4. Smart money alignment
  5. Market regime compatibility
  6. Session quality
  7. Volatility suitability
  8. Timeframe agreement
  9. Freshness of evidence
"""

from __future__ import annotations

import logging
from collections.abc import Sequence

from app.shared.contracts.context import MarketContextResponse
from app.shared.contracts.decision import OpportunityScoreBreakdown
from app.shared.contracts.evidence import CompositeEvidenceSnapshot, EvidenceItem
from app.shared.contracts.scenario import ScenarioItem
from app.shared.contracts.smart_money import SmartMoneyResponse
from app.shared.contracts.structure import StructureAnalysis

logger = logging.getLogger(__name__)


class OpportunityScorer:
    """Computes deterministic composite opportunity scores."""

    def calculate_score(
        self,
        scenario: ScenarioItem,
        evidence_items: Sequence[EvidenceItem],
        composite: CompositeEvidenceSnapshot | None = None,
        context: MarketContextResponse | None = None,
        structure: StructureAnalysis | None = None,
        smart_money: SmartMoneyResponse | None = None,
    ) -> OpportunityScoreBreakdown:
        """Compute score breakdown across 9 factors."""
        # 1. Evidence Quality (0-100)
        if evidence_items:
            ev_quality = sum(
                e.confidence * (e.strength / 100.0) for e in evidence_items
            ) / len(evidence_items)
            ev_quality = min(100.0, max(0.0, ev_quality))
        else:
            ev_quality = 50.0

        # 2. Scenario Probability (0-100)
        sc_prob = min(100.0, max(0.0, scenario.probability * 100.0))

        # 3. Market Structure Quality (0-100)
        struct_qual = float(structure.confidence) if structure else 70.0

        # 4. Smart Money Alignment (0-100)
        if smart_money and smart_money.order_blocks:
            ob_score = sum(ob.score for ob in smart_money.order_blocks) / max(
                1, len(smart_money.order_blocks)
            )
            sm_align = min(100.0, max(60.0, ob_score))
        else:
            sm_align = 70.0

        # 5. Market Regime Compatibility (0-100)
        if context and context.regime_detail:
            regime_score = float(context.regime_detail.confidence)
        else:
            regime_score = 65.0

        # 6. Session Quality (0-100)
        if context and context.session_detail:
            sess_name = context.session_detail.session
            is_major = "London" in sess_name or "New York" in sess_name
            session_score = 90.0 if is_major else 65.0
        else:
            session_score = 75.0

        # 7. Volatility Suitability (0-100)
        if context and context.volatility_detail:
            vol_score = float(context.volatility_detail.score)
        else:
            vol_score = 70.0

        # 8. Timeframe Agreement (0-100)
        tf_agree = 85.0 if scenario.timeframe in ("M15", "H1", "H4") else 70.0

        # 9. Freshness Score (0-100)
        freshness = 90.0  # Recency default

        # Composite Weighted Calculation
        weights = {
            "ev": 0.20,
            "sc": 0.20,
            "struct": 0.15,
            "sm": 0.15,
            "regime": 0.10,
            "session": 0.05,
            "vol": 0.05,
            "tf": 0.05,
            "fresh": 0.05,
        }

        total = (
            ev_quality * weights["ev"]
            + sc_prob * weights["sc"]
            + struct_qual * weights["struct"]
            + sm_align * weights["sm"]
            + regime_score * weights["regime"]
            + session_score * weights["session"]
            + vol_score * weights["vol"]
            + tf_agree * weights["tf"]
            + freshness * weights["fresh"]
        )
        total_score = round(min(100.0, max(0.0, total)), 2)

        return OpportunityScoreBreakdown(
            evidence_quality_score=round(ev_quality, 2),
            scenario_probability_score=round(sc_prob, 2),
            market_structure_score=round(struct_qual, 2),
            smart_money_score=round(sm_align, 2),
            market_regime_score=round(regime_score, 2),
            session_quality_score=round(session_score, 2),
            volatility_score=round(vol_score, 2),
            timeframe_agreement_score=round(tf_agree, 2),
            freshness_score=round(freshness, 2),
            total_score=total_score,
        )
