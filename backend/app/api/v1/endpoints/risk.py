"""API Endpoints for Institutional Risk Committee."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.risk.service import RiskService
from app.shared.contracts.risk import RiskApprovalObject, RiskPolicyConfig

router = APIRouter()

_risk_service: RiskService | None = None


def get_risk_service() -> RiskService:
    """Dependency provider for RiskService."""
    global _risk_service
    if _risk_service is None:
        raise RuntimeError("RiskService is not initialized. Call set_risk_service first.")
    return _risk_service


def set_risk_service(service: RiskService) -> None:
    """Inject a RiskService instance."""
    global _risk_service
    _risk_service = service


@router.get("/latest", response_model=RiskApprovalObject)
async def get_latest_approval(
    symbol: str | None = Query(None, description="Filter by symbol"),
    service: RiskService = Depends(get_risk_service),
):
    """Get the most recent risk approval decision."""
    approval = await service.get_latest_approval(symbol)
    if not approval:
        raise HTTPException(status_code=404, detail="No risk approvals found.")
    return approval


@router.get("/policies", response_model=RiskPolicyConfig)
async def get_active_policies(
    service: RiskService = Depends(get_risk_service),
):
    """Get the currently active risk policies."""
    return await service.get_active_policy()


@router.post("/policies", response_model=RiskPolicyConfig)
async def update_active_policies(
    policy: RiskPolicyConfig,
    service: RiskService = Depends(get_risk_service),
):
    """Update the active risk policy configuration."""
    return await service.update_policy(policy)
