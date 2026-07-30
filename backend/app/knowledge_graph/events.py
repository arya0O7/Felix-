"""Knowledge Graph Event Handlers (Phase 18).

Subscribes to all domain events and updates the knowledge graph.
Each handler extracts entity data from event payloads, creates/
updates graph nodes, and builds relationships between them.
"""

from __future__ import annotations

import logging
from uuid import uuid4

from app.events.bus import Event, EventBus
from app.knowledge_graph.service import KnowledgeGraphService
from app.shared.contracts.events import DomainEventType

logger = logging.getLogger(__name__)


class GraphEventHandler:
    """Handles domain events by updating the knowledge graph.

    Each method handles one event type, extracting entities and
    creating/updating graph nodes and relationships.
    """

    def __init__(self, graph_service: KnowledgeGraphService) -> None:
        self._gs = graph_service

    # --- Market Data Events ---

    async def _handle_new_candle(self, event: Event) -> None:
        """Create candle node and link to instrument."""
        data = event.payload
        symbol = data["symbol"]
        timeframe = data["timeframe"]
        timestamp = str(data.get("timestamp", ""))

        # Create instrument node
        inst_id = f"instrument_{symbol.lower()}"
        await self._gs.upsert_node(
            node_id=inst_id,
            node_type="instrument",
            label=f"Instrument {symbol}",
            domain="market_data",
            properties={"symbol": symbol},
        )

        # Create candle node
        candle_id = f"candle_{symbol.lower()}_{timeframe}_{timestamp[:10]}"
        await self._gs.upsert_node(
            node_id=candle_id,
            node_type="candle",
            label=f"{symbol} {timeframe} {timestamp[:10]}",
            domain="market_data",
            properties=data,
        )

        # Create CONTAINS relationship
        await self._gs.create_relationship(
            source_id=inst_id,
            target_id=candle_id,
            rel_type="CONTAINS",
            properties={"timeframe": timeframe},
        )

    async def _handle_symbol_list_updated(self, event: Event) -> None:
        """Update instrument nodes when symbol list changes."""
        data = event.payload
        symbols = data.get("symbols", [])
        for symbol in symbols:
            inst_id = f"instrument_{symbol.lower()}"
            await self._gs.upsert_node(
                node_id=inst_id,
                node_type="instrument",
                label=f"Instrument {symbol}",
                domain="market_data",
                properties={"symbol": symbol},
            )

    # --- Market Structure Events ---

    async def _handle_structure_updated(self, event: Event) -> None:
        """Create structure snapshot node and link to market data."""
        data = event.payload
        symbol = data["symbol"]
        trend = data.get("trend", "unknown")
        confidence = data.get("confidence", 0)
        snapshot_id = f"struct_{uuid4().hex[:8]}"

        await self._gs.upsert_node(
            node_id=snapshot_id,
            node_type="structure_snapshot",
            label=f"Structure {symbol} trend={trend}",
            domain="market_structure",
            properties=data,
        )

        # Link to instrument
        inst_id = f"instrument_{symbol.lower()}"
        await self._gs.create_relationship(
            source_id=snapshot_id,
            target_id=inst_id,
            rel_type="DETECTED_FROM",
            weight=confidence / 100.0 if isinstance(confidence, (int, float)) else 0.5,
        )

    async def _handle_bos_detected(self, event: Event) -> None:
        """Create BOS node and link to structure."""
        data = event.payload
        symbol = data["symbol"]
        direction = data.get("direction", "unknown")
        price = data.get("price", 0)
        bos_id = f"bos_{uuid4().hex[:8]}"

        await self._gs.upsert_node(
            node_id=bos_id,
            node_type="bos",
            label=f"BOS {symbol} {direction} @ {price}",
            domain="market_structure",
            properties=data,
        )

    async def _handle_choch_detected(self, event: Event) -> None:
        """Create CHoCH node."""
        data = event.payload
        symbol = data["symbol"]
        direction = data.get("direction", "unknown")
        choch_id = f"choch_{uuid4().hex[:8]}"

        await self._gs.upsert_node(
            node_id=choch_id,
            node_type="choch",
            label=f"CHoCH {symbol} {direction}",
            domain="market_structure",
            properties=data,
        )

    async def _handle_trend_changed(self, event: Event) -> None:
        """Update trend on instrument node."""
        data = event.payload
        symbol = data["symbol"]
        inst_id = f"instrument_{symbol.lower()}"
        node = await self._gs.get_node(inst_id)
        if node:
            props = dict(node.properties)
            props["trend"] = data.get("new_trend", "unknown")
            await self._gs.upsert_node(
                node_id=inst_id,
                node_type="instrument",
                label=node.label,
                domain="market_data",
                properties=props,
            )

    # --- Smart Money Events ---

    async def _handle_smart_money_updated(self, event: Event) -> None:
        """Create smart money snapshot node."""
        data = event.payload
        symbol = data["symbol"]
        sm_id = f"sm_{uuid4().hex[:8]}"

        await self._gs.upsert_node(
            node_id=sm_id,
            node_type="smart_money_snapshot",
            label=f"Smart Money {symbol}",
            domain="smart_money",
            properties=data,
        )

    async def _handle_order_block_created(self, event: Event) -> None:
        """Create order block node."""
        data = event.payload
        symbol = data["symbol"]
        ob_type = data.get("order_block_type", data.get("type", "unknown"))
        ob_id = f"ob_{uuid4().hex[:8]}"

        await self._gs.upsert_node(
            node_id=ob_id,
            node_type="order_block",
            label=f"OB {symbol} {ob_type}",
            domain="smart_money",
            properties=data,
        )

        # Link to instrument
        inst_id = f"instrument_{symbol.lower()}"
        await self._gs.create_relationship(
            source_id=ob_id,
            target_id=inst_id,
            rel_type="FORMED_AT",
            weight=1.0,
        )

    async def _handle_ob_invalidated(self, event: Event) -> None:
        """Mark order block node as inactive."""
        ob_id = event.payload.get("order_block_id", "")
        if ob_id:
            await self._gs.deactivate_node(ob_id)

    async def _handle_fvg_created(self, event: Event) -> None:
        """Create FVG node."""
        data = event.payload
        symbol = data["symbol"]
        fvg_type = data.get("fvg_type", data.get("type", "unknown"))
        fvg_id = f"fvg_{uuid4().hex[:8]}"

        await self._gs.upsert_node(
            node_id=fvg_id,
            node_type="fvg",
            label=f"FVG {symbol} {fvg_type}",
            domain="smart_money",
            properties=data,
        )

    async def _handle_fvg_filled(self, event: Event) -> None:
        """Mark FVG node as filled."""
        fvg_id = event.payload.get("fvg_id", "")
        if fvg_id:
            node = await self._gs.get_node(fvg_id)
            if node:
                props = dict(node.properties)
                props["status"] = "filled"
                await self._gs.upsert_node(
                    node_id=fvg_id,
                    node_type=node.node_type,
                    label=node.label,
                    domain=node.domain,
                    properties=props,
                )

    async def _handle_liquidity_sweep(self, event: Event) -> None:
        """Create liquidity sweep node."""
        data = event.payload
        symbol = data["symbol"]
        direction = data.get("direction", "unknown")
        ls_id = f"ls_{uuid4().hex[:8]}"

        await self._gs.upsert_node(
            node_id=ls_id,
            node_type="liquidity_sweep",
            label=f"Sweep {symbol} {direction}",
            domain="smart_money",
            properties=data,
        )

    # --- Market Context Events ---

    async def _handle_context_updated(self, event: Event) -> None:
        """Create context snapshot node."""
        data = event.payload
        symbol = data["symbol"]
        regime = data.get("regime", "unknown")
        ctx_id = f"ctx_{uuid4().hex[:8]}"

        await self._gs.upsert_node(
            node_id=ctx_id,
            node_type="market_context",
            label=f"Context {symbol} regime={regime}",
            domain="market_context",
            properties=data,
        )

    async def _handle_regime_changed(self, event: Event) -> None:
        """Create regime-specific context node."""
        data = event.payload
        symbol = data["symbol"]
        regime = data.get("new_regime", data.get("regime", "unknown"))
        regime_id = f"regime_{symbol.lower()}_{uuid4().hex[:8]}"

        await self._gs.upsert_node(
            node_id=regime_id,
            node_type="market_context",
            label=f"Regime {symbol}={regime}",
            domain="market_context",
            properties=data,
        )

    # --- Evidence Events ---

    async def _handle_evidence_created(self, event: Event) -> None:
        """Create evidence node and link to related entities."""
        data = event.payload
        evidence_id = data.get("evidence_id", f"ev_{uuid4().hex[:8]}")
        category = data.get("category", "unknown")
        direction = data.get("direction", "neutral")
        symbol = data.get("symbol", "unknown")

        await self._gs.upsert_node(
            node_id=evidence_id,
            node_type="evidence_item",
            label=f"Evidence {category} {direction}",
            domain="evidence",
            properties=data,
        )

        # Link to instrument
        inst_id = f"instrument_{symbol.lower()}"
        inst_node = await self._gs.get_node(inst_id)
        if inst_node:
            await self._gs.create_relationship(
                source_id=evidence_id,
                target_id=inst_id,
                rel_type="ABOUT",
                weight=1.0,
            )

    async def _handle_evidence_updated(self, event: Event) -> None:
        """Update evidence node properties."""
        evidence_id = event.payload.get("evidence_id", "")
        data = event.payload
        if evidence_id:
            node = await self._gs.get_node(evidence_id)
            if node:
                props = dict(node.properties)
                props.update(data)
                await self._gs.upsert_node(
                    node_id=evidence_id,
                    node_type=node.node_type,
                    label=node.label,
                    domain=node.domain,
                    properties=props,
                )

    async def _handle_evidence_expired(self, event: Event) -> None:
        """Deactivate expired evidence nodes."""
        evidence_id = event.payload.get("evidence_id", "")
        if evidence_id:
            node = await self._gs.get_node(evidence_id)
            if node:
                props = dict(node.properties)
                props["expired"] = True
                await self._gs.upsert_node(
                    node_id=evidence_id,
                    node_type=node.node_type,
                    label=node.label,
                    domain=node.domain,
                    properties=props,
                )

    # --- Scenario Events ---

    async def _handle_scenario_created(self, event: Event) -> None:
        """Create scenario node and link to evidence."""
        data = event.payload
        symbol = data.get("symbol", "unknown")
        scenario_id = data.get("scenario_id", data.get("id", f"sc_{uuid4().hex[:8]}"))
        scenario_type = data.get("type", "unknown")
        probability = data.get("probability", 0.0)

        await self._gs.upsert_node(
            node_id=scenario_id,
            node_type="scenario",
            label=f"Scenario {symbol} {scenario_type} p={probability}",
            domain="scenarios",
            properties=data,
        )

        # Link to instrument
        inst_id = f"instrument_{symbol.lower()}"
        inst_node = await self._gs.get_node(inst_id)
        if inst_node:
            await self._gs.create_relationship(
                source_id=scenario_id,
                target_id=inst_id,
                rel_type="ABOUT",
                weight=probability / 100.0 if isinstance(probability, (int, float)) else 0.5,
            )

    async def _handle_scenario_confirmed(self, event: Event) -> None:
        """Update scenario node to confirmed status."""
        scenario_id = event.payload.get("scenario_id", "")
        data = event.payload
        if scenario_id:
            node = await self._gs.get_node(scenario_id)
            if node:
                props = dict(node.properties)
                props["status"] = "confirmed"
                props.update(data)
                await self._gs.upsert_node(
                    node_id=scenario_id,
                    node_type=node.node_type,
                    label=node.label,
                    domain=node.domain,
                    properties=props,
                )

    async def _handle_scenario_invalidated(self, event: Event) -> None:
        """Update scenario node to invalidated."""
        scenario_id = event.payload.get("scenario_id", "")
        if scenario_id:
            node = await self._gs.get_node(scenario_id)
            if node:
                props = dict(node.properties)
                props["status"] = "invalidated"
                await self._gs.upsert_node(
                    node_id=scenario_id,
                    node_type=node.node_type,
                    label=node.label,
                    domain=node.domain,
                    properties=props,
                )

    # --- Decision Events ---

    async def _handle_decision_created(self, event: Event) -> None:
        """Create decision node and link to scenarios/evidence."""
        data = event.payload
        symbol = data.get("symbol", "unknown")
        decision_id = data.get("decision_id", f"dec_{uuid4().hex[:8]}")
        status = data.get("status", "pending")
        score = data.get("opportunity_score", 0.0)

        await self._gs.upsert_node(
            node_id=decision_id,
            node_type="decision",
            label=f"Decision {symbol} status={status} score={score}",
            domain="decision",
            properties=data,
        )

        # Link to instrument
        inst_id = f"instrument_{symbol.lower()}"
        inst_node = await self._gs.get_node(inst_id)
        if inst_node:
            await self._gs.create_relationship(
                source_id=decision_id,
                target_id=inst_id,
                rel_type="INSTRUMENT_OF",
                weight=score / 100.0 if isinstance(score, (int, float)) else 0.5,
            )

        # Link to selected scenario
        scenario_id = data.get("selected_scenario")
        if scenario_id:
            scenario_node = await self._gs.get_node(scenario_id)
            if scenario_node:
                await self._gs.create_relationship(
                    source_id=decision_id,
                    target_id=scenario_id,
                    rel_type="SELECTED_SCENARIO",
                    weight=1.0,
                )

    async def _handle_decision_updated(self, event: Event) -> None:
        """Update decision node."""
        decision_id = event.payload.get("decision_id", "")
        data = event.payload
        if decision_id:
            node = await self._gs.get_node(decision_id)
            if node:
                props = dict(node.properties)
                props.update(data)
                await self._gs.upsert_node(
                    node_id=decision_id,
                    node_type=node.node_type,
                    label=node.label,
                    domain=node.domain,
                    properties=props,
                )

    async def _handle_decision_withdrawn(self, event: Event) -> None:
        """Mark decision as withdrawn."""
        decision_id = event.payload.get("decision_id", "")
        if decision_id:
            node = await self._gs.get_node(decision_id)
            if node:
                props = dict(node.properties)
                props["status"] = "withdrawn"
                props["reason"] = event.payload.get("reason", "")
                await self._gs.upsert_node(
                    node_id=decision_id,
                    node_type=node.node_type,
                    label=node.label,
                    domain=node.domain,
                    properties=props,
                )

    async def _handle_trade_candidate(self, event: Event) -> None:
        """Create trade candidate node and link to decision."""
        data = event.payload
        candidate_id = data.get("candidate_id", f"tc_{uuid4().hex[:8]}")
        decision_id = data.get("decision_id", "")
        direction = data.get("direction", "unknown")

        await self._gs.upsert_node(
            node_id=candidate_id,
            node_type="trade_candidate",
            label=f"Candidate {direction} from {decision_id[:8]}",
            domain="decision",
            properties=data,
        )

        if decision_id:
            dec_node = await self._gs.get_node(decision_id)
            if dec_node:
                await self._gs.create_relationship(
                    source_id=candidate_id,
                    target_id=decision_id,
                    rel_type="ORIGINATES_FROM",
                    weight=1.0,
                )

    # --- Risk Events ---

    async def _handle_trade_approved(self, event: Event) -> None:
        """Create risk approval node."""
        data = event.payload
        approval_id = data.get("approval_id", f"ra_{uuid4().hex[:8]}")
        candidate_id = data.get("trade_candidate_id", "") or data.get("candidate_id", "")

        await self._gs.upsert_node(
            node_id=approval_id,
            node_type="risk_approval",
            label=f"Approval {approval_id[:8]} status=approved",
            domain="risk",
            properties={**data, "status": "approved"},
        )

        if candidate_id:
            cand_node = await self._gs.get_node(candidate_id)
            if cand_node:
                await self._gs.create_relationship(
                    source_id=approval_id,
                    target_id=candidate_id,
                    rel_type="EVALUATED_BY",
                    weight=1.0,
                )

    async def _handle_trade_rejected(self, event: Event) -> None:
        """Create risk rejection node."""
        data = event.payload
        approval_id = data.get("approval_id", f"ra_{uuid4().hex[:8]}")
        candidate_id = data.get("trade_candidate_id", "") or data.get("candidate_id", "")

        await self._gs.upsert_node(
            node_id=approval_id,
            node_type="risk_approval",
            label=f"Rejection {approval_id[:8]}",
            domain="risk",
            properties={**data, "status": "rejected"},
        )

        if candidate_id:
            cand_node = await self._gs.get_node(candidate_id)
            if cand_node:
                await self._gs.create_relationship(
                    source_id=approval_id,
                    target_id=candidate_id,
                    rel_type="EVALUATED_BY",
                    weight=0.0,
                )

    # --- Strategy Events ---

    async def _handle_strategy_created(self, event: Event) -> None:
        """Create strategy node and link to decision."""
        data = event.payload
        strategy_id = data.get("strategy_id", f"strat_{uuid4().hex[:8]}")
        decision_id = data.get("decision_id", "")
        symbol = data.get("symbol", "unknown")

        await self._gs.upsert_node(
            node_id=strategy_id,
            node_type="strategy",
            label=f"Strategy {symbol} type={data.get('strategy_type', 'unknown')}",
            domain="strategy",
            properties=data,
        )

        if decision_id:
            dec_node = await self._gs.get_node(decision_id)
            if dec_node:
                await self._gs.create_relationship(
                    source_id=strategy_id,
                    target_id=decision_id,
                    rel_type="GENERATED_FROM",
                    weight=1.0,
                )

    async def _handle_strategy_completed(self, event: Event) -> None:
        """Mark strategy completed."""
        strategy_id = event.payload.get("strategy_id", "")
        data = event.payload
        if strategy_id:
            node = await self._gs.get_node(strategy_id)
            if node:
                props = dict(node.properties)
                props["status"] = "completed"
                props.update(data)
                await self._gs.upsert_node(
                    node_id=strategy_id,
                    node_type=node.node_type,
                    label=node.label,
                    domain=node.domain,
                    properties=props,
                )

    # --- Digital Twin Events ---

    async def _handle_twin_completed(self, event: Event) -> None:
        """Create digital twin report node and link to strategy."""
        data = event.payload
        report_id = data.get("report_id", f"tw_{uuid4().hex[:8]}")
        strategy_id = data.get("strategy_id", "")

        await self._gs.upsert_node(
            node_id=report_id,
            node_type="digital_twin_report",
            label=f"Digital Twin {report_id[:8]}",
            domain="digital_twin",
            properties=data,
        )

        if strategy_id:
            strat_node = await self._gs.get_node(strategy_id)
            if strat_node:
                await self._gs.create_relationship(
                    source_id=report_id,
                    target_id=strategy_id,
                    rel_type="VALIDATED_BY",
                    weight=1.0,
                )

    # --- Audit Events ---

    async def _handle_audit_created(self, event: Event) -> None:
        """Create audit record node."""
        data = event.payload
        audit_id = data.get("audit_id", f"aud_{uuid4().hex[:8]}")
        decision_id = data.get("decision_id", "")

        await self._gs.upsert_node(
            node_id=audit_id,
            node_type="audit_record",
            label=f"Audit {decision_id[:16] if decision_id else audit_id[:8]}",
            domain="audit",
            properties=data,
        )

        if decision_id:
            dec_node = await self._gs.get_node(decision_id)
            if dec_node:
                await self._gs.create_relationship(
                    source_id=audit_id,
                    target_id=decision_id,
                    rel_type="AUDITED_BY",
                    weight=1.0,
                )

    # --- Execution Events ---

    async def _handle_order_filled(self, event: Event) -> None:
        """Create execution order node."""
        data = event.payload
        order_id = data.get("order_id", f"ord_{uuid4().hex[:8]}")
        strategy_id = data.get("strategy_id", data.get("strategy_id", ""))
        symbol = data.get("symbol", "unknown")

        await self._gs.upsert_node(
            node_id=order_id,
            node_type="execution_order",
            label=f"Order {symbol} {data.get('side', 'unknown')} filled",
            domain="execution",
            properties=data,
        )

        if strategy_id:
            strat_node = await self._gs.get_node(strategy_id)
            if strat_node:
                await self._gs.create_relationship(
                    source_id=strategy_id,
                    target_id=order_id,
                    rel_type="EXECUTED_AS",
                    weight=1.0,
                )

    async def _handle_position_opened(self, event: Event) -> None:
        """Create position node and link to order."""
        data = event.payload
        position_id = data.get("position_id", f"pos_{uuid4().hex[:8]}")
        order_id = data.get("order_id", "")
        symbol = data.get("symbol", "unknown")

        await self._gs.upsert_node(
            node_id=position_id,
            node_type="position",
            label=f"Position {symbol} {data.get('side', 'unknown')}",
            domain="execution",
            properties=data,
        )

        if order_id:
            order_node = await self._gs.get_node(order_id)
            if order_node:
                await self._gs.create_relationship(
                    source_id=order_id,
                    target_id=position_id,
                    rel_type="FILLED_POSITION",
                    weight=1.0,
                )

    async def _handle_position_closed(self, event: Event) -> None:
        """Update position node with close info."""
        position_id = event.payload.get("position_id", "")
        data = event.payload
        if position_id:
            node = await self._gs.get_node(position_id)
            if node:
                props = dict(node.properties)
                props["closed"] = True
                props["pnl"] = data.get("pnl_usd", data.get("pnl", 0))
                props.update(data)
                await self._gs.upsert_node(
                    node_id=position_id,
                    node_type=node.node_type,
                    label=node.label,
                    domain=node.domain,
                    properties=props,
                )

    # --- Paper Trading Events ---

    async def _handle_paper_order(self, event: Event) -> None:
        """Create paper order node."""
        data = event.payload
        order_id = data.get("order_id", f"po_{uuid4().hex[:8]}")
        symbol = data.get("symbol", "unknown")

        await self._gs.upsert_node(
            node_id=order_id,
            node_type="paper_order",
            label=f"Paper Order {symbol}",
            domain="paper",
            properties=data,
        )

    async def _handle_paper_position_closed(self, event: Event) -> None:
        """Create paper position node."""
        data = event.payload
        pos_id = data.get("position_id", f"pp_{uuid4().hex[:8]}")
        symbol = data.get("symbol", "unknown")

        await self._gs.upsert_node(
            node_id=pos_id,
            node_type="paper_position",
            label=f"Paper Position {symbol} closed P&L={data.get('pnl', 0)}",
            domain="paper",
            properties=data,
        )

    # --- Research Events ---

    async def _handle_experiment_created(self, event: Event) -> None:
        """Create experiment node."""
        data = event.payload
        exp_id = data.get("experiment_id", f"exp_{uuid4().hex[:8]}")
        hypothesis = data.get("hypothesis", "No hypothesis")
        category = data.get("category", "unknown")

        await self._gs.upsert_node(
            node_id=exp_id,
            node_type="experiment",
            label=f"Experiment {category}: {hypothesis[:50]}",
            domain="research",
            properties=data,
        )

    async def _handle_promotion_approved(self, event: Event) -> None:
        """Create promotion record node and link experiment to strategy."""
        data = event.payload
        promotion_id = f"prom_{uuid4().hex[:8]}"
        experiment_id = data.get("experiment_id", "")
        strategy_id = data.get("strategy_id", "")

        await self._gs.upsert_node(
            node_id=promotion_id,
            node_type="promotion",
            label=f"Promotion {experiment_id[:12] if experiment_id else promotion_id[:8]}",
            domain="research",
            properties=data,
        )

        if experiment_id and strategy_id:
            exp_node = await self._gs.get_node(experiment_id)
            strat_node = await self._gs.get_node(strategy_id)
            if exp_node and strat_node:
                await self._gs.create_relationship(
                    source_id=experiment_id,
                    target_id=strategy_id,
                    rel_type="PROMOTED_FROM",
                    weight=1.0,
                )

    # --- Mission Control Events ---

    async def _handle_alert(self, event: Event) -> None:
        """Create system alert node."""
        data = event.payload
        alert_id = data.get("alert_id", f"alert_{uuid4().hex[:8]}")
        severity = data.get("severity", "info")

        await self._gs.upsert_node(
            node_id=alert_id,
            node_type="system_alert",
            label=f"Alert [{severity}] {data.get('message', '')[:50]}",
            domain="mission_control",
            properties=data,
        )

    async def _handle_config_changed(self, event: Event) -> None:
        """Create config version node."""
        data = event.payload
        config_id = data.get("config_id", f"cfg_{uuid4().hex[:8]}")
        scope = data.get("scope", "global")

        await self._gs.upsert_node(
            node_id=config_id,
            node_type="config_version",
            label=f"Config {scope} v{data.get('version_number', '?')}",
            domain="mission_control",
            properties=data,
        )

    async def _handle_report_generated(self, event: Event) -> None:
        """Create report metadata node."""
        data = event.payload
        report_id = data.get("report_id", f"rpt_{uuid4().hex[:8]}")
        report_type = data.get("report_type", "unknown")

        await self._gs.upsert_node(
            node_id=report_id,
            node_type="report",
            label=f"Report {report_type} {report_id[:8]}",
            domain="mission_control",
            properties=data,
        )


