"""Volatility Risk Evaluator."""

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


class VolatilityRiskEvaluator(BaseRiskEvaluator):
    """Evaluates ATR percentiles and volatility spikes."""

    @property
    def name(self) -> str:
        return "VolatilityRisk"

    def evaluate(
        self,
        candidate: TradeCandidate,
        context: MarketContextResponse,
        account: AccountState,
        portfolio: PortfolioState,
        execution: ExecutionState,
        policy: RiskPolicyConfig,
    ) -> CommitteeVote:
        
        atr_pct = context.volatility_detail.atr_percentile
        is_spiking = context.volatility_detail.abnormal_volatility
        
        if is_spiking:
            return CommitteeVote(
                committee=self.name,
                vote=CommitteeVoteResult.FAIL,
                score=25.0,
                reason="Volatility is currently spiking, presenting unpredictable risk.",
            )
            
        if atr_pct > 95.0:
            return CommitteeVote(
                committee=self.name,
                vote=CommitteeVoteResult.CONDITIONAL,
                score=50.0,
                reason=f"Volatility is abnormally high ({atr_pct:.1f}th percentile). Suggest widened stops and reduced sizing.",
            )
            
        if atr_pct < 10.0:
            return CommitteeVote(
                committee=self.name,
                vote=CommitteeVoteResult.CONDITIONAL,
                score=60.0,
                reason=f"Volatility is abnormally low ({atr_pct:.1f}th percentile). Breakout risk is elevated.",
            )
            
        return CommitteeVote(
            committee=self.name,
            vote=CommitteeVoteResult.PASS,
            score=90.0,
            reason=f"Volatility is normal ({atr_pct:.1f}th percentile).",
        )
