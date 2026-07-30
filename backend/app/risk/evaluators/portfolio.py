"""Portfolio Risk Evaluator."""

from app.risk.evaluators.base import BaseRiskEvaluator
from app.shared.contracts.context import MarketContextResponse
from app.shared.contracts.decision import TradeCandidate
from app.shared.contracts.risk import (
    AccountState,
    CommitteeVote,
    CommitteeVoteResult,
    ExecutionState,
    PortfolioState,
    RiskPolicyConfig,
)


class PortfolioRiskEvaluator(BaseRiskEvaluator):
    """Evaluates total exposure, capital allocation, and concentration."""

    @property
    def name(self) -> str:
        return "PortfolioRisk"

    def evaluate(
        self,
        candidate: TradeCandidate,
        context: MarketContextResponse,
        account: AccountState,
        portfolio: PortfolioState,
        execution: ExecutionState,
        policy: RiskPolicyConfig,
    ) -> CommitteeVote:
        
        # Check max simultaneous positions
        if len(portfolio.active_positions) >= policy.max_simultaneous_positions:
            return CommitteeVote(
                committee=self.name,
                vote=CommitteeVoteResult.VETO,
                score=0.0,
                reason=f"Maximum simultaneous positions reached ({len(portfolio.active_positions)}/{policy.max_simultaneous_positions})",
            )
            
        # Check if we already have a position open for this symbol
        for pos in portfolio.active_positions:
            if pos.symbol == candidate.symbol:
                return CommitteeVote(
                    committee=self.name,
                    vote=CommitteeVoteResult.FAIL,
                    score=20.0,
                    reason=f"Already have an active position open for {candidate.symbol}",
                )
                
        # Check total account exposure
        if portfolio.total_exposure_pct >= policy.max_account_exposure_pct:
            return CommitteeVote(
                committee=self.name,
                vote=CommitteeVoteResult.VETO,
                score=0.0,
                reason=f"Maximum account exposure reached ({portfolio.total_exposure_pct}% / {policy.max_account_exposure_pct}%)",
            )
            
        return CommitteeVote(
            committee=self.name,
            vote=CommitteeVoteResult.PASS,
            score=100.0,
            reason="Portfolio risk within acceptable limits",
        )
