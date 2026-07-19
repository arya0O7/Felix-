"""
Fundamental Analysis Agent — Financial statements, valuation, and company health.

Inspired by TradingAgents' fundamentals_analyst.py which uses
balance sheets, cash flows, income statements, and company profiles.
"""

from __future__ import annotations

from typing import Any, Dict

from omnitrader.agents.base_agent import BaseAgent
from omnitrader.core.types import AgentRole
from omnitrader.schemas.models import MarketSnapshot


class FundamentalAgent(BaseAgent):
    """
    Specialist agent evaluating company fundamentals — financials,
    valuation metrics, growth trajectory, and competitive positioning.
    """

    def __init__(self, weight: float = 1.0):
        super().__init__(role=AgentRole.FUNDAMENTAL, weight=weight)

    @property
    def system_prompt(self) -> str:
        return (
            "You are a senior fundamental analyst with deep expertise in "
            "financial statement analysis, valuation modeling, and competitive "
            "strategy. You evaluate P/E, P/B, PEG, DCF, revenue growth, margins, "
            "cash flow quality, debt levels, and management effectiveness. "
            "Provide specific, evidence-backed insights. "
            "End with: Direction: BUY/SELL/HOLD and Confidence: 0.0-1.0"
        )

    def build_prompt(
        self,
        snapshot: MarketSnapshot,
        indicators: Dict[str, Any],
        **kwargs,
    ) -> str:
        # Attempt to get financial info from kwargs or snapshot
        info = kwargs.get("fundamentals", {})

        return f"""Analyze the fundamental health of {snapshot.ticker}:

## Market Data
- Current Price: ${snapshot.current_price:.2f}
- Market Cap: ${snapshot.market_cap or 0:,.0f}
- P/E Ratio: {snapshot.pe_ratio or 'N/A'}
- Beta: {snapshot.beta or 'N/A'}
- 52-Week High: ${snapshot.high_52w or 0:.2f}
- 52-Week Low: ${snapshot.low_52w or 0:.2f}

## Financial Metrics (if available)
- Revenue: {info.get('totalRevenue', 'N/A')}
- Net Income: {info.get('netIncome', 'N/A')}
- Profit Margin: {info.get('profitMargins', 'N/A')}
- Operating Margin: {info.get('operatingMargins', 'N/A')}
- Return on Equity: {info.get('returnOnEquity', 'N/A')}
- Debt to Equity: {info.get('debtToEquity', 'N/A')}
- Current Ratio: {info.get('currentRatio', 'N/A')}
- Free Cash Flow: {info.get('freeCashflow', 'N/A')}
- Revenue Growth: {info.get('revenueGrowth', 'N/A')}
- Earnings Growth: {info.get('earningsGrowth', 'N/A')}
- Dividend Yield: {info.get('dividendYield', 'N/A')}
- Forward P/E: {info.get('forwardPE', 'N/A')}
- PEG Ratio: {info.get('pegRatio', 'N/A')}
- Price to Book: {info.get('priceToBook', 'N/A')}
- Enterprise Value: {info.get('enterpriseValue', 'N/A')}
- Sector: {info.get('sector', 'N/A')}
- Industry: {info.get('industry', 'N/A')}

Evaluate the company on:
1. Valuation — Is the stock fairly valued, overvalued, or undervalued?
2. Growth — Revenue and earnings trajectory
3. Profitability — Margin quality and ROE
4. Financial health — Debt levels, current ratio, cash flow
5. Competitive positioning — Moat, market share, industry trends

Provide your analysis with key factors as bullet points, then end with:
Direction: BUY or SELL or HOLD
Confidence: (a number from 0.0 to 1.0)
"""
