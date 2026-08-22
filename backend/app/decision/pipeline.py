"""Deterministic Decision Pipeline.

Implements the 8-step decision pipeline:
  1. Validate inputs
  2. Rank all active scenarios
  3. Reject scenarios below configurable thresholds
  4. Evaluate evidence alignment
  5. Detect conflicting evidence
  6. Calculate opportunity score
  7. Select highest-quality scenario
  8. Produce structured decision
"""

from __future__ import annotations

import logging
import uuid
from typing import TYPE_CHECKING

from app.core import clock
from app.decision.conflict import DecisionConflictResolver
from app.decision.policies import DecisionPolicyEvaluator
from app.decision.scoring import OpportunityScorer
from app.shared.contracts.decision import (
    DecisionItem,
    DecisionLifecycleStatus,
    DecisionPolicyConfig,
    DecisionState,
    TradeCandidate,
)

if TYPE_CHECKING:
    from app.shared.contracts.context import MarketContextResponse
    from app.shared.contracts.evidence import EvidenceResponse
    from app.shared.contracts.scenario import ScenarioItem, ScenarioListResponse
    from app.shared.contracts.smart_money import SmartMoneyResponse
    from app.shared.contracts.structure import StructureAnalysis

logger = logging.getLogger(__name__)


class DecisionPipeline:
    """Executes the 8-step decision pipeline."""

    def __init__(
        self,
        policy_config: DecisionPolicyConfig | None = None,
        scorer: OpportunityScorer | None = None,
        evaluator: DecisionPolicyEvaluator | None = None,
        conflict_resolver: DecisionConflictResolver | None = None,
    ) -> None:
        self.policy_config = policy_config or DecisionPolicyConfig()
        self.scorer = scorer or OpportunityScorer()
        self.evaluator = evaluator or DecisionPolicyEvaluator(self.policy_config)
        self.conflict_resolver = conflict_resolver or DecisionConflictResolver()

    def run_pipeline(
        self,
        symbol: str,
        timeframe: str,
        scenarios_resp: ScenarioListResponse | None = None,
        evidence_resp: EvidenceResponse | None = None,
        context_resp: MarketContextResponse | None = None,
        structure: StructureAnalysis | None = None,
        smart_money: SmartMoneyResponse | None = None,
    ) -> DecisionItem:
        """Run 8-step decision pipeline."""
        now = clock.now()

        # Step 1: Validate inputs
        active_scenarios = scenarios_resp.scenarios if scenarios_resp else []
        evidence_items = evidence_resp.active_evidence if evidence_resp else []
        composite = evidence_resp.composite if evidence_resp else None

        if not active_scenarios:
            return DecisionItem(
                decision_id=str(uuid.uuid4()),
                symbol=symbol,
                timeframe=timeframe,
                status=DecisionState.NO_ACTION,
                lifecycle_status=DecisionLifecycleStatus.CREATED,
                selected_scenario=None,
                opportunity_score=0.0,
                decision_confidence=50,
                supporting_evidence_count=0,
                conflicting_evidence_count=0,
                summary="No active scenarios available for evaluation.",
                explanation=["Inputs validated: Zero active scenarios detected."],
                rejected_scenarios=[],
                score_breakdown=None,
                trade_candidate=None,
                timestamp=now,
            )

        # Step 2: Rank active scenarios
        ranked_scenarios = active_scenarios

        # Step 3: Reject scenarios below policy thresholds
        rejected_scenarios: list[dict] = []
        qualifying_scenarios: list[tuple[ScenarioItem, list[str]]] = []

        for sc in ranked_scenarios:
            score_bd = self.scorer.calculate_score(
                scenario=sc,
                evidence_items=evidence_items,
                composite=composite,
                context=context_resp,
                structure=structure,
                smart_money=smart_money,
            )
            (
                _supp_cnt,
                conf_cnt,
                expl,
            ) = self.conflict_resolver.analyze_evidence_alignment(
                sc, evidence_items
            )
            passed, policy_rejections = self.evaluator.evaluate_policy(
                sc, score_bd, evidence_items, conf_cnt
            )

            if passed:
                qualifying_scenarios.append((sc, expl))
            else:
                rejected_scenarios.append(
                    {
                        "scenario_id": sc.id,
                        "title": sc.title,
                        "reasons": policy_rejections,
                    }
                )

        if not qualifying_scenarios:
            best_sc = ranked_scenarios[0]
            best_bd = self.scorer.calculate_score(
                best_sc, evidence_items, composite, context_resp, structure, smart_money
            )
            return DecisionItem(
                decision_id=str(uuid.uuid4()),
                symbol=symbol,
                timeframe=timeframe,
                status=DecisionState.WAIT,
                lifecycle_status=DecisionLifecycleStatus.CREATED,
                selected_scenario=best_sc.title,
                opportunity_score=best_bd.total_score,
                decision_confidence=best_sc.confidence,
                supporting_evidence_count=len(evidence_items),
                conflicting_evidence_count=0,
                summary="Scenarios exist but failed strict policy criteria thresholds.",
                explanation=[
                    f"Selected candidate '{best_sc.title}' failed policy rules."
                ],
                rejected_scenarios=rejected_scenarios,
                score_breakdown=best_bd,
                trade_candidate=None,
                timestamp=now,
            )

        # Step 4, 5, 6: Select highest-quality scenario & calculate scores
        top_sc, top_expl = qualifying_scenarios[0]
        score_breakdown = self.scorer.calculate_score(
            top_sc, evidence_items, composite, context_resp, structure, smart_money
        )
        supp_count, conf_count, _ = self.conflict_resolver.analyze_evidence_alignment(
            top_sc, evidence_items
        )

        # Step 7: Determine decision state mapping
        if score_breakdown.total_score >= self.policy_config.min_opportunity_score:
            status = DecisionState.TRADE_CANDIDATE
            summary = (
                f"High-quality {top_sc.type} opportunity with strong "
                f"institutional structure and evidence confirmation."
            )
        elif score_breakdown.total_score >= 60.0:
            status = DecisionState.PREPARE
            summary = (
                f"Promising {top_sc.type} scenario preparing for potential trigger."
            )
        elif score_breakdown.total_score >= 50.0:
            status = DecisionState.WATCH
            summary = f"Watch scenario '{top_sc.title}' under development."
        else:
            status = DecisionState.WAIT
            summary = "Wait for higher quality market structure confirmation."

        # Step 8: Build trade candidate if state is TRADE_CANDIDATE
        trade_candidate = None
        if status == DecisionState.TRADE_CANDIDATE:
            has_bull = (
                "Bullish" in top_sc.title or "Expansion" in top_sc.title
            )
            direction = "Bullish" if has_bull else "Bearish"
            entry_zone = (
                "Discount Order Block"
                if direction == "Bullish"
                else "Premium Supply Zone"
            )
            trade_candidate = TradeCandidate(
                candidate_id=str(uuid.uuid4()),
                symbol=symbol,
                timeframe=timeframe,
                direction=direction,
                scenario_title=top_sc.title,
                entry_zone=entry_zone,
                invalidation_price=None,
                target_price=None,
                risk_reward_ratio=2.5,
                timestamp=now,
            )

        return DecisionItem(
            decision_id=str(uuid.uuid4()),
            symbol=symbol,
            timeframe=timeframe,
            status=status,
            lifecycle_status=DecisionLifecycleStatus.CREATED,
            selected_scenario=top_sc.title,
            opportunity_score=score_breakdown.total_score,
            decision_confidence=top_sc.confidence,
            supporting_evidence_count=supp_count,
            conflicting_evidence_count=conf_count,
            summary=summary,
            explanation=top_expl + top_sc.supporting_evidence,
            rejected_scenarios=rejected_scenarios,
            score_breakdown=score_breakdown,
            trade_candidate=trade_candidate,
            timestamp=now,
        )
