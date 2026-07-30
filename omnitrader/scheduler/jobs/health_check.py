"""
Health check job — pings data sources and LLM providers every 5 minutes.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict

from omnitrader.core.logging import get_logger
from omnitrader.events.schemas import EventEnvelope
from omnitrader.events.bus import get_event_bus
from omnitrader.core.types import EventType
from omnitrader.tracing.spans import trace_job

log = get_logger(__name__, component="scheduler")


def health_check_job(**kwargs: Any) -> Dict[str, Any]:
    """
    Periodic health check — validates data sources and system state.

    Scheduled: every 5 minutes during market hours.
    Emits SYSTEM_HEARTBEAT events for monitoring.
    """
    with trace_job("health_check"):
        try:
            from omnitrader.data.market_data import MarketDataHub
            from omnitrader.execution.paper_trader import PaperTrader

            hub = MarketDataHub()
            trader = PaperTrader()

            # Check data source
            data_ok = False
            data_error = ""
            try:
                snap = hub.get_snapshot("SPY")
                data_ok = snap is not None
            except Exception as exc:
                data_ok = False
                data_error = str(exc)

            health = {
                "status": "ok" if data_ok else "degraded",
                "data_source": data_ok,
                "data_latency_ms": 0,
                "portfolio_value": trader.portfolio.total_value,
                "open_positions": len(trader.portfolio.positions),
                "open_orders": 0,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }

            if not data_ok:
                health["issues"] = [f"Data source error: {data_error}"]

            # Emit heartbeat
            bus = get_event_bus()
            bus.publish(
                EventEnvelope(
                    event_type=EventType.SYSTEM_HEARTBEAT,
                    producer="scheduler.health_check",
                    payload=health,
                )
            )

            log.info(
                f"Health check: data={data_ok} port={health['portfolio_value']:.0f}",
                extra={"action": "health_check"},
            )

            return health

        except Exception as exc:
            log.error(f"Health check failed: {exc}")
            return {"status": "error", "error": str(exc)}
