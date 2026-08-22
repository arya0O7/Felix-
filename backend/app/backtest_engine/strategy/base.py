"""Strategy Protocol supporting all Phase 2 contracts."""

from typing import Protocol

from app.backtest_engine.clock import ReadOnlyClock
from app.backtest_engine.events import SignalEvent
from app.shared.contracts.decision import DecisionItem
from app.shared.contracts.evidence import CompositeEvidenceSnapshot
from app.shared.contracts.smart_money import SmartMoneyResponse
from app.shared.contracts.structure import StructureAnalysis


class StrategyProtocol(Protocol):
    """Protocol for strategies consuming Phase 2 contracts and producing SignalEvents."""

    def on_market_structure(self, analysis: StructureAnalysis, clock: ReadOnlyClock) -> SignalEvent | None:
        """Handle Market Structure analysis event (BOS, CHoCH, Trend)."""
        ...

    def on_smart_money(self, analysis: SmartMoneyResponse, clock: ReadOnlyClock) -> SignalEvent | None:
        """Handle Smart Money analysis event (Order Block, FVG, Liquidity)."""
        ...

    def on_evidence_snapshot(self, snapshot: CompositeEvidenceSnapshot, clock: ReadOnlyClock) -> SignalEvent | None:
        """Handle composite Evidence Snapshot event."""
        ...

    def on_decision_payload(self, decision: DecisionItem, clock: ReadOnlyClock) -> SignalEvent | None:
        """Handle Decision Policy payload event."""
        ...
