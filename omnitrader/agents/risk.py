"""
Risk Management Agent — Position sizing, drawdown, and portfolio risk.

Inspired by:
  - TradingAgents' risk management debate system (aggressive/conservative/neutral)
  - NautilusTrader's risk controller architecture
"""

from __future__ import annotations

from typing import Any, Dict

from omnitrader.agents.base_agent import BaseAgent
from omnitrader.core.types import AgentRole
from omnitrader.schemas.models import MarketSnapshot, PortfolioState


class RiskAgent(BaseAgent):
    """
    Risk management specialist — evaluates trade proposals against
    portfolio constraints, drawdown limits, and risk/reward profiles.
    """

    def __init__(self, weight: float = 1.2):
        super().__init__(role=AgentRole.RISK, weight=weight)

    @property
    def system_prompt(self) -> str:
        return (
            "You are a senior risk manager with expertise in portfolio risk, "
            "position sizing, drawdown management, and risk/reward optimization. "
            "You evaluate proposed trades against risk parameters and recommend "
            "adjustments. You are cautious but not paralyzed — good risk management "
            "enables profitable trading, it doesn't prevent it. "
            "End with: Direction: BUY/SELL/HOLD and Confidence: 0.0-1.0"
        )

    def build_prompt(
        self,
        snapshot: MarketSnapshot,
        indicators: Dict[str, Any],
        **kwargs,
    ) -> str:
        portfolio: PortfolioState = kwargs.get("portfolio", PortfolioState())
        proposed_direction = kwargs.get("proposed_direction", "UNKNOWN")
        proposed_confidence = kwargs.get("proposed_confidence", 0.5)

        existing_position = portfolio.positions.get(snapshot.ticker, 0)
        position_value = existing_position * snapshot.current_price

        return f"""Risk assessment for proposed {proposed_direction} on {snapshot.ticker}:

## Proposed Trade
- Direction: {proposed_direction}
- Confidence: {proposed_confidence:.2f}
- Current Price: ${snapshot.current_price:.2f}

## Current Portfolio
- Cash: ${portfolio.cash:,.2f}
- Total Value: ${portfolio.total_value:,.2f}
- Unrealized P&L: ${portfolio.unrealized_pnl:,.2f}
- Realized P&L: ${portfolio.realized_pnl:,.2f}
- Trade Count: {portfolio.trade_count}
- Win Rate: {portfolio.win_rate:.1%}
- Existing Position in {snapshot.ticker}: {existing_position} shares (${position_value:,.2f})

## Risk Metrics
- Beta: {snapshot.beta or 'N/A'}
- ATR (14): {indicators.get('atr_14', 'N/A')}
- 20-Day Volatility: {indicators.get('volatility_20d', 'N/A')}%
- Bollinger Width: {indicators.get('bb_width', 'N/A')}%
- Volume Ratio: {indicators.get('volume_ratio', 'N/A')}
- Day Change: {snapshot.day_change_pct:+.2f}%

Evaluate:
1. Position sizing — Is this trade appropriately sized for the portfolio?
2. Concentration risk — Would this overweight one position?
3. Volatility risk — Is current volatility too high for the proposed size?
4. Drawdown risk — Could this trade breach maximum drawdown limits?
5. Risk/reward — Is the potential reward worth the risk?
6. Correlation — Does this add diversification or increase concentration?

Provide your risk assessment with key factors as bullet points, then end with:
Direction: BUY or SELL or HOLD
Confidence: (a number from 0.0 to 1.0)
"""
