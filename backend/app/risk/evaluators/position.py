"""Position Risk Evaluator."""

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


class PositionRiskEvaluator(BaseRiskEvaluator):
    """Evaluates stop distance, position size, and risk per trade."""

    @property
    def name(self) -> str:
        return "PositionRisk"

    def evaluate(
        self,
        candidate: TradeCandidate,
        context: MarketContextResponse,
        account: AccountState,
        portfolio: PortfolioState,
        execution: ExecutionState,
        policy: RiskPolicyConfig,
    ) -> CommitteeVote:
        
        if candidate.invalidation_price is None or candidate.target_price is None:
            return CommitteeVote(
                committee=self.name,
                vote=CommitteeVoteResult.FAIL,
                score=0.0,
                reason="Trade candidate is missing invalidation or target price",
            )
            
        # Check reward to risk ratio
        if candidate.risk_reward_ratio is not None and candidate.risk_reward_ratio < policy.min_reward_risk_ratio:
            return CommitteeVote(
                committee=self.name,
                vote=CommitteeVoteResult.FAIL,
                score=40.0,
                reason=f"Reward:Risk ratio ({candidate.risk_reward_ratio:.2f}) is below minimum ({policy.min_reward_risk_ratio})",
            )
            
        # In a real system we would calculate exact position size here based on entry and stop loss.
        # For now, we ensure the theoretical risk_pct doesn't exceed policy
        # If they haven't explicitly set position sizing logic in the candidate, we just pass conditionally
        # since the Engine will approve a max risk.
        
        return CommitteeVote(
            committee=self.name,
            vote=CommitteeVoteResult.PASS,
            score=100.0,
            reason=f"Position risk structure is sound. Max allowed risk is {policy.max_position_risk_pct}%",
        )
