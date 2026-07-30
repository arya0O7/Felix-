"""Drawdown Risk Evaluator."""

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


class DrawdownRiskEvaluator(BaseRiskEvaluator):
    """Evaluates daily, weekly, and monthly drawdown limits."""

    @property
    def name(self) -> str:
        return "DrawdownRisk"

    def evaluate(
        self,
        candidate: TradeCandidate,
        context: MarketContextResponse,
        account: AccountState,
        portfolio: PortfolioState,
        execution: ExecutionState,
        policy: RiskPolicyConfig,
    ) -> CommitteeVote:
        
        if account.daily_drawdown_pct >= policy.max_daily_loss_pct:
            return CommitteeVote(
                committee=self.name,
                vote=CommitteeVoteResult.VETO,
                score=0.0,
                reason=f"Maximum daily drawdown reached ({account.daily_drawdown_pct}% / {policy.max_daily_loss_pct}%)",
            )
            
        if account.weekly_drawdown_pct >= policy.max_weekly_loss_pct:
            return CommitteeVote(
                committee=self.name,
                vote=CommitteeVoteResult.VETO,
                score=0.0,
                reason=f"Maximum weekly drawdown reached ({account.weekly_drawdown_pct}% / {policy.max_weekly_loss_pct}%)",
            )
            
        if account.monthly_drawdown_pct >= policy.max_monthly_loss_pct:
            return CommitteeVote(
                committee=self.name,
                vote=CommitteeVoteResult.VETO,
                score=0.0,
                reason=f"Maximum monthly drawdown reached ({account.monthly_drawdown_pct}% / {policy.max_monthly_loss_pct}%)",
            )
            
        return CommitteeVote(
            committee=self.name,
            vote=CommitteeVoteResult.PASS,
            score=100.0,
            reason="Account drawdown is within acceptable limits",
        )
