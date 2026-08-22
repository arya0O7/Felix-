"""
OmniTrader FastAPI Server — REST API for the Web UI.

Includes Phase 3 infrastructure: event bus, scheduler, delivery,
observability, and all REST routes.
"""

import logging
from contextlib import asynccontextmanager
from typing import Any, Dict, List
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from omnitrader.core.orchestrator import Orchestrator
from omnitrader.execution.paper_trader import PaperTrader
from omnitrader.memory.trade_memory import TradeMemory
from omnitrader.policy.engine import PolicyEngine
from omnitrader.schemas.models import PolicyDryRunRequest

# Event Bus
from omnitrader.events.bus import get_event_bus
from omnitrader.events.outbox import OutboxStore

# Scheduler
from omnitrader.scheduler.scheduler import get_scheduler

# Delivery / Notifications
from omnitrader.delivery.router import get_delivery_router
from omnitrader.delivery.channels import WebhookChannel

# Tracing
from omnitrader.tracing.otel import setup_tracing

# Calendar
from omnitrader.calendar.market_calendar import MarketCalendar

# Existing routers
from omnitrader.api.routes.agent_registration import router as agent_registration_router
from omnitrader.api.routes.risk_routes import router as risk_router, init_risk_routes
from omnitrader.api.routes.calendar_routes import router as calendar_router, init_calendar_routes
from omnitrader.api.routes.validation_routes import router as validation_router

# Phase 3 routers
from omnitrader.api.routes.signal_routes import router as signal_router
from omnitrader.api.routes.order_routes import router as order_router
from omnitrader.api.routes.screener_routes import router as screener_router
from omnitrader.api.routes.backtest_routes import router as backtest_router
from omnitrader.api.routes.health_routes import router as health_router

log = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Global state
# ---------------------------------------------------------------------------
# Eagerly constructed defaults so routes behave sensibly even when a client
# skips ASGI lifespan (e.g. bare TestClient calls); lifespan() re-creates
# them fresh on real startup.
paper_trader = PaperTrader()
memory = TradeMemory()
orchestrator: Orchestrator = Orchestrator(portfolio=paper_trader.portfolio)
policy_engine = PolicyEngine()
market_calendar = MarketCalendar()
outbox_store = OutboxStore()
event_bridge = None


# ---------------------------------------------------------------------------
# Lifespan
# ---------------------------------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown hooks for Phase 3 infrastructure."""
    # Startup
    global paper_trader, memory, orchestrator, policy_engine, market_calendar, outbox_store, event_bridge

    paper_trader = PaperTrader()
    memory = TradeMemory()
    orchestrator = Orchestrator(portfolio=paper_trader.portfolio)
    policy_engine = PolicyEngine()
    market_calendar = MarketCalendar()
    outbox_store = OutboxStore()

    # Init routes with shared state
    init_risk_routes(paper_trader.portfolio)
    init_calendar_routes(market_calendar)

    # Tracing
    cfg = __import__("omnitrader.core.config", fromlist=["config"]).config
    otel_endpoint = getattr(cfg, "otel_endpoint", None)
    setup_tracing(otel_endpoint=otel_endpoint)

    # Event bus
    bus = get_event_bus()

    # Cross-system event bridge (Redis Streams) — active only when a Redis URL
    # is configured; degrades gracefully when Redis is unreachable.
    global event_bridge
    redis_url = getattr(cfg, "redis_url", None)
    if redis_url:
        try:
            import redis as sync_redis

            from omnitrader.events.redis_bridge import RedisEventBridge

            event_bridge = RedisEventBridge(bus, sync_redis.Redis.from_url(redis_url))
            event_bridge.start()
        except Exception as exc:
            log.warning("Event bridge could not start: %s", exc)

    # Delivery router
    router = get_delivery_router()
    webhook_url = getattr(cfg, "webhook_url", None)
    if webhook_url:
        router.add_channel(WebhookChannel(url=webhook_url))

    # Scheduler
    scheduler = get_scheduler(use_job_store=False)
    if getattr(cfg, "scheduler_enabled", False):
        scheduler.start()
        log.info("Scheduler started via startup hook")

    log.info(
        f"OmniTrader API ready: events={bus.stats['total_published']} "
        f"delivery={router.channel_names} "
        f"scheduler={'running' if scheduler.running else 'stopped'}"
    )

    yield

    # Shutdown
    if event_bridge is not None:
        event_bridge.stop()
    from omnitrader.scheduler.scheduler import get_scheduler as gs
    sched = gs()
    if sched.running:
        sched.stop()
    log.info("OmniTrader API shutdown complete")


# ---------------------------------------------------------------------------
# FastAPI app
# ---------------------------------------------------------------------------

app = FastAPI(
    title="OmniTrader API",
    description="REST API for OmniTrader Web UI",
    version="0.2.0",
    lifespan=lifespan,
)

# Enable CORS for the frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include all routers
app.include_router(agent_registration_router)
app.include_router(risk_router)
app.include_router(calendar_router)
app.include_router(validation_router)
app.include_router(signal_router)
app.include_router(order_router)
app.include_router(screener_router)
app.include_router(backtest_router)
app.include_router(health_router)


