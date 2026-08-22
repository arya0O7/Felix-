"""
OmniTrader MCP Server — Exposes OmniTrader REST API as Model Context Protocol tools.
Allows Cursor, Claude Code, or Codex to query portfolio and run agent analysis.
"""

import os
import sys
import httpx
from mcp.server.fastmcp import FastMCP

# Base URL for the OmniTrader service. It runs on :8100 — :8000 is the Hermes X
# backend, which speaks a different API.
BASE_URL = os.environ.get("OMNITRADER_API_URL", "http://localhost:8100").rstrip("/")

mcp = FastMCP(
    "omnitrader",
    instructions=(
        "You are interacting with OmniTrader: an AI-Powered Multi-Agent Trading System. "
        "Use these tools to query paper trading portfolio state, inspect active risk rules, "
        "view historical trade journals (Hermes trade memory), and trigger multi-agent analysis on any ticker."
    )
)

# Shared client
client = httpx.Client(base_url=BASE_URL, timeout=120.0)

@mcp.tool()
def check_health() -> str:
    """Check if the OmniTrader backend is reachable."""
    try:
        r = client.get("/health")
        if r.status_code == 200:
            return f"OmniTrader backend is ONLINE and healthy at {BASE_URL}. {r.text}"
        return f"OmniTrader backend at {BASE_URL} returned status code {r.status_code}."
    except Exception as e:
        return f"OmniTrader backend at {BASE_URL} is OFFLINE: {e}"

@mcp.tool()
def get_portfolio() -> dict:
    """Retrieve the current paper trading portfolio stats and open positions."""
    try:
        r = client.get("/api/portfolio")
        r.raise_for_status()
        return r.json()
    except Exception as e:
        return {"error": f"Failed to retrieve portfolio: {e}"}

@mcp.tool()
def get_journal(limit: int = 10) -> list:
    """Retrieve recent trade history and Hermes-style lessons learned."""
    try:
        r = client.get("/api/journal", params={"limit": limit})
        r.raise_for_status()
        return r.json()
    except Exception as e:
        return [{"error": f"Failed to retrieve trade journal: {e}"}]

@mcp.tool()
def get_policies() -> list:
    """Retrieve active risk policies and parameters currently running in the Policy Engine."""
    try:
        r = client.get("/api/policy")
        r.raise_for_status()
        return r.json()
    except Exception as e:
        return [{"error": f"Failed to retrieve policies: {e}"}]

@mcp.tool()
def analyze_ticker(ticker: str) -> dict:
    """
    Run the full OmniTrader multi-agent pipeline for a specific ticker.
    This fetches market data, runs indicators, dispatches the Technical, Fundamental,
    Sentiment, and Risk agents, debated internally, decides a trade direction (BUY/SELL/HOLD),
    validates the decision against the active policy rules, executes the paper order if approved,
    and saves the outcome in memory.
    """
    try:
        r = client.post(f"/api/analyze/{ticker.upper()}")
        r.raise_for_status()
        return r.json()
    except Exception as e:
        return {"error": f"Analysis failed for {ticker}: {e}"}

if __name__ == "__main__":
    # FastMCP uses stdio by default when run directly
    mcp.run()
