"""
OmniTrader Terminal Dashboard — Rich-powered live UI.

Displays trade decisions, agent outputs, portfolio state,
and market data in a beautiful terminal interface.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from omnitrader.core.types import Direction, PolicyDecision
from omnitrader.schemas.models import (
    AgentOutput,
    MarketSnapshot,
    PolicyResult,
    PortfolioState,
    TradeDecision,
)


def _safe_import_rich():
    """Import rich with graceful fallback."""
    try:
        from rich.console import Console
        from rich.panel import Panel
        from rich.table import Table
        from rich.text import Text
        from rich.columns import Columns
        from rich.layout import Layout
        return Console, Panel, Table, Text, Columns, Layout
    except ImportError:
        return None, None, None, None, None, None


Console, Panel, Table, Text, Columns, Layout = _safe_import_rich()


def _get_console():
    if Console is None:
        raise ImportError("Rich is required for the dashboard. Run: pip install rich")
    return Console()


# ---------------------------------------------------------------------------
# Trade Card (single analysis result)
# ---------------------------------------------------------------------------

def print_trade_card(result: Dict[str, Any]) -> None:
    """Print a beautiful trade analysis card."""
    console = _get_console()

    decision: TradeDecision = result["decision"]
    policy: PolicyResult = result["policy_result"]
    snapshot: MarketSnapshot = result["snapshot"]
    agent_outputs: List[AgentOutput] = result["agent_outputs"]

    # Direction color
    dir_colors = {"BUY": "bold green", "SELL": "bold red", "HOLD": "bold yellow"}
    dir_color = dir_colors.get(decision.direction.value, "bold white")

    # Header
    dir_emoji = {"BUY": "🟢", "SELL": "🔴", "HOLD": "🟡"}.get(decision.direction.value, "⚪")
    policy_emoji = "✅" if policy.decision == PolicyDecision.APPROVED else "❌"

    console.print()
    console.print(Panel(
        f"[{dir_color}]{dir_emoji} {decision.direction.value}[/] "
        f"{snapshot.ticker} @ ${snapshot.current_price:.2f}  "
        f"Confidence: [{dir_color}]{decision.confidence:.0%}[/]  "
        f"Policy: {policy_emoji} {policy.decision.value}",
        title=f"🤖 OmniTrader Analysis — {snapshot.ticker}",
        subtitle=f"⏱️ {result.get('duration_ms', 0)}ms",
        border_style="cyan",
    ))

    # Agent votes table
    table = Table(title="Agent Breakdown", border_style="dim")
    table.add_column("Agent", style="bold")
    table.add_column("Vote", justify="center")
    table.add_column("Confidence", justify="center")
    table.add_column("Key Insight")

    for output in agent_outputs:
        vote_style = {"BUY": "green", "SELL": "red", "HOLD": "yellow"}.get(
            output.direction.value, "white"
        )
        insight = output.key_factors[0] if output.key_factors else "—"
        table.add_row(
            output.agent_role.value,
            f"[{vote_style}]{output.direction.value}[/]",
            f"{output.confidence:.0%}",
            insight[:60],
        )

    console.print(table)

    # Policy violations
    if policy.violations:
        for v in policy.violations:
            console.print(f"  ❌ {v}", style="red")

    # Price context
    console.print(
        f"  📊 Day: {snapshot.day_change_pct:+.2f}%  "
        f"Volume: {snapshot.volume:,.0f}  "
        f"52W: ${snapshot.low_52w or 0:.0f}–${snapshot.high_52w or 0:.0f}",
        style="dim",
    )
    console.print()


# ---------------------------------------------------------------------------
# Portfolio Dashboard
# ---------------------------------------------------------------------------

def print_portfolio(portfolio: PortfolioState) -> None:
    """Print portfolio overview."""
    console = _get_console()

    pnl_style = "green" if portfolio.realized_pnl >= 0 else "red"

    console.print(Panel(
        f"💰 Cash: ${portfolio.cash:,.2f}  "
        f"📈 Value: ${portfolio.total_value:,.2f}  "
        f"[{pnl_style}]P&L: ${portfolio.realized_pnl:+,.2f}[/]  "
        f"🎯 Win Rate: {portfolio.win_rate:.0%} ({portfolio.win_count}W/{portfolio.loss_count}L)  "
        f"📊 Trades: {portfolio.trade_count}",
        title="📋 Portfolio",
        border_style="green",
    ))

    if portfolio.positions:
        table = Table(title="Open Positions", border_style="dim")
        table.add_column("Ticker", style="bold cyan")
        table.add_column("Shares", justify="right")
        table.add_column("Cost Basis", justify="right")

        for ticker, shares in portfolio.positions.items():
            cost = portfolio.cost_basis.get(ticker, 0)
            table.add_row(ticker, str(shares), f"${cost:.2f}")

        console.print(table)


# ---------------------------------------------------------------------------
# Watchlist Screen
# ---------------------------------------------------------------------------

def print_screen_results(results: List[Dict[str, Any]]) -> None:
    """Print screening results for multiple tickers."""
    console = _get_console()

    table = Table(title="📡 Market Screen", border_style="cyan")
    table.add_column("Ticker", style="bold")
    table.add_column("Price", justify="right")
    table.add_column("Change", justify="right")
    table.add_column("Signal", justify="center")
    table.add_column("Confidence", justify="center")
    table.add_column("Policy", justify="center")

    for result in results:
        snapshot = result["snapshot"]
        decision = result["decision"]
        policy = result["policy_result"]

        change_style = "green" if snapshot.day_change_pct >= 0 else "red"
        dir_style = {"BUY": "green", "SELL": "red", "HOLD": "yellow"}.get(
            decision.direction.value, "white"
        )
        policy_icon = "✅" if policy.decision == PolicyDecision.APPROVED else "❌"

        table.add_row(
            snapshot.ticker,
            f"${snapshot.current_price:.2f}",
            f"[{change_style}]{snapshot.day_change_pct:+.2f}%[/]",
            f"[{dir_style}]{decision.direction.value}[/]",
            f"{decision.confidence:.0%}",
            policy_icon,
        )

    console.print(table)


# ---------------------------------------------------------------------------
# Welcome Banner
# ---------------------------------------------------------------------------

def print_banner() -> None:
    """Print the OmniTrader startup banner."""
    console = _get_console()
    console.print()
    console.print(Panel(
        "[bold cyan]OmniTrader[/] [dim]v0.1.0[/]\n"
        "[dim]AI-Powered Multi-Agent Trading System[/]\n"
        "[dim]Combining the best of 10 open-source trading agents[/]",
        border_style="cyan",
    ))
