"""Market Data REST API endpoints.

Exposes the MarketDataService through clean REST endpoints for:
  - Symbol discovery and metadata
  - Historical candle download
  - Candle querying
  - Live stream management
  - Provider status monitoring

Architectural decision: All endpoints delegate to MarketDataService via
dependency injection. The service is injected as a dependency, keeping
endpoints thin and testable. No business logic lives in the API layer.
"""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.market_data.schemas import (
    Candle,
    DownloadRequest,
    DownloadResult,
    ProviderStatus,
    SymbolInfo,
)
from app.market_data.service import MarketDataService

router = APIRouter()


# --- Dependency Injection ---

_market_data_service: MarketDataService | None = None


def get_market_data_service() -> MarketDataService:
    """Get the market data service instance.

    This is set during application startup in the lifespan handler.
    Using a module-level getter avoids circular imports while enabling
    FastAPI dependency injection.
    """
    if _market_data_service is None:
        raise RuntimeError("MarketDataService not initialized")
    return _market_data_service


def set_market_data_service(service: MarketDataService) -> None:
    """Set the market data service instance (called at startup)."""
    global _market_data_service
    _market_data_service = service


# --- Response Models ---


class SymbolListResponse(BaseModel):
    """Response for symbol listing endpoints."""

    symbols: list[SymbolInfo]
    count: int


class CandleListResponse(BaseModel):
    """Response for candle listing endpoints."""

    candles: list[Candle]
    count: int
    symbol: str
    timeframe: str


class StreamSubscriptionResponse(BaseModel):
    """Response for stream subscription."""

    subscription_key: str
    symbol: str
    timeframe: str
    status: str


class ServiceStatusResponse(BaseModel):
    """Overall market data service status."""

    providers: list[ProviderStatus]
    active_subscriptions: int


# --- Symbol Endpoints ---


@router.get("/symbols", response_model=SymbolListResponse, tags=["market-data"])
async def list_symbols(
    provider: str | None = Query(None, description="Filter by provider name"),
) -> SymbolListResponse:
    """List all available trading symbols."""
    service = get_market_data_service()
    symbols = await service.get_symbols(provider_name=provider)
    return SymbolListResponse(symbols=symbols, count=len(symbols))


async def get_symbol(
    symbol_name: str,
    provider: str | None = Query(None, description="Provider name"),
) -> SymbolInfo:
    """Get metadata for a specific symbol."""
    service = get_market_data_service()
    symbol = await service.get_symbol(symbol_name, provider_name=provider)
    if symbol is None:
        raise HTTPException(
            status_code=404,
            detail=f"Symbol '{symbol_name}' not found",
        )
    return symbol


@router.get("/symbols/search", response_model=SymbolListResponse, tags=["market-data"])
async def search_symbols(
    q: str = Query(..., min_length=1, description="Search query"),
    provider: str | None = Query(None, description="Provider name"),
) -> SymbolListResponse:
    """Search symbols by name or description."""
    service = get_market_data_service()
    symbols = await service.search_symbols(q, provider_name=provider)
    return SymbolListResponse(symbols=symbols, count=len(symbols))


# Registered after /symbols/search on purpose: Starlette resolves routes in
# registration order, so declaring "/symbols/{symbol_name}" first would serve
# every /symbols/search request as get_symbol(symbol_name="search").
router.add_api_route(
    "/symbols/{symbol_name}",
    get_symbol,
    methods=["GET"],
    response_model=SymbolInfo,
    tags=["market-data"],
)


# --- Candle Endpoints ---


@router.get("/candles", response_model=CandleListResponse, tags=["market-data"])
async def list_candles(
    symbol: str = Query(..., description="Trading symbol"),
    timeframe: str = Query(..., description="Candle timeframe"),
    start: datetime | None = Query(None, description="Start time (ISO 8601)"),
    end: datetime | None = Query(None, description="End time (ISO 8601)"),
    limit: int = Query(1000, ge=1, le=50000, description="Max candles to return"),
    order: str = Query("desc", description="'asc' or 'desc'"),
    db: AsyncSession = Depends(get_db),
) -> CandleListResponse:
    """Query stored candles for a symbol/timeframe."""
    from app.market_data.repository import CandleRepository
    from app.market_data.schemas import CandleQuery

    service = get_market_data_service()
    service.set_repository(CandleRepository(db))
    query = CandleQuery(
        symbol=symbol,
        timeframe=timeframe,
        start=start,
        end=end,
        limit=limit,
        order=order,  # type: ignore[arg-type]
    )
    candles = await service.get_candles(query)
    return CandleListResponse(
        candles=candles,
        count=len(candles),
        symbol=symbol,
        timeframe=timeframe,
    )


