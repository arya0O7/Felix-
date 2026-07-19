"""
Screener API routes — screen watchlists and custom ticker lists.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException, Query

from omnitrader.core.config import config
from omnitrader.core.logging import get_logger

log = get_logger(__name__, component="api.screener")

router = APIRouter(prefix="/api/screener", tags=["screener"])


@router.get("/")
def run_screener(
    tickers: str = Query("", description="Comma-separated tickers"),
    limit: int = Query(50, le=200),
) -> Dict[str, Any]:
    """
    Run the screener on a list of tickers.

    If no tickers provided, defaults to the configured watchlist.
    Returns analysis results for each ticker with decision, confidence,
    and any applicable signals.

    Usage:
        GET /api/screener?tickers=AAPL,MSFT,TSLA
        GET /api/screener  (uses default watchlist)
    """
    from omnitrader.core.orchestrator import Orchestrator

    try:
        ticker_list = (
            [t.strip().upper() for t in tickers.split(",") if t.strip()]
            if tickers
            else config.default_watchlist
        )

        if not ticker_list:
            raise HTTPException(status_code=400, detail="No tickers provided")

        orchestrator = Orchestrator()
        results = orchestrator.screen(ticker_list)

        screen_results = []
        for r in results:
            decision = r.get("decision")
            policy = r.get("policy_result")
            screen_results.append({
                "ticker": r["snapshot"].ticker if "snapshot" in r else None,
                "direction": decision.direction.value if decision else None,
                "confidence": decision.confidence if decision else 0.0,
                "reasoning": decision.reasoning if decision else "",
                "policy_status": policy.decision.value if policy else "UNKNOWN",
                "policy_explanation": policy.explanation if policy else "",
                "price": r["snapshot"].current_price if "snapshot" in r else None,
                "change_pct": r["snapshot"].day_change_pct if "snapshot" in r else None,
                "status": "ok",
            })

        return {
            "count": len(screen_results),
            "tickers": ticker_list,
            "results": screen_results,
        }

    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.get("/watchlist")
def get_watchlist() -> Dict[str, Any]:
    """Get the default configured watchlist."""
    return {
        "watchlist": config.default_watchlist,
        "count": len(config.default_watchlist),
    }
