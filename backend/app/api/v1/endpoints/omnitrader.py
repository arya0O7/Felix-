"""OmniTrader bridge endpoints.

Proxies the OmniTrader service (see :mod:`app.omnitrader.client`) behind the
Hermes X API so the frontend has a single authenticated origin and a single
versioned prefix.

OmniTrader is an optional peer: when it is not running these routes return 503
and every other part of Hermes X keeps working.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Path, Query, status

from app.core.config import get_settings
from app.omnitrader.client import (
    OmniTraderClient,
    OmniTraderUnavailableError,
    OmniTraderUpstreamError,
)

router = APIRouter()

_omnitrader_client: OmniTraderClient | None = None

_TICKER = Path(..., min_length=1, max_length=20, description="Ticker symbol, e.g. AAPL")


def set_omnitrader_client(client: OmniTraderClient) -> None:
    """Inject the shared client during application startup."""
    global _omnitrader_client
    _omnitrader_client = client


def _client() -> OmniTraderClient:
    """Return the shared client, building a fallback if startup did not run."""
    global _omnitrader_client
    if _omnitrader_client is None:
        settings = get_settings()
        _omnitrader_client = OmniTraderClient(
            base_url=settings.omnitrader_url,
            timeout_seconds=settings.omnitrader_timeout_seconds,
        )
    return _omnitrader_client


async def _call(coro: Any) -> Any:
    """Await a client coroutine, translating bridge errors into HTTP responses."""
    try:
        return await coro
    except OmniTraderUnavailableError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "error": "OmniTrader is unavailable",
                "service_url": exc.base_url,
                "reason": exc.reason,
                "hint": (
                    "Start it with: python -m uvicorn omnitrader.api.server:app "
                    "--reload --port 8100"
                ),
            },
        ) from exc
    except OmniTraderUpstreamError as exc:
        # Pass client errors through unchanged; report upstream faults as 502 so
        # they are not mistaken for a Hermes X bug.
        code = (
            exc.status_code
            if 400 <= exc.status_code < 500
            else status.HTTP_502_BAD_GATEWAY
        )
        raise HTTPException(
            status_code=code,
            detail={"error": "OmniTrader returned an error", "upstream_status": exc.status_code, "detail": exc.detail},
        ) from exc


@router.get("/health")
async def omnitrader_health(client: OmniTraderClient = Depends(_client)) -> dict[str, Any]:
    """Report whether OmniTrader is reachable.

    Always 200 — the ``connected`` flag carries the answer, so a dashboard can
    poll this without treating a stopped peer as a request failure.
    """
    try:
        payload = await client.health()
    except OmniTraderUnavailableError as exc:
        return {"connected": False, "service_url": exc.base_url, "reason": exc.reason}
    except OmniTraderUpstreamError as exc:
        return {
            "connected": False,
            "service_url": client.base_url,
            "reason": f"upstream status {exc.status_code}",
        }
    return {"connected": True, "service_url": client.base_url, "upstream": payload}


@router.get("/portfolio")
async def omnitrader_portfolio(client: OmniTraderClient = Depends(_client)) -> Any:
    """Paper-trading portfolio stats and open positions."""
    return await _call(client.portfolio())


@router.get("/journal")
async def omnitrader_journal(
    limit: int = Query(default=10, ge=1, le=200),
    client: OmniTraderClient = Depends(_client),
) -> Any:
    """Recent trade history and lessons learned."""
    return await _call(client.journal(limit=limit))


@router.get("/policies")
async def omnitrader_policies(client: OmniTraderClient = Depends(_client)) -> Any:
    """Risk policies active in the OmniTrader policy engine."""
    return await _call(client.policies())


@router.get("/dashboard")
async def omnitrader_dashboard(client: OmniTraderClient = Depends(_client)) -> Any:
    """Aggregated payload backing the OmniTrader dashboard."""
    return await _call(client.dashboard())


@router.get("/preview/{ticker}")
async def omnitrader_preview(
    ticker: str = _TICKER,
    client: OmniTraderClient = Depends(_client),
) -> Any:
    """Read-only multi-agent preview for a ticker. Places no orders."""
    return await _call(client.preview(ticker))


@router.post("/analyze/{ticker}")
async def omnitrader_analyze(
    ticker: str = _TICKER,
    client: OmniTraderClient = Depends(_client),
) -> Any:
    """Run the full OmniTrader multi-agent pipeline for a ticker.

    Mutating: OmniTrader may place a paper order and append to its journal when
    its policy engine approves the resulting decision.
    """
    return await _call(client.analyze(ticker))
