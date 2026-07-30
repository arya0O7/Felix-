"""Risk Engine Orchestrator."""

from app.core import clock
from app.risk.committee import RiskCommittee
from app.risk.policy import RiskPolicyEngine
from app.shared.contracts.context import MarketContextResponse
from app.shared.contracts.decision import TradeCandidate
from app.shared.contracts.risk import (
    AccountState,
    CommitteeVoteResult,
    ExecutionState,
    PortfolioState,
    RiskApprovalObject,
    RiskApprovalStatus,
)


class RiskEngine:
    """Master orchestrator for institutional risk approval."""
    
    def __init__(self, policy_engine: RiskPolicyEngine | None = None):
        self.committee = RiskCommittee()
        self.policy_engine = policy_engine or RiskPolicyEngine()
        
    async def evaluate_trade_candidate(
        self,
        candidate: TradeCandidate,
        context: MarketContextResponse,
        account: AccountState,
        portfolio: PortfolioState,
        execution: ExecutionState,
    ) -> RiskApprovalObject:
        """Evaluate a trade candidate against all risk parameters."""
        
        # Load active risk policies
        policy = await self.policy_engine.get_active_policy()
        
        # Collect committee votes
        votes = self.committee.evaluate_candidate(
            candidate=candidate,
            context=context,
            account=account,
            portfolio=portfolio,
            execution=execution,
            policy=policy,
        )
        
        # Calculate overall score and status
        vetoes = [v for v in votes if v.vote == CommitteeVoteResult.VETO]
        fails = [v for v in votes if v.vote == CommitteeVoteResult.FAIL]
        conditionals = [v for v in votes if v.vote == CommitteeVoteResult.CONDITIONAL]
        
        overall_score = sum(v.score for v in votes) / len(votes) if votes else 0.0
        conditions = [v.reason for v in conditionals]
        
        status = RiskApprovalStatus.APPROVED
        summary = "Trade approved under current portfolio constraints."
        approved_position_size = policy.max_position_risk_pct  # Defaults to max risk
        
        if vetoes:
            status = RiskApprovalStatus.REJECTED
            summary = "Trade REJECTED due to absolute risk veto."
            approved_position_size = 0.0
            conditions.extend([v.reason for v in vetoes])
        elif fails:
            status = RiskApprovalStatus.REJECTED
            summary = "Trade REJECTED due to failed risk evaluations."
            approved_position_size = 0.0
            conditions.extend([v.reason for v in fails])
        elif conditionals:
            status = RiskApprovalStatus.CONDITIONAL_APPROVAL
            summary = "Trade CONDITIONALLY APPROVED. Proceed with caution."
            # Example: Cut risk size in half if there are conditional warnings
            approved_position_size = max(0.1, policy.max_position_risk_pct * 0.5)
            
        return RiskApprovalObject(
            trade_candidate_id=candidate.candidate_id,
            symbol=candidate.symbol,
            status=status,
            overall_risk_score=round(overall_score, 2),
            approved_position_size=round(approved_position_size, 2),
            maximum_allowed_risk=policy.max_position_risk_pct,
            committee_votes=votes,
            conditions=conditions,
            summary=summary,
            timestamp=clock.now(),
        )
