"""Liquidity Risk Evaluator."""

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


class LiquidityRiskEvaluator(BaseRiskEvaluator):
    """Evaluates spread and session liquidity."""

    @property
    def name(self) -> str:
        return "LiquidityRisk"

    def evaluate(
        self,
        candidate: TradeCandidate,
        context: MarketContextResponse,
        account: AccountState,
        portfolio: PortfolioState,
        execution: ExecutionState,
        policy: RiskPolicyConfig,
    ) -> CommitteeVote:
        
        # We rely on ExecutionState for real-time spread data
        spread = execution.current_spread_pips
        if spread > policy.max_spread_pips:
            return CommitteeVote(
                committee=self.name,
                vote=CommitteeVoteResult.FAIL,
                score=10.0,
                reason=f"Current spread ({spread} pips) exceeds maximum allowed ({policy.max_spread_pips} pips).",
            )
            
        session = context.session_detail.session
        if "Asian" in session:
            # Just an example of how session might impact liquidity scoring
            return CommitteeVote(
                committee=self.name,
                vote=CommitteeVoteResult.CONDITIONAL,
                score=65.0,
                reason=f"Current session ({session}) traditionally has lower liquidity. Execution slippage risk elevated.",
            )
            
        return CommitteeVote(
            committee=self.name,
            vote=CommitteeVoteResult.PASS,
            score=90.0,
            reason=f"Spread ({spread} pips) and session ({session}) are within optimal liquidity parameters.",
        )
