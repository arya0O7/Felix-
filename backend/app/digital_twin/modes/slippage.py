"""Slippage stress simulator."""

from __future__ import annotations

import random
from typing import Any

from app.digital_twin.modes.base import BaseSimulator
from app.shared.contracts.digital_twin import DigitalTwinRunConfig, SimulationMode
from app.shared.contracts.strategy import StrategyItem


class SlippageSimulator(BaseSimulator):
    """Models spread expansion and dynamic slippage degradation."""

    @property
    def mode_name(self) -> str:
        return SimulationMode.SLIPPAGE.value

    def simulate(
        self, strategy: StrategyItem, config: DigitalTwinRunConfig, seed: int = 0
    ) -> dict[str, Any]:
        rng = random.Random(seed + 303)

        slippage_pips = config.base_slippage_pips * rng.uniform(0.8, 2.5)
        slippage_impact = (slippage_pips * 0.0001)

        # Slippage reduces win probability and R:R
        base_prob = min(0.85, max(0.30, (strategy.score / 100.0) * 0.82 - (slippage_pips * 0.02)))
        win = rng.random() < base_prob

        target_dist = abs(strategy.take_profit[0] - strategy.entry) if strategy.take_profit else 0.0100
        stop_dist = abs(strategy.entry - strategy.stop_loss) if strategy.stop_loss else 0.0050
        rr = (target_dist - slippage_impact) / (stop_dist + slippage_impact) if stop_dist > 0 else 1.8

        if win:
            pnl_r = max(0.1, rr * 0.9)
            drawdown_pct = round(rng.uniform(0.2, 0.6), 2)
            mae_pips = round((stop_dist + slippage_impact) * 10000 * rng.uniform(0.2, 0.6), 1)
            mfe_pips = round(target_dist * 10000, 1)
        else:
            pnl_r = -1.0 * (1.0 + (slippage_pips / 10.0))
            drawdown_pct = round(rng.uniform(0.8, 1.8), 2)
            mae_pips = round((stop_dist + slippage_impact) * 10000 * 1.1, 1)
            mfe_pips = round(target_dist * 10000 * rng.uniform(0.0, 0.3), 1)

        return {
            "mode": self.mode_name,
            "seed": seed,
            "win": win,
            "pnl_r": round(pnl_r, 2),
            "holding_time_hours": round(strategy.expected_duration_hours * rng.uniform(0.7, 1.3), 1),
            "mae_pips": mae_pips,
            "mfe_pips": mfe_pips,
            "drawdown_pct": drawdown_pct,
            "stopped_out": not win,
            "slippage_pips": round(slippage_pips, 2),
            "latency_ms": round(config.base_latency_ms * rng.uniform(0.5, 1.0), 1),
        }
