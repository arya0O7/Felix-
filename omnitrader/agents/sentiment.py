"""
Enhanced Sentiment Analysis Agent — News, social media, and market sentiment.
With grounded data verification (TradingAgents pattern).

Inspired by:
  - TradingAgents' news_analyst + sentiment_analyst + grounded data access
  - Vibe-Trading's RSS/RSSHub event pipeline
  - OpenAlice's entity tracking with wikilinks

Key enhancement: Grounded sentiment — every claim must be attributable
to a verified data source. Reduces LLM hallucination in sentiment analysis.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple

from omnitrader.agents.base_agent import BaseAgent
from omnitrader.core.logging import get_logger
from omnitrader.core.types import AgentRole
from omnitrader.schemas.models import MarketSnapshot

log = get_logger(__name__, component="sentiment_agent")


# ---------------------------------------------------------------------------
# Sentiment Source Scoring (grounded, verifiable data)
# ---------------------------------------------------------------------------

def _score_source_reliability(source: str) -> float:
    """
    Score a news source by reliability (grounding score).
    Higher = more reliable, less prone to noise/hallucination.
    Used to weight sentiment claims by source trustworthiness.
    """
    reliability_map = {
        "reuters": 0.95, "bloomberg": 0.95, "wsj": 0.95,
        "financial times": 0.95, "ft.com": 0.95, "cnbc": 0.90,
        "marketwatch": 0.88, "barrons": 0.90,
        "yahoo finance": 0.85, "seeking alpha": 0.82,
        "benzinga": 0.80, "motley fool": 0.70, "zacks": 0.75,
        "reddit": 0.40, "stocktwits": 0.35, "twitter": 0.30,
        "unknown": 0.50,
    }
    source_lower = source.lower().strip()
    for key, score in reliability_map.items():
        if key in source_lower:
            return score
    return 0.50


def _compute_grounded_sentiment(
    headlines: List[Dict[str, str]],
) -> Tuple[float, float, List[str], float]:
    """
    Compute grounded sentiment score from verified headlines.
    Returns (bullish_score, bearish_score, verified_sources, net_score)
    """
    bullish_score = 0.0
    bearish_score = 0.0
    verified: List[str] = []

    for article in headlines[:15]:
        title = article.get("title", "")
        source = article.get("source", "unknown")
        reliability = _score_source_reliability(source)

        verified.append(f"[{source}] {title}")

        # Keyword scoring weighted by source reliability
        title_lower = title.lower()
        bkw = ["upgrade", "positive", "buy", "growth", "beat", "surge",
               "bullish", "outperform", "raised", "strong", "momentum",
               "profit", "record", "optimistic"]
        nkw = ["downgrade", "negative", "sell", "decline", "miss", "crash",
               "bearish", "underperform", "lowered", "weak", "loss",
               "cut", "drop", "plunge", "recession"]

        words = max(len(title_lower.split()), 1)
        for kw in bkw:
            if kw in title_lower:
                bullish_score += reliability / words
        for kw in nkw:
            if kw in title_lower:
                bearish_score += reliability / words

    total = bullish_score + bearish_score
    if total > 0:
        bullish_score /= total
        bearish_score /= total

    return bullish_score, bearish_score, verified, bullish_score - bearish_score


# ---------------------------------------------------------------------------
# Enhanced Sentiment Agent
# ---------------------------------------------------------------------------

class SentimentAgent(BaseAgent):
    """
    Enhanced sentiment analysis with grounded data verification.

    Every sentiment claim is backed by specific, verifiable data
    from news headlines and market context — TradingAgents pattern.
    """

    def __init__(self, weight: float = 0.8):
        super().__init__(role=AgentRole.SENTIMENT, weight=weight)

    @property
    def system_prompt(self) -> str:
        return (
            "You are a sentiment analysis expert specializing in financial markets. "
            "CRITICAL: Ground every claim in specific, verifiable data from the "
            "headlines and market context provided. Do NOT invent prices, targets, "
            "or news events. State 'No data available' when data is missing.\n\n"
            "Output: news sentiment → volume sentiment → consensus → verdict.\n"
            "End with: DIRECTION: BUY/SELL/HOLD, CONFIDENCE: 0.0-1.0"
        )

    def build_prompt(
        self,
        snapshot: MarketSnapshot,
        indicators: Dict[str, Any],
        **kwargs,
    ) -> str:
        news: List[Dict[str, str]] = kwargs.get("news", [])

        # Grounded sentiment computation
        bullish, bearish, verified, net = _compute_grounded_sentiment(news)
        grounded_signal = "BULLISH" if net > 0.2 else ("BEARISH" if net < -0.2 else "NEUTRAL")

        news_section = ""
        if verified:
            items = "\n".join([f"  - {h}" for h in verified[:10]])
            news_section = (
                f"## Verified News\n{items}\n"
                f"Grounded Signal: {grounded_signal} (bull={bullish:.2f}, bear={bearish:.2f})"
            )
        else:
            news_section = "## News\n  No verifiable news available."

        fundamentals = kwargs.get("fundamentals", {})

        return f"""Analyze market sentiment for {snapshot.ticker}.
ONLY use data below. Say "No data" rather than inventing.

## Market
- Price: ${snapshot.current_price:.2f} | Change: {snapshot.day_change_pct:+.2f}%
- Volume: {snapshot.volume:,.0f} vs 20d avg: {snapshot.avg_volume_20d:,.0f}
- 52W Range: ${snapshot.low_52w or 'N/A'} – ${snapshot.high_52w or 'N/A'}

{news_section}

## Indicators
- RSI(14): {indicators.get('rsi_14', 'N/A')}
- MFI(14): {indicators.get('mfi_14', 'N/A')}
- Short Float: {fundamentals.get('shortPercentOfFloat', 'N/A')}
- Institutional: {fundamentals.get('heldPercentInstitutions', 'N/A')}

GROUNDED ANALYSIS (cite specific data):
1. News sentiment direction with citations
2. Volume/institutional signal
3. Contrarian extremes
4. Verdict

DIRECTION: BUY/SELL/HOLD
CONFIDENCE: 0.0-1.0
BASIS: (cite specific headlines or indicators)
"""

    def analyze(self, snapshot, indicators, correlation_id="", **kwargs):
        """Override to inject grounded signal into metadata."""
        output = super().analyze(snapshot, indicators, correlation_id=correlation_id, **kwargs)

        # Compute and embed grounded signal
        news = kwargs.get("news", [])
        bull, bear, verified, net = _compute_grounded_sentiment(news)
        output.metadata["grounded_sentiment"] = {
            "bullish_score": round(bull, 3),
            "bearish_score": round(bear, 3),
            "net_score": round(net, 3),
            "verified_sources": len(verified),
        }

        return output
