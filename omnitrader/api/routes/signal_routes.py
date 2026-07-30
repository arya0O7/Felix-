"""
Signal API routes — get latest generated signals for a ticker.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from omnitrader.core.logging import get_logger
from omnitrader.core.types import Direction

log = get_logger(__name__, component="api.signal")

router = APIRouter(prefix="/api/signal", tags=["signals"])


@router.get("/{ticker}")
def get_signal(ticker: str) -> Dict[str, Any]:
    """
    Get the latest generated signal for a ticker.

    Runs analysis pipeline in preview mode and returns signal data.
    """
    from omnitrader.core.orchestrator import Orchestrator

    ticker = ticker.upper()
    try:
        orchestrator = Orchestrator()
        result = orchestrator.analyze(ticker)

        decision = result["decision"]
        policy_result = result["policy_result"]

        return {
            "ticker": ticker,
            "signal": {
                "direction": decision.direction.value,
                "confidence": decision.confidence,
                "reasoning": decision.reasoning,
                "quantity": decision.quantity,
                "entry_price": decision.entry_price,
                "stop_loss": decision.stop_loss,
                "take_profit": decision.take_profit,
            },
            "policy": {
                "decision": policy_result.decision.value,
                "explanation": policy_result.explanation,
            },
            "agent_count": len(result.get("agent_outputs", [])),
            "duration_ms": result.get("duration_ms", 0),
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.get("/{ticker}/preview")
def preview_signal(ticker: str) -> Dict[str, Any]:
    """
    Get a preview of signals without executing or journaling.

    Lightweight version of the full analysis for UI auto-refresh.
    """
    from omnitrader.core.orchestrator import Orchestrator
    from omnitrader.core.logging import get_logger as gl

    log = gl(__name__)
    ticker = ticker.upper()

    try:
        orchestrator = Orchestrator()
        result = orchestrator.analyze(ticker)

        return {
            "ticker": ticker,
            "direction": result["decision"].direction.value,
            "confidence": result["decision"].confidence,
            "agent_votes": {
                o.agent_role.value: {
                    "direction": o.direction.value,
                    "confidence": o.confidence,
                }
                for o in result["agent_outputs"]
            },
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
