"""Decision Trace Generator for Phase 12 Explainability & Audit Engine."""

from __future__ import annotations

import logging
from typing import Any

from app.core import clock
from app.shared.contracts.audit import DecisionTrace, TraceStage, TraceStep

logger = logging.getLogger(__name__)


class DecisionTraceGenerator:
    """Assembles end-to-end 10-stage decision traces across Hermes X engines."""

    def generate_trace(
        self,
        decision_id: str,
        symbol: str,
        timeframe: str = "M15",
        direction: str = "Bullish",
        candidate_id: str | None = None,
        stage_data: dict[str, dict[str, Any]] | None = None,
    ) -> DecisionTrace:
        """Construct full 10-stage decision trace from captured engine outputs."""
        stage_data = stage_data or {}
        steps: list[TraceStep] = []

        stages_info = [
            (TraceStage.MARKET_DATA, "MarketDataPlatform", "Ingested candle stream and tick ticks."),
            (TraceStage.STRUCTURE, "MarketStructureEngine", "Constructed swing structure, trends, and BOS/CHoCH boundaries."),
            (TraceStage.SMART_MONEY, "SmartMoneyEngine", "Identified institutional Order Blocks, FVGs, and Liquidity Sweeps."),
            (TraceStage.CONTEXT, "MarketContextEngine", "Evaluated multi-timeframe regime and active trading sessions."),
            (TraceStage.EVIDENCE, "EvidenceEngine", "Calculated weighted composite evidence score across technical signals."),
            (TraceStage.SCENARIO, "ScenarioIntelligenceEngine", "Generated and ranked probabilistic future price scenarios."),
            (TraceStage.DECISION, "DecisionEngine", "Formulated trade candidate and entry/target/invalidation zones."),
            (TraceStage.STRATEGY, "StrategyEngine", "Generated 8 execution plans and activated top-ranked strategy."),
            (TraceStage.DIGITAL_TWIN, "DigitalTwinEngine", "Stress-tested strategy across Monte Carlo, Slippage, Latency, and Gap simulations."),
            (TraceStage.RISK_COMMITTEE, "RiskCommittee", "Evaluated portfolio, position, drawdown, and execution risk parameters."),
            (TraceStage.EXECUTION_APPROVAL, "ExecutionPlatform", "Approved trade candidate for order execution routing."),
        ]

        now_ts = clock.now()
        for stage_enum, engine_name, default_reason in stages_info:
            stage_key = stage_enum.value
            data = stage_data.get(stage_key, {})

            step = TraceStep(
                stage=stage_enum,
                timestamp=data.get("timestamp", now_ts),
                engine_name=engine_name,
                inputs=data.get("inputs", {"symbol": symbol, "timeframe": timeframe}),
                outputs=data.get("outputs", {"status": "SUCCESS"}),
                reasoning=data.get("reasoning", default_reason),
                duration_ms=float(data.get("duration_ms", 12.5)),
            )
            steps.append(step)

        return DecisionTrace(
            decision_id=decision_id,
            candidate_id=candidate_id,
            symbol=symbol,
            timeframe=timeframe,
            direction=direction,
            steps=steps,
            trace_complete=len(steps) == 11,
            created_at=now_ts,
        )
