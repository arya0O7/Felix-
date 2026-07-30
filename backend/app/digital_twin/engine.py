"""Phase 11 Digital Twin Engine Core.

Orchestrates batch stress simulations, metrics calculation, failure analysis,
approval determination, twin report generation, and domain event publishing.
"""

from __future__ import annotations

import asyncio
import logging
import uuid
from typing import Any

from app.events.bus import Event, EventBus
from app.shared.contracts.digital_twin import (
    DigitalTwinApproval,
    DigitalTwinRunConfig,
    TwinReport,
)
from app.shared.contracts.events import DomainEventType
from app.shared.contracts.strategy import StrategyItem
from app.digital_twin.failure_analyzer import FailureAnalyzer
from app.digital_twin.manager import SimulationManager
from app.digital_twin.metrics import TwinMetricsCalculator

logger = logging.getLogger(__name__)


class DigitalTwinEngine:
    """Core Digital Twin Engine for evaluating proposed execution strategies."""

    def __init__(self, event_bus: EventBus | None = None) -> None:
        self.event_bus = event_bus
        self.manager = SimulationManager()
        self.metrics_calculator = TwinMetricsCalculator()
        self.failure_analyzer = FailureAnalyzer()

    def run_twin_simulation(
        self,
        strategy: StrategyItem,
        config: DigitalTwinRunConfig | None = None,
    ) -> TwinReport:
        """Run batch stress simulations and generate structured Twin Report."""
        if config is None:
            config = DigitalTwinRunConfig()

        # 1. Run batch simulations across requested modes
        outcomes = self.manager.run_batch(strategy=strategy, config=config)

        # 2. Compute statistical performance metrics
        metrics = self.metrics_calculator.calculate_metrics(strategy=strategy, outcomes=outcomes)

        # 3. Diagnose failure modes and generate warnings
        failure_analysis = self.failure_analyzer.analyze(
            strategy=strategy, outcomes=outcomes, metrics=metrics
        )

        # 4. Determine approval recommendation
        recommendation = self._determine_approval(metrics=metrics, failure_analysis=failure_analysis)

        # 5. Build TwinReport
        report = TwinReport(
            report_id=str(uuid.uuid4()),
            strategy_id=strategy.strategy_id,
            simulations=len(outcomes),
            expected_return=metrics.expected_return,
            expected_drawdown=metrics.expected_drawdown,
            worst_drawdown=metrics.worst_drawdown,
            expected_win_rate=metrics.expected_win_rate,
            profit_factor=metrics.profit_factor,
            robustness=metrics.robustness_score,
            approval_recommendation=recommendation,
            warnings=failure_analysis.warnings,
            metrics=metrics,
            failure_analysis=failure_analysis,
        )

        # 6. Publish domain events
        self._publish_events(report=report)

        logger.info(
            "Digital Twin simulation completed for strategy %s: %s (Robustness: %.1f, Recommendation: %s)",
            strategy.strategy_id,
            report.report_id,
            report.robustness,
            report.approval_recommendation,
        )

        return report

    @staticmethod
    def _determine_approval(metrics: Any, failure_analysis: Any) -> DigitalTwinApproval:
        """Determine PASS, WARN, or FAIL recommendation."""
        robustness = metrics.robustness_score

        if robustness < 55.0 or failure_analysis.poor_robustness:
            return DigitalTwinApproval.FAIL
        if (
            robustness < 70.0
            or failure_analysis.frequent_stop_outs
            or failure_analysis.excessive_slippage_sensitivity
            or failure_analysis.excessive_latency_sensitivity
        ):
            return DigitalTwinApproval.WARN
        return DigitalTwinApproval.PASS

    def _publish_events(self, report: TwinReport) -> None:
        """Publish DIGITAL_TWIN_COMPLETED or DIGITAL_TWIN_FAILED event."""
        if not self.event_bus:
            return

        rec = (
            report.approval_recommendation.value
            if hasattr(report.approval_recommendation, "value")
            else str(report.approval_recommendation)
        )
        event_type = (
            DomainEventType.DIGITAL_TWIN_FAILED
            if rec == DigitalTwinApproval.FAIL.value
            else DomainEventType.DIGITAL_TWIN_COMPLETED
        )

        event = Event(
            event_type=event_type,
            payload={
                "report_id": report.report_id,
                "strategy_id": report.strategy_id,
                "simulations": report.simulations,
                "expected_return": report.expected_return,
                "expected_drawdown": report.expected_drawdown,
                "robustness": report.robustness,
                "approval_recommendation": rec,
                "warnings": report.warnings,
            },
        )

        try:
            loop = asyncio.get_running_loop()
            loop.create_task(self.event_bus.publish(event))
        except RuntimeError:
            pass
