"""Virtual Account Manager for Phase 13 Paper Trading Engine."""

from __future__ import annotations

import logging
from typing import Any

from app.core import clock
from app.shared.contracts.paper import PaperPosition, VirtualAccount

logger = logging.getLogger(__name__)


class VirtualAccountManager:
    """Manages virtual account balance, equity, margin usage, and drawdown accounting."""

    def __init__(self, starting_balance: float = 100000.0, leverage: float = 100.0) -> None:
        self.starting_balance = starting_balance
        self.balance = starting_balance
        self.leverage = leverage
        self.peak_equity = starting_balance
        self.account_id = "paper-acc-1"

    def update_account(self, open_positions: list[PaperPosition]) -> VirtualAccount:
        """Recalculate account equity, free margin, margin level, and drawdown."""
        unrealized_pnl = sum(p.unrealized_pnl_usd for p in open_positions if p.is_open)
        margin_used = sum(p.margin_used_usd for p in open_positions if p.is_open)

        equity = self.balance + unrealized_pnl
        free_margin = max(0.0, equity - margin_used)

        if margin_used > 0:
            margin_level = (equity / margin_used) * 100.0
        else:
            margin_level = 999.0

        if equity > self.peak_equity:
            self.peak_equity = equity

        drawdown_pct = ((self.peak_equity - equity) / self.peak_equity) * 100.0 if self.peak_equity > 0 else 0.0

        return VirtualAccount(
            account_id=self.account_id,
            starting_balance=self.starting_balance,
            balance=round(self.balance, 2),
            equity=round(equity, 2),
            free_margin=round(free_margin, 2),
            margin_used=round(margin_used, 2),
            margin_level_pct=round(margin_level, 1),
            leverage=self.leverage,
            drawdown_pct=round(drawdown_pct, 2),
            max_drawdown_pct=round(drawdown_pct, 2),
            daily_pnl_usd=round(equity - self.starting_balance, 2),
            weekly_pnl_usd=round(equity - self.starting_balance, 2),
            monthly_pnl_usd=round(equity - self.starting_balance, 2),
            updated_at=clock.now(),
        )

    def apply_realized_pnl(self, pnl_usd: float) -> None:
        """Apply closed trade realized P/L to account balance."""
        self.balance += pnl_usd

    def reset_account(self, starting_balance: float | None = None) -> VirtualAccount:
        """Reset virtual account to initial state."""
        if starting_balance:
            self.starting_balance = starting_balance
        self.balance = self.starting_balance
        self.peak_equity = self.starting_balance
        return self.update_account([])
