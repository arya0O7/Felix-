"""
Monte Carlo risk simulation engine.

Runs N forward-looking scenarios using historical return distributions
to estimate portfolio risk metrics: VaR, CVaR, max drawdown, Sharpe.
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

from omnitrader.core.logging import get_logger
from omnitrader.core.types import Direction
from omnitrader.schemas.models import PortfolioState, TradeDecision

log = get_logger(__name__, component="risk_simulator")


class RiskSimulator:
    """
    Monte Carlo forward simulation for portfolio risk assessment.

    Takes a proposed trade + current portfolio state, runs N scenarios,
    and returns distribution-based risk metrics.
    """

    def __init__(
        self,
        n_simulations: int = 10_000,
        horizon_days: int = 20,
        confidence_levels: Optional[List[float]] = None,
        seed: Optional[int] = None,
    ):
        self.n_simulations = n_simulations
        self.horizon_days = horizon_days
        self.confidence_levels = confidence_levels or [0.95, 0.99]
        self.rng = np.random.default_rng(seed)

    def simulate(
        self,
        portfolio: PortfolioState,
        decision: TradeDecision,
        historical_returns: Optional[List[float]] = None,
        volatility: Optional[float] = None,
        current_price: float = 0.0,
    ) -> Dict[str, Any]:
        """
        Run Monte Carlo simulation for a proposed trade.

        Args:
            portfolio: Current portfolio state
            decision: Proposed trade decision
            historical_returns: Daily log returns for the ticker (if available)
            volatility: Annualized volatility (fallback if no returns provided)
            current_price: Current price for the ticker

        Returns:
            Dict with risk metrics: var, cvar, max_drawdown, sharpe, etc.
        """
        if historical_returns and len(historical_returns) >= 20:
            returns = np.array(historical_returns[-252:])  # Last year max
        elif volatility:
            # Generate synthetic returns from volatility
            daily_vol = volatility / math.sqrt(252)
            returns = self.rng.normal(0, daily_vol, 252)
        else:
            # Default: assume moderate equity volatility
            returns = self.rng.normal(0.0003, 0.015, 252)

        # Extract current position info
        current_shares = portfolio.positions.get(decision.ticker, 0)
        position_value = current_shares * current_price
        trade_qty = decision.quantity or self._default_quantity(
            portfolio, current_price, decision.direction
        )
        trade_value = trade_qty * current_price

        # Build portfolio value array (initial)
        total_portfolio_value = portfolio.total_value

        # Run simulations
        terminal_values = np.zeros(self.n_simulations)
        peak_values = np.zeros(self.n_simulations)
        path_returns = np.zeros((self.n_simulations, self.horizon_days))

        for i in range(self.n_simulations):
            # Sample daily returns for the horizon
            sampled_indices = self.rng.choice(len(returns), size=self.horizon_days, replace=True)
            daily_rets = returns[sampled_indices]
            path_returns[i] = daily_rets

            # Calculate terminal portfolio value
            # Position P&L
            cumulative_return = np.prod(1 + daily_rets) - 1
            new_position_value = (position_value + trade_value) * (1 + cumulative_return)

            # Cash impact from trade
            if decision.direction == Direction.BUY:
                new_cash = portfolio.cash - trade_value
            elif decision.direction == Direction.SELL:
                new_cash = portfolio.cash + trade_value
            else:
                new_cash = portfolio.cash

            terminal_values[i] = new_cash + new_position_value

            # Track peak for max drawdown
            path_values = new_cash + (position_value + trade_value) * np.cumprod(1 + daily_rets)
            peak_values[i] = np.max(path_values)

        # Calculate risk metrics
        pnl_distribution = terminal_values - total_portfolio_value
        returns_distribution = pnl_distribution / total_portfolio_value

        metrics = {
            "n_simulations": self.n_simulations,
            "horizon_days": self.horizon_days,
            "current_portfolio_value": total_portfolio_value,
            "proposed_trade": {
                "ticker": decision.ticker,
                "direction": decision.direction.value,
                "quantity": trade_qty,
                "value": trade_value,
            },
            "expected_return": float(np.mean(returns_distribution)),
            "expected_pnl": float(np.mean(pnl_distribution)),
            "volatility": float(np.std(returns_distribution)),
            "sharpe_ratio": self._sharpe_ratio(returns_distribution),
            "max_drawdown": self._max_drawdown(terminal_values, total_portfolio_value),
            "var": {},
            "cvar": {},
            "percentiles": {},
            "probability_of_loss": float(np.mean(pnl_distribution < 0)),
            "probability_of_ruin": float(np.mean(terminal_values < total_portfolio_value * 0.5)),
            "best_case": float(np.max(pnl_distribution)),
            "worst_case": float(np.min(pnl_distribution)),
        }

        # VaR and CVaR at each confidence level
        for level in self.confidence_levels:
            alpha = 1 - level
            var = float(np.percentile(pnl_distribution, alpha * 100))
            cvar = float(np.mean(pnl_distribution[pnl_distribution <= var]))
            metrics["var"][str(level)] = var
            metrics["cvar"][str(level)] = cvar

        # Key percentiles
        for p in [5, 10, 25, 50, 75, 90, 95]:
            metrics["percentiles"][f"p{p}"] = float(np.percentile(pnl_distribution, p))

        # Risk score (0-100, higher = riskier)
        metrics["risk_score"] = self._compute_risk_score(metrics)

        log.info(
            f"Risk simulation: {decision.ticker} {decision.direction.value} "
            f"| VaR(95%): ${metrics['var']['0.95']:,.0f} "
            f"| Risk score: {metrics['risk_score']}/100",
            extra={"ticker": decision.ticker, "risk_score": metrics["risk_score"]},
        )

        return metrics

    def stress_test(
        self,
        portfolio: PortfolioState,
        scenarios: Optional[List[Dict[str, Any]]] = None,
    ) -> List[Dict[str, Any]]:
        """
        Run predefined stress scenarios against the portfolio.

        Each scenario defines a market shock (e.g., -30% equities, +2% rates).
        """
        if scenarios is None:
            scenarios = self._default_scenarios()

        results = []
        for scenario in scenarios:
            name = scenario.get("name", "unnamed")
            shocks = scenario.get("shocks", {})

            total_impact = 0.0
            position_impacts = {}

            for ticker, shares in portfolio.positions.items():
                cost = portfolio.cost_basis.get(ticker, 0)
                mark = portfolio.marks.get(ticker, cost)
                # Apply shock percentage to this position
                shock_pct = shocks.get(ticker, shocks.get("equities", 0))
                new_value = shares * mark * (1 + shock_pct / 100)
                impact = new_value - (shares * mark)
                position_impacts[ticker] = impact
                total_impact += impact

            new_portfolio_value = portfolio.total_value + total_impact
            drawdown_pct = total_impact / portfolio.total_value if portfolio.total_value > 0 else 0

            results.append({
                "scenario": name,
                "description": scenario.get("description", ""),
                "total_impact": total_impact,
                "impact_pct": drawdown_pct,
                "portfolio_before": portfolio.total_value,
                "portfolio_after": new_portfolio_value,
                "position_impacts": position_impacts,
                "severity": self._classify_severity(drawdown_pct),
            })

        # Sort by impact (worst first)
        results.sort(key=lambda r: r["total_impact"])

        log.info(
            f"Stress test complete: {len(results)} scenarios, "
            f"worst case: {results[0]['scenario']} ({results[0]['impact_pct']:.1%})",
        )

        return results

    def _default_quantity(
        self, portfolio: PortfolioState, price: float, direction: Direction
    ) -> int:
        if direction == Direction.BUY:
            max_alloc = portfolio.total_value * 0.25  # 25% max position
            return int(min(max_alloc, portfolio.cash * 0.95) / price) if price > 0 else 0
        elif direction == Direction.SELL:
            return portfolio.positions.get("ticker", 0)
        return 0

    def _sharpe_ratio(
        self, returns: np.ndarray, risk_free_rate: float = 0.04 / 252
    ) -> float:
        if len(returns) == 0 or np.std(returns) == 0:
            return 0.0
        excess = returns - risk_free_rate
        return float(np.mean(excess) / np.std(excess) * math.sqrt(252))

    def _max_drawdown(
        self, terminal_values: np.ndarray, initial_value: float
    ) -> float:
        """Estimate max drawdown from simulation terminal values."""
        # Use worst-path approach: find the scenario with largest drawdown
        worst = np.min(terminal_values)
        if initial_value <= 0:
            return 0.0
        return float((worst - initial_value) / initial_value)

    def _compute_risk_score(self, metrics: Dict[str, Any]) -> float:
        """Composite risk score 0-100. Higher = riskier."""
        score = 0.0

        # Probability of loss (0-30 points)
        score += metrics["probability_of_loss"] * 30

        # VaR as % of portfolio (0-30 points)
        var_95 = abs(metrics["var"].get("0.95", 0))
        portfolio_val = metrics["current_portfolio_value"]
        if portfolio_val > 0:
            var_pct = var_95 / portfolio_val
            score += min(var_pct * 100, 30)

        # Volatility (0-20 points)
        vol = metrics["volatility"]
        score += min(vol * 500, 20)  # Cap at 20

        # Sharpe penalty (0-20 points) — lower sharpe = higher risk
        sharpe = metrics["sharpe_ratio"]
        if sharpe < 0:
            score += min(abs(sharpe) * 10, 20)
        elif sharpe < 1:
            score += (1 - sharpe) * 10

        return round(min(score, 100), 1)

    def _classify_severity(self, impact_pct: float) -> str:
        if impact_pct <= -0.20:
            return "CRITICAL"
        elif impact_pct <= -0.10:
            return "HIGH"
        elif impact_pct <= -0.05:
            return "MEDIUM"
        return "LOW"

    def _default_scenarios(self) -> List[Dict[str, Any]]:
        return [
            {
                "name": "2008 Financial Crisis",
                "description": "Broad market crash similar to 2008 GFC",
                "shocks": {"equities": -40, "crypto": -60, "forex_usd": 5},
            },
            {
                "name": "2020 COVID Crash",
                "description": "Fast pandemic-driven selloff",
                "shocks": {"equities": -30, "crypto": -40, "oil": -50},
            },
            {
                "name": "Rate Shock (+200bp)",
                "description": "Sudden 200 basis point rate increase",
                "shocks": {"equities": -15, "bonds": -10, "reits": -25},
            },
            {
                "name": "Flash Crash (-10%)",
                "description": "Intraday flash crash, partial recovery",
                "shocks": {"equities": -10, "crypto": -15},
            },
            {
                "name": "Stagflation",
                "description": "High inflation + low growth",
                "shocks": {"equities": -20, "bonds": -5, "commodities": 15, "gold": 10},
            },
            {
                "name": "Bull Run (+25%)",
                "description": "Strong rally scenario",
                "shocks": {"equities": 25, "crypto": 40},
            },
        ]
