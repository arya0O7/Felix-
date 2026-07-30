"""Decision Repository — Persistence & Query Layer.

Handles database storage and retrieval of decisions, trade candidates,
timeline audit logs, and policy configurations. Supports historical replay.
"""

from __future__ import annotations

import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.decision import (
    DecisionModel,
    DecisionTimelineModel,
    TradeCandidateModel,
)
from app.shared.contracts.decision import (
    DecisionItem,
    OpportunityScoreBreakdown,
    TradeCandidate,
)

logger = logging.getLogger(__name__)


class DecisionRepository:
    """Async database repository for Decision Engine data."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def save_decision(self, decision: DecisionItem) -> None:
        """Persist or update decision record."""
        stmt = select(DecisionModel).where(DecisionModel.id == decision.decision_id)
        res = await self.session.execute(stmt)
        existing = res.scalar_one_or_none()

        breakdown_dict = (
            decision.score_breakdown.model_dump(mode="json")
            if decision.score_breakdown
            else None
        )

        if existing:
            existing.status = decision.status
            existing.lifecycle_status = decision.lifecycle_status
            existing.opportunity_score = decision.opportunity_score
            existing.explanation = decision.explanation
            existing.score_breakdown = breakdown_dict
        else:
            model = DecisionModel(
                id=decision.decision_id,
                symbol=decision.symbol,
                timeframe=decision.timeframe,
                status=decision.status,
                lifecycle_status=decision.lifecycle_status,
                selected_scenario=decision.selected_scenario,
                opportunity_score=decision.opportunity_score,
                decision_confidence=decision.decision_confidence,
                supporting_evidence_count=decision.supporting_evidence_count,
                conflicting_evidence_count=decision.conflicting_evidence_count,
                summary=decision.summary,
                explanation=decision.explanation,
                rejected_scenarios=decision.rejected_scenarios,
                score_breakdown=breakdown_dict,
                timestamp=decision.timestamp,
            )
            self.session.add(model)

        if decision.trade_candidate:
            await self.save_trade_candidate(decision.trade_candidate)

        await self.session.commit()

    async def save_trade_candidate(self, candidate: TradeCandidate) -> None:
        """Persist trade candidate record."""
        stmt = select(TradeCandidateModel).where(
            TradeCandidateModel.id == candidate.candidate_id
        )
        res = await self.session.execute(stmt)
        existing = res.scalar_one_or_none()

        if not existing:
            model = TradeCandidateModel(
                id=candidate.candidate_id,
                decision_id=candidate.candidate_id,
                symbol=candidate.symbol,
                timeframe=candidate.timeframe,
                direction=candidate.direction,
                scenario_title=candidate.scenario_title,
                entry_zone=candidate.entry_zone,
                invalidation_price=candidate.invalidation_price,
                target_price=candidate.target_price,
                risk_reward_ratio=candidate.risk_reward_ratio,
                timestamp=candidate.timestamp,
            )
            self.session.add(model)

    async def save_timeline_entry(
        self,
        decision_id: str,
        symbol: str,
        timeframe: str,
        event_type: str,
        new_status: str,
        new_score: float,
        reason: str,
        old_status: str | None = None,
        old_score: float | None = None,
        timestamp=None,
    ) -> None:
        """Persist decision timeline entry."""
        model = DecisionTimelineModel(
            decision_id=decision_id,
            symbol=symbol,
            timeframe=timeframe,
            event_type=event_type,
            old_status=old_status,
            new_status=new_status,
            old_score=old_score,
            new_score=new_score,
            reason=reason,
            timestamp=timestamp,
        )
        self.session.add(model)
        await self.session.commit()

    async def get_latest_decision(
        self, symbol: str, timeframe: str
    ) -> DecisionItem | None:
        """Fetch latest decision record."""
        stmt = (
            select(DecisionModel)
            .where(
                DecisionModel.symbol == symbol,
                DecisionModel.timeframe == timeframe,
            )
            .order_by(DecisionModel.timestamp.desc())
            .limit(1)
        )
        res = await self.session.execute(stmt)
        r = res.scalar_one_or_none()
        if not r:
            return None

        bd = (
            OpportunityScoreBreakdown(**r.score_breakdown)
            if r.score_breakdown
            else None
        )
        return DecisionItem(
            decision_id=r.id,
            symbol=r.symbol,
            timeframe=r.timeframe,
            status=r.status,
            lifecycle_status=r.lifecycle_status,
            selected_scenario=r.selected_scenario,
            opportunity_score=r.opportunity_score,
            decision_confidence=r.decision_confidence,
            supporting_evidence_count=r.supporting_evidence_count,
            conflicting_evidence_count=r.conflicting_evidence_count,
            summary=r.summary,
            explanation=r.explanation,
            rejected_scenarios=r.rejected_scenarios,
            score_breakdown=bd,
            timestamp=r.timestamp,
        )

    async def get_active_decisions(
        self, symbol: str, timeframe: str
    ) -> list[DecisionItem]:
        """Fetch active decisions (TRADE_CANDIDATE, PREPARE, WATCH)."""
        stmt = (
            select(DecisionModel)
            .where(
                DecisionModel.symbol == symbol,
                DecisionModel.timeframe == timeframe,
                DecisionModel.status.in_(["TRADE_CANDIDATE", "PREPARE", "WATCH"]),
            )
            .order_by(DecisionModel.opportunity_score.desc())
        )
        res = await self.session.execute(stmt)
        rows = res.scalars().all()
        return [
            DecisionItem(
                decision_id=r.id,
                symbol=r.symbol,
                timeframe=r.timeframe,
                status=r.status,
                lifecycle_status=r.lifecycle_status,
                selected_scenario=r.selected_scenario,
                opportunity_score=r.opportunity_score,
                decision_confidence=r.decision_confidence,
                supporting_evidence_count=r.supporting_evidence_count,
                conflicting_evidence_count=r.conflicting_evidence_count,
                summary=r.summary,
                explanation=r.explanation,
                rejected_scenarios=r.rejected_scenarios,
                score_breakdown=OpportunityScoreBreakdown(**r.score_breakdown)
                if r.score_breakdown
                else None,
                timestamp=r.timestamp,
            )
            for r in rows
        ]

    async def get_trade_candidates(
        self, symbol: str, timeframe: str
    ) -> list[TradeCandidate]:
        """Fetch active trade candidates."""
        stmt = (
            select(TradeCandidateModel)
            .where(
                TradeCandidateModel.symbol == symbol,
                TradeCandidateModel.timeframe == timeframe,
            )
            .order_by(TradeCandidateModel.timestamp.desc())
        )
        res = await self.session.execute(stmt)
        rows = res.scalars().all()
        return [
            TradeCandidate(
                candidate_id=r.id,
                symbol=r.symbol,
                timeframe=r.timeframe,
                direction=r.direction,
                scenario_title=r.scenario_title,
                entry_zone=r.entry_zone,
                invalidation_price=r.invalidation_price,
                target_price=r.target_price,
                risk_reward_ratio=r.risk_reward_ratio,
                timestamp=r.timestamp,
            )
            for r in rows
        ]

    async def get_decision_history(
        self, symbol: str, timeframe: str, limit: int = 50
    ) -> list[dict]:
        """Fetch historical decision timeline audit records for replay."""
        if not self.session:
            return []
        try:
            stmt = (
                select(DecisionTimelineModel)
                .where(
                    DecisionTimelineModel.symbol == symbol,
                    DecisionTimelineModel.timeframe == timeframe,
                )
                .order_by(DecisionTimelineModel.timestamp.desc())
                .limit(limit)
            )
            res = await self.session.execute(stmt)
            rows = res.scalars().all()
            return [
                {
                    "id": r.id,
                    "decision_id": r.decision_id,
                    "symbol": r.symbol,
                    "timeframe": r.timeframe,
                    "event_type": r.event_type,
                    "old_status": r.old_status,
                    "new_status": r.new_status,
                    "old_score": r.old_score,
                    "new_score": r.new_score,
                    "reason": r.reason,
                    "timestamp": r.timestamp.isoformat() if r.timestamp else None,
                }
                for r in rows
            ]
        except Exception:
            return []
