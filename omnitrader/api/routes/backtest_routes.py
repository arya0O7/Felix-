"""
Backtest API routes — run historical backtests on tickers.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from omnitrader.core.logging import get_logger
from omnitrader.core.types import Direction, Timeframe

log = get_logger(__name__, component="api.backtest")

router = APIRouter(prefix="/api/backtest", tags=["backtest"])


class BacktestRequest(BaseModel):
    ticker: str
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    initial_capital: float = 100_000.0
    timeframe: str = "1d"


@router.post("/")
def run_backtest(request: BacktestRequest) -> Dict[str, Any]:
    """
    Run a historical backtest for a ticker.

    Runs the analysis pipeline against historical data and returns
    performance metrics. This is a simplified backtest — for robust
    evaluation use the dedicated backtesting module.
    """
    ticker = request.ticker.upper()

    try:
        # Simplified backtest: fetch historical data, compute indicators,
        # simulate trades on signal crossovers
        from omnitrader.data.market_data import MarketDataHub
        from omnitrader.indicators.technical import compute_all_indicators
        from omnitrader.decision.engine import DecisionEngine
        import pandas as pd

        hub = MarketDataHub()
        df = hub.get_ohlcv(ticker, period="1y" if not request.start_date else None)

        if df is None or df.empty:
            raise HTTPException(status_code=404, detail=f"No data for {ticker}")

        # Compute indicators
        df = compute_all_indicators(df)

        # Simple signal generation
        trades = []
        position = 0
        cash = request.initial_capital
        pnl = 0.0

        for i in range(1, len(df)):
            row = df.iloc[i]
            prev = df.iloc[i - 1]

            # Simple crossover signal: RSI < 30 → buy, RSI > 70 → sell
            rsi = row.get("rsi_14", 50)
            if rsi < 30 and position == 0:
                # Buy signal
                price = row["close"]
                shares = int(cash * 0.25 / price)
                if shares > 0:
                    cost = shares * price
                    cash -= cost
                    position = shares
                    trades.append({
                        "date": str(row.name),
                        "action": "BUY",
                        "price": float(price),
                        "shares": shares,
                        "cost": float(cost),
                    })
            elif rsi > 70 and position > 0:
                # Sell signal
                price = row["close"]
                proceeds = position * price
                cash += proceeds
                trade_pnl = proceeds - (trades[-1]["cost"] if trades else 0)
                pnl += trade_pnl
                trades.append({
                    "date": str(row.name),
                    "action": "SELL",
                    "price": float(price),
                    "shares": position,
                    "proceeds": float(proceeds),
                    "pnl": float(trade_pnl),
                })
                position = 0

        # Close any remaining position at last price
        if position > 0:
            price = float(df.iloc[-1]["close"])
            proceeds = position * price
            cash += proceeds
            pnl += proceeds - (trades[-1]["cost"] if trades else 0)
            trades.append({
                "date": str(df.index[-1]),
                "action": "SELL (close)",
                "price": price,
                "shares": position,
                "proceeds": float(proceeds),
            })

        total_return = (cash - request.initial_capital) / request.initial_capital
        trade_count = len([t for t in trades if t["action"] in ("BUY",)])
        win_count = len([t for t in trades if t.get("pnl", 0) > 0])

        return {
            "ticker": ticker,
            "initial_capital": request.initial_capital,
            "final_value": round(cash, 2),
            "total_return_pct": round(total_return * 100, 2),
            "total_pnl": round(pnl, 2),
            "trade_count": trade_count,
            "win_count": win_count,
            "trades": trades[-20:],  # Last 20 trades
            "data_points": len(df),
        }

    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
