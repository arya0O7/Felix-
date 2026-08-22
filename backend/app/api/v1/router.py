"""API v1 router aggregation.

All versioned endpoints are registered here. As the API grows, additional
routers are added as sub-routers with appropriate prefixes and tags.

Architectural decision: We use URL versioning (/api/v1/) to allow
simultaneous support of multiple API versions during client migrations.
Each version has its own router to keep schemas and logic isolated.
"""

from fastapi import APIRouter, Depends

from app.api.v1.endpoints.agents import router as agents_router
from app.api.v1.endpoints.ai import router as ai_router
from app.api.v1.endpoints.audit import router as audit_router
from app.api.v1.endpoints.backtest import router as backtest_router
from app.api.v1.endpoints.broker import router as broker_router
from app.api.v1.endpoints.copilot import router as copilot_router
from app.api.v1.endpoints.decisions import (
    router as decisions_router,
)
from app.api.v1.endpoints.digital_twin import router as digital_twin_router
from app.api.v1.endpoints.evidence import (
    router as evidence_router,
)
from app.api.v1.endpoints.execution import router as execution_router
from app.api.v1.endpoints.knowledge_graph import router as knowledge_graph_router
from app.api.v1.endpoints.market_context import (
    router as market_context_router,
)
from app.api.v1.endpoints.market_data import router as market_data_router
from app.api.v1.endpoints.market_intelligence import (
    router as market_intelligence_router,
)
from app.api.v1.endpoints.market_realtime import (
    router as market_realtime_router,
)
from app.api.v1.endpoints.market_structure import (
    router as market_structure_router,
)
from app.api.v1.endpoints.mission_control import router as mission_control_router
from app.api.v1.endpoints.omnitrader import router as omnitrader_router
from app.api.v1.endpoints.paper import router as paper_router
from app.api.v1.endpoints.replay import router as replay_router
from app.api.v1.endpoints.research import router as research_router
from app.api.v1.endpoints.research_lab import router as research_lab_router
from app.api.v1.endpoints.risk import router as risk_router
from app.api.v1.endpoints.scenarios import router as scenarios_router
from app.api.v1.endpoints.smart_money import router as smart_money_router
from app.api.v1.endpoints.strategies import router as strategies_router
from app.api.v1.endpoints.workflows import router as workflows_router
from app.core.security import get_current_principal

api_v1_router = APIRouter(dependencies=[Depends(get_current_principal)])

api_v1_router.include_router(market_data_router, prefix="/market-data", tags=["Market Data"])
api_v1_router.include_router(market_realtime_router, prefix="/market-realtime", tags=["Market Realtime Data"])
api_v1_router.include_router(backtest_router, prefix="/backtest", tags=["Pine Script Backtesting Engine"])
api_v1_router.include_router(
    market_structure_router, prefix="/market-structure", tags=["Market Structure"]
)
api_v1_router.include_router(smart_money_router, prefix="/smart-money", tags=["Smart Money"])
api_v1_router.include_router(market_context_router, prefix="/market-context", tags=["Market Context"])
api_v1_router.include_router(evidence_router, prefix="/evidence", tags=["Evidence"])
api_v1_router.include_router(scenarios_router, prefix="/scenarios", tags=["Scenarios"])
api_v1_router.include_router(decisions_router, prefix="/decisions", tags=["Decisions"])
api_v1_router.include_router(risk_router, prefix="/risk", tags=["Risk Committee"])
api_v1_router.include_router(replay_router, prefix="/replay", tags=["Simulation & Replay"])
api_v1_router.include_router(strategies_router, prefix="/strategies", tags=["Strategy Engine"])
api_v1_router.include_router(digital_twin_router, prefix="/digital-twin", tags=["Digital Twin Engine"])
api_v1_router.include_router(audit_router, prefix="/audit", tags=["Explainability & Audit Engine"])
api_v1_router.include_router(paper_router, prefix="/paper", tags=["Paper Trading Engine & Feature Flags"])
api_v1_router.include_router(execution_router, prefix="/execution", tags=["MT5 Execution Engine"])
api_v1_router.include_router(mission_control_router, prefix="/system", tags=["Mission Control & Operations Platform"])
api_v1_router.include_router(research_router, prefix="/research", tags=["AI Research & Continuous Improvement Platform"])
api_v1_router.include_router(knowledge_graph_router, prefix="/graph", tags=["Knowledge Graph"])
api_v1_router.include_router(market_intelligence_router, prefix="/intelligence", tags=["Market Intelligence"])
api_v1_router.include_router(broker_router, prefix="/broker", tags=["XM MT5 Broker"])
api_v1_router.include_router(copilot_router, prefix="/copilot", tags=["Hermes AI Copilot"])
api_v1_router.include_router(ai_router, prefix="/ai", tags=["AI Platform"])
api_v1_router.include_router(agents_router, prefix="/agents", tags=["Multi-Agent Intelligence"])
api_v1_router.include_router(workflows_router, prefix="/workflows", tags=["Automation & Workflow Engine"])
api_v1_router.include_router(research_lab_router, prefix="/research-lab", tags=["Quant Research Laboratory"])
api_v1_router.include_router(omnitrader_router, prefix="/omnitrader", tags=["OmniTrader Bridge"])