def _serialize_analysis(result: Dict[str, Any]) -> Dict[str, Any]:
    """Serialize the analysis portion shared by execute and preview routes."""
    decision = result["decision"].model_dump(mode="json")
    policy = result["policy_result"].model_dump(mode="json")
    snapshot = result["snapshot"].model_dump(mode="json")

    agents = [
        {
            "agent_role": output.agent_role.value,
            "direction": output.direction.value,
            "confidence": output.confidence,
            "key_factors": output.key_factors,
            "analysis": output.analysis,
        }
        for output in result["agent_outputs"]
    ]

    return {
        "ticker": snapshot["ticker"],
        "decision": decision,
        "policy": policy,
        "snapshot": snapshot,
        "agents": agents,
        "debate_history": result.get("debate_history", []),
        "duration_ms": result.get("duration_ms", 0),
    }


def _run_read_only_analysis(ticker: str) -> Dict[str, Any]:
    """Run analysis while intentionally skipping execution and journaling."""
    result = _serialize_analysis(orchestrator.analyze(ticker.upper()))
    result.update({
        "mode": "preview",
        "read_only": True,
        "executed": False,
        "journaled": False,
        "order": None,
    })
    return result


@app.get("/health")
@app.get("/api/health")
def health() -> Dict[str, Any]:
    """Return a lightweight liveness response without touching trading state."""
    return {
        "status": "ok",
        "service": "omnitrader",
        "version": app.version,
        "execution_mode": "PAPER",
    }

@app.get("/api/portfolio")
def get_portfolio() -> Dict[str, Any]:
    """Get current portfolio state."""
    return paper_trader.portfolio.model_dump(mode="json")

@app.get("/api/journal")
def get_journal(limit: int = 20) -> List[Dict[str, Any]]:
    """Get recent trade memory entries."""
    entries = memory.get_history(limit=limit)
    return [entry.model_dump(mode="json") for entry in entries]

@app.get("/api/policy")
def get_policy() -> List[Dict[str, Any]]:
    """Get current policy rules."""
    return policy_engine._rules


