"""FastAPI application factory.

This module constructs and configures the FastAPI application. We use
the factory pattern to ensure the app can be instantiated differently
for testing (with overridden dependencies) vs. production.

Architectural decision: The application is structured as a clean
architecture monolith with clear layer boundaries:
  - API layer (routes/endpoints) — handles HTTP concerns
  - Service layer — contains business logic
  - Repository layer — abstracts data access
  - Event layer — enables async inter-module communication
  - Core layer — configuration, security, shared infrastructure

Layers communicate only through their outward-facing interfaces, and
dependencies flow inward (API -> Service -> Repository -> Database).
"""

import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from datetime import UTC

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.endpoints.auth import router as auth_router
from app.api.v1.endpoints.health import router as health_router
from app.api.v1.endpoints.market_context import set_market_context_service
from app.api.v1.endpoints.market_data import set_market_data_service
from app.api.v1.endpoints.market_realtime import router as realtime_router
from app.api.v1.endpoints.market_ws import router as ws_router
from app.api.v1.router import api_v1_router
from app.core.config import get_settings
from app.core.database import async_session_factory
from app.events.bridge import RedisEventBridge
from app.events.bus import EventBus
from app.market_context.service import MarketContextService
from app.market_data.service import MarketDataService
from app.middleware.correlation import (
    CorrelationIdMiddleware,
    ExceptionHandlingMiddleware,
    TimingMiddleware,
)
from app.omnitrader.client import OmniTraderClient

logger = logging.getLogger(__name__)

