"""
OmniTrader Core Types — Shared Enumerations & Type Aliases

Inspired by:
  - NautilusTrader's event-driven type system
  - TradingAgents' structured output schemas
  - Vibe-Trading's multi-asset support
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum, auto
from typing import Optional

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Direction & Order Types
# ---------------------------------------------------------------------------

class Direction(str, Enum):
    """Trade direction — mirrors NautilusTrader's OrderSide."""
    BUY = "BUY"
    SELL = "SELL"
    HOLD = "HOLD"


class OrderType(str, Enum):
    """Order execution type."""
    MARKET = "MARKET"
    LIMIT = "LIMIT"
    STOP = "STOP"
    STOP_LIMIT = "STOP_LIMIT"


class AssetClass(str, Enum):
    """Supported asset classes — inspired by Vibe-Trading's multi-market engine."""
    EQUITY = "EQUITY"
    FOREX = "FOREX"
    CRYPTO = "CRYPTO"
    COMMODITY = "COMMODITY"
    ETF = "ETF"
    INDEX = "INDEX"
    OPTIONS = "OPTIONS"
    FUTURES = "FUTURES"


# ---------------------------------------------------------------------------
# Market Regime (Kronos-style market context)
# ---------------------------------------------------------------------------

class MarketRegime(str, Enum):
    """
    Market regime classification — adapted from Kronos unified financial
    language layer. Agents and strategies adjust behavior per regime.
    """
    BULL_TRENDING = "BULL_TRENDING"
    BEAR_TRENDING = "BEAR_TRENDING"
    RANGE_BOUND = "RANGE_BOUND"
    HIGH_VOLATILITY = "HIGH_VOLATILITY"
    LOW_VOLATILITY = "LOW_VOLATILITY"
    CRISIS = "CRISIS"
    UNKNOWN = "UNKNOWN"


# ---------------------------------------------------------------------------
# Agent & Confidence Types (TradingAgents-inspired)
# ---------------------------------------------------------------------------

class AgentRole(str, Enum):
    """
    Specialist agent roles — inspired by TradingAgents' multi-agent
    debate architecture with bull/bear researchers.
    """
    TECHNICAL = "TECHNICAL"
    FUNDAMENTAL = "FUNDAMENTAL"
    SENTIMENT = "SENTIMENT"
    MACRO = "MACRO"
    RISK = "RISK"
    BULL_RESEARCHER = "BULL_RESEARCHER"
    BEAR_RESEARCHER = "BEAR_RESEARCHER"
    TRADER = "TRADER"
    HERMES_PLANNER = "HERMES_PLANNER"


class ConfidenceLevel(str, Enum):
    """Discrete confidence bins for human-readable output."""
    VERY_HIGH = "VERY_HIGH"     # >= 0.85
    HIGH = "HIGH"               # >= 0.70
    MODERATE = "MODERATE"       # >= 0.50
    LOW = "LOW"                 # >= 0.30
    VERY_LOW = "VERY_LOW"      # < 0.30


class PortfolioRating(str, Enum):
    """5-tier investment rating — directly from TradingAgents."""
    BUY = "Buy"
    OVERWEIGHT = "Overweight"
    HOLD = "Hold"
    UNDERWEIGHT = "Underweight"
    SELL = "Sell"


# ---------------------------------------------------------------------------
# Policy Decisions
# ---------------------------------------------------------------------------

class PolicyDecision(str, Enum):
    """Policy engine outcome — approve, reject, modify, or defer."""
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    MODIFIED = "MODIFIED"
    DEFERRED = "DEFERRED"


# ---------------------------------------------------------------------------
# Event Types (NautilusTrader event-driven architecture)
# ---------------------------------------------------------------------------

class EventType(str, Enum):
    """Core event types for the internal event bus."""
    MARKET_DATA = "MARKET_DATA"
    SIGNAL_GENERATED = "SIGNAL_GENERATED"
    AGENT_OUTPUT = "AGENT_OUTPUT"
    DECISION_MADE = "DECISION_MADE"
    POLICY_CHECK = "POLICY_CHECK"
    ORDER_SUBMITTED = "ORDER_SUBMITTED"
    ORDER_FILLED = "ORDER_FILLED"
    ORDER_REJECTED = "ORDER_REJECTED"
    RISK_ALERT = "RISK_ALERT"
    SYSTEM_HEARTBEAT = "SYSTEM_HEARTBEAT"
    # Events arriving from the Hermes X bridge (original type kept in metadata)
    EXTERNAL = "EXTERNAL"


# ---------------------------------------------------------------------------
# Execution Mode
# ---------------------------------------------------------------------------

class ExecutionMode(str, Enum):
    """Execution mode ladder — paper → sandbox → live."""
    PAPER = "PAPER"
    SANDBOX = "SANDBOX"
    LIVE = "LIVE"


# ---------------------------------------------------------------------------
# Timeframe
# ---------------------------------------------------------------------------

class Timeframe(str, Enum):
    """Supported candlestick timeframes."""
    M1 = "1m"
    M5 = "5m"
    M15 = "15m"
    M30 = "30m"
    H1 = "1h"
    H4 = "4h"
    D1 = "1d"
    W1 = "1w"
    MN1 = "1M"


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def confidence_to_level(score: float) -> ConfidenceLevel:
    """Convert a 0.0–1.0 confidence float to a discrete level."""
    if score >= 0.85:
        return ConfidenceLevel.VERY_HIGH
    elif score >= 0.70:
        return ConfidenceLevel.HIGH
    elif score >= 0.50:
        return ConfidenceLevel.MODERATE
    elif score >= 0.30:
        return ConfidenceLevel.LOW
    else:
        return ConfidenceLevel.VERY_LOW