def register_knowledge_graph_event_handlers(
    event_bus: EventBus,
    graph_service: KnowledgeGraphService,
) -> None:
    """Subscribe all knowledge graph event handlers."""
    handler = GraphEventHandler(graph_service)

    # Market Data
    event_bus.subscribe(DomainEventType.NEW_CANDLE, handler._handle_new_candle)
    event_bus.subscribe(
        DomainEventType.SYMBOL_LIST_UPDATED, handler._handle_symbol_list_updated
    )

    # Market Structure
    event_bus.subscribe(
        DomainEventType.STRUCTURE_UPDATED, handler._handle_structure_updated
    )
    event_bus.subscribe(DomainEventType.BOS_DETECTED, handler._handle_bos_detected)
    event_bus.subscribe(
        DomainEventType.CHOCH_DETECTED, handler._handle_choch_detected
    )
    event_bus.subscribe(DomainEventType.TREND_CHANGED, handler._handle_trend_changed)

    # Smart Money
    event_bus.subscribe(
        DomainEventType.SMART_MONEY_UPDATED, handler._handle_smart_money_updated
    )
    event_bus.subscribe(
        DomainEventType.ORDER_BLOCK_CREATED, handler._handle_order_block_created
    )
    event_bus.subscribe(
        DomainEventType.ORDER_BLOCK_INVALIDATED, handler._handle_ob_invalidated
    )
    event_bus.subscribe(DomainEventType.FVG_CREATED, handler._handle_fvg_created)
    event_bus.subscribe(DomainEventType.FVG_FILLED, handler._handle_fvg_filled)
    event_bus.subscribe(
        DomainEventType.LIQUIDITY_SWEEP, handler._handle_liquidity_sweep
    )

    # Market Context
    event_bus.subscribe(
        DomainEventType.MARKET_CONTEXT_UPDATED, handler._handle_context_updated
    )
    event_bus.subscribe(
        DomainEventType.REGIME_CHANGED, handler._handle_regime_changed
    )

    # Evidence
    event_bus.subscribe(
        DomainEventType.EVIDENCE_CREATED, handler._handle_evidence_created
    )
    event_bus.subscribe(
        DomainEventType.EVIDENCE_UPDATED, handler._handle_evidence_updated
    )
    event_bus.subscribe(
        DomainEventType.EVIDENCE_EXPIRED, handler._handle_evidence_expired
    )

    # Scenarios
    event_bus.subscribe(
        DomainEventType.SCENARIO_CREATED, handler._handle_scenario_created
    )
    event_bus.subscribe(
        DomainEventType.SCENARIO_CONFIRMED, handler._handle_scenario_confirmed
    )
    event_bus.subscribe(
        DomainEventType.SCENARIO_INVALIDATED, handler._handle_scenario_invalidated
    )

    # Decisions
    event_bus.subscribe(
        DomainEventType.DECISION_CREATED, handler._handle_decision_created
    )
    event_bus.subscribe(
        DomainEventType.DECISION_UPDATED, handler._handle_decision_updated
    )
    event_bus.subscribe(
        DomainEventType.DECISION_WITHDRAWN, handler._handle_decision_withdrawn
    )
    event_bus.subscribe(
        DomainEventType.TRADE_CANDIDATE_CREATED, handler._handle_trade_candidate
    )

    # Risk
    event_bus.subscribe(
        DomainEventType.TRADE_APPROVED, handler._handle_trade_approved
    )
    event_bus.subscribe(
        DomainEventType.TRADE_REJECTED, handler._handle_trade_rejected
    )

    # Strategy
    event_bus.subscribe(
        DomainEventType.STRATEGY_CREATED, handler._handle_strategy_created
    )
    event_bus.subscribe(
        DomainEventType.STRATEGY_COMPLETED, handler._handle_strategy_completed
    )

    # Digital Twin
    event_bus.subscribe(
        DomainEventType.DIGITAL_TWIN_COMPLETED, handler._handle_twin_completed
    )

    # Audit
    event_bus.subscribe(
        DomainEventType.AUDIT_RECORD_CREATED, handler._handle_audit_created
    )

    # Execution
    event_bus.subscribe(DomainEventType.ORDER_FILLED, handler._handle_order_filled)
    event_bus.subscribe(
        DomainEventType.POSITION_OPENED, handler._handle_position_opened
    )
    event_bus.subscribe(
        DomainEventType.POSITION_CLOSED, handler._handle_position_closed
    )

    # Paper Trading
    event_bus.subscribe(
        DomainEventType.PAPER_ORDER_CREATED, handler._handle_paper_order
    )
    event_bus.subscribe(
        DomainEventType.PAPER_POSITION_CLOSED, handler._handle_paper_position_closed
    )

    # Research
    event_bus.subscribe(
        DomainEventType.EXPERIMENT_CREATED, handler._handle_experiment_created
    )
    event_bus.subscribe(
        DomainEventType.PROMOTION_APPROVED, handler._handle_promotion_approved
    )

    # Mission Control
    event_bus.subscribe(DomainEventType.SYSTEM_ALERT_RAISED, handler._handle_alert)
    event_bus.subscribe(
        DomainEventType.CONFIG_CHANGED, handler._handle_config_changed
    )
    event_bus.subscribe(
        DomainEventType.REPORT_GENERATED, handler._handle_report_generated
    )

    logger.info(
        "Registered %d knowledge graph event handlers", 32
    )
