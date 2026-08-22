"""Integration tests for DigitalTwinEngine."""


from app.digital_twin.engine import DigitalTwinEngine
from app.events.bus import EventBus
from app.shared.contracts.digital_twin import DigitalTwinApproval, DigitalTwinRunConfig
from app.shared.contracts.strategy import (
    PositionSizingConfig,
    StrategyItem,
    StrategyType,
)


def test_digital_twin_engine_run():
    bus = EventBus()
    engine = DigitalTwinEngine(event_bus=bus)

    strategy = StrategyItem(
        strategy_id="strat-engine-1",
        symbol="EURUSD",
        timeframe="M15",
        direction="Bullish",
        type=StrategyType.LIMIT_ENTRY,
        score=88.0,
        entry=1.1000,
        stop_loss=1.0950,
        take_profit=[1.1150],
        position_sizing=PositionSizingConfig(),
        reason="Digital twin engine test plan",
    )

    config = DigitalTwinRunConfig(simulations=60)
    report = engine.run_twin_simulation(strategy=strategy, config=config)

    assert report is not None
    assert report.strategy_id == "strat-engine-1"
    assert report.simulations == 60
    assert report.robustness > 50.0
    assert report.approval_recommendation in (
        DigitalTwinApproval.PASS,
        DigitalTwinApproval.WARN,
        DigitalTwinApproval.FAIL,
        "PASS", "WARN", "FAIL",
    )
    assert report.metrics is not None
    assert report.failure_analysis is not None
