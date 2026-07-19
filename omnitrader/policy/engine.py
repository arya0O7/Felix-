"""
OmniTrader Policy Engine — YAML-driven zero-code rule management.

Rules are loaded from policies.yaml and evaluated against every trade
decision before execution. No code changes needed to add new rules.
"""

from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml

from omnitrader.core.logging import get_logger
from omnitrader.core.types import PolicyDecision
from omnitrader.schemas.models import PolicyResult, TradeDecision

log = get_logger(__name__, component="policy_engine")


# ---------------------------------------------------------------------------
# Policy loader
# ---------------------------------------------------------------------------

def _load_policies(path: Optional[str] = None) -> List[Dict[str, Any]]:
    """Load policy rules from YAML file."""
    if path is None:
        path = os.path.join(os.path.dirname(__file__), "policies", "policies.yaml")

    config_path = Path(path)
    if not config_path.exists():
        log.warning(f"Policy file not found: {path}, using empty policy set")
        return []

    with open(config_path) as f:
        data = yaml.safe_load(f) or {}

    return data.get("rules", [])


# ---------------------------------------------------------------------------
# Individual rule evaluators
# ---------------------------------------------------------------------------

def _eval_min_confidence(rule: Dict, decision: TradeDecision, ctx: Dict) -> Optional[str]:
    threshold = rule.get("threshold", 0.6)
    if decision.confidence < threshold:
        return f"Confidence {decision.confidence:.2f} below minimum {threshold}"
    return None


def _eval_max_trades(rule: Dict, decision: TradeDecision, ctx: Dict) -> Optional[str]:
    max_trades = rule.get("limit", 10)
    current_trades = ctx.get("trades_today", 0)
    if current_trades >= max_trades:
        return f"Daily trade limit reached ({current_trades}/{max_trades})"
    return None


def _eval_no_friday_leverage(rule: Dict, decision: TradeDecision, ctx: Dict) -> Optional[str]:
    if datetime.now().weekday() == 4:  # Friday
        if ctx.get("uses_leverage", False):
            return "No leverage allowed on Fridays"
    return None


def _eval_max_position_pct(rule: Dict, decision: TradeDecision, ctx: Dict) -> Optional[str]:
    max_pct = rule.get("threshold", 0.25)
    portfolio_value = ctx.get("portfolio_value", 100000)
    position_value = ctx.get("position_value", 0)
    pct = position_value / portfolio_value if portfolio_value > 0 else 0
    if pct > max_pct:
        return f"Position {pct:.1%} exceeds max {max_pct:.1%}"
    return None


def _eval_vix_limit(rule: Dict, decision: TradeDecision, ctx: Dict) -> Optional[str]:
    max_vix = rule.get("threshold", 35)
    current_vix = ctx.get("vix", 0)
    if current_vix > max_vix:
        return f"VIX at {current_vix:.1f} exceeds limit {max_vix}"
    return None


_RULE_EVALUATORS = {
    "min_confidence": _eval_min_confidence,
    "max_trades_per_day": _eval_max_trades,
    "no_friday_leverage": _eval_no_friday_leverage,
    "max_position_pct": _eval_max_position_pct,
    "vix_limit": _eval_vix_limit,
}


# ---------------------------------------------------------------------------
# Policy Engine
# ---------------------------------------------------------------------------

class PolicyEngine:
    """
    YAML-driven policy evaluator — checks every trade decision against
    configurable rules. Zero code changes to add new rules.
    """

    def __init__(self, policy_path: Optional[str] = None):
        self._rules = _load_policies(policy_path)
        log.info(f"Loaded {len(self._rules)} policy rules")

    def evaluate(
        self,
        decision: TradeDecision,
        context: Optional[Dict[str, Any]] = None,
    ) -> PolicyResult:
        """
        Evaluate a trade decision against all active policy rules.

        Args:
            decision: The proposed trade decision
            context: Additional context (portfolio state, VIX, trade count, etc.)
        """
        ctx = context or {}
        violations: List[str] = []
        rules_evaluated = 0
        rules_passed = 0

        for rule in self._rules:
            if not rule.get("enabled", True):
                continue

            rule_type = rule.get("type", "")
            evaluator = _RULE_EVALUATORS.get(rule_type)

            if evaluator is None:
                log.warning(f"Unknown policy rule type: {rule_type}")
                continue

            rules_evaluated += 1
            violation = evaluator(rule, decision, ctx)

            if violation:
                violations.append(f"[{rule.get('name', rule_type)}] {violation}")
                log.warning(
                    f"Policy violation: {violation}",
                    extra={"ticker": decision.ticker, "component": "policy_engine"},
                )
            else:
                rules_passed += 1

        # Determine outcome
        if violations:
            policy_decision = PolicyDecision.REJECTED
            explanation = "Trade rejected by policy engine:\n" + "\n".join(
                f"  ❌ {v}" for v in violations
            )
        else:
            policy_decision = PolicyDecision.APPROVED
            explanation = f"All {rules_passed} policy rules passed ✅"

        return PolicyResult(
            decision=policy_decision,
            original_trade=decision,
            violations=violations,
            rules_evaluated=rules_evaluated,
            rules_passed=rules_passed,
            explanation=explanation,
        )

    def diagnose(
        self,
        decision: TradeDecision,
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Evaluate a decision and return rule-level diagnostics.

        This method deliberately only reads the loaded rules and supplied
        context. It does not execute, mutate the decision, or write journal
        state, making it suitable for API dry-runs and governance UIs.
        """
        ctx = context or {}
        rule_results: List[Dict[str, Any]] = []

        for rule in self._rules:
            rule_type = rule.get("type", "")
            name = rule.get("name", rule_type)
            if not rule.get("enabled", True):
                rule_results.append({
                    "name": name,
                    "type": rule_type,
                    "enabled": False,
                    "status": "disabled",
                    "passed": None,
                    "reason": "Rule is disabled",
                })
                continue

            evaluator = _RULE_EVALUATORS.get(rule_type)
            if evaluator is None:
                rule_results.append({
                    "name": name,
                    "type": rule_type,
                    "enabled": True,
                    "status": "unknown",
                    "passed": None,
                    "reason": f"Unknown policy rule type: {rule_type}",
                })
                continue

            violation = evaluator(rule, decision, ctx)
            rule_results.append({
                "name": name,
                "type": rule_type,
                "enabled": True,
                "status": "failed" if violation else "passed",
                "passed": violation is None,
                "reason": violation or "Rule passed",
            })

        result = self.evaluate(decision, ctx)
        return {
            "result": result,
            "rules": rule_results,
            "context": dict(ctx),
        }

    def reload(self, path: Optional[str] = None) -> None:
        """Hot-reload policy rules without restart."""
        self._rules = _load_policies(path)
        log.info(f"Reloaded {len(self._rules)} policy rules")
