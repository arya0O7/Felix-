"""
Portfolio Optimizer — Position sizing with Kelly criterion and risk constraints.

Inspired by:
  - TradingAgents' Portfolio Manager role in the debate pipeline
  - Vibe-Trading's risk-parity and mandate-based position sizing
  - NautilusTrader's portfolio-level risk controls
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

from omnitrader.core.logging import get_logger
from omnitrader.core.types import Direction
from omnitrader.schemas.models import PortfolioState, TradeDecision

log = get_logger(__name__, component="portfolio_optimizer")


class PortfolioOptimizer:
    """
    Position sizing engine that respects portfolio-level risk constraints.

    Methods:
      - kelly_criterion: Optimal bet size given edge and odds
      - risk_parity: Equal risk contribution per position
      - max_drawdown_sized: Size to cap drawdown at threshold
      - optimize_batch: Size multiple trade decisions at once
    """

    def __init__(
        self,
        max_position_pct: float = 0.25,
        max_portfolio_risk: float = 0.02,
        max_correlated_exposure: float = 0.40,
        kelly_fraction: float = 0.25,
    ):
        """
        Args:
            max_position_pct: Max single position as % of portfolio
            max_portfolio_risk: Max daily portfolio VaR (2% default)
            max_correlated_exposure: Max combined exposure in correlated assets
            kelly_fraction: Fractional Kelly (1/4 Kelly = conservative)
        """
        self.max_position_pct = max_position_pct
        self.max_portfolio_risk = max_portfolio_risk
        self.max_correlated_exposure = max_correlated_exposure
        self.kelly_fraction = kelly_fraction

    def kelly_criterion(
        self,
        win_rate: float,
        avg_win: float,
        avg_loss: float,
    ) -> float:
        """
        Kelly criterion: f* = (p * b - q) / b
        where p = win probability, q = 1-p, b = avg_win/avg_loss

        Returns fractional Kelly (default 1/4 Kelly for safety).
        """
        if avg_loss == 0 or win_rate <= 0 or win_rate >= 1:
            return 0.0

        b = abs(avg_win / avg_loss)
        p = win_rate
        q = 1 - p

        full_kelly = (p * b - q) / b
        fractional = full_kelly * self.kelly_fraction

        return max(0.0, min(fractional, 0.25))  # Cap at 25%

    def size_position(
        self,
        portfolio: PortfolioState,
        decision: TradeDecision,
        current_price: float,
        win_rate: float = 0.55,
        avg_win: float = 0.03,
        avg_loss: float = 0.02,
        atr: Optional[float] = None,
    ) -> Dict[str, Any]:
        """
        Calculate optimal position size for a single trade.

        Uses Kelly criterion modified by portfolio constraints.
        """
        if decision.direction == Direction.HOLD or current_price <= 0:
            return {"quantity": 0, "method": "hold", "reason": "HOLD signal"}

        portfolio_value = portfolio.total_value
        cash_available = portfolio.cash
        existing_shares = portfolio.positions.get(decision.ticker, 0)
        existing_value = existing_shares * current_price

        # 1. Kelly-optimal size
        kelly_pct = self.kelly_criterion(win_rate, avg_win, avg_loss)
        kelly_value = portfolio_value * kelly_pct
        kelly_shares = int(kelly_value / current_price)

        # 2. Max position constraint
        max_value = portfolio_value * self.max_position_pct
        max_shares_by_concentration = int((max_value - existing_value) / current_price)

        # 3. Cash constraint
        max_shares_by_cash = int((cash_available * 0.95) / current_price)

        # 4. ATR-based stop distance (if available)
        atr_shares = None
        if atr and atr > 0:
            # Risk 1% of portfolio per trade, stop at 2x ATR
            risk_per_share = atr * 2
            max_risk = portfolio_value * 0.01
            atr_shares = int(max_risk / risk_per_share)

        # Take the minimum of all constraints
        candidates = [kelly_shares, max_shares_by_concentration, max_shares_by_cash]
        if atr_shares is not None:
            candidates.append(atr_shares)

        optimal_shares = max(0, min(candidates))

        # Determine which constraint was binding
        binding = "kelly"
        if optimal_shares == max_shares_by_concentration:
            binding = "concentration_limit"
        elif optimal_shares == max_shares_by_cash:
            binding = "cash_limit"
        elif atr_shares is not None and optimal_shares == atr_shares:
            binding = "atr_risk_limit"

        result = {
            "ticker": decision.ticker,
            "direction": decision.direction.value,
            "quantity": optimal_shares,
            "value": optimal_shares * current_price,
            "pct_of_portfolio": (optimal_shares * current_price) / portfolio_value if portfolio_value > 0 else 0,
            "method": "kelly_modified",
            "binding_constraint": binding,
            "kelly_raw": round(kelly_pct, 4),
            "constraints": {
                "kelly_shares": kelly_shares,
                "concentration_limit": max_shares_by_concentration,
                "cash_limit": max_shares_by_cash,
                "atr_limit": atr_shares,
            },
        }

        log.info(
            f"Position sizing: {decision.ticker} → {optimal_shares} shares "
            f"({result['pct_of_portfolio']:.1%} of portfolio) "
            f"[binding: {binding}]",
            extra={"ticker": decision.ticker, "quantity": optimal_shares},
        )

        return result

    def optimize_batch(
        self,
        portfolio: PortfolioState,
        decisions: List[Tuple[TradeDecision, float]],
        prices: Optional[Dict[str, float]] = None,
    ) -> List[Dict[str, Any]]:
        """
        Size multiple trade decisions simultaneously, respecting
        total portfolio risk budget.

        Args:
            decisions: List of (TradeDecision, current_price) tuples
        """
        if not decisions:
            return []

        # First pass: individual sizing
        sized = []
        for decision, price in decisions:
            sizing = self.size_position(portfolio, decision, price)
            sized.append((decision, price, sizing))

        # Check total exposure
        total_new_exposure = sum(s["value"] for _, _, s in sized)
        current_positions_value = sum(
            shares * (prices or {}).get(t, portfolio.cost_basis.get(t, 0))
            for t, shares in portfolio.positions.items()
        )
        total_exposure_pct = (current_positions_value + total_new_exposure) / portfolio.total_value

        # If total exposure exceeds limit, scale down proportionally
        max_total = 0.95  # Max 95% invested
        if total_exposure_pct > max_total:
            scale = max_total / total_exposure_pct
            log.warning(
                f"Batch exposure {total_exposure_pct:.1%} exceeds {max_total:.0%}, "
                f"scaling positions by {scale:.2f}"
            )
            for _, _, sizing in sized:
                sizing["quantity"] = int(sizing["quantity"] * scale)
                sizing["value"] = sizing["quantity"] * sizing.get("value", 0) / max(sizing.get("quantity", 1), 1)
                sizing["scaled"] = True

        return [sizing for _, _, sizing in sized]

    def risk_parity_weights(
        self,
        assets: List[Dict[str, Any]],
    ) -> Dict[str, float]:
        """
        Calculate risk-parity weights: each asset contributes equal risk.

        Args:
            assets: List of {"ticker": str, "volatility": float}
        """
        if not assets:
            return {}

        vols = np.array([a["volatility"] for a in assets])
        vols = np.maximum(vols, 1e-8)  # Avoid division by zero

        # Inverse volatility weighting
        inv_vols = 1.0 / vols
        weights = inv_vols / inv_vols.sum()

        return {
            a["ticker"]: round(float(w), 4)
            for a, w in zip(assets, weights)
        }

    def max_drawdown_sized(
        self,
        portfolio: PortfolioState,
        decision: TradeDecision,
        current_price: float,
        max_drawdown_pct: float = 0.10,
        historical_vol: float = 0.20,
    ) -> Dict[str, Any]:
        """
        Size position to keep expected drawdown under threshold.

        Uses: position_value × vol × z_score ≤ max_drawdown × portfolio_value
        """
        portfolio_value = portfolio.total_value
        if portfolio_value <= 0 or current_price <= 0:
            return {"quantity": 0, "method": "invalid_portfolio"}

        daily_vol = historical_vol / math.sqrt(252)
        z_95 = 1.645  # 95% confidence

        # Max position value that keeps 95% VaR under max_drawdown
        max_var = portfolio_value * max_drawdown_pct
        max_position_value = max_var / (daily_vol * z_95)

        # Apply concentration limit
        max_position_value = min(
            max_position_value,
            portfolio_value * self.max_position_pct,
        )

        optimal_shares = int(max_position_value / current_price)

        return {
            "ticker": decision.ticker,
            "direction": decision.direction.value,
            "quantity": optimal_shares,
            "value": optimal_shares * current_price,
            "pct_of_portfolio": (optimal_shares * current_price) / portfolio_value,
            "method": "max_drawdown_constraint",
            "max_drawdown_pct": max_drawdown_pct,
            "implied_var": optimal_shares * current_price * daily_vol * z_95,
        }
