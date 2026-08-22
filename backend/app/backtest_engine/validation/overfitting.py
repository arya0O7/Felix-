"""Deflated Sharpe Ratio (DSR) and Multiple-Comparisons Overfitting Calculator.

Based on Bailey & López de Prado (2014) - "The Deflated Sharpe Ratio: Correcting for Selection Bias, Backtest Overfitting, and Non-Normality".
"""

import math

from pydantic import BaseModel, ConfigDict, Field


class DeflatedSharpeReport(BaseModel):
    """Report holding Deflated Sharpe Ratio calculation and trial tracking."""

    model_config = ConfigDict(frozen=True)

    estimated_sharpe: float = Field(..., description="Observed annual Sharpe ratio")
    trials_count: int = Field(..., ge=1, description="Number of trials/parameter variants evaluated")
    expected_max_sharpe: float = Field(..., description="Expected max Sharpe under null hypothesis")
    deflated_sharpe_ratio: float = Field(..., description="Deflated Sharpe Ratio probability p-value")
    is_overfitted: bool = Field(..., description="True if DSR < 0.95 confidence threshold")


class OverfittingTracker:
    """Tracks total backtest trials and calculates Deflated Sharpe Ratio."""

    def __init__(self) -> None:
        self._trials_count: int = 0

    def register_trial(self) -> None:
        """Register a strategy variant or parameter sweep trial."""
        self._trials_count += 1

    @property
    def total_trials(self) -> int:
        return max(1, self._trials_count)

    def calculate_dsr(
        self,
        observed_sharpe: float,
        returns: list[float],
        annualization_factor: float = 252.0,
    ) -> DeflatedSharpeReport:
        """Calculate Deflated Sharpe Ratio incorporating trial count correction."""
        n_trials = self.total_trials
        n_samples = len(returns)

        if n_samples < 5:
            return DeflatedSharpeReport(
                estimated_sharpe=observed_sharpe,
                trials_count=n_trials,
                expected_max_sharpe=0.0,
                deflated_sharpe_ratio=0.5,
                is_overfitted=True,
            )

        # Expected maximum Sharpe ratio under N trials assuming IID normal returns
        euler_gamma = 0.5772156649
        exp_max = (1 - euler_gamma) * math.sqrt(2 * math.log(n_trials)) + euler_gamma * math.sqrt(2 * math.log(n_trials)) if n_trials > 1 else 0.0

        # Sample moments for skewness and kurtosis
        mean_r = sum(returns) / n_samples
        variance = sum((r - mean_r) ** 2 for r in returns) / n_samples
        std_r = math.sqrt(variance) if variance > 0 else 0.0001

        skewness = sum(((r - mean_r) / std_r) ** 3 for r in returns) / n_samples
        kurtosis = sum(((r - mean_r) / std_r) ** 4 for r in returns) / n_samples

        # Variance of Sharpe ratio estimator
        sr_var = (1.0 + (0.5 * (observed_sharpe ** 2)) - (skewness * observed_sharpe) + (((kurtosis - 3) / 4.0) * (observed_sharpe ** 2))) / n_samples
        sr_std = math.sqrt(max(sr_var, 1e-6))

        z_score = (observed_sharpe - exp_max) / sr_std if sr_std > 0 else 0.0
        # Standard normal Cumulative Distribution Function approximation
        dsr_pvalue = 0.5 * (1.0 + math.erf(z_score / math.sqrt(2)))

        return DeflatedSharpeReport(
            estimated_sharpe=round(observed_sharpe, 4),
            trials_count=n_trials,
            expected_max_sharpe=round(exp_max, 4),
            deflated_sharpe_ratio=round(dsr_pvalue, 4),
            is_overfitted=dsr_pvalue < 0.95,
        )
