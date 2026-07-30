"""
OmniTrader Decision Engine — Confidence-Weighted Multi-Agent Voting.

Phase 4 enhancements:
  - Calibrated agent weights from historical accuracy
  - Dissent detection and position sizing adjustment
  - Regime-aware confidence adjustment
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from omnitrader.core.logging import get_logger
from omnitrader.core.types import Direction, MarketRegime, OrderType, confidence_to_level
from omnitrader.schemas.models import AgentOutput, MarketSnapshot, TradeDecision

log = get_logger(__name__, component="decision_engine")


class DecisionEngine:
    """
    Combines agent outputs into a calibrated trade decision.

    Calibration process:
      1. Historical accuracy adjusts agent weights
      2. Weighted voting produces direction + confidence
      3. Dissent detection adjusts size
      4. Regime adjustment modifies final confidence
    """

    def __init__(self, min_confidence: float = 0.60):
        self.min_confidence = min_confidence
        # Agent accuracy tracking: agent_name → {correct, total}
        self._accuracy: Dict[str, Dict[str, float]] = {}

    # ------------------------------------------------------------------
    # Calibration
    # ------------------------------------------------------------------

    def record_outcome(self, agent_name: str, correct: bool) -> None:
        """Record whether an agent's prediction was correct."""
        if agent_name not in self._accuracy:
            self._accuracy[agent_name] = {"correct": 0, "total": 0}
        self._accuracy[agent_name]["total"] += 1
        if correct:
            self._accuracy[agent_name]["correct"] += 1

    def get_agent_accuracy(self, agent_name: str) -> float:
        """Get historical accuracy for an agent (0-1). Default 0.5 for unknown."""
        stats = self._accuracy.get(agent_name)
        if stats and stats["total"] > 0:
            return stats["correct"] / stats["total"]
        return 0.5

    def get_calibrated_weight(self, agent_name: str, base_weight: float) -> float:
        """Adjust agent weight by historical accuracy."""
        accuracy = self.get_agent_accuracy(agent_name)
        # Blend: base_weight × (0.5 + accuracy/2) — ranges 0.25 to 1.0 of base
        return base_weight * (0.5 + accuracy / 2)

    # ------------------------------------------------------------------
    # Decision
    # ------------------------------------------------------------------

    def decide(
        self,
        agent_outputs: List[AgentOutput],
        snapshot: MarketSnapshot,
        correlation_id: str = "",
        regime: Optional[MarketRegime] = None,
        debate_history: Optional[List[Dict[str, str]]] = None,
    ) -> TradeDecision:
        """
        Aggregate agent votes into a calibrated trade decision.

        Algorithm:
          1. Each agent votes BUY/SELL/HOLD
          2. Votes weighted by (calibrated_weight × agent.confidence)
          3. Net score → direction
          4. Calibrated confidence = weighted average
          5. Dissent detection flags disagreement
          6. Regime adjustment fine-tunes confidence
        """
        if not agent_outputs:
            return TradeDecision(
                ticker=snapshot.ticker,
                direction=Direction.HOLD,
                confidence=0.0,
                reasoning="No agent outputs to evaluate.",
                correlation_id=correlation_id,
            )

        # Weighted voting with calibration
        buy_score = 0.0
        sell_score = 0.0
        hold_score = 0.0
        total_weight = 0.0
        agent_votes: Dict[str, Direction] = {}
        agent_confidences: Dict[str, float] = {}
        dissenters: List[str] = []

        for output in agent_outputs:
            agent_name = output.agent_role.value
            base_weight = output.metadata.get("weight", 1.0)

            # Calibrate weight by historical accuracy
            calibrated_weight = self.get_calibrated_weight(agent_name, base_weight)
            weighted_conf = calibrated_weight * output.confidence

            agent_votes[agent_name] = output.direction
            agent_confidences[agent_name] = output.confidence

            if output.direction == Direction.BUY:
                buy_score += weighted_conf
            elif output.direction == Direction.SELL:
                sell_score += weighted_conf
            else:
                hold_score += weighted_conf

            total_weight += calibrated_weight

        # Determine direction
        net_bull = buy_score - sell_score
        if net_bull > 0 and buy_score > hold_score:
            direction = Direction.BUY
        elif net_bull < 0 and sell_score > hold_score:
            direction = Direction.SELL
        else:
            direction = Direction.HOLD

        # Combined confidence
        if total_weight > 0:
            if direction == Direction.BUY:
                confidence = buy_score / total_weight
            elif direction == Direction.SELL:
                confidence = sell_score / total_weight
            else:
                confidence = hold_score / total_weight
        else:
            confidence = 0.0

        # Dissent detection
        dissenters = self._detect_dissent(agent_outputs, direction)

        # Regime adjustment
        regime_adjustment = self._regime_adjust(regime, direction)

        # Apply size adjustment from dissent
        dissent_penalty = min(0.5, len(dissenters) * 0.15)  # -15% per dissenter, max -50%

        # Apply regime adjustment
        confidence = confidence * regime_adjustment * (1.0 - dissent_penalty)
        confidence = min(1.0, max(0.0, confidence))

        # Build reasoning
        reasoning = self._build_reasoning(
            agent_outputs, direction, confidence, buy_score, sell_score,
            hold_score, dissenters, regime, regime_adjustment, debate_history,
        )

        decision = TradeDecision(
            ticker=snapshot.ticker,
            direction=direction,
            confidence=confidence,
            agent_votes=agent_votes,
            agent_confidences=agent_confidences,
            reasoning=reasoning,
            correlation_id=correlation_id,
        )

        log.info(
            f"Decision: {direction.value} {snapshot.ticker} @ {confidence:.2f} "
            f"(dissent={len(dissenters)}, regime_adj={regime_adjustment:.2f})",
            extra={
                "ticker": snapshot.ticker,
                "action": direction.value,
                "confidence": confidence,
                "dissenters_count": len(dissenters),
                "correlation_id": correlation_id,
            },
        )

        return decision

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _detect_dissent(
        self,
        outputs: List[AgentOutput],
        final_direction: Direction,
    ) -> List[str]:
        """Identify agents whose vote contradicts the final direction."""
        dissenters = []
        for out in outputs:
            if out.direction == Direction.HOLD:
                continue
            if final_direction == Direction.BUY and out.direction == Direction.SELL:
                dissenters.append(out.agent_role.value)
            elif final_direction == Direction.SELL and out.direction == Direction.BUY:
                dissenters.append(out.agent_role.value)
        return dissenters

    def _regime_adjust(
        self,
        regime: Optional[MarketRegime],
        direction: Direction,
    ) -> float:
        """
        Adjust confidence based on market regime.

        Example: Bull + Buy → boost. Bear + Buy → reduce. Crisis → reduce all.
        """
        if regime is None:
            return 1.0

        regime_adj = {
            MarketRegime.BULL_TRENDING: 1.10 if direction == Direction.BUY else 0.90,
            MarketRegime.BEAR_TRENDING: 0.85 if direction == Direction.BUY else 1.05,
            MarketRegime.HIGH_VOLATILITY: 0.85,
            MarketRegime.LOW_VOLATILITY: 1.05,
            MarketRegime.CRISIS: 0.70,
        }
        return regime_adj.get(regime, 1.0)

    def _build_reasoning(
        self,
        outputs: List[AgentOutput],
        direction: Direction,
        confidence: float,
        buy_score: float,
        sell_score: float,
        hold_score: float,
        dissenters: List[str],
        regime: Optional[MarketRegime],
        regime_adjustment: float,
        debate_history: Optional[List[Dict[str, str]]] = None,
    ) -> str:
        """Generate explainability card."""
        hermes_output = None
        specialist_outputs = []
        for out in outputs:
            if out.agent_role.value == "HERMES_PLANNER":
                hermes_output = out
            else:
                specialist_outputs.append(out)

        lines = [
            f"## Trade Decision: {direction.value}",
            f"**Confidence**: {confidence:.2%} ({confidence_to_level(confidence).value})",
            f"**Vote Scores**: BUY={buy_score:.2f} | SELL={sell_score:.2f} | HOLD={hold_score:.2f}",
            f"**Agents Voting**: {len(outputs)}",
        ]

        if regime:
            lines.append(f"**Regime**: {regime.value} (adj: {regime_adjustment:.2f})")
        if dissenters:
            dissent_str = ", ".join(dissenters)
            lines.append(f"**⚠️ Dissent detected**: {dissent_str}")
            lines.append(f"**Size reduction**: {len(dissenters) * 15}% (dissenter penalty)")
        lines.append("")

        # Accuracy tracking per agent
        lines.append("### Agent Calibration")
        for out in specialist_outputs[:5]:
            agent_name = out.agent_role.value
            accuracy = self.get_agent_accuracy(agent_name)
            emoji = "📊"
            lines.append(f"- {emoji} **{agent_name}**: {accuracy:.0%} historical accuracy")

        lines.append("")

        if hermes_output:
            lines.append("### ☤ Hermes Strategic Plan")
            for l in hermes_output.analysis.split("\n"):
                lines.append(f"> {l}")
            lines.append("")

        lines.append("### Agent Breakdown")
        for output in specialist_outputs:
            emoji = {"BUY": "🟢", "SELL": "🔴", "HOLD": "🟡"}.get(output.direction.value, "⚪")
            acc = self.get_agent_accuracy(output.agent_role.value)
            lines.append(
                f"- {emoji} **{output.agent_role.value}**: {output.direction.value} "
                f"({output.confidence:.2f}) [acc: {acc:.0%}]"
            )
            if output.key_factors:
                for factor in output.key_factors[:2]:
                    lines.append(f"  - {factor}")

        if debate_history:
            lines.append("")
            lines.append("### Bull vs Bear Debate")
            for item in debate_history[-4:]:  # Last 4 entries
                emoji = "🐂" if "bull" in item["role"].lower() else "🐻"
                snippet = item["content"][:200] + "..." if len(item["content"]) > 200 else item["content"]
                lines.append(f"**{emoji} {item['role']}**:")
                for l in snippet.split("\n"):
                    lines.append(f"> {l}")
                lines.append("")

        return "\n".join(lines)
