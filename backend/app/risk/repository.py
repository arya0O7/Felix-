"""Risk Repository."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.risk import CommitteeVoteTable, RiskApprovalTable, RiskPolicyTable
from app.shared.contracts.risk import (
    CommitteeVote,
    CommitteeVoteResult,
    RiskApprovalObject,
    RiskApprovalStatus,
    RiskPolicyConfig,
)


class RiskRepository:
    """Database operations for risk policies and approvals."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_active_policy(self) -> RiskPolicyConfig | None:
        """Get the currently active risk policy from the DB."""
        if not self.session:
            return None
        try:
            stmt = select(RiskPolicyTable).where(RiskPolicyTable.is_active == True)
            result = await self.session.execute(stmt)
            record = result.scalars().first()
            
            if not record:
                return None
                
            return RiskPolicyConfig(
                max_daily_loss_pct=record.max_daily_loss_pct,
                max_weekly_loss_pct=record.max_weekly_loss_pct,
                max_monthly_loss_pct=record.max_monthly_loss_pct,
                max_account_exposure_pct=record.max_account_exposure_pct,
                max_simultaneous_positions=record.max_simultaneous_positions,
                max_position_risk_pct=record.max_position_risk_pct,
                min_reward_risk_ratio=record.min_reward_risk_ratio,
                max_spread_pips=record.max_spread_pips,
                max_slippage_pips=record.max_slippage_pips,
                max_correlation=record.max_correlation,
                news_blackout_minutes_before=record.news_blackout_minutes_before,
                news_blackout_minutes_after=record.news_blackout_minutes_after,
            )
        except Exception:
            return None

    async def save_policy(self, policy: RiskPolicyConfig) -> None:
        """Save a new active policy, deactivating older ones."""
        # Deactivate current
        stmt = select(RiskPolicyTable).where(RiskPolicyTable.is_active == True)
        result = await self.session.execute(stmt)
        current = result.scalars().all()
        for c in current:
            c.is_active = False
            
        new_record = RiskPolicyTable(
            is_active=True,
            max_daily_loss_pct=policy.max_daily_loss_pct,
            max_weekly_loss_pct=policy.max_weekly_loss_pct,
            max_monthly_loss_pct=policy.max_monthly_loss_pct,
            max_account_exposure_pct=policy.max_account_exposure_pct,
            max_simultaneous_positions=policy.max_simultaneous_positions,
            max_position_risk_pct=policy.max_position_risk_pct,
            min_reward_risk_ratio=policy.min_reward_risk_ratio,
            max_spread_pips=policy.max_spread_pips,
            max_slippage_pips=policy.max_slippage_pips,
            max_correlation=policy.max_correlation,
            news_blackout_minutes_before=policy.news_blackout_minutes_before,
            news_blackout_minutes_after=policy.news_blackout_minutes_after,
        )
        self.session.add(new_record)
        await self.session.flush()

    async def save_approval(self, approval: RiskApprovalObject) -> None:
        """Persist a risk approval and its committee votes."""
        approval_record = RiskApprovalTable(
            approval_id=approval.approval_id,
            trade_candidate_id=approval.trade_candidate_id,
            symbol=approval.symbol,
            status=approval.status.value,
            overall_risk_score=approval.overall_risk_score,
            approved_position_size=approval.approved_position_size,
            maximum_allowed_risk=approval.maximum_allowed_risk,
            conditions=approval.conditions,
            summary=approval.summary,
            timestamp=approval.timestamp,
        )
        self.session.add(approval_record)
        
        for vote in approval.committee_votes:
            vote_record = CommitteeVoteTable(
                approval_id=approval.approval_id,
                committee=vote.committee,
                vote=vote.vote.value,
                score=vote.score,
                reason=vote.reason,
            )
            self.session.add(vote_record)
            
        await self.session.flush()
        
    async def get_latest_approval(self, symbol: str | None = None) -> RiskApprovalObject | None:
        """Get the most recent risk approval, optionally filtered by symbol."""
        stmt = select(RiskApprovalTable).order_by(RiskApprovalTable.timestamp.desc())
        if symbol:
            stmt = stmt.where(RiskApprovalTable.symbol == symbol)
        
        result = await self.session.execute(stmt.limit(1))
        record = result.scalars().first()
        
        if not record:
            return None
            
        # Get votes
        vote_stmt = select(CommitteeVoteTable).where(CommitteeVoteTable.approval_id == record.approval_id)
        vote_res = await self.session.execute(vote_stmt)
        vote_records = vote_res.scalars().all()
        
        votes = [
            CommitteeVote(
                committee=v.committee,
                vote=CommitteeVoteResult(v.vote),
                score=v.score,
                reason=v.reason,
            )
            for v in vote_records
        ]
        
        return RiskApprovalObject(
            approval_id=record.approval_id,
            trade_candidate_id=record.trade_candidate_id,
            symbol=record.symbol,
            status=RiskApprovalStatus(record.status),
            overall_risk_score=record.overall_risk_score,
            approved_position_size=record.approved_position_size,
            maximum_allowed_risk=record.maximum_allowed_risk,
            committee_votes=votes,
            conditions=record.conditions,
            summary=record.summary,
            timestamp=record.timestamp,
        )
