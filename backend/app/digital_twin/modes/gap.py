"""Gap stress simulator."""

from __future__ import annotations

import random
from typing import Any

from app.digital_twin.modes.base import BaseSimulator
from app.shared.contracts.digital_twin import DigitalTwinRunConfig, SimulationMode
from app.shared.contracts.strategy import StrategyItem


class GapSimulator(BaseSimulator):
    """Models overnight price gaps and weekend jumps across stop-loss boundaries."""

    @property
    def mode_name(self) -> str:
        return SimulationMode.GAP.value

    def simulate(
        self, strategy: StrategyItem, config: DigitalTwinRunConfig, seed: int = 0
    ) -> dict[str, Any]:
        rng = random.Random(seed + 505)

        # 15% probability of a significant price gap
        gap_event = rng.random() < 0.15
        gap_pips = rng.uniform(5.0, 25.0) if gap_event else 0.0

        base_prob = min(0.82, max(0.25, (strategy.score / 100.0) * 0.80 - (0.10 if gap_event else 0.0)))
        win = rng.random() < base_prob

        target_dist = abs(strategy.take_profit[0] - strategy.entry) if strategy.take_profit else 0.0100
        stop_dist = abs(strategy.entry - strategy.stop_loss) if strategy.stop_loss else 0.0050
        rr = target_dist / stop_dist if stop_dist > 0 else 2.0

        if win:
            pnl_r = rr * (1.1 if gap_event else 0.95)
            drawdown_pct = round(rng.uniform(0.1, 0.4), 2)
            mae_pips = round(stop_dist * 10000 * rng.uniform(0.1, 0.4), 1)
            mfe_pips = round((target_dist + (gap_pips * 0.0001 if gap_event else 0)) * 10000, 1)
        else:
            # Adverse gap can cause loss exceeding -1.0 R
            pnl_r = -1.0 * (1.0 + (gap_pips / 10.0 if gap_event else 0.0))
            drawdown_pct = round(rng.uniform(0.8, 2.2 if gap_event else 1.2), 2)
            mae_pips = round((stop_dist + (gap_pips * 0.0001 if gap_event else 0)) * 10000, 1)
            mfe_pips = round(target_dist * 10000 * rng.uniform(0.0, 0.2), 1)

        return {
            "mode": self.mode_name,
            "seed": seed,
            "win": win,
            "pnl_r": round(pnl_r, 2),
            "holding_time_hours": round(strategy.expected_duration_hours * rng.uniform(0.9, 1.4), 1),
            "mae_pips": mae_pips,
            "mfe_pips": mfe_pips,
            "drawdown_pct": drawdown_pct,
            "stopped_out": not win,
            "gap_event": gap_event,
            "gap_pips": round(gap_pips, 1),
            "slippage_pips": round(gap_pips if gap_event else 0.5, 1),
            "latency_ms": round(config.base_latency_ms, 1),
        }
