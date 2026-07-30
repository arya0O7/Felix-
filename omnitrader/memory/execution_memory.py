"""
Execution Memory — tracks slippage, fill quality, and commission costs.

Feeds back into the execution engine for smarter order routing and
into the optimizer for more accurate position sizing.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from omnitrader.core.config import config
from omnitrader.core.logging import get_logger

log = get_logger(__name__, component="execution_memory")


class ExecutionMemory:
    """Tracks execution quality metrics for order routing optimization."""

    def __init__(self):
        self._path = config.memory_dir / "execution_memory.json"
        self._records: List[Dict[str, Any]] = []
        self._load()

    def record_fill(
        self,
        ticker: str,
        direction: str,
        quantity: int,
        intended_price: float,
        fill_price: float,
        commission: float = 0.0,
        latency_ms: float = 0.0,
    ) -> None:
        slippage = fill_price - intended_price
        slippage_pct = (slippage / intended_price * 100) if intended_price > 0 else 0
        self._records.append({
            "ticker": ticker,
            "direction": direction,
            "quantity": quantity,
            "intended_price": intended_price,
            "fill_price": fill_price,
            "slippage": round(slippage, 4),
            "slippage_pct": round(slippage_pct, 4),
            "commission": commission,
            "latency_ms": latency_ms,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })
        self._save()

    def get_stats(self, ticker: Optional[str] = None) -> Dict[str, Any]:
        records = self._records
        if ticker:
            records = [r for r in records if r["ticker"] == ticker]
        if not records:
            return {"count": 0, "avg_slippage_pct": 0, "total_commission": 0}
        return {
            "count": len(records),
            "avg_slippage_pct": sum(r["slippage_pct"] for r in records) / len(records),
            "total_commission": sum(r["commission"] for r in records),
            "avg_latency_ms": sum(r["latency_ms"] for r in records) / len(records),
        }

    def _save(self) -> None:
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            with open(self._path, "w") as f:
                json.dump(self._records[-500:], f, indent=2, default=str)
        except Exception as e:
            log.error(f"Failed to save execution memory: {e}")

    def _load(self) -> None:
        try:
            if self._path.exists():
                with open(self._path) as f:
                    self._records = json.load(f)
        except Exception:
            pass
