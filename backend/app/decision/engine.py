"""Decision Engine — Core Master Orchestrator.

Evaluates competing market scenarios and evidence facts, applies policy rules,
scores opportunity quality, and produces decision items & trade candidates.
"""

from __future__ import annotations

import logging
from collections import defaultdict

from app.decision.lifecycle import DecisionLifecycleManager
from app.decision.pipeline import DecisionPipeline
from app.decision.timeline import DecisionTimeline
from app.shared.contracts.context import MarketContextResponse
from app.shared.contracts.decision import (
    DecisionItem,
    DecisionPolicyConfig,
    DecisionState,
    TradeCandidate,
)
from app.shared.contracts.evidence import EvidenceResponse
from app.shared.contracts.scenario import ScenarioListResponse
from app.shared.contracts.smart_money import SmartMoneyResponse
from app.shared.contracts.structure import StructureAnalysis

logger = logging.getLogger(__name__)


class DecisionEngine:
    """Master Decision Engine."""

    def __init__(self, policy_config: DecisionPolicyConfig | None = None) -> None:
        self.policy_config = policy_config or DecisionPolicyConfig()
        self.pipeline = DecisionPipeline(policy_config=self.policy_config)
        self.lifecycle = DecisionLifecycleManager()
        self.timeline = DecisionTimeline()

        self._decisions: dict[tuple[str, str], list[DecisionItem]] = defaultdict(list)
        self._trade_candidates: dict[
            tuple[str, str], list[TradeCandidate]
        ] = defaultdict(list)

    def set_policy_config(self, config: DecisionPolicyConfig) -> None:
        """Update decision policy rules dynamically."""
        self.policy_config = config
        self.pipeline.policy_config = config
        self.pipeline.evaluator.config = config
        logger.info("Updated Decision Engine policy config.")

    def evaluate_facts(
        self,
        symbol: str,
        timeframe: str,
        scenarios_resp: ScenarioListResponse | None = None,
        evidence_resp: EvidenceResponse | None = None,
        context_resp: MarketContextResponse | None = None,
        structure: StructureAnalysis | None = None,
        smart_money: SmartMoneyResponse | None = None,
    ) -> DecisionItem:
        """Run Decision Pipeline and record state and audit log."""
        scope = (symbol, timeframe)
        decision = self.pipeline.run_pipeline(
            symbol=symbol,
            timeframe=timeframe,
            scenarios_resp=scenarios_resp,
            evidence_resp=evidence_resp,
            context_resp=context_resp,
            structure=structure,
            smart_money=smart_money,
        )

        self._decisions[scope].append(decision)

        if decision.trade_candidate:
            self._trade_candidates[scope].append(decision.trade_candidate)

        self.timeline.record_event(
            decision_id=decision.decision_id,
            symbol=symbol,
            timeframe=timeframe,
            event_type="CREATED",
            new_status=decision.status,
            new_score=decision.opportunity_score,
            reason=decision.summary,
        )

        return decision

    def get_latest_decision(self, symbol: str, timeframe: str) -> DecisionItem | None:
        """Get latest decision for symbol and timeframe."""
        scope = (symbol, timeframe)
        decisions = self._decisions.get(scope, [])
        return decisions[-1] if decisions else None

    def get_active_decisions(self, symbol: str, timeframe: str) -> list[DecisionItem]:
        """Get active decisions (TRADE_CANDIDATE, PREPARE, WATCH)."""
        scope = (symbol, timeframe)
        active_states = (
            DecisionState.TRADE_CANDIDATE,
            DecisionState.PREPARE,
            DecisionState.WATCH,
        )
        return [d for d in self._decisions.get(scope, []) if d.status in active_states]

    def get_trade_candidates(self, symbol: str, timeframe: str) -> list[TradeCandidate]:
        """Get generated trade candidates for symbol/timeframe."""
        scope = (symbol, timeframe)
        return list(self._trade_candidates.get(scope, []))
