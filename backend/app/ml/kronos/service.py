"""Kronos Foundation Model Adapter (AAAI 2026).

Implements K-Line quantization (BSQ-Tokenizer) and zero-shot transformer autoregressive
forecasting for financial market K-lines (candlesticks) using pre-trained PyTorch models.
"""

import logging
from typing import Any

from pydantic import BaseModel

from app.ml.kronos.predictor import KronosPredictor

logger = logging.getLogger(__name__)


class KLineToken(BaseModel):
    """Discrete K-Line Token representation."""
    index: int
    log_return: float
    body_ratio: float
    upper_wick_ratio: float
    lower_wick_ratio: float
    volume_token: int


class KronosForecast(BaseModel):
    """Structured Forecast output from Kronos Foundation Model."""
    symbol: str
    timeframe: str
    model_version: str = "NeoQuasar/Kronos-small"
    forecast_horizon: int
    confidence_score: float
    expected_direction: str  # "Bullish", "Bearish", "Neutral"
    expected_change_pct: float
    predicted_candles: list[dict[str, Any]]
    upper_band: list[float]
    lower_band: list[float]
    volatility_forecast: float
    timestamp: str


class KronosModelService:
    """Service wrapper for Kronos K-Line Foundation Model inference."""

    def __init__(self, model_name: str = "NeoQuasar/Kronos-small") -> None:
        self.model_name = model_name
        self.predictor = KronosPredictor(model_name=model_name)

    def predict_candles(
        self, symbol: str, timeframe: str, candles: list[dict[str, Any]], horizon: int = 24
    ) -> KronosForecast:
        """Autoregressively forecast future K-line candles using PyTorch Kronos Transformer."""
        res = self.predictor.predict(symbol, timeframe, candles, horizon=horizon)
        return KronosForecast(**res)


_kronos_service: KronosModelService | None = None


def get_kronos_service() -> KronosModelService:
    global _kronos_service
    if _kronos_service is None:
        _kronos_service = KronosModelService()
    return _kronos_service
