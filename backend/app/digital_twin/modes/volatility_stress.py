"""Volatility stress simulator."""

from __future__ import annotations

import random
from typing import Any

from app.digital_twin.modes.base import BaseSimulator
from app.shared.contracts.digital_twin import DigitalTwinRunConfig, SimulationMode
from app.shared.contracts.strategy import StrategyItem


class VolatilityStressSimulator(BaseSimulator):
    """Scales volatility (0.5x to 2.5x) to evaluate strategy resilience under news/shocks."""

    @property
    def mode_name(self) -> str:
        return SimulationMode.VOLATILITY_STRESS.value

    def simulate(
        self, strategy: StrategyItem, config: DigitalTwinRunConfig, seed: int = 0
    ) -> dict[str, Any]:
        rng = random.Random(seed + 606)

        vol_mult = config.volatility_multiplier * rng.uniform(0.7, 1.4)
        # High volatility increases stop-out frequency unless stop is wide
        stop_dist = abs(strategy.entry - strategy.stop_loss) if strategy.stop_loss else 0.0050
        target_dist = abs(strategy.take_profit[0] - strategy.entry) if strategy.take_profit else 0.0100

        stop_pips = stop_dist * 10000
        vol_stress = (vol_mult * 15.0) / max(5.0, stop_pips)

        base_prob = min(0.85, max(0.25, (strategy.score / 100.0) * 0.85 - (vol_stress * 0.05)))
        win = rng.random() < base_prob

        rr = target_dist / stop_dist if stop_dist > 0 else 2.0

        if win:
            pnl_r = rr * (0.9 + (vol_mult * 0.1))
            drawdown_pct = round(rng.uniform(0.2, 0.7 * vol_mult), 2)
            mae_pips = round(stop_dist * 10000 * rng.uniform(0.2, 0.7 * vol_mult), 1)
            mfe_pips = round(target_dist * 10000 * vol_mult, 1)
        else:
            pnl_r = -1.0 * (1.0 + (vol_mult * 0.1))
            drawdown_pct = round(rng.uniform(0.7, 2.0 * vol_mult), 2)
            mae_pips = round(stop_dist * 10000 * (1.0 + (vol_mult * 0.1)), 1)
            mfe_pips = round(target_dist * 10000 * rng.uniform(0.0, 0.4), 1)

        return {
            "mode": self.mode_name,
            "seed": seed,
            "win": win,
            "pnl_r": round(pnl_r, 2),
            "holding_time_hours": round((strategy.expected_duration_hours / vol_mult) * rng.uniform(0.8, 1.2), 1),
            "mae_pips": mae_pips,
            "mfe_pips": mfe_pips,
            "drawdown_pct": drawdown_pct,
            "stopped_out": not win,
            "volatility_multiplier": round(vol_mult, 2),
            "slippage_pips": round(1.0 * vol_mult, 1),
            "latency_ms": round(config.base_latency_ms, 1),
        }
