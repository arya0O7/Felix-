"""
Crypto market analysis agent — on-chain data, network metrics, market structure.
"""

from __future__ import annotations

from typing import Any, Dict

from omnitrader.agents.base_agent import BaseAgent
from omnitrader.core.types import AgentRole
from omnitrader.schemas.models import AgentOutput, MarketSnapshot


class CryptoAgent(BaseAgent):
    """Specialist in cryptocurrency market analysis."""

    def __init__(self, weight: float = 0.5):
        super().__init__(role=AgentRole.RISK, weight=weight)
        self.name = "crypto"

    @property
    def system_prompt(self) -> str:
        return (
            "You are a crypto market specialist. Analyze cryptocurrency data "
            "including on-chain metrics, network activity, market structure, "
            "and regulatory context. Crypto is 24/7 with unique volatility patterns. "
            "End with BUY/SELL/HOLD and a confidence score (0-1)."
        )

    def build_prompt(
        self,
        snapshot: MarketSnapshot,
        indicators: Dict[str, Any],
        **kwargs,
    ) -> str:
        return (
            f"Crypto analysis for {snapshot.ticker} at ${snapshot.current_price:.2f}:\n"
            f"- 24h Volume: {kwargs.get('volume_24h', 'N/A')}\n"
            f"- Market Cap: {kwargs.get('market_cap', 'N/A')}\n"
            f"- Dominance: {kwargs.get('dominance', 'N/A')}%\n\n"
            "Analyze from a crypto-native perspective. Consider market structure, "
            "liquidity, regulatory news, and on-chain signals."
        )


from omnitrader.core.orchestrator import _AGENT_MAP
_AGENT_MAP["crypto"] = CryptoAgent
