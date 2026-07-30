"""Monte Carlo stress simulator."""

from __future__ import annotations

import random
from typing import Any

from app.digital_twin.modes.base import BaseSimulator
from app.shared.contracts.digital_twin import DigitalTwinRunConfig, SimulationMode
from app.shared.contracts.strategy import StrategyItem


class MonteCarloSimulator(BaseSimulator):
    """Perturbs fill order, Gaussian price noise, and returns."""

    @property
    def mode_name(self) -> str:
        return SimulationMode.MONTE_CARLO.value

    def simulate(
        self, strategy: StrategyItem, config: DigitalTwinRunConfig, seed: int = 0
    ) -> dict[str, Any]:
        rng = random.Random(seed + 202)

        # Gaussian noise perturbation
        noise = rng.gauss(0.0, 0.05)
        base_prob = min(0.88, max(0.35, (strategy.score / 100.0) * 0.85 + noise))
        win = rng.random() < base_prob

        target_dist = abs(strategy.take_profit[0] - strategy.entry) if strategy.take_profit else 0.0100
        stop_dist = abs(strategy.entry - strategy.stop_loss) if strategy.stop_loss else 0.0050
        rr = target_dist / stop_dist if stop_dist > 0 else 2.0

        if win:
            pnl_r = rr * (0.9 + rng.random() * 0.2)
            drawdown_pct = round(rng.uniform(0.15, 0.5), 2)
            mae_pips = round(stop_dist * 10000 * rng.uniform(0.15, 0.6), 1)
            mfe_pips = round(target_dist * 10000 * 1.0, 1)
        else:
            pnl_r = -1.0 * (1.0 + max(0.0, rng.gauss(0.0, 0.05)))
            drawdown_pct = round(rng.uniform(0.6, 1.5), 2)
            mae_pips = round(stop_dist * 10000 * 1.05, 1)
            mfe_pips = round(target_dist * 10000 * rng.uniform(0.0, 0.5), 1)

        return {
            "mode": self.mode_name,
            "seed": seed,
            "win": win,
            "pnl_r": round(pnl_r, 2),
            "holding_time_hours": round(strategy.expected_duration_hours * rng.uniform(0.5, 1.5), 1),
            "mae_pips": mae_pips,
            "mfe_pips": mfe_pips,
            "drawdown_pct": drawdown_pct,
            "stopped_out": not win,
            "slippage_pips": round(rng.uniform(0.1, 0.8), 1),
            "latency_ms": round(rng.uniform(10, 100), 1),
        }