@app.post("/api/policy/dry-run")
def policy_dry_run(request: PolicyDryRunRequest) -> Dict[str, Any]:
    """Diagnose a proposed decision without execution, persistence, or mutation."""
    try:
        diagnostic = policy_engine.diagnose(request.decision, request.context)
        policy = diagnostic["result"].model_dump(mode="json")
        return {
            "dry_run": True,
            "read_only": True,
            "executed": False,
            "journaled": False,
            "policy": policy,
            "rules": diagnostic["rules"],
            "context": diagnostic["context"],
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/analyze/{ticker}")
def analyze_ticker(ticker: str) -> Dict[str, Any]:
    """Run full analysis pipeline for a ticker."""
    try:
        # Run orchestrator
        result = orchestrator.analyze(ticker.upper())
        response = _serialize_analysis(result)
        decision = response["decision"]
        
        # Execute paper trade if approved
        order_info = None
        if result["policy_result"].decision.value == "APPROVED":
            if decision["direction"] != "HOLD":
                order = paper_trader.execute(result["decision"], result["snapshot"].current_price)
                if order:
                    order_info = order.model_dump(mode="json")
                    
        # Record in memory
        memory.record(
            decision=result["decision"],
            agent_outputs={
                o.agent_role.value: {
                    "direction": o.direction.value,
                    "confidence": o.confidence,
                }
                for o in result["agent_outputs"]
            },
        )
        
        response["order"] = order_info
        return response
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/preview/{ticker}")
@app.post("/api/preview/{ticker}")
@app.get("/api/analyze/{ticker}/preview")
@app.post("/api/analyze/{ticker}/preview")
def analyze_preview(ticker: str) -> Dict[str, Any]:
    """Return an analysis preview; this route never executes or journals."""
    try:
        return _run_read_only_analysis(ticker)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/tradingagents/analyze/{ticker}")
def run_tradingagents(ticker: str, date: str = None) -> Dict[str, Any]:
    """Run TradingAgents multi-agent propagation."""
    from tradingagents.graph.trading_graph import TradingAgentsGraph
    from tradingagents.default_config import DEFAULT_CONFIG
    from omnitrader.core.config import config as omni_config
    import datetime
    import os

    if not date:
        date = datetime.datetime.now().strftime("%Y-%m-%d")

    try:
        # Inject API Key into environment variables so tradingagents' openai client can read it
        os.environ["OPENAI_API_KEY"] = omni_config.openai_api_key

        # Clone default config
        config_copy = DEFAULT_CONFIG.copy()
        
        # Override backend URL and LLM settings to match OmniTrader's local proxy
        config_copy["llm_provider"] = omni_config.llm_provider
        config_copy["backend_url"] = omni_config.openai_base_url
        config_copy["deep_think_llm"] = omni_config.llm_model
        config_copy["quick_think_llm"] = omni_config.llm_fast_model
        
        # Disable checkpoint to avoid DB locks during parallel web runs
        config_copy["checkpoint_enabled"] = False
        
        ta = TradingAgentsGraph(debug=True, config=config_copy)
        
        # Run propagation graph
        final_state = ta.propagate(ticker.upper(), date)
        
        # --- Native Hermes Agent Execution ---
        try:
            from omnitrader.agents.hermes import HermesAgent
            from omnitrader.core.orchestrator import orchestrator
            from omnitrader.data.hub import compute_all_indicators
            import uuid
            
            cid = str(uuid.uuid4())
            snapshot = orchestrator.data_hub.get_snapshot(ticker.upper())
            ohlcv_df = orchestrator.data_hub.get_ohlcv(ticker.upper())
            enriched_df = compute_all_indicators(ohlcv_df)
            
            indicators = {}
            for col in enriched_df.columns:
                if col not in ("open", "high", "low", "close", "volume"):
                    try:
                        indicators[col] = enriched_df[col].iloc[-1]
                    except Exception:
                        pass
                        
            specialist_insights = (
                f"[Technical Agent]\n{final_state.get('market_report', '')}\n\n"
                f"[Sentiment Agent]\n{final_state.get('sentiment_report', '')}\n\n"
                f"[Macro Agent]\n{final_state.get('news_report', '')}\n\n"
                f"[Fundamental Agent]\n{final_state.get('fundamentals_report', '')}"
            )
            
            lessons = orchestrator.trade_memory.get_lessons(limit=10)
            hermes_agent = HermesAgent(weight=1.0)
            hermes_output = hermes_agent.analyze(
                snapshot,
                indicators,
                correlation_id=cid,
                specialist_insights=specialist_insights,
                lessons=lessons
            )
            hermes_plan = hermes_output.analysis
        except Exception as e:
            import logging
            logging.error(f"Failed to run native Hermes agent: {e}")
            hermes_plan = f"Native Hermes execution failed: {e}"
        # ------------------------------------
        
        # Serialize the response state
        return {
            "ticker": ticker.upper(),
            "date": date,
            "final_trade_decision": final_state.get("final_trade_decision"),
            "market_report": final_state.get("market_report"),
            "sentiment_report": final_state.get("sentiment_report"),
            "news_report": final_state.get("news_report"),
            "fundamentals_report": final_state.get("fundamentals_report"),
            "trader_investment_plan": final_state.get("trader_investment_plan"),
            "investment_debate": final_state.get("investment_debate_state"),
            "risk_debate": final_state.get("risk_debate_state"),
            "hermes_plan": hermes_plan,
        }
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/dashboard/data")
def get_dashboard_data() -> Dict[str, Any]:
    """Get watchlist quotes, market news, and detailed portfolio positions for the dashboard."""
    watchlist_tickers = ["AAPL", "NVDA", "MSFT", "GOOGL", "TSLA"]
    
    # 1. Fetch Watchlist snapshots
    watchlist_data = []
    try:
        snapshots = orchestrator.data_hub.get_multiple(watchlist_tickers)
        for ticker, snap in snapshots.items():
            watchlist_data.append({
                "ticker": ticker,
                "price": snap.current_price,
                "prev_close": snap.prev_close,
                "change_pct": snap.day_change_pct,
                "volume": snap.volume,
                "high_52w": snap.high_52w,
                "low_52w": snap.low_52w
            })
    except Exception as e:
        print(f"Watchlist fetch failed: {e}")
        watchlist_data = []

    # 2. Fetch Market News
    news_data = []
    try:
        news_data = orchestrator.data_hub.get_news("market", max_items=8)
    except Exception as e:
        print(f"News fetch failed: {e}")
        news_data = []

    # 3. Compile portfolio stats and holdings
    portfolio_state = paper_trader.portfolio.model_dump(mode="json")
    
    # Calculate detailed holdings with current prices and PnL
    holdings = []
    for ticker, qty in portfolio_state.get("positions", {}).items():
        if qty <= 0:
            continue
        avg_cost = portfolio_state.get("cost_basis", {}).get(ticker, 0.0)
        current_price = portfolio_state.get("marks", {}).get(ticker, avg_cost)
        
        # Try to get live mark from cache or yfinance
        try:
            snap = orchestrator.data_hub.get_snapshot(ticker)
            current_price = snap.current_price
        except Exception:
            pass
            
        cost_value = qty * avg_cost
        market_value = qty * current_price
        pnl = market_value - cost_value
        pnl_pct = (pnl / cost_value * 100) if cost_value > 0 else 0.0
        allocation_pct = (market_value / portfolio_state.get("total_value", 100000.0) * 100)
        
        holdings.append({
            "ticker": ticker,
            "quantity": qty,
            "avg_cost": avg_cost,
            "current_price": current_price,
            "market_value": market_value,
            "pnl": pnl,
            "pnl_pct": pnl_pct,
            "allocation_pct": allocation_pct
        })
        
    return {
        "watchlist": watchlist_data,
        "news": news_data,
        "portfolio": portfolio_state,
        "holdings": holdings
    }


