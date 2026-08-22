"""Backtest Performance Metrics and Analytics Reporting Engine."""

import math

from pydantic import BaseModel, ConfigDict, Field

from app.backtest_engine.validation.overfitting import DeflatedSharpeReport


class PerformanceMetricsReport(BaseModel):
    """Complete institutional backtest performance report."""

    model_config = ConfigDict(frozen=True)

    run_id: str = Field(..., description="Deterministic backtest execution ID")
    initial_capital: float = Field(...)
    ending_capital: float = Field(...)
    net_pnl: float = Field(...)
    net_pnl_percent: float = Field(...)
    total_trades: int = Field(...)
    winning_trades: int = Field(...)
    losing_trades: int = Field(...)
    win_rate: float = Field(...)
    profit_factor: float = Field(...)
    sharpe_ratio: float = Field(...)
    sortino_ratio: float = Field(...)
    calmar_ratio: float = Field(...)
    max_drawdown_percent: float = Field(...)
    turnover: float = Field(default=0.0)
    deflated_sharpe_report: DeflatedSharpeReport | None = Field(default=None)


class MetricsCalculator:
    """Calculates performance analytics from backtest equity curve and trades log."""

    @staticmethod
    def calculate_report(
        run_id: str,
        initial_capital: float,
        equity_curve: list[float],
        trades: list[dict[str, int | float | str]],
        dsr_report: DeflatedSharpeReport | None = None,
    ) -> PerformanceMetricsReport:
        ending_capital = equity_curve[-1] if equity_curve else initial_capital
        net_pnl = round(ending_capital - initial_capital, 2)
        net_pnl_pct = round((net_pnl / initial_capital) * 100.0, 2) if initial_capital > 0 else 0.0

        total_trades = len(trades)
        wins = [t for t in trades if float(t.get("pnl", 0)) > 0]
        losses = [t for t in trades if float(t.get("pnl", 0)) <= 0]
        win_rate = round((len(wins) / total_trades) * 100.0, 2) if total_trades > 0 else 0.0

        gross_profit = sum(float(t.get("pnl", 0)) for t in wins)
        gross_loss = abs(sum(float(t.get("pnl", 0)) for t in losses))
        profit_factor = round(gross_profit / gross_loss, 2) if gross_loss > 0 else round(gross_profit, 2)

        # Returns calculation
        returns = []
        for i in range(1, len(equity_curve)):
            if equity_curve[i - 1] > 0:
                ret = (equity_curve[i] - equity_curve[i - 1]) / equity_curve[i - 1]
                returns.append(ret)

        # Sharpe & Sortino
        avg_ret = sum(returns) / len(returns) if returns else 0.0
        var_ret = sum((r - avg_ret) ** 2 for r in returns) / len(returns) if len(returns) > 1 else 0.0001
        std_ret = math.sqrt(var_ret)

        downside_returns = [r for r in returns if r < 0]
        downside_var = sum(r ** 2 for r in downside_returns) / len(downside_returns) if downside_returns else 0.0001
        downside_std = math.sqrt(downside_var)

        sharpe = round((avg_ret / std_ret) * math.sqrt(252), 2) if std_ret > 0 else 0.0
        sortino = round((avg_ret / downside_std) * math.sqrt(252), 2) if downside_std > 0 else 0.0

        # Max Drawdown & Calmar Ratio
        peak = initial_capital
        max_dd = 0.0
        for eq in equity_curve:
            if eq > peak:
                peak = eq
            dd = (peak - eq) / peak * 100.0 if peak > 0 else 0.0
            if dd > max_dd:
                max_dd = dd

        calmar = round(net_pnl_pct / max_dd, 2) if max_dd > 0 else net_pnl_pct

        return PerformanceMetricsReport(
            run_id=run_id,
            initial_capital=initial_capital,
            ending_capital=round(ending_capital, 2),
            net_pnl=net_pnl,
            net_pnl_percent=net_pnl_pct,
            total_trades=total_trades,
            winning_trades=len(wins),
            losing_trades=len(losses),
            win_rate=win_rate,
            profit_factor=profit_factor,
            sharpe_ratio=sharpe,
            sortino_ratio=sortino,
            calmar_ratio=calmar,
            max_drawdown_percent=round(max_dd, 2),
            deflated_sharpe_report=dsr_report,
        )
