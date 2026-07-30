"""
End-of-day report job — portfolio snapshot, P&L, trade summary.

Scheduled: 16:30 (after market close).
"""

from __future__ import annotations

import logging
from typing import Any, Dict

from omnitrader.core.logging import get_logger
from omnitrader.events.schemas import EventEnvelope
from omnitrader.events.bus import get_event_bus
from omnitrader.core.types import EventType
from omnitrader.tracing.spans import trace_job

log = get_logger(__name__, component="scheduler")


def eod_report_job(**kwargs: Any) -> Dict[str, Any]:
    """
    Generate end-of-day portfolio report.

    Produces a snapshot of the current portfolio state, recent trades,
    and win/loss summary. Emits an event for delivery channels.
    """
    with trace_job("eod_report"):
        log.info("Generating EOD report", extra={"action": "eod_report"})

        from omnitrader.execution.paper_trader import PaperTrader
        from omnitrader.memory.trade_memory import TradeMemory

        try:
            trader = PaperTrader()
            memory = TradeMemory()

            portfolio = trader.portfolio
            stats = memory.get_stats()
            history = memory.get_history(limit=10)

            report = {
                "portfolio_value": portfolio.total_value,
                "cash": portfolio.cash,
                "realized_pnl": portfolio.realized_pnl,
                "unrealized_pnl": portfolio.unrealized_pnl,
                "positions": len(portfolio.positions),
                "trade_count": portfolio.trade_count,
                "win_rate": portfolio.win_rate,
                "journal_entries": stats["total_entries"],
                "journal_win_rate": stats["win_rate"],
                "recent_trades": [
                    {
                        "ticker": e.ticker,
                        "direction": e.direction.value,
                        "confidence": e.confidence,
                        "outcome": e.outcome,
                    }
                    for e in history[-5:]
                ],
            }

            # Emit event
            bus = get_event_bus()
            bus.publish(
                EventEnvelope(
                    event_type=EventType.SYSTEM_HEARTBEAT,
                    producer="scheduler.eod_report",
                    payload=report,
                )
            )

            log.info(
                f"EOD report: port={portfolio.total_value:.2f} "
                f"pnl_r={portfolio.realized_pnl:+.2f} "
                f"trades={portfolio.trade_count}",
                extra={"action": "eod_report"},
            )

            return {"status": "ok", "report": report}

        except Exception as exc:
            log.error(f"EOD report failed: {exc}")
            return {"status": "error", "error": str(exc)}
