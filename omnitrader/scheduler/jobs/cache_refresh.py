"""
Cache refresh job — pre-fetch watchlist data into the feature store cache.

Scheduled: 06:00 (before morning scan), also every 30 min during trading.
"""

from __future__ import annotations

import logging
from typing import Any, Dict

from omnitrader.core.config import config
from omnitrader.core.logging import get_logger
from omnitrader.tracing.spans import trace_job

log = get_logger(__name__, component="scheduler")


def cache_refresh_job(**kwargs: Any) -> Dict[str, Any]:
    """
    Pre-fetch market data for the watchlist into the data cache.

    This ensures the morning scan and analysis runs have fresh data
    without waiting for API calls.
    """
    with trace_job("cache_refresh"):
        log.info("Refreshing data cache", extra={"action": "cache_refresh"})

        from omnitrader.data.market_data import MarketDataHub

        tickers = kwargs.get("tickers", config.default_watchlist)

        try:
            hub = MarketDataHub()

            successes = 0
            failures = 0

            for ticker in tickers:
                try:
                    hub.get_snapshot(ticker)
                    successes += 1
                except Exception as exc:
                    log.warning(f"Cache refresh failed for {ticker}: {exc}")
                    failures += 1

            log.info(
                f"Cache refresh: {successes} ok, {failures} failed",
                extra={"action": "cache_refresh", "tickers": tickers},
            )

            return {
                "status": "ok",
                "tickers_attempted": len(tickers),
                "successes": successes,
                "failures": failures,
            }

        except Exception as exc:
            log.error(f"Cache refresh failed: {exc}")
            return {"status": "error", "error": str(exc)}
