"""Indicator Evidence Extractor.

Extracts normalized EvidenceItem objects from technical indicator inputs.
Indicators act purely as supporting evidence objects in Hermes X.
"""

from __future__ import annotations

import hashlib
from datetime import datetime

from app.shared.contracts.evidence import EvidenceItem


class IndicatorEvidenceExtractor:
    """Extracts indicator evidence items."""

    def extract_ema_alignment(
        self,
        symbol: str,
        timeframe: str,
        alignment: str,
        timestamp: datetime,
    ) -> EvidenceItem | None:
        """Extract EMA alignment evidence (e.g. Bullish Alignment of 20/50/200 EMA)."""
        if alignment not in ("Bullish", "Bearish"):
            return None

        ev_id = hashlib.md5(
            f"ind:ema:{symbol}:{timeframe}:{timestamp.isoformat()}".encode()
        ).hexdigest()
        return EvidenceItem(
            id=ev_id,
            category="Indicators",
            name=f"EMA Multi-Timeframe {alignment} Alignment",
            direction=alignment,  # type: ignore[arg-type]
            strength=80,
            confidence=85,
            weight=0.15,
            reason=(
                f"Moving averages (EMA 20/50/200) exhibit full "
                f"{alignment.lower()} alignment."
            ),
            timestamp=timestamp,
            timeframe=timeframe,
        )

    def extract_rsi_momentum(
        self,
        symbol: str,
        timeframe: str,
        rsi_val: float,
        timestamp: datetime,
    ) -> EvidenceItem | None:
        """Extract RSI momentum evidence."""
        if rsi_val >= 60.0:
            direction = "Bullish"
            reason = f"RSI indicates bullish momentum ({rsi_val:.1f} > 60)."
        elif rsi_val <= 40.0:
            direction = "Bearish"
            reason = f"RSI indicates bearish momentum ({rsi_val:.1f} < 40)."
        else:
            return None

        ev_id = hashlib.md5(
            f"ind:rsi:{symbol}:{timeframe}:{timestamp.isoformat()}".encode()
        ).hexdigest()
        return EvidenceItem(
            id=ev_id,
            category="Indicators",
            name=f"RSI Momentum ({direction})",
            direction=direction,
            strength=75,
            confidence=80,
            weight=0.15,
            reason=reason,
            timestamp=timestamp,
            timeframe=timeframe,
        )
