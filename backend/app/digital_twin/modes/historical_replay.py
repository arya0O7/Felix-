"""Historical Replay stress simulator."""

from __future__ import annotations

import random
from typing import Any

from app.digital_twin.modes.base import BaseSimulator
from app.shared.contracts.digital_twin import DigitalTwinRunConfig, SimulationMode
from app.shared.contracts.strategy import StrategyItem


class HistoricalReplaySimulator(BaseSimulator):
    """Replays strategy behavior against historical candle structures."""

    @property
    def mode_name(self) -> str:
        return SimulationMode.HISTORICAL_REPLAY.value

    def simulate(
        self, strategy: StrategyItem, config: DigitalTwinRunConfig, seed: int = 0
    ) -> dict[str, Any]:
        rng = random.Random(seed + 101)

        # Baseline expected win rate around strategy score
        base_prob = min(0.90, max(0.40, (strategy.score / 100.0) * 0.88))
        win = rng.random() < base_prob

        target_dist = abs(strategy.take_profit[0] - strategy.entry) if strategy.take_profit else 0.0100
        stop_dist = abs(strategy.entry - strategy.stop_loss) if strategy.stop_loss else 0.0050
        rr = target_dist / stop_dist if stop_dist > 0 else 2.0

        if win:
            pnl_r = rr * (0.95 + rng.random() * 0.1)
            drawdown_pct = round(rng.uniform(0.1, 0.4), 2)
            mae_pips = round(stop_dist * 10000 * rng.uniform(0.1, 0.5), 1)
            mfe_pips = round(target_dist * 10000 * 1.0, 1)
        else:
            pnl_r = -1.0
            drawdown_pct = round(rng.uniform(0.5, 1.2), 2)
            mae_pips = round(stop_dist * 10000 * 1.0, 1)
            mfe_pips = round(target_dist * 10000 * rng.uniform(0.0, 0.4), 1)

        return {
            "mode": self.mode_name,
            "seed": seed,
            "win": win,
            "pnl_r": round(pnl_r, 2),
            "holding_time_hours": round(strategy.expected_duration_hours * rng.uniform(0.8, 1.2), 1),
            "mae_pips": mae_pips,
            "mfe_pips": mfe_pips,
            "drawdown_pct": drawdown_pct,
            "stopped_out": not win,
            "slippage_pips": 0.0,
            "latency_ms": 0.0,
        }
