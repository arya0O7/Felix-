"""Causal Analysis Engine (Phase 18).

Reconstructs explainable causal chains showing how events contributed
to outcomes. Supports forward (impact) and backward (root cause) tracing
with confidence scoring.
"""

from __future__ import annotations

import logging

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.knowledge_graph.query_engine import GraphQueryEngine
from app.knowledge_graph.repository import KnowledgeGraphRepository
from app.shared.contracts.knowledge_graph import (
    CausalChain,
    CausalStep,
    DecisionExplanation,
    GraphNode,
    TradeLineage,
)

logger = logging.getLogger(__name__)


class CausalAnalysisEngine:
    """Reconstructs causal chains for explainable AI.

    Walks the graph forward (impact analysis) and backward (root cause analysis)
    to build explainable chains of causality.
    """

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self.repo = KnowledgeGraphRepository(session)
        self.qe = GraphQueryEngine(session)

    async def trace_cause(
        self, node_id: str, max_depth: int = 10
    ) -> CausalChain:
        """Walk backward from a node to find root causes.

        Traces relationships in reverse (target->source) to identify
        what led to this node's creation.
        """
        steps: list[CausalStep] = []
        visited: set[str] = {node_id}
        frontier: list[tuple[str, int]] = [(node_id, 0)]

        while frontier and len(steps) < max_depth:
            current_id, depth = frontier.pop(0)

            # Get inbound relationships (things that influenced this node)
            rels = await self.repo.get_node_relationships(
                node_id=current_id, direction="in"
            )

            for rel in rels:
                source_id = rel.source_node_id
                if source_id in visited:
                    continue
                visited.add(source_id)

                source_node = await self.repo.get_node(source_id)
                if not source_node:
                    continue

                # Determine causality type based on relationship
                causality_type = self._classify_causality(rel.relationship_type)

                step = CausalStep(
                    node=source_node,
                    relationship=rel,
                    causality_type=causality_type,
                    weight=rel.weight,
                )
                steps.append(step)

                if depth < max_depth:
                    frontier.append((source_id, depth + 1))

        target_node = await self.repo.get_node(node_id)
        chain_confidence = (
            min(1.0, sum(s.weight for s in steps) / max(len(steps), 1))
            if steps
            else 0.0
        )

        return CausalChain(
            target_node_id=node_id,
            chain=steps,
            depth=len(steps),
            confidence=chain_confidence,
        )

    async def trace_impact(
        self, node_id: str, max_depth: int = 10
    ) -> CausalChain:
        """Walk forward from a node to see all downstream impacts.

        Traces outbound relationships to discover what this node influenced.
        """
        steps: list[CausalStep] = []
        visited: set[str] = {node_id}
        frontier: list[tuple[str, int]] = [(node_id, 0)]

        while frontier and len(steps) < max_depth:
            current_id, depth = frontier.pop(0)

            # Get outbound relationships (things this node influenced)
            rels = await self.repo.get_node_relationships(
                node_id=current_id, direction="out"
            )

            for rel in rels:
                target_id = rel.target_node_id
                if target_id in visited:
                    continue
                visited.add(target_id)

                target_node = await self.repo.get_node(target_id)
                if not target_node:
                    continue

                causality_type = self._classify_causality(rel.relationship_type)

                step = CausalStep(
                    node=target_node,
                    relationship=rel,
                    causality_type=causality_type,
                    weight=rel.weight,
                )
                steps.append(step)

                if depth < max_depth:
                    frontier.append((target_id, depth + 1))

        chain_confidence = (
            min(1.0, sum(s.weight for s in steps) / max(len(steps), 1))
            if steps
            else 0.0
        )

        return CausalChain(
            target_node_id=node_id,
            chain=steps,
            depth=len(steps),
            confidence=chain_confidence,
        )

    async def explain_decision(
        self, decision_id: str
    ) -> DecisionExplanation:
        """Full explanation of what led to a decision.

        Traces evidence, scenario, market context, and risk chains
        that contributed to this decision.
        """
        decision_node = await self.repo.get_node(decision_id)
        if not decision_node:
            raise ValueError(f"Decision node not found: {decision_id}")

        # Get inbound relationships to classify contributing factors
        rels = await self.repo.get_node_relationships(
            node_id=decision_id, direction="in"
        )

        evidence_chain: list[CausalStep] = []
        scenario_chain: list[CausalStep] = []
        context_chain: list[CausalStep] = []
        risk_chain: list[CausalStep] = []

        for rel in rels:
            source_node = await self.repo.get_node(rel.source_node_id)
            if not source_node:
                continue

            step = CausalStep(
                node=source_node,
                relationship=rel,
                causality_type="contributing",
                weight=rel.weight,
            )

            if source_node.domain == "evidence":
                evidence_chain.append(step)
            elif source_node.domain == "scenarios":
                scenario_chain.append(step)
            elif source_node.domain == "market_context":
                context_chain.append(step)
            elif source_node.domain == "risk":
                risk_chain.append(step)
            else:
                # Default: evidence
                evidence_chain.append(step)

        # Generate summary
        evidence_summary = (
            f"Decision informed by {len(evidence_chain)} evidence items, "
            f"{len(scenario_chain)} scenarios analyzed, "
            f"{len(context_chain)} market context factors, "
            f"and {len(risk_chain)} risk assessments."
        )

        return DecisionExplanation(
            decision_id=decision_id,
            decision_node=decision_node,
            evidence_chain=evidence_chain,
            scenario_chain=scenario_chain,
            market_context_chain=context_chain,
            risk_chain=risk_chain,
            summary=evidence_summary,
        )

    async def trade_lineage(self, position_id: str) -> TradeLineage:
        """Full trade lineage from detection through to P&L.

        Traces: instrument -> market_data -> structure -> smart_money ->
        evidence -> scenario -> decision -> strategy -> execution -> position
        """
        position_node = await self.repo.get_node(position_id)
        if not position_node:
            raise ValueError(f"Position node not found: {position_id}")

        steps: list[CausalStep] = []
        visited: set[str] = {position_id}
        frontier: list[str] = [position_id]

        # Walk backward to build full chain
        while frontier and len(steps) < 20:
            current_id = frontier.pop(0)

            rels = await self.repo.get_node_relationships(
                node_id=current_id, direction="in"
            )

            for rel in rels:
                source_id = rel.source_node_id
                if source_id in visited:
                    continue
                visited.add(source_id)

                source_node = await self.repo.get_node(source_id)
                if not source_node:
                    continue

                step = CausalStep(
                    node=source_node,
                    relationship=rel,
                    causality_type="direct",
                    weight=rel.weight,
                )
                steps.append(step)
                frontier.append(source_id)

        # Extract P&L from position properties
        pnl = position_node.properties.get("pnl", position_node.properties.get("pnl_usd"))
        outcome = f"P&L: {pnl}" if pnl is not None else None

        return TradeLineage(
            position_id=position_id,
            position_node=position_node,
            chain=steps,
            total_depth=len(steps),
            outcome_summary=outcome,
        )

    async def find_rejection_causes(
        self, decision_id: str
    ) -> dict:
        """For rejected decisions, find the rejection chain.

        Determines which risk evaluator rejected, which policy triggered,
        and what evidence was insufficient.
        """
        result = {
            "decision_id": decision_id,
            "rejection_reason": None,
            "rejecting_evaluator": None,
            "policy_triggered": None,
            "insufficient_evidence": [],
        }

        rels = await self.repo.get_node_relationships(
            node_id=decision_id, direction="in"
        )

        for rel in rels:
            source_node = await self.repo.get_node(rel.source_node_id)
            if not source_node:
                continue

            if source_node.node_type == "risk_approval":
                props = source_node.properties
                if props.get("status") == "rejected":
                    result["rejection_reason"] = props.get("summary", props.get("reason"))
                    # Check for related committee votes
                    vote_rels = await self.repo.get_node_relationships(
                        node_id=source_node.id, direction="in"
                    )
                    for vrel in vote_rels:
                        vote_node = await self.repo.get_node(vrel.source_node_id)
                        if vote_node and vote_node.node_type == "committee_vote":
                            vote_props = vote_node.properties
                            if vote_props.get("vote") in ("FAIL", "VETO"):
                                result["rejecting_evaluator"] = vote_props.get("committee")
                                result["policy_triggered"] = vote_props.get("reason")

            if source_node.node_type == "evidence_item":
                props = source_node.properties
                strength = props.get("strength", 0)
                if isinstance(strength, (int, float)) and strength < 50:
                    result["insufficient_evidence"].append(source_node.label)

        return result

    # --- Private Helpers ---

    @staticmethod
    def _classify_causality(rel_type: str) -> str:
        """Classify a relationship type into a causality category."""
        direct_relations = {
            "CONTAINS", "DETECTED_FROM", "FORMS", "TRIGGERED_BY",
            "FEEDS_INTO", "SUPPORTS", "SELECTED_SCENARIO",
            "GENERATED_FROM", "FILLED_POSITION",
            "INSTRUMENT_OF", "EXECUTED_AS",
        }
        contributing_relations = {
            "INFORMED_BY", "EVALUATED_BY", "VALIDATED_BY",
            "AUDITED_BY", "SNAPSHOT_AT", "SUPERSEDES",
        }
        if rel_type in direct_relations:
            return "direct"
        elif rel_type in contributing_relations:
            return "contributing"
        else:
            return "contextual"
