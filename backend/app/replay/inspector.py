"""Replay Inspector — Point-in-Time Inspection for Simulation Debugging.

Gathers complete state from all Hermes X engines at any replay checkpoint.
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any

from app.shared.contracts.replay import ReplayInspectionPoint, SimulationJournalEntry

logger = logging.getLogger(__name__)


class ReplayInspector:
    """Provides single point-in-time deep inspection for debugging."""

    def inspect_point(
        self,
        replay_id: str,
        timestamp: datetime,
        current_candle: dict[str, Any] | None = None,
        market_structure: dict[str, Any] | None = None,
        smart_money: dict[str, Any] | None = None,
        market_context: dict[str, Any] | None = None,
        evidence: dict[str, Any] | None = None,
        scenarios: list[dict[str, Any]] | None = None,
        decision: dict[str, Any] | None = None,
        risk_approval: dict[str, Any] | None = None,
        journal_entries: list[SimulationJournalEntry] | None = None,
    ) -> ReplayInspectionPoint:
        """Construct a structured point-in-time inspection response."""
        return ReplayInspectionPoint(
            replay_id=replay_id,
            timestamp=timestamp,
            current_candle=current_candle,
            market_structure=market_structure,
            smart_money=smart_money,
            market_context=market_context,
            evidence=evidence,
            scenarios=scenarios or [],
            decision=decision,
            risk_approval=risk_approval,
            journal_entries=journal_entries or [],
        )
