"""
Morning scan job — runs the screener on the watchlist before market open.
"""

from __future__ import annotations

import logging
from typing import Any, Dict

from omnitrader.core.config import config
from omnitrader.core.logging import get_logger
from omnitrader.events.schemas import EventEnvelope
from omnitrader.events.bus import get_event_bus
from omnitrader.core.types import EventType
from omnitrader.tracing.spans import trace_job

log = get_logger(__name__, component="scheduler")


def morning_scan_job(**kwargs: Any) -> Dict[str, Any]:
    """
    Run morning market scan on the default watchlist.

    Scheduled: 07:00 daily (before market open).
    Emits MARKET_DATA events with scan results.
    """
    with trace_job("morning_scan"):
        log.info("Starting morning scan", extra={"action": "morning_scan"})

        # Lazy import to avoid circular deps at module load time
        from omnitrader.core.orchestrator import Orchestrator

        try:
            orchestrator = Orchestrator()
            tickers = kwargs.get("tickers", config.default_watchlist)
            results = orchestrator.screen(tickers)

            # Publish events
            bus = get_event_bus()
            bus.publish(
                EventEnvelope(
                    event_type=EventType.MARKET_DATA,
                    producer="scheduler.morning_scan",
                    payload={
                        "tickers": tickers,
                        "result_count": len(results),
                        "action": "morning_scan",
                    },
                    aggregate_id=",".join(tickers),
                )
            )

            summary = []
            for r in results:
                decision = r.get("decision")
                if decision:
                    summary.append({
                        "ticker": decision.ticker,
                        "direction": decision.direction.value,
                        "confidence": decision.confidence,
                    })

            log.info(
                f"Morning scan complete: {len(results)} tickers",
                extra={"action": "morning_scan", "tickers": tickers},
            )

            return {
                "status": "ok",
                "tickers_scanned": len(results),
                "summary": summary,
            }

        except Exception as exc:
            log.error(f"Morning scan failed: {exc}")
            return {"status": "error", "error": str(exc)}
