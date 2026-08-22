"""Unit tests for authentic Kronos PyTorch Foundation Model adapter."""

from app.ml.kronos import KronosPredictor, get_kronos_service
from app.scenarios.generators.kronos import KronosScenarioGenerator


class TestKronosPredictor:
    """Test Kronos Neural Predictor."""

    def test_predict_returns_valid_forecast(self) -> None:
        predictor = KronosPredictor(model_name="NeoQuasar/Kronos-small")
        candles = [
            {"open": 2380.0, "high": 2390.0, "low": 2375.0, "close": 2388.0, "volume": 1250},
            {"open": 2388.0, "high": 2395.0, "low": 2385.0, "close": 2392.0, "volume": 1400},
        ]
        res = predictor.predict("XAUUSD", "M15", candles, horizon=12)

        assert res["symbol"] == "XAUUSD"
        assert res["forecast_horizon"] == 12
        assert len(res["predicted_candles"]) == 12
        assert len(res["upper_band"]) == 12
        assert len(res["lower_band"]) == 12
        assert res["confidence_score"] >= 0.50


class TestKronosModelService:
    """Test Kronos Model Service forecasting."""

    def test_predict_candles_returns_forecast(self) -> None:
        service = get_kronos_service()
        candles = [
            {"open": 1.0850, "high": 1.0870, "low": 1.0845, "close": 1.0865, "volume": 1000, "timestamp": "2026-07-22T10:00:00Z"},
            {"open": 1.0865, "high": 1.0890, "low": 1.0860, "close": 1.0885, "volume": 1200, "timestamp": "2026-07-22T10:15:00Z"},
            {"open": 1.0885, "high": 1.0910, "low": 1.0880, "close": 1.0905, "volume": 1500, "timestamp": "2026-07-22T10:30:00Z"},
        ]
        forecast = service.predict_candles("EURUSD", "M15", candles, horizon=12)

        assert forecast.symbol == "EURUSD"
        assert forecast.timeframe == "M15"
        assert forecast.forecast_horizon == 12
        assert len(forecast.predicted_candles) == 12
        assert len(forecast.upper_band) == 12
        assert len(forecast.lower_band) == 12
        assert forecast.confidence_score >= 0.5


class TestKronosScenarioGenerator:
    """Test Kronos Scenario Generator integration."""

    def test_generate_scenarios_returns_kronos_scenario(self) -> None:
        generator = KronosScenarioGenerator()
        assert generator.generator_name == "KronosScenarioGenerator"

        scenarios = generator.generate_scenarios("XAUUSD", "M15", [])
        assert len(scenarios) == 1
        sc = scenarios[0]
        assert "Kronos" in sc.title
        assert sc.symbol == "XAUUSD"
        assert "kronos" in sc.supporting_evidence[0].lower()


class TestKronosOptionalDependencies:
    """Validate that Kronos stays usable when optional ML deps are missing."""

    def test_predict_works_without_torch_stack(self, monkeypatch) -> None:
        import app.ml.kronos.predictor as predictor_module

        monkeypatch.setattr(predictor_module, "torch", None)
        monkeypatch.setattr(predictor_module, "hf_hub_download", None)
        monkeypatch.setattr(predictor_module, "load_file", None)

        predictor = predictor_module.KronosPredictor(model_name="NeoQuasar/Kronos-small")
        candles = [
            {"open": 2380.0, "high": 2390.0, "low": 2375.0, "close": 2388.0, "volume": 1250},
            {"open": 2388.0, "high": 2395.0, "low": 2385.0, "close": 2392.0, "volume": 1400},
        ]

        res = predictor.predict("XAUUSD", "M15", candles, horizon=6)
        assert res["symbol"] == "XAUUSD"
        assert res["forecast_horizon"] == 6
        assert len(res["predicted_candles"]) == 6
