"""Phase 2 Adapter Strategy binding directly to Market Structure & Evidence outputs."""

from typing import Any
from app.shared.contracts.structure import StructureAnalysis
from app.shared.contracts.smart_money import SmartMoneyResponse
from app.shared.contracts.evidence import CompositeEvidenceSnapshot
from app.shared.contracts.decision import DecisionItem
from app.backtest_engine.events import SignalEvent
from app.backtest_engine.clock import ReadOnlyClock


class Phase2ConfluenceStrategy:
    """Strategy adapter that consumes Phase 2 Market Structure and Evidence Snapshot contracts."""

    def __init__(self, min_confidence: float = 0.65, min_confluence_score: float = 70.0) -> None:
        self.min_confidence = min_confidence
        self.min_confluence_score = min_confluence_score

    def on_market_structure(self, analysis: StructureAnalysis, clock: ReadOnlyClock) -> SignalEvent | None:
        """Generate signal when Market Structure detects BOS or CHoCH with high confidence."""
        if analysis.confidence < self.min_confidence:
            return None

        signal_type = None
        if analysis.bos.detected:
            if analysis.bos.direction == "Bullish":
                signal_type = "LONG"
            elif analysis.bos.direction == "Bearish":
                signal_type = "SHORT"
        elif analysis.choch.detected:
            if analysis.choch.direction == "Bullish":
                signal_type = "LONG"
            elif analysis.choch.direction == "Bearish":
                signal_type = "SHORT"

        if signal_type is None:
            return None

        return SignalEvent(
            timestamp=clock.now,
            symbol=analysis.symbol,
            signal_type=signal_type,
            confidence=min(1.0, float(analysis.confidence) / 100.0),
            source_stage="MARKET_STRUCTURE",
            payload={
                "trend": analysis.trend,
                "bos": analysis.bos.model_dump(mode="json"),
                "choch": analysis.choch.model_dump(mode="json"),
            },
        )

    def on_smart_money(self, analysis: SmartMoneyResponse, clock: ReadOnlyClock) -> SignalEvent | None:
        """Handle Smart Money analysis event."""
        return None

    def on_evidence_snapshot(self, snapshot: CompositeEvidenceSnapshot, clock: ReadOnlyClock) -> SignalEvent | None:
        """Generate signal when composite evidence score exceeds threshold."""
        if snapshot.composite_score < self.min_confluence_score:
            return None

        signal_type = "LONG" if snapshot.regime in ["Bullish", "Breakout"] else "SHORT" if snapshot.regime in ["Bearish", "Distribution"] else "FLAT"
        if signal_type == "FLAT":
            return None

        return SignalEvent(
            timestamp=clock.now,
            symbol=snapshot.symbol,
            signal_type=signal_type,
            confidence=min(1.0, snapshot.composite_score / 100.0),
            source_stage="EVIDENCE",
            payload={"regime": snapshot.regime, "composite_score": snapshot.composite_score},
        )

    def on_decision_payload(self, decision: DecisionItem, clock: ReadOnlyClock) -> SignalEvent | None:
        """Handle final decision payload."""
        return None
