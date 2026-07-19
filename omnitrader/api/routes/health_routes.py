"""
Health check API routes — liveness and readiness probes.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List

from fastapi import APIRouter

from omnitrader.core.logging import get_logger

log = get_logger(__name__, component="api.health")

router = APIRouter(prefix="/api/health", tags=["health"])


@router.get("/ready")
def readiness() -> Dict[str, Any]:
    """
    Readiness probe — checks that all core dependencies are available.

    Used by Kubernetes/orchestrator to decide if the service can accept traffic.
    """
    status = "ok"
    checks: Dict[str, Any] = {}

    # Check data source
    try:
        from omnitrader.data.market_data import MarketDataHub

        hub = MarketDataHub()
        snap = hub.get_snapshot("SPY")
        checks["data_source"] = {
            "status": "ok" if snap else "degraded",
            "price": snap.current_price if snap else None,
        }
    except Exception as exc:
        checks["data_source"] = {"status": "error", "error": str(exc)}
        status = "degraded"

    # Check paper trader state
    try:
        from omnitrader.execution.paper_trader import PaperTrader

        trader = PaperTrader()
        checks["paper_trader"] = {
            "status": "ok",
            "cash": trader.portfolio.cash,
            "positions": len(trader.portfolio.positions),
            "total_value": trader.portfolio.total_value,
        }
    except Exception as exc:
        checks["paper_trader"] = {"status": "error", "error": str(exc)}
        status = "degraded"

    # Check event bus
    try:
        from omnitrader.events.bus import get_event_bus

        bus = get_event_bus()
        checks["event_bus"] = {"status": "ok", "published": bus.stats["total_published"]}
    except Exception as exc:
        checks["event_bus"] = {"status": "error", "error": str(exc)}

    return {
        "status": status,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "checks": checks,
    }
