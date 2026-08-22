"""Scenario Intelligence Engine — Core Orchestrator.

Generates competing market scenarios, manages lifecycle state, calculates ranks,
resolves scenario conflicts, and provides structured response contracts.
"""

from __future__ import annotations

import logging
from collections.abc import Sequence

from app.scenarios.conflict import ScenarioConflictResolver
from app.scenarios.generators.base import BaseScenarioGenerator
from app.scenarios.generators.breakout import BreakoutGenerator
from app.scenarios.generators.compression_expansion import (
    CompressionExpansionGenerator,
)
from app.scenarios.generators.failed_breakout import FailedBreakoutGenerator
from app.scenarios.generators.kronos import KronosScenarioGenerator
from app.scenarios.generators.liquidity_sweep import LiquiditySweepGenerator
from app.scenarios.generators.pullback import PullbackGenerator
from app.scenarios.generators.range_continuation import RangeContinuationGenerator
from app.scenarios.generators.reversal import ReversalGenerator
from app.scenarios.generators.trend_continuation import (
    TrendContinuationGenerator,
)
from app.scenarios.manager import ScenarioManager
from app.scenarios.ranking import ScenarioRanker
from app.shared.contracts.evidence import EvidenceResponse
from app.shared.contracts.scenario import (
    ScenarioItem,
    ScenarioListResponse,
    ScenarioResponse,
)

logger = logging.getLogger(__name__)


class ScenarioEngine:
    """Master Scenario Intelligence Engine."""

    def __init__(
        self,
        custom_generators: Sequence[BaseScenarioGenerator] | None = None,
    ) -> None:
        self.generators: list[BaseScenarioGenerator] = [
            TrendContinuationGenerator(),
            BreakoutGenerator(),
            PullbackGenerator(),
            ReversalGenerator(),
            LiquiditySweepGenerator(),
            RangeContinuationGenerator(),
            FailedBreakoutGenerator(),
            CompressionExpansionGenerator(),
            KronosScenarioGenerator(),
        ]
        if custom_generators:
            self.generators.extend(custom_generators)

        self.ranker = ScenarioRanker()
        self.conflict_resolver = ScenarioConflictResolver(self.ranker)
        self.manager = ScenarioManager(ranker=self.ranker)

    def register_generator(self, generator: BaseScenarioGenerator) -> None:
        """Register a new custom scenario generator plugin."""
        self.generators.append(generator)
        logger.info(
            "Registered scenario generator plugin: %s", generator.generator_name
        )

    def evaluate_evidence(
        self, evidence_response: EvidenceResponse
    ) -> ScenarioListResponse:
        """Process EvidenceResponse and generate/update market scenarios."""
        symbol = evidence_response.symbol
        timeframe = evidence_response.timeframe
        items = evidence_response.active_evidence
        composite = evidence_response.composite

        generated_scenarios: list[ScenarioItem] = []
        for gen in self.generators:
            try:
                res = gen.generate_scenarios(
                    symbol=symbol,
                    timeframe=timeframe,
                    evidence_items=items,
                    composite=composite,
                )
                generated_scenarios.extend(res)
            except Exception as e:
                logger.error(
                    "Error running scenario generator %s: %s", gen.generator_name, e
                )

        self.manager.add_scenarios(symbol, timeframe, generated_scenarios)
        active_scenarios = self.manager.get_active_scenarios(symbol, timeframe)

        top_scenario = active_scenarios[0] if active_scenarios else None

        return ScenarioListResponse(
            symbol=symbol,
            timeframe=timeframe,
            total_count=len(active_scenarios),
            top_scenario=top_scenario,
            scenarios=active_scenarios,
        )

    def get_single_scenario_response(
        self, symbol: str, timeframe: str, scenario_id: str
    ) -> ScenarioResponse | None:
        """Fetch single scenario detail with rank and conflicts."""
        active = self.manager.get_active_scenarios(symbol, timeframe)
        target = next((s for s in active if s.id == scenario_id), None)
        if not target:
            return None

        rank = next((idx + 1 for idx, s in enumerate(active) if s.id == scenario_id), 1)
        conflicts = self.conflict_resolver.resolve_conflicts(active)

        return ScenarioResponse(
            scenario=target,
            rank=rank,
            total_active=len(active),
            conflicts=conflicts,
        )
