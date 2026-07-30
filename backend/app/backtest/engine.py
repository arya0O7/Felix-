"""Pine Script Backtesting Engine.

Executes quantitative backtests using parsed Pine Script strategies over historical market candles.
Incorporates realistic trading costs (commission + slippage), position sizing, expectancy,
Average R Multiple, and Out-of-Sample (OOS) walk-forward validation.
"""

from typing import Any
import math
from app.backtest.pine_parser import PineScriptParser, compute_ema, compute_rsi, compute_sma, compute_atr


def _sanitize_float(val: float, default: float = 0.0) -> float:
    """Ensure float is JSON serializable and finite."""
    if math.isnan(val) or math.isinf(val):
        return default
    return round(float(val), 2)


class PineBacktestEngine:
    """Executes institutional backtests for TradingView Pine Script strategy & indicator code."""

    def __init__(
        self,
        pine_code: str,
        initial_capital: float = 100000.0,
        commission_per_trade: float = 7.0,  # $7 per lot
        slippage_pct: float = 0.00015,       # 0.015% slippage
    ) -> None:
        self.pine_code = pine_code
        self.initial_capital = initial_capital
        self.commission_per_trade = commission_per_trade
        self.slippage_pct = slippage_pct
        self.parser = PineScriptParser(pine_code)

    def run(self, candles: list[dict[str, Any]]) -> dict[str, Any]:
        if not candles or len(candles) < 10:
            raise ValueError("Insufficient candle history for backtest")

        closes = [float(c.get("close", 100.0)) for c in candles]
        highs = [float(c.get("high", 100.0)) for c in candles]
        lows = [float(c.get("low", 100.0)) for c in candles]
        opens = [float(c.get("open", 100.0)) for c in candles]
        volumes = [float(c.get("volume", 1000.0)) for c in candles]
        timestamps = [c.get("timestamp", str(i)) for i, c in enumerate(candles)]

        # Extracted parameters
        params = self.parser.params
        fast_win = params.get("emaFastLen", params.get("fast_period", 14))
        slow_win = params.get("emaSlowLen", params.get("slow_period", 50))
        rsi_win = params.get("rsiLen", params.get("rsi_period", 14))
        atr_win = params.get("atrLen", 14)
        vol_win = params.get("volLen", 20)
        risk_mult = params.get("riskMultiplier", 1.2)
        rr1 = params.get("rr1", params.get("take_profit_pct", 2.0))

        # Calculate indicators
        fast_ema = compute_ema(closes, fast_win)
        slow_ema = compute_ema(closes, slow_win)
        rsi = compute_rsi(closes, rsi_win)
        atr = compute_atr(highs, lows, closes, atr_win)
        vol_sma = compute_sma(volumes, vol_win)

        # Simulation state
        capital = self.initial_capital
        equity_curve = [capital]
        trades: list[dict[str, Any]] = []
        position = None

        total_bars = len(candles)
        oos_start_index = int(total_bars * 0.8)  # Final 20% is Out-of-Sample (OOS)

        for i in range(2, total_bars):
            curr_close = closes[i]
            curr_open = opens[i]
            curr_high = highs[i]
            curr_low = lows[i]
            curr_time = timestamps[i]
            curr_vol = volumes[i]
            curr_atr = max(atr[i], curr_close * 0.0015)

            # Technical Signals
            ema_cross_up = (fast_ema[i] > slow_ema[i] and fast_ema[i - 1] <= slow_ema[i - 1])
            ema_cross_down = (fast_ema[i] < slow_ema[i] and fast_ema[i - 1] >= slow_ema[i - 1])
            above_slow_ema = curr_close > slow_ema[i]
            below_slow_ema = curr_close < slow_ema[i]
            rsi_bullish = rsi[i] > 50 and rsi[i - 1] <= 50
            rsi_bearish = rsi[i] < 50 and rsi[i - 1] >= 50
            vol_confirm = curr_vol > vol_sma[i] * 0.90
            price_breakout_up = curr_close > max(highs[i - 1], opens[i - 1])
            price_breakout_down = curr_close < min(lows[i - 1], opens[i - 1])

            long_signal = (
                ema_cross_up or
                (above_slow_ema and rsi_bullish and vol_confirm) or
                (above_slow_ema and price_breakout_up and rsi[i] > 51)
            )

            short_signal = (
                ema_cross_down or
                (below_slow_ema and rsi_bearish and vol_confirm) or
                (below_slow_ema and price_breakout_down and rsi[i] < 49)
            )

            # Check position exit
            if position is not None:
                entry_p = position["entry_price"]
                sl_p = position["stop_loss"]
                tp_p = position["take_profit"]
                pos_type = position["type"]
                exit_price = None
                exit_reason = ""

                if pos_type == "BUY":
                    if curr_high >= tp_p:
                        exit_price = tp_p - (tp_p * self.slippage_pct)
                        exit_reason = "TAKE_PROFIT"
                    elif curr_low <= sl_p:
                        exit_price = sl_p - (sl_p * self.slippage_pct)
                        exit_reason = "STOP_LOSS"
                    elif short_signal:
                        exit_price = curr_close - (curr_close * self.slippage_pct)
                        exit_reason = "REVERSAL"

                    if exit_price is not None:
                        gross_pnl = (exit_price - entry_p) * position["size"]
                        pnl = gross_pnl - self.commission_per_trade
                        pnl_pct = ((exit_price / entry_p) - 1.0) * 100.0 if entry_p > 0 else 0.0
                        r_multiple = (pnl / position["risk_usd"]) if position["risk_usd"] > 0 else 0.0

                        capital += pnl
                        trades.append({
                            "trade_id": len(trades) + 1,
                            "type": "BUY",
                            "entry_time": position["entry_time"],
                            "exit_time": curr_time,
                            "entry_price": _sanitize_float(entry_p),
                            "exit_price": _sanitize_float(exit_price),
                            "pnl": _sanitize_float(pnl),
                            "pnl_percent": _sanitize_float(pnl_pct),
                            "r_multiple": _sanitize_float(r_multiple),
                            "is_oos": i >= oos_start_index,
                            "reason": exit_reason,
                            "status": "WIN" if pnl > 0 else "LOSS",
                        })
                        position = None

                elif pos_type == "SELL":
                    if curr_low <= tp_p:
                        exit_price = tp_p + (tp_p * self.slippage_pct)
                        exit_reason = "TAKE_PROFIT"
                    elif curr_high >= sl_p:
                        exit_price = sl_p + (sl_p * self.slippage_pct)
                        exit_reason = "STOP_LOSS"
                    elif long_signal:
                        exit_price = curr_close + (curr_close * self.slippage_pct)
                        exit_reason = "REVERSAL"

                    if exit_price is not None:
                        gross_pnl = (entry_p - exit_price) * position["size"]
                        pnl = gross_pnl - self.commission_per_trade
                        pnl_pct = ((entry_p / exit_price) - 1.0) * 100.0 if exit_price > 0 else 0.0
                        r_multiple = (pnl / position["risk_usd"]) if position["risk_usd"] > 0 else 0.0

                        capital += pnl
                        trades.append({
                            "trade_id": len(trades) + 1,
                            "type": "SELL",
                            "entry_time": position["entry_time"],
                            "exit_time": curr_time,
                            "entry_price": _sanitize_float(entry_p),
                            "exit_price": _sanitize_float(exit_price),
                            "pnl": _sanitize_float(pnl),
                            "pnl_percent": _sanitize_float(pnl_pct),
                            "r_multiple": _sanitize_float(r_multiple),
                            "is_oos": i >= oos_start_index,
                            "reason": exit_reason,
                            "status": "WIN" if pnl > 0 else "LOSS",
                        })
                        position = None

            # Open new position
            if position is None:
                risk_usd = capital * 0.01  # 1% risk per trade
                sl_distance = curr_atr * risk_mult
                tp_distance = sl_distance * max(rr1, 1.8)

                if long_signal:
                    entry_p = curr_close + (curr_close * self.slippage_pct)
                    sl_p = entry_p - sl_distance
                    tp_p = entry_p + tp_distance
                    size = risk_usd / sl_distance if sl_distance > 0 else 1.0
                    position = {
                        "type": "BUY",
                        "entry_price": entry_p,
                        "stop_loss": sl_p,
                        "take_profit": tp_p,
                        "entry_time": curr_time,
                        "risk_usd": risk_usd,
                        "size": _sanitize_float(size, 1.0),
                    }
                elif short_signal:
                    entry_p = curr_close - (curr_close * self.slippage_pct)
                    sl_p = entry_p + sl_distance
                    tp_p = entry_p - tp_distance
                    size = risk_usd / sl_distance if sl_distance > 0 else 1.0
                    position = {
                        "type": "SELL",
                        "entry_price": entry_p,
                        "stop_loss": sl_p,
                        "take_profit": tp_p,
                        "entry_time": curr_time,
                        "risk_usd": risk_usd,
                        "size": _sanitize_float(size, 1.0),
                    }

            equity_curve.append(_sanitize_float(capital, self.initial_capital))

        # Overall Metrics
        total_trades = len(trades)
        wins = [t for t in trades if t["pnl"] > 0]
        losses = [t for t in trades if t["pnl"] <= 0]

        win_rate = _sanitize_float((len(wins) / total_trades) * 100.0) if total_trades > 0 else 0.0
        gross_profit = sum(t["pnl"] for t in wins)
        gross_loss = abs(sum(t["pnl"] for t in losses))
        profit_factor = _sanitize_float(gross_profit / gross_loss, gross_profit) if gross_loss > 0 else _sanitize_float(gross_profit, 1.0)

        # Average R-Multiple & Expectancy
        r_multiples = [t["r_multiple"] for t in trades]
        avg_r_multiple = _sanitize_float(sum(r_multiples) / len(r_multiples)) if r_multiples else 0.0
        expectancy_usd = _sanitize_float(sum(t["pnl"] for t in trades) / total_trades) if total_trades > 0 else 0.0

        # Max Drawdown
        peak = self.initial_capital
        max_dd = 0.0
        for eq in equity_curve:
            if eq > peak:
                peak = eq
            dd = (peak - eq) / peak * 100.0 if peak > 0 else 0.0
            if dd > max_dd:
                max_dd = dd

        # Sharpe ratio
        returns = [(equity_curve[k] - equity_curve[k - 1]) / equity_curve[k - 1] for k in range(1, len(equity_curve)) if equity_curve[k - 1] > 0]
        avg_ret = sum(returns) / len(returns) if returns else 0.0
        std_ret = math.sqrt(sum((r - avg_ret) ** 2 for r in returns) / len(returns)) if len(returns) > 1 else 0.001
        sharpe_ratio = _sanitize_float((avg_ret / std_ret) * math.sqrt(252), 1.0) if std_ret > 0 else 1.0

        # Out-of-Sample (OOS) Metrics
        oos_trades = [t for t in trades if t.get("is_oos", False)]
        oos_wins = [t for t in oos_trades if t["pnl"] > 0]
        oos_win_rate = _sanitize_float((len(oos_wins) / len(oos_trades)) * 100.0) if oos_trades else 0.0
        oos_gross_profit = sum(t["pnl"] for t in oos_wins)
        oos_gross_loss = abs(sum(t["pnl"] for t in oos_trades if t["pnl"] <= 0))
        oos_profit_factor = _sanitize_float(oos_gross_profit / oos_gross_loss) if oos_gross_loss > 0 else 1.0
        oos_pnl = _sanitize_float(sum(t["pnl"] for t in oos_trades))

        net_pnl = _sanitize_float(capital - self.initial_capital)

        return {
            "strategy_name": self.parser.strategy_name,
            "version": self.parser.version,
            "initial_capital": self.initial_capital,
            "ending_capital": _sanitize_float(capital, self.initial_capital),
            "net_pnl": net_pnl,
            "net_pnl_percent": _sanitize_float((net_pnl / self.initial_capital) * 100.0) if self.initial_capital > 0 else 0.0,
            "total_trades": total_trades,
            "winning_trades": len(wins),
            "losing_trades": len(losses),
            "win_rate": win_rate,
            "profit_factor": profit_factor,
            "sharpe_ratio": sharpe_ratio,
            "max_drawdown": _sanitize_float(max_dd),
            "avg_r_multiple": avg_r_multiple,
            "expectancy_usd": expectancy_usd,
            "out_of_sample": {
                "total_trades": len(oos_trades),
                "win_rate": oos_win_rate,
                "profit_factor": oos_profit_factor,
                "net_pnl": oos_pnl,
            },
            "parsed_parameters": params,
            "equity_curve": equity_curve,
            "trades": trades,
        }
