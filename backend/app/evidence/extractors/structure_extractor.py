"""Market Structure Evidence Extractor.

Extracts normalized EvidenceItem objects from StructureAnalysis.
"""

from __future__ import annotations

import hashlib

from app.shared.contracts.evidence import EvidenceItem
from app.shared.contracts.structure import StructureAnalysis


class StructureEvidenceExtractor:
    """Extracts market structure evidence items."""

    def extract_evidence(self, analysis: StructureAnalysis) -> list[EvidenceItem]:
        """Extract evidence items from StructureAnalysis."""
        items: list[EvidenceItem] = []
        sym = analysis.symbol
        tf = analysis.timeframe
        ts = analysis.timestamp

        # 1. Structural Trend Evidence
        if "Bullish" in analysis.trend or "Bearish" in analysis.trend:
            direction = "Bullish" if "Bullish" in analysis.trend else "Bearish"
            strength = 85 if "Strong" in analysis.trend else 65
            ev_id = hashlib.md5(
                f"struct:trend:{sym}:{tf}:{ts.isoformat()}".encode()
            ).hexdigest()
            items.append(
                EvidenceItem(
                    id=ev_id,
                    category="MarketStructure",
                    name=f"{analysis.trend} Trend Alignment",
                    direction=direction,
                    strength=strength,
                    confidence=analysis.confidence,
                    weight=0.25,
                    reason=(
                        f"Market structure classified as {analysis.trend} "
                        f"with {analysis.confidence}% confidence."
                    ),
                    timestamp=ts,
                    timeframe=tf,
                )
            )

        # 2. Break of Structure (BOS) Evidence
        if analysis.bos.detected and analysis.bos.direction:
            bos = analysis.bos
            bos_ts = bos.timestamp or ts
            ev_id = hashlib.md5(
                f"struct:bos:{sym}:{tf}:{bos_ts.isoformat()}".encode()
            ).hexdigest()
            items.append(
                EvidenceItem(
                    id=ev_id,
                    category="MarketStructure",
                    name=f"Confirmed {bos.direction} Break of Structure (BOS)",
                    direction=bos.direction,
                    strength=90,
                    confidence=88,
                    weight=0.25,
                    reason=(
                        f"{bos.direction} BOS confirmed breaking key level {bos.price}."
                    ),
                    timestamp=bos_ts,
                    timeframe=tf,
                )
            )

        # 3. Change of Character (CHoCH) Evidence
        if analysis.choch.detected:
            choch = analysis.choch
            choch_ts = choch.timestamp or ts
            ev_id = hashlib.md5(
                f"struct:choch:{sym}:{tf}:{choch_ts.isoformat()}".encode()
            ).hexdigest()
            direction = "Bullish" if choch.to_trend == "Bullish" else "Bearish"
            items.append(
                EvidenceItem(
                    id=ev_id,
                    category="MarketStructure",
                    name=f"Structural CHoCH ({choch.from_trend} -> {choch.to_trend})",
                    direction=direction,
                    strength=92,
                    confidence=90,
                    weight=0.25,
                    reason=(
                        f"Change of Character detected transitioning from "
                        f"{choch.from_trend} to {choch.to_trend}."
                    ),
                    timestamp=choch_ts,
                    timeframe=tf,
                )
            )

        return items
