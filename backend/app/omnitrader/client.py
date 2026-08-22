"""HTTP client for the OmniTrader service.

Architectural decision: the two systems are joined over HTTP rather than by
importing OmniTrader into this process. OmniTrader owns a threaded event bus and
an APScheduler; sharing a process would mean sharing those lifecycles, and the
two event buses have incompatible contracts (``app.events.bus`` is async and
publishes :class:`~app.events.bus.Event`, OmniTrader's is synchronous and
publishes ``EventEnvelope``). Keeping the boundary at HTTP means either service
can restart without the other.

OmniTrader is treated as an *optional* peer. Connection failures raise
:class:`OmniTraderUnavailableError`, which the API layer renders as 503 so that a
stopped OmniTrader never presents as a Hermes X fault.
"""

from __future__ import annotations

import logging
from typing import Any

import httpx

logger = logging.getLogger(__name__)


class OmniTraderError(Exception):
    """Base class for OmniTrader bridge failures."""


class OmniTraderUnavailableError(OmniTraderError):
    """OmniTrader could not be reached — not running, or the network failed."""

    def __init__(self, base_url: str, reason: str) -> None:
        self.base_url = base_url
        self.reason = reason
        super().__init__(f"OmniTrader at {base_url} is unavailable: {reason}")


class OmniTraderUpstreamError(OmniTraderError):
    """OmniTrader was reached but returned an error response."""

    def __init__(self, status_code: int, detail: str) -> None:
        self.status_code = status_code
        self.detail = detail
        super().__init__(f"OmniTrader returned {status_code}: {detail}")


class OmniTraderClient:
    """Async client for the OmniTrader REST API.

    One instance is created during application startup and shared across
    requests so the underlying connection pool is reused. Call :meth:`aclose`
    on shutdown.
    """

    def __init__(self, base_url: str, timeout_seconds: float = 120.0) -> None:
        self._base_url = base_url.rstrip("/")
        self._client = httpx.AsyncClient(
            base_url=self._base_url,
            timeout=timeout_seconds,
            headers={"User-Agent": "hermes-x-bridge"},
        )

    @property
    def base_url(self) -> str:
        """The configured OmniTrader origin."""
        return self._base_url

    async def aclose(self) -> None:
        """Close the underlying connection pool."""
        await self._client.aclose()

    # --- Internal ---

    async def _request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json: dict[str, Any] | None = None,
    ) -> Any:
        """Issue a request and return the decoded JSON body.

        Raises:
            OmniTraderUnavailableError: OmniTrader is unreachable or timed out.
            OmniTraderUpstreamError: OmniTrader returned a non-2xx response, or a
                body that is not JSON.
        """
        try:
            response = await self._client.request(method, path, params=params, json=json)
        except httpx.TimeoutException as exc:
            raise OmniTraderUnavailableError(self._base_url, f"request timed out ({exc})") from exc
        except httpx.HTTPError as exc:
            raise OmniTraderUnavailableError(self._base_url, str(exc) or type(exc).__name__) from exc

        if response.status_code >= 400:
            raise OmniTraderUpstreamError(response.status_code, response.text[:500])

        try:
            return response.json()
        except ValueError as exc:
            raise OmniTraderUpstreamError(
                response.status_code, f"response was not JSON: {response.text[:200]}"
            ) from exc

    # --- OmniTrader API surface ---
    # Paths mirror omnitrader/api/server.py.

    async def health(self) -> Any:
        """Liveness of the OmniTrader process (``GET /health``)."""
        return await self._request("GET", "/health")

    async def portfolio(self) -> Any:
        """Paper-trading portfolio stats and open positions."""
        return await self._request("GET", "/api/portfolio")

    async def journal(self, limit: int = 10) -> Any:
        """Recent trade history and lessons learned."""
        return await self._request("GET", "/api/journal", params={"limit": limit})

    async def policies(self) -> Any:
        """Risk policies active in the OmniTrader policy engine."""
        return await self._request("GET", "/api/policy")

    async def dashboard(self) -> Any:
        """Aggregated payload backing the OmniTrader dashboard."""
        return await self._request("GET", "/api/dashboard/data")

    async def preview(self, ticker: str) -> Any:
        """Read-only agent preview for a ticker — does not place an order."""
        return await self._request("GET", f"/api/preview/{ticker.upper()}")

    async def analyze(self, ticker: str) -> Any:
        """Run the full multi-agent pipeline for a ticker.

        This is a *mutating* call: OmniTrader may place a paper order and write
        to its journal when the policy engine approves the decision.
        """
        return await self._request("POST", f"/api/analyze/{ticker.upper()}")
