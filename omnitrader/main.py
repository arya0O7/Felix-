"""
OmniTrader — Main CLI Entry Point

Commands:
  python -m omnitrader analyze AAPL        # Analyze a single ticker
  python -m omnitrader screen              # Screen default watchlist
  python -m omnitrader portfolio           # Show portfolio
  python -m omnitrader policy              # Show active policies
  python -m omnitrader journal             # Show trade journal
"""

from __future__ import annotations

import argparse
import sys
from typing import List, Optional

from omnitrader.core.config import config
from omnitrader.core.logging import get_logger
from omnitrader.core.orchestrator import Orchestrator
from omnitrader.execution.paper_trader import PaperTrader
from omnitrader.memory.trade_memory import TradeMemory
from omnitrader.ui.dashboard import (
    print_banner,
    print_portfolio,
    print_screen_results,
    print_trade_card,
)

log = get_logger(__name__, component="cli")


def cmd_analyze(args) -> None:
    """Analyze a single ticker with the full multi-agent pipeline."""
    ticker = args.ticker.upper()

    paper_trader = PaperTrader()
    memory = TradeMemory()
    orchestrator = Orchestrator(portfolio=paper_trader.portfolio)

    result = orchestrator.analyze(ticker)
    print_trade_card(result)

    # Journal the decision
    memory.record(
        decision=result["decision"],
        agent_outputs={
            o.agent_role.value: {
                "direction": o.direction.value,
                "confidence": o.confidence,
            }
            for o in result["agent_outputs"]
        },
    )

    # Execute paper trade if approved
    if result["policy_result"].decision.value == "APPROVED":
        decision = result["decision"]
        if decision.direction.value != "HOLD":
            order = paper_trader.execute(decision, result["snapshot"].current_price)
            if order:
                from rich.console import Console
                Console().print(
                    f"  📝 Paper trade executed: "
                    f"{'BOUGHT' if order.direction.value == 'BUY' else 'SOLD'} "
                    f"{order.quantity} {order.ticker} @ ${order.fill_price:.2f}",
                    style="bold green",
                )


def cmd_screen(args) -> None:
    """Screen multiple tickers from the watchlist."""
    tickers = args.tickers if args.tickers else config.default_watchlist

    paper_trader = PaperTrader()
    orchestrator = Orchestrator(portfolio=paper_trader.portfolio)

    results = orchestrator.screen(tickers)
    print_screen_results(results)


def cmd_portfolio(args) -> None:
    """Display current portfolio state."""
    paper_trader = PaperTrader()
    print_portfolio(paper_trader.portfolio)


def cmd_policy(args) -> None:
    """Display active policy rules."""
    from omnitrader.policy.engine import PolicyEngine
    from rich.console import Console
    from rich.table import Table

    console = Console()
    engine = PolicyEngine()

    table = Table(title="🛂 Active Policy Rules", border_style="cyan")
    table.add_column("Rule", style="bold")
    table.add_column("Type")
    table.add_column("Enabled", justify="center")
    table.add_column("Description")

    for rule in engine._rules:
        enabled = "✅" if rule.get("enabled", True) else "❌"
        table.add_row(
            rule.get("name", "—"),
            rule.get("type", "—"),
            enabled,
            rule.get("description", "—"),
        )

    console.print(table)


def cmd_journal(args) -> None:
    """Display trade journal entries."""
    from rich.console import Console
    from rich.table import Table

    memory = TradeMemory()
    console = Console()

    stats = memory.get_stats()
    console.print(
        f"\n📓 Journal: {stats['total_entries']} entries | "
        f"Resolved: {stats['resolved']} | "
        f"Win Rate: {stats['win_rate']:.0%} | "
        f"P&L: ${stats['total_pnl']:+,.2f}\n",
        style="bold",
    )

    entries = memory.get_history(limit=20)
    if entries:
        table = Table(title="Recent Entries", border_style="dim")
        table.add_column("Time", style="dim")
        table.add_column("Ticker", style="bold cyan")
        table.add_column("Direction", justify="center")
        table.add_column("Confidence", justify="center")
        table.add_column("Outcome", justify="center")

        for entry in entries[-20:]:
            dir_style = {"BUY": "green", "SELL": "red", "HOLD": "yellow"}.get(
                entry.direction.value, "white"
            )
            outcome = entry.outcome or "⏳"
            table.add_row(
                entry.timestamp.strftime("%m/%d %H:%M"),
                entry.ticker,
                f"[{dir_style}]{entry.direction.value}[/]",
                f"{entry.confidence:.0%}",
                outcome,
            )

        console.print(table)
    else:
        console.print("  No journal entries yet.", style="dim")


def cmd_config(args) -> None:
    """Display current configuration."""
    from rich.console import Console
    from rich.table import Table

    console = Console()
    table = Table(title="⚙️ Configuration", border_style="cyan")
    table.add_column("Setting", style="bold")
    table.add_column("Value")

    settings = [
        ("LLM Provider", config.llm_provider),
        ("Model", config.llm_model),
        ("Execution Mode", config.execution_mode),
        ("Watchlist", ", ".join(config.default_watchlist)),
        ("Daily Budget", f"${config.daily_budget_usd:.2f}"),
        ("Max Position %", f"{config.max_position_pct:.0%}"),
        ("Min Confidence", f"{config.min_confidence:.0%}"),
        ("Enabled Agents", ", ".join(config.enabled_agents)),
        ("Data Source", config.data_primary),
        ("Initial Capital", f"${config.initial_capital:,.0f}"),
    ]

    for name, value in settings:
        table.add_row(name, str(value))

    console.print(table)


def main() -> None:
    """OmniTrader CLI main entry point."""
    print_banner()

    parser = argparse.ArgumentParser(
        prog="omnitrader",
        description="OmniTrader — AI-Powered Multi-Agent Trading System",
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # analyze
    p_analyze = subparsers.add_parser("analyze", help="Analyze a single ticker")
    p_analyze.add_argument("ticker", type=str, help="Stock ticker (e.g., AAPL)")
    p_analyze.set_defaults(func=cmd_analyze)

    # screen
    p_screen = subparsers.add_parser("screen", help="Screen watchlist")
    p_screen.add_argument("tickers", nargs="*", help="Tickers to screen (default: watchlist)")
    p_screen.set_defaults(func=cmd_screen)

    # portfolio
    p_portfolio = subparsers.add_parser("portfolio", help="Show portfolio")
    p_portfolio.set_defaults(func=cmd_portfolio)

    # policy
    p_policy = subparsers.add_parser("policy", help="Show active policies")
    p_policy.set_defaults(func=cmd_policy)

    # journal
    p_journal = subparsers.add_parser("journal", help="Show trade journal")
    p_journal.set_defaults(func=cmd_journal)

    # config
    p_config = subparsers.add_parser("config", help="Show configuration")
    p_config.set_defaults(func=cmd_config)

    args = parser.parse_args()

    if args.command is None:
        parser.print_help()
        sys.exit(0)

    args.func(args)


if __name__ == "__main__":
    main()
