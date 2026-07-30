"""Simulation Manager for Phase 11 Digital Twin Engine."""

from __future__ import annotations

import logging
from typing import Any

from app.digital_twin.modes import (
    BaseSimulator,
    GapSimulator,
    HistoricalReplaySimulator,
    LatencySimulator,
    MonteCarloSimulator,
    SlippageSimulator,
    VolatilityStressSimulator,
)
from app.shared.contracts.digital_twin import DigitalTwinRunConfig, SimulationMode
from app.shared.contracts.strategy import StrategyItem

logger = logging.getLogger(__name__)


class SimulationManager:
    """Orchestrates batch runs of stress testing simulation modes."""

    def __init__(self) -> None:
        self.simulators: dict[str, BaseSimulator] = {
            SimulationMode.HISTORICAL_REPLAY.value: HistoricalReplaySimulator(),
            SimulationMode.MONTE_CARLO.value: MonteCarloSimulator(),
            SimulationMode.SLIPPAGE.value: SlippageSimulator(),
            SimulationMode.LATENCY.value: LatencySimulator(),
            SimulationMode.GAP.value: GapSimulator(),
            SimulationMode.VOLATILITY_STRESS.value: VolatilityStressSimulator(),
        }

    def run_batch(
        self, strategy: StrategyItem, config: DigitalTwinRunConfig
    ) -> list[dict[str, Any]]:
        """Run batch of simulations (e.g. 25, 100, 500) across requested modes."""
        results: list[dict[str, Any]] = []
        mode_names = [
            m.value if hasattr(m, "value") else str(m) for m in config.modes
        ]
        active_simulators = [
            sim for name, sim in self.simulators.items() if name in mode_names
        ]

        if not active_simulators:
            active_simulators = list(self.simulators.values())

        num_sims = max(1, config.simulations)
        sims_per_mode = max(1, num_sims // len(active_simulators))

        seed_counter = 0
        for sim in active_simulators:
            for _ in range(sims_per_mode):
                outcome = sim.simulate(strategy=strategy, config=config, seed=seed_counter)
                results.append(outcome)
                seed_counter += 1

        # Fill remaining iterations if division had remainder
        while len(results) < num_sims:
            sim = active_simulators[len(results) % len(active_simulators)]
            outcome = sim.simulate(strategy=strategy, config=config, seed=seed_counter)
            results.append(outcome)
            seed_counter += 1

        logger.info(
            "Executed %d stress simulation iterations for strategy %s across %d modes",
            len(results),
            strategy.strategy_id,
            len(active_simulators),
        )

        return results
