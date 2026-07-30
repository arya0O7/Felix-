"""Market Risk Evaluator."""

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


class MarketRiskEvaluator(BaseRiskEvaluator):
    """Evaluates market regime and structural uncertainty."""

    @property
    def name(self) -> str:
        return "MarketRisk"

    def evaluate(
        self,
        candidate: TradeCandidate,
        context: MarketContextResponse,
        account: AccountState,
        portfolio: PortfolioState,
        execution: ExecutionState,
        policy: RiskPolicyConfig,
    ) -> CommitteeVote:
        
        regime = context.regime_detail.regime
        
        if regime in ["Range", "Compression", "News Driven"]:
            return CommitteeVote(
                committee=self.name,
                vote=CommitteeVoteResult.FAIL,
                score=30.0,
                reason=f"Market regime is {regime}, which is unfavorable for risk-taking.",
            )
            
        if regime == "Weak Trend":
            return CommitteeVote(
                committee=self.name,
                vote=CommitteeVoteResult.CONDITIONAL,
                score=60.0,
                reason=f"Market regime is {regime}. Recommend reduced position sizing.",
            )
            
        return CommitteeVote(
            committee=self.name,
            vote=CommitteeVoteResult.PASS,
            score=95.0,
            reason=f"Market regime is {regime}, which supports trade execution.",
        )