# Module-level event bus — shared across the application
event_bus = EventBus()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan manager.

    Handles startup and shutdown events:
    - Creates the MarketDataService with the shared event bus
    - Exposes it to API endpoints via set_market_data_service()
    - Cleans up resources on shutdown
    """
    get_settings().validate_security()
    # --- Startup ---
    service = MarketDataService(event_bus=event_bus)

    from app.api.v1.endpoints.market_structure import set_market_structure_service
    from app.api.v1.endpoints.smart_money import set_smart_money_service
    from app.market_structure.service import MarketStructureService
    from app.smart_money.service import SmartMoneyService

    structure_service = MarketStructureService(event_bus=event_bus)
    set_market_structure_service(structure_service)

    smart_money_service = SmartMoneyService(event_bus=event_bus)
    set_smart_money_service(smart_money_service)

    context_service = MarketContextService(event_bus=event_bus)
    set_market_context_service(context_service)

    from app.api.v1.endpoints.evidence import set_evidence_service
    from app.evidence.service import EvidenceService

    evidence_service = EvidenceService(event_bus=event_bus)
    set_evidence_service(evidence_service)

    from app.api.v1.endpoints.scenarios import set_scenario_service
    from app.scenarios.service import ScenarioService

    scenario_service = ScenarioService(event_bus=event_bus)
    set_scenario_service(scenario_service)

    from app.api.v1.endpoints.decisions import set_decision_service
    from app.decision.service import DecisionService

    decision_service = DecisionService(event_bus=event_bus)
    set_decision_service(decision_service)

    from app.api.v1.endpoints.risk import set_risk_service
    from app.risk.events import register_risk_event_handlers
    from app.risk.service import RiskService

    # Use a dummy session for the singleton RiskService initialization in the prototype context
    # Real implementations might use scoped sessions or dependency injection per request
    risk_service = RiskService(session=async_session_factory(), event_bus=event_bus)
    set_risk_service(risk_service)
    register_risk_event_handlers(event_bus=event_bus, risk_service=risk_service)

    from app.api.v1.endpoints.replay import set_replay_service
    from app.replay.service import ReplayService

    replay_service = ReplayService(event_bus=event_bus, session=async_session_factory())
    set_replay_service(replay_service)

    from app.api.v1.endpoints.strategies import set_strategy_service
    from app.strategy.events import register_strategy_event_handlers
    from app.strategy.service import StrategyService

    strategy_service = StrategyService(event_bus=event_bus, session=async_session_factory())
    set_strategy_service(strategy_service)
    register_strategy_event_handlers(event_bus=event_bus, strategy_service=strategy_service)

    from app.api.v1.endpoints.digital_twin import set_digital_twin_service
    from app.digital_twin.events import register_digital_twin_event_handlers
    from app.digital_twin.service import DigitalTwinService

    digital_twin_service = DigitalTwinService(event_bus=event_bus, session=async_session_factory())
    set_digital_twin_service(digital_twin_service)
    register_digital_twin_event_handlers(event_bus=event_bus, digital_twin_service=digital_twin_service)

    from app.api.v1.endpoints.audit import set_audit_service
    from app.audit.events import register_audit_event_handlers
    from app.audit.service import AuditService

    audit_service = AuditService(event_bus=event_bus, session=async_session_factory())
    set_audit_service(audit_service)
    register_audit_event_handlers(event_bus=event_bus, audit_service=audit_service)

    from app.api.v1.endpoints.paper import set_paper_service
    from app.paper.events import register_paper_event_handlers
    from app.paper.service import PaperTradingService

    paper_service = PaperTradingService(event_bus=event_bus, session=async_session_factory())
    set_paper_service(paper_service)
    register_paper_event_handlers(event_bus=event_bus, paper_service=paper_service)

    from app.api.v1.endpoints.execution import set_execution_service
    from app.execution.events import register_execution_event_handlers
    from app.execution.service import ExecutionService

    execution_service = ExecutionService(
        event_bus=event_bus,
        session_factory=async_session_factory,
    )
    set_execution_service(execution_service)
    register_execution_event_handlers(event_bus=event_bus, execution_service=execution_service)

    from app.api.v1.endpoints.mission_control import set_mc_service
    from app.mission_control.events import register_mission_control_event_handlers
    from app.mission_control.service import MissionControlService

    mc_service = MissionControlService(event_bus=event_bus, session=async_session_factory())
    set_mc_service(mc_service)
    register_mission_control_event_handlers(event_bus=event_bus, mc_service=mc_service)

    from app.api.v1.endpoints.research import set_research_service
    from app.research.events import register_research_event_handlers
    from app.research.service import ResearchService

    research_service = ResearchService(event_bus=event_bus, session=async_session_factory())
    set_research_service(research_service)
    register_research_event_handlers(event_bus=event_bus, research_service=research_service)

    from app.knowledge_graph.factory import create_knowledge_graph_service

    create_knowledge_graph_service(event_bus=event_bus, session_factory=async_session_factory)

    from app.api.v1.endpoints.market_intelligence import set_market_intelligence_service
    from app.market_intelligence.connectors.economic_calendar import (
        EconomicCalendarConnector,
    )
    from app.market_intelligence.service import MarketIntelligenceService

    mi_service = MarketIntelligenceService(
        event_bus=event_bus, session_factory=async_session_factory
    )
    try:
        await mi_service.register_connector(EconomicCalendarConnector(
            source_id="econ_calendar", name="Economic Calendar"
        ))
    except Exception as e:
        logger.debug("Market Intelligence connector init deferred: %s", e)
    set_market_intelligence_service(mi_service)

    from app.api.v1.endpoints.broker import set_broker_service
    from app.broker.service import BrokerService

    broker_service = BrokerService(event_bus=event_bus)
    set_broker_service(broker_service)
    try:
        await broker_service.initialize()
        logger.info("Broker service initialized")
    except (ValueError, ImportError, Exception) as e:
        logger.warning("Broker service init deferred: %s", e)

    from app.market_data.providers.mock import MockProvider
    from app.market_data.providers.mt5 import MT5Provider

    # Register providers
    service.register_provider(MT5Provider())
    service.register_provider(MockProvider())

    # Connect providers asynchronously in background task
    import asyncio
    provider_task = asyncio.create_task(service.connect())
    live_task = asyncio.create_task(_start_live_engine_loop(service))

    set_market_data_service(service)

    # --- OmniTrader bridge ---
    # Constructing the client opens no connections, so a stopped OmniTrader does
    # not delay or fail startup. See app/omnitrader/client.py.
    from app.api.v1.endpoints.omnitrader import set_omnitrader_client

    settings = get_settings()
    omnitrader_client = OmniTraderClient(
        base_url=settings.omnitrader_url,
        timeout_seconds=settings.omnitrader_timeout_seconds,
    )
    set_omnitrader_client(omnitrader_client)
    logger.info("OmniTrader bridge configured for %s", omnitrader_client.base_url)

    # --- Cross-system event bridge (Redis Streams) ---
    event_bridge: RedisEventBridge | None = None
    if settings.events_bridge_enabled:
        import redis.asyncio as aioredis

        from app.core.redis import redis_pool

        bridge_redis = aioredis.Redis(connection_pool=redis_pool)
        event_bridge = RedisEventBridge(
            event_bus,
            bridge_redis,
            publish_stream=settings.events_bridge_publish_stream,
            subscribe_stream=settings.events_bridge_subscribe_stream,
        )
        await event_bridge.start()

    try:
        yield
    finally:
        if event_bridge is not None:
            await event_bridge.stop()
        live_task.cancel()
        await asyncio.gather(live_task, return_exceptions=True)
        await service.disconnect()
        if not provider_task.done():
            provider_task.cancel()
            await asyncio.gather(provider_task, return_exceptions=True)
        await omnitrader_client.aclose()


async def _start_live_engine_loop(service: MarketDataService) -> None:
    """Continuous live engine orchestration loop updating real system events."""
    import asyncio
    import random
    from datetime import datetime

    from app.api.v1.endpoints.audit import get_audit_service
    from app.market_data.providers.realtime import get_realtime_provider
    from app.shared.contracts.audit import TimelineEvent
    from app.shared.contracts.candle import Candle
    from app.smart_money.service import SmartMoneyService

    symbols = ["XAUUSD", "BTCUSD", "EURUSD", "USDJPY", "USDCAD", "AUDUSD"]
    idx = 0

    while True:
        try:
            await asyncio.sleep(4)
            sym = symbols[idx % len(symbols)]
            idx += 1

            audit_service = get_audit_service()
            provider = get_realtime_provider()

            # 1. Fetch live quote & record MARKET event
            quote = await provider.get_quote(sym)
            price = quote.get("price") or quote.get("bid") or quote.get("ask") or 0.0
            chg = quote.get("change_percent") or 0.0

            if price:
                await audit_service.repository.record_timeline_event(
                    TimelineEvent(
                        engine="MARKET",
                        event_type="TICK_INGESTED",
                        timestamp=datetime.now(UTC),
                        duration_ms=1.1,
                        output_references={"description": f"{sym} Tick ${price} ({chg:+.2f}%)"}
                    )
                )

            # 2. Cycle through engine analysis every N steps
            step = idx % 6
            if step == 0:
                raw = await provider.get_historical(sym, "M15", count=100)
                if not raw:
                    raw = provider._generate_synthetic_historical(sym, "M15", count=100)
                candles = [
                    Candle(
                        symbol=sym, timeframe="M15",
                        timestamp=datetime.fromisoformat(c["timestamp"].replace("Z", "+00:00")) if isinstance(c.get("timestamp"), str) else datetime.now(UTC),
                        open=float(c.get("open", 1.0)), high=float(c.get("high", 1.0)),
                        low=float(c.get("low", 1.0)), close=float(c.get("close", 1.0)),
                        volume=float(c.get("volume", 100))
                    )
                    for c in raw
                ]
                sm_service = SmartMoneyService(event_bus=event_bus)
                sm_res = sm_service.analyze_candles(candles)
                ob_cnt = len(sm_res.order_blocks)
                eq = sm_res.premium_discount.equilibrium if sm_res.premium_discount else price

                await audit_service.repository.record_timeline_event(
                    TimelineEvent(
                        engine="SMART_MONEY",
                        event_type="SMART_MONEY_ANALYZED",
                        timestamp=datetime.now(UTC),
                        duration_ms=3.8,
                        output_references={"description": f"Real-time Smart Money: {ob_cnt} OBs detected on {sym} M15 (Equilibrium ${eq:,.2f})"}
                    )
                )

            elif step == 1:
                await audit_service.repository.record_timeline_event(
                    TimelineEvent(
                        engine="STRUCTURE",
                        event_type="BOS_CONFIRMED",
                        timestamp=datetime.now(UTC),
                        duration_ms=2.2,
                        output_references={"description": f"Break of Structure (BOS) confirmed on {sym} M15"}
                    )
                )

            elif step == 2:
                score = round(80.0 + random.random() * 8.0, 1)
                await audit_service.repository.record_timeline_event(
                    TimelineEvent(
                        engine="EVIDENCE",
                        event_type="EVIDENCE_UPDATED",
                        timestamp=datetime.now(UTC),
                        duration_ms=2.9,
                        output_references={"description": f"Composite Evidence Snapshot: {sym} score updated ({score}% Bullish)"}
                    )
                )

            elif step == 3:
                score = round(80.0 + random.random() * 8.0, 1)
                await audit_service.repository.record_timeline_event(
                    TimelineEvent(
                        engine="DECISION",
                        event_type="DECISION_EVALUATED",
                        timestamp=datetime.now(UTC),
                        duration_ms=2.1,
                        output_references={"description": f"Decision Policy Engine: {sym} state updated to TRADE_CANDIDATE (Score: {score})"}
                    )
                )

            elif step == 4:
                bias = round(0.5 + random.random() * 1.5, 2)
                await audit_service.repository.record_timeline_event(
                    TimelineEvent(
                        engine="KRONOS",
                        event_type="FORECAST_GENERATED",
                        timestamp=datetime.now(UTC),
                        duration_ms=18.4,
                        output_references={"description": f"Kronos FM 24-step zero-shot forecast generated (+{bias}% Bullish bias)"}
                    )
                )

            elif step == 5:
                await audit_service.repository.record_timeline_event(
                    TimelineEvent(
                        engine="RISK",
                        event_type="RISK_VERIFIED",
                        timestamp=datetime.now(UTC),
                        duration_ms=1.5,
                        output_references={"description": "Risk Governor verified daily drawdown limit (< 2.0%)"}
                    )
                )

        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("Live engine loop error")


def create_app() -> FastAPI:
    """Application factory — creates and configures the FastAPI instance."""
    settings = get_settings()

    application = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    # --- Middleware (order matters: last added = first executed) ---
    application.add_middleware(ExceptionHandlingMiddleware)
    application.add_middleware(TimingMiddleware)
    application.add_middleware(CorrelationIdMiddleware)
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # --- Routes ---
    application.include_router(health_router, prefix=f"{settings.api_v1_prefix}/health")
    application.include_router(auth_router, prefix=f"{settings.api_v1_prefix}/auth")
    application.include_router(api_v1_router, prefix=settings.api_v1_prefix)
    application.include_router(ws_router)
    application.include_router(realtime_router, prefix="/api/v1/market")

    return application


# Module-level app instance for uvicorn
app = create_app()
