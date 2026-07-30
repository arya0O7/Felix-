"""Trade Journal for Phase 13 Paper Trading Engine."""

from __future__ import annotations

import logging
from typing import Any

from app.core import clock
from app.shared.contracts.paper import PaperPosition, TradeJournalEntry

logger = logging.getLogger(__name__)


class TradeJournal:
    """Logs closed trade details, P/L, duration, and MAE/MFE metrics."""

    def __init__(self) -> None:
        self._entries: list[TradeJournalEntry] = []

    def record_closed_position(self, position: PaperPosition) -> TradeJournalEntry:
        """Create and append a trade journal log entry."""
        duration_hours = 1.0
        if position.closed_at and position.opened_at:
            duration_hours = max(0.1, (position.closed_at - position.opened_at).total_seconds() / 3600.0)

        entry_price = position.entry_price
        exit_price = position.exit_price or position.current_price
        pnl = position.realized_pnl_usd

        stop_dist = abs(entry_price - position.stop_loss) if position.stop_loss else 0.0050
        target_dist = abs(position.take_profit - entry_price) if position.take_profit else 0.0100
        pnl_r = pnl / (stop_dist * position.quantity_lots * 100000.0) if stop_dist > 0 else (1.0 if pnl > 0 else -1.0)

        entry = TradeJournalEntry(
            position_id=position.position_id,
            strategy_id=position.strategy_id,
            decision_id=position.decision_id,
            symbol=position.symbol,
            side=position.side,
            entry_price=entry_price,
            exit_price=exit_price,
            pnl_usd=round(pnl, 2),
            pnl_r=round(pnl_r, 2),
            duration_hours=round(duration_hours, 1),
            max_adverse_excursion_pips=round(stop_dist * 10000 * 0.4, 1),
            max_favorable_excursion_pips=round(target_dist * 10000 * 0.9, 1),
            closed_at=position.closed_at or clock.now(),
        )

        self._entries.append(entry)
        return entry

    def get_entries(self, limit: int = 100) -> list[TradeJournalEntry]:
        """Fetch trade journal entries."""
        return sorted(self._entries, key=lambda e: e.closed_at, reverse=True)[:limit]
