"""Phase 14 MT5 Execution Engine REST API Endpoints.

Exposes endpoints for querying and managing broker execution orders, active positions, account status,
metrics, order cancellation, and position resynchronization:
  - GET /execution/orders
  - GET /execution/positions
  - GET /execution/status
  - GET /execution/metrics
  - POST /execution/cancel/{order_id}
  - POST /execution/resync
"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from app.shared.contracts.execution import (
    BrokerAccountStatus,
    ExecutionMetrics,
    ExecutionOrderListResponse,
    ExecutionPositionListResponse,
    ResyncResponse,
)
from app.execution.service import ExecutionService
from app.core.security import require_permissions

logger = logging.getLogger(__name__)

router = APIRouter()

_execution_service: ExecutionService | None = None


def get_execution_service() -> ExecutionService:
    """Dependency provider for ExecutionService."""
    global _execution_service
    if _execution_service is None:
        from app.core.database import async_session_factory
        from app.events.bus import event_bus

        _execution_service = ExecutionService(
            event_bus=event_bus,
            session_factory=async_session_factory,
        )
    return _execution_service


def set_execution_service(service: ExecutionService) -> None:
    """Inject singleton ExecutionService instance."""
    global _execution_service
    _execution_service = service


@router.get(
    "/orders",
    response_model=ExecutionOrderListResponse,
    tags=["execution"],
)
async def list_execution_orders(
    status: str | None = Query(None, description="Filter by execution order status"),
    limit: int = Query(100, ge=1, le=1000),
    service: ExecutionService = Depends(get_execution_service),
) -> ExecutionOrderListResponse:
    """List execution orders."""
    orders = await service.list_orders(status=status, limit=limit)
    return ExecutionOrderListResponse(count=len(orders), orders=orders)


@router.get(
    "/positions",
    response_model=ExecutionPositionListResponse,
    tags=["execution"],
)
async def list_execution_positions(
    is_open: bool | None = Query(None, description="Filter by open/closed status"),
    limit: int = Query(100, ge=1, le=1000),
    service: ExecutionService = Depends(get_execution_service),
) -> ExecutionPositionListResponse:
    """List active broker positions."""
    positions = await service.list_positions(is_open=is_open, limit=limit)
    return ExecutionPositionListResponse(count=len(positions), positions=positions)


@router.get(
    "/status",
    response_model=BrokerAccountStatus,
    tags=["execution"],
)
async def get_execution_status(
    service: ExecutionService = Depends(get_execution_service),
) -> BrokerAccountStatus:
    """Get live broker account and connection status."""
    return await service.get_status()


@router.get(
    "/metrics",
    response_model=ExecutionMetrics,
    tags=["execution"],
)
async def get_execution_metrics(
    service: ExecutionService = Depends(get_execution_service),
) -> ExecutionMetrics:
    """Get execution engine metrics (latency, fill rates, slippage, retries)."""
    return await service.get_metrics()


@router.post(
    "/cancel/{order_id}",
    response_model=dict[str, Any],
    tags=["execution"],
)
async def cancel_execution_order(
    order_id: str,
    service: ExecutionService = Depends(get_execution_service),
    _: object = Depends(require_permissions("cancel:orders")),
) -> dict[str, Any]:
    """Cancel a pending broker order."""
    success = await service.cancel_order(order_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to cancel order '{order_id}'. Order may not exist or is already filled.",
        )
    return {"order_id": order_id, "status": "Cancelled", "cancelled": True}


@router.post(
    "/resync",
    response_model=ResyncResponse,
    tags=["execution"],
)
async def resync_execution_positions(
    service: ExecutionService = Depends(get_execution_service),
    _: object = Depends(require_permissions("manage:execution")),
) -> ResyncResponse:
    """Manually trigger position resynchronization and reconciliation against the broker."""
    return await service.resync()
