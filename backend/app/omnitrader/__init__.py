"""Bridge to the OmniTrader service.

OmniTrader (``omnitrader/`` at the repository root) is a separate multi-agent
trading system with its own FastAPI application, event bus and scheduler. It runs
as its own process on ``HERMES_OMNITRADER_URL`` (default ``http://localhost:8100``).

This package is the only place in the backend that knows OmniTrader exists.
Nothing here imports from the ``omnitrader`` package — the two systems are wired
over HTTP so they stay independently deployable.
"""

from app.omnitrader.client import (
    OmniTraderClient,
    OmniTraderError,
    OmniTraderUnavailableError,
    OmniTraderUpstreamError,
)

__all__ = [
    "OmniTraderClient",
    "OmniTraderError",
    "OmniTraderUnavailableError",
    "OmniTraderUpstreamError",
]