@router.get(
    "/candles/latest",
    response_model=Candle,
    tags=["market-data"],
)
async def get_latest_candle(
    symbol: str = Query(..., description="Trading symbol"),
    timeframe: str = Query(..., description="Candle timeframe"),
    db: AsyncSession = Depends(get_db),
) -> Candle:
    """Get the most recent stored candle for a symbol/timeframe."""
    from app.market_data.repository import CandleRepository

    service = get_market_data_service()
    service.set_repository(CandleRepository(db))
    candle = await service.get_latest_candle(symbol, timeframe)
    if candle is None:
        raise HTTPException(
            status_code=404,
            detail=f"No candles found for {symbol} {timeframe}",
        )
    return candle


@router.get(
    "/candles/count",
    tags=["market-data"],
)
async def get_candle_count(
    symbol: str = Query(..., description="Trading symbol"),
    timeframe: str = Query(..., description="Candle timeframe"),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Count stored candles for a symbol/timeframe."""
    from app.market_data.repository import CandleRepository

    service = get_market_data_service()
    service.set_repository(CandleRepository(db))
    count = await service.get_candle_count(symbol, timeframe)
    return {"symbol": symbol, "timeframe": timeframe, "count": count}


# --- Download Endpoints ---


@router.post(
    "/download",
    response_model=DownloadResult,
    tags=["market-data"],
)
async def download_candles(
    request: DownloadRequest,
    db: AsyncSession = Depends(get_db),
) -> DownloadResult:
    """Download historical candles from the provider and store them."""
    from app.market_data.repository import CandleRepository

    service = get_market_data_service()
    service.set_repository(CandleRepository(db))
    try:
        return await service.download_history(request)
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Download failed: {e}",
        ) from e


# --- Live Stream Endpoints ---


@router.post(
    "/stream/subscribe",
    response_model=StreamSubscriptionResponse,
    tags=["market-data"],
)
async def subscribe_stream(
    symbol: str = Query(..., description="Trading symbol"),
    timeframe: str = Query(..., description="Candle timeframe"),
    provider: str | None = Query(None, description="Provider name"),
) -> StreamSubscriptionResponse:
    """Subscribe to live candle updates for a symbol/timeframe."""
    service = get_market_data_service()
    try:
        key = service.subscribe_live(symbol, timeframe, provider_name=provider)
    except (KeyError, RuntimeError) as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    return StreamSubscriptionResponse(
        subscription_key=key,
        symbol=symbol,
        timeframe=timeframe,
        status="active",
    )


@router.post("/stream/unsubscribe", tags=["market-data"])
async def unsubscribe_stream(
    symbol: str = Query(..., description="Trading symbol"),
    timeframe: str = Query(..., description="Candle timeframe"),
    provider: str | None = Query(None, description="Provider name"),
) -> dict:
    """Unsubscribe from live candle updates."""
    service = get_market_data_service()
    service.unsubscribe_live(symbol, timeframe, provider_name=provider)
    return {"status": "unsubscribed", "symbol": symbol, "timeframe": timeframe}


@router.post("/stream/start", tags=["market-data"])
async def start_stream(
    provider: str | None = Query(None, description="Provider name"),
) -> dict:
    """Start live candle streaming for a provider."""
    service = get_market_data_service()
    await service.start_live_stream(provider_name=provider)
    return {"status": "started"}


@router.post("/stream/stop", tags=["market-data"])
async def stop_stream(
    provider: str | None = Query(None, description="Provider name"),
) -> dict:
    """Stop live candle streaming for a provider."""
    service = get_market_data_service()
    await service.stop_live_stream(provider_name=provider)
    return {"status": "stopped"}


# --- Provider Status ---


@router.get(
    "/providers",
    response_model=list[ProviderStatus],
    tags=["market-data"],
)
async def list_providers() -> list[ProviderStatus]:
    """Get connection status of all registered providers."""
    service = get_market_data_service()
    return await service.get_all_provider_status()


@router.get(
    "/providers/{provider_name}",
    response_model=ProviderStatus,
    tags=["market-data"],
)
async def get_provider_status(provider_name: str) -> ProviderStatus:
    """Get connection status of a specific provider."""
    service = get_market_data_service()
    status = await service.get_provider_status(provider_name)
    return status
