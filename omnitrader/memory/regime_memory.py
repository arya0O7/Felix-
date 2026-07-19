"""
Regime Memory — tracks what strategies worked in each market regime.

Feeds regime→outcome data back to the regime controller and decision
engine so the system learns which approaches succeed in which conditions.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from omnitrader.core.config import config
from omnitrader.core.logging import get_logger
from omnitrader.core.types import MarketRegime

log = get_logger(__name__, component="regime_memory")


class RegimeMemory:
    """Tracks regime→strategy outcome mappings."""

    def __init__(self):
        self._path = config.memory_dir / "regime_memory.json"
        self._records: List[Dict[str, Any]] = []
        self._load()

    def record(
        self,
        regime: MarketRegime,
        strategy: str,
        ticker: str,
        outcome: str,
        pnl: float = 0.0,
    ) -> None:
        self._records.append({
            "regime": regime.value,
            "strategy": strategy,
            "ticker": ticker,
            "outcome": outcome,
            "pnl": pnl,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })
        self._save()

    def get_strategy_performance(
        self,
        regime: Optional[MarketRegime] = None,
    ) -> Dict[str, Dict[str, Any]]:
        """Get win rate and avg P&L per strategy, optionally filtered by regime."""
        from collections import defaultdict
        stats: Dict[str, Dict] = defaultdict(lambda: {"wins": 0, "losses": 0, "total_pnl": 0.0, "count": 0})

        for r in self._records:
            if regime and r["regime"] != regime.value:
                continue
            key = r["strategy"]
            stats[key]["count"] += 1
            stats[key]["total_pnl"] += r["pnl"]
            if r["outcome"] == "WIN":
                stats[key]["wins"] += 1
            else:
                stats[key]["losses"] += 1

        result = {}
        for strat, s in stats.items():
            total = s["wins"] + s["losses"]
            result[strat] = {
                "win_rate": s["wins"] / total if total > 0 else 0,
                "avg_pnl": s["total_pnl"] / s["count"] if s["count"] > 0 else 0,
                "total_trades": s["count"],
            }
        return result

    def _save(self) -> None:
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            with open(self._path, "w") as f:
                json.dump(self._records[-500:], f, indent=2, default=str)
        except Exception as e:
            log.error(f"Failed to save regime memory: {e}")

    def _load(self) -> None:
        try:
            if self._path.exists():
                with open(self._path) as f:
                    self._records = json.load(f)
        except Exception:
            pass
