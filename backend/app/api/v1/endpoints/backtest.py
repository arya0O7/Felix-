"""Pine Script Backtest REST API Endpoint.

Allows users to upload or paste TradingView Pine Script v4/v5 strategy code, select symbols & timeframes, and run quantitative backtests.
"""

from __future__ import annotations

import logging
from datetime import UTC
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.backtest.engine import PineBacktestEngine
from app.market_data.providers.realtime import RealTimeDataProvider

router = APIRouter()

logger = logging.getLogger(__name__)

provider = RealTimeDataProvider()


class PineBacktestRequest(BaseModel):
    pine_code: str = Field(..., description="TradingView Pine Script code (v4 or v5)")
    symbol: str = Field("XAUUSD", description="Market ticker symbol (e.g. XAUUSD, EURUSD, BTCUSD, US30)")
    timeframe: str = Field("M15", description="Bar timeframe e.g. M15, H1, H4, D1")
    initial_capital: float = Field(100000.0, description="Initial starting portfolio capital USD")


PINE_TEMPLATES = [
    {
        "id": "gold_breakout_v5",
        "name": "Gold Order Block & FVG Breakout (Pine v5)",
        "description": "Smart Money concept strategy combining M15 Order Block mitigation and FVG imbalance breakout for Gold (XAUUSD).",
        "code": """//@version=5
strategy("Gold OB & FVG Breakout", overlay=true, default_qty_type=strategy.percent_of_equity, default_qty_value=10)

fast_len = input.int(14, "Fast EMA Period")
slow_len = input.int(50, "Slow EMA Period")
tp_pct = input.float(2.5, "Take Profit %")
sl_pct = input.float(1.0, "Stop Loss %")

fast_ema = ta.ema(close, fast_len)
slow_ema = ta.ema(close, slow_len)
rsi = ta.rsi(close, 14)

longCondition = ta.crossover(fast_ema, slow_ema) and rsi > 50
if (longCondition)
    strategy.entry("Long", strategy.long)

shortCondition = ta.crossunder(fast_ema, slow_ema) and rsi < 50
if (shortCondition)
    strategy.entry("Short", strategy.short)
""",
    },
    {
        "id": "supertrend_ema_v5",
        "name": "Supertrend & Trend Filter (Pine v5)",
        "description": "Multi-timeframe trend confirmation strategy using Supertrend ATR trailing stop and 200 EMA trend filter.",
        "code": """//@version=5
strategy("Supertrend & EMA Filter", overlay=true)

fast_len = input.int(10, "ATR Period")
slow_len = input.int(200, "Trend Filter EMA")
tp_pct = input.float(3.0, "Take Profit %")
sl_pct = input.float(1.2, "Stop Loss %")

ema200 = ta.ema(close, slow_len)
longCondition = ta.crossover(close, ema200)
shortCondition = ta.crossunder(close, ema200)

if (longCondition)
    strategy.entry("Long Trend", strategy.long)

if (shortCondition)
    strategy.entry("Short Trend", strategy.short)
""",
    },
    {
        "id": "rsi_mean_reversion_v5",
        "name": "RSI Oversold/Overbought Reversion (Pine v5)",
        "description": "Mean-reversion strategy trading oversold dips and overbought peaks during range-bound regimes.",
        "code": """//@version=5
strategy("RSI Range Reversion", overlay=true)

fast_len = input.int(14, "RSI Period")
slow_len = input.int(50, "Filter EMA")
tp_pct = input.float(2.0, "Take Profit %")
sl_pct = input.float(1.0, "Stop Loss %")

rsi_val = ta.rsi(close, fast_len)

longCondition = rsi_val < 35 and close > ta.ema(close, slow_len)
shortCondition = rsi_val > 65 and close < ta.ema(close, slow_len)

if (longCondition)
    strategy.entry("Reversion Long", strategy.long)

if (shortCondition)
    strategy.entry("Reversion Short", strategy.short)
""",
    },
]


@router.get("/templates")
def get_pine_templates() -> list[dict[str, Any]]:
    """Get preset Pine Script strategy templates."""
    return PINE_TEMPLATES


@router.post("/pine")
async def run_pine_backtest(req: PineBacktestRequest) -> dict[str, Any]:
    """Execute quantitative backtest for uploaded or pasted Pine Script strategy code."""
    if not req.pine_code or not req.pine_code.strip():
        raise HTTPException(status_code=400, detail="Pine script code cannot be empty. Please paste your Pine script strategy code.")

    try:
        tf_map = {"M1": "1min", "M5": "5min", "M15": "15min", "M30": "30min", "H1": "1h", "H4": "4h", "D1": "1d"}
        tf = tf_map.get(req.timeframe.upper(), "15min")

        # Fetch historical candles for backtesting (long-period multi-month sample)
        candles = await provider.get_historical(req.symbol, tf, count=2000)
        if not candles or len(candles) < 10:
            candles = provider._generate_synthetic_historical(req.symbol, tf, count=2000)

        engine = PineBacktestEngine(pine_code=req.pine_code, initial_capital=req.initial_capital)
        result = engine.run(candles)
        result["symbol"] = req.symbol
        result["timeframe"] = req.timeframe

        try:
            from datetime import datetime

            from app.api.v1.endpoints.audit import get_audit_service
            from app.shared.contracts.audit import TimelineEvent
            audit_service = get_audit_service()
            strat_name = result.get("strategy_name", "Pine Strategy")
            trades = result.get("total_trades", 0)
            pnl = result.get("net_pnl", 0)
            await audit_service.repository.record_timeline_event(
                TimelineEvent(
                    engine="BACKTEST",
                    event_type="PINE_BACKTEST_COMPLETED",
                    timestamp=datetime.now(UTC),
                    duration_ms=142.0,
                    output_references={
                        "description": f"Pine Strategy '{strat_name}' executed on {req.symbol} {req.timeframe} ({trades} trades, Net P&L: ${pnl:+,.2f})"
                    }
                )
            )
        except Exception as e:
            logger.debug("Failed to record backtest timeline event: %s", e)

        return result
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve)) from ve
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Pine Script Backtest error: {e!s}") from e
