"""Market Context Evidence Extractor.

Extracts normalized EvidenceItem objects from MarketContextResponse.
"""

from __future__ import annotations

import hashlib

from app.shared.contracts.context import MarketContextResponse
from app.shared.contracts.evidence import EvidenceItem


class ContextEvidenceExtractor:
    """Extracts market context evidence items."""

    def extract_evidence(self, ctx: MarketContextResponse) -> list[EvidenceItem]:
        """Extract evidence items from MarketContextResponse."""
        items: list[EvidenceItem] = []
        sym = ctx.symbol
        tf = ctx.timeframe
        ts = ctx.timestamp

        regime = ctx.regime_detail
        session = ctx.session_detail
        volatility = ctx.volatility_detail
        participation = ctx.participation_detail

        # 1. Market Regime Evidence
        if regime.regime in ("Strong Trend", "Weak Trend", "Breakout"):
            direction = "Bullish"
            ev_id = hashlib.md5(
                f"ctx:regime:{sym}:{tf}:{ts.isoformat()}".encode()
            ).hexdigest()
            items.append(
                EvidenceItem(
                    id=ev_id,
                    category="MarketContext",
                    name=f"Regime: {regime.regime}",
                    direction=direction,
                    strength=regime.confidence,
                    confidence=regime.confidence,
                    weight=0.20,
                    reason=f"Current market regime classified as {regime.regime}.",
                    timestamp=ts,
                    timeframe=tf,
                )
            )

        high_liquidity_sessions = ("London Session", "New York Session")
        if session.is_overlap or session.session in high_liquidity_sessions:
            ev_id = hashlib.md5(
                f"ctx:session:{sym}:{tf}:{ts.isoformat()}".encode()
            ).hexdigest()
            items.append(
                EvidenceItem(
                    id=ev_id,
                    category="MarketContext",
                    name=f"Trading Session: {session.session}",
                    direction="Neutral",
                    strength=85,
                    confidence=90,
                    weight=0.20,
                    reason=(
                        f"Operating during high liquidity {session.session} "
                        f"({session.expected_liquidity} liquidity profile)."
                    ),
                    timestamp=ts,
                    timeframe=tf,
                )
            )

        # 3. Volatility Expansion / High Volatility Evidence
        if volatility.is_expanding or volatility.regime in ("High", "Extreme"):
            ev_id = hashlib.md5(
                f"ctx:vol:{sym}:{tf}:{ts.isoformat()}".encode()
            ).hexdigest()
            items.append(
                EvidenceItem(
                    id=ev_id,
                    category="MarketContext",
                    name=f"Volatility State: {volatility.regime}",
                    direction="Neutral",
                    strength=volatility.score,
                    confidence=85,
                    weight=0.20,
                    reason=(
                        f"Volatility score is {volatility.score} "
                        f"(ATR Percentile: {volatility.atr_percentile:.1f}%)."
                    ),
                    timestamp=ts,
                    timeframe=tf,
                )
            )

        # 4. Participation Evidence
        if participation.classification == "Institutional Heavy":
            ev_id = hashlib.md5(
                f"ctx:part:{sym}:{tf}:{ts.isoformat()}".encode()
            ).hexdigest()
            items.append(
                EvidenceItem(
                    id=ev_id,
                    category="Participation",
                    name="Institutional Heavy Participation",
                    direction="Neutral",
                    strength=participation.score,
                    confidence=88,
                    weight=0.10,
                    reason=(
                        f"Relative Volume (RVOL) is "
                        f"{participation.relative_volume:.2f}."
                    ),
                    timestamp=ts,
                    timeframe=tf,
                )
            )

        return items
