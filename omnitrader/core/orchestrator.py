"""
OmniTrader Orchestrator — Master coordinator for the analysis pipeline.

Decides which agents to run, manages parallel execution,
handles retries, and feeds results to the decision engine.
"""

from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any, Dict, List, Optional

from omnitrader.agents.base_agent import BaseAgent
from omnitrader.agents.fundamental import FundamentalAgent
from omnitrader.agents.risk import RiskAgent
from omnitrader.agents.sentiment import SentimentAgent
from omnitrader.agents.technical import TechnicalAgent
from omnitrader.agents.macro import MacroAgent
from omnitrader.agents.bull import BullAgent
from omnitrader.agents.bear import BearAgent
from omnitrader.agents.hermes import HermesAgent
from omnitrader.agents.plugins.options_agent import OptionsAgent
from omnitrader.agents.plugins.crypto_agent import CryptoAgent
from omnitrader.agents.plugins.volatility_agent import VolatilityAgent
from omnitrader.memory.trade_memory import TradeMemory
from omnitrader.core.config import config
from omnitrader.core.logging import create_correlation_id, get_logger
from omnitrader.data.market_data import MarketDataHub
from omnitrader.decision.engine import DecisionEngine
from omnitrader.indicators.technical import compute_all_indicators
from omnitrader.policy.engine import PolicyEngine
from omnitrader.schemas.models import (
    AgentOutput,
    MarketSnapshot,
    PolicyResult,
    PortfolioState,
    TradeDecision,
)

log = get_logger(__name__, component="orchestrator")


# ---------------------------------------------------------------------------
# Agent Registry
# ---------------------------------------------------------------------------

_AGENT_MAP = {
    "technical": TechnicalAgent,
    "fundamental": FundamentalAgent,
    "sentiment": SentimentAgent,
    "macro": MacroAgent,
    "risk": RiskAgent,
    "bull_researcher": BullAgent,
    "bear_researcher": BearAgent,
    "hermes": HermesAgent,
    "options": OptionsAgent,
    "crypto": CryptoAgent,
    "volatility": VolatilityAgent,
}


class Orchestrator:
    """
    Master coordinator that:
      1. Fetches market data
      2. Computes indicators
      3. Dispatches agents (parallel when possible)
      4. Runs the decision engine
      5. Evaluates policy rules
      6. Returns final approved/rejected decision
    """

    def __init__(
        self,
        portfolio: Optional[PortfolioState] = None,
        policy_path: Optional[str] = None,
    ):
        self.data_hub = MarketDataHub()
        self.decision_engine = DecisionEngine(min_confidence=config.min_confidence)
        self.policy_engine = PolicyEngine(policy_path=policy_path)
        self.portfolio = portfolio or PortfolioState(cash=config.initial_capital)
        self.trade_memory = TradeMemory()
        self._agents: Dict[str, BaseAgent] = {}
        self._init_agents()

        # Phase 4: Regime controller, vector memory, model router
        from omnitrader.regime.controller import RegimeController
        from omnitrader.memory.vector_store import VectorMemory
        from omnitrader.models.model_router import ModelRouter
        self.regime_controller = RegimeController()
        self.vector_memory = VectorMemory()
        self.model_router = ModelRouter()

    def _init_agents(self) -> None:
        """Initialize enabled agents from config."""
        for agent_name in config.enabled_agents:
            agent_cls = _AGENT_MAP.get(agent_name)
            if agent_cls:
                self._agents[agent_name] = agent_cls()
                log.info(f"Registered agent: {agent_name}")
            else:
                log.warning(f"Unknown agent: {agent_name}, skipping")

    def analyze(
        self,
        ticker: str,
        correlation_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Run the full analysis pipeline for a single ticker.

        Returns a dict with:
          - snapshot: MarketSnapshot
          - indicators: enriched DataFrame
          - agent_outputs: list of AgentOutput
          - decision: TradeDecision
          - policy_result: PolicyResult
        """
        cid = correlation_id or create_correlation_id()
        start_time = time.time()

        log.info(f"Starting analysis pipeline for {ticker}", extra={
            "ticker": ticker, "correlation_id": cid,
        })

        # Step 1: Fetch market data
        snapshot = self.data_hub.get_snapshot(ticker)
        news = self.data_hub.get_news(ticker)

        # Step 2: Compute indicators
        ohlcv_df = self.data_hub.get_ohlcv(ticker)
        enriched_df = compute_all_indicators(ohlcv_df)

        # Extract latest indicator values as dict for agents
        indicators = {}
        for col in enriched_df.columns:
            if col not in ("open", "high", "low", "close", "volume"):
                try:
                    indicators[col] = enriched_df[col].iloc[-1]
                except (IndexError, KeyError):
                    pass

        # Step 3: Fetch fundamentals info
        fundamentals = {}
        try:
            import yfinance as yf
            fundamentals = yf.Ticker(ticker).info or {}
        except Exception:
            pass

        # Step 4: Run standard specialist agents (parallel)
        specialist_names = [name for name in self._agents.keys() if name not in ("hermes", "bull_researcher", "bear_researcher")]
        specialists_to_run = {name: self._agents[name] for name in specialist_names}
        agent_outputs = self._run_agents(
            specialists_to_run, snapshot, indicators, news, fundamentals, cid
        )

        # Step 4.2: Run Hermes Planner Agent (Project Head)
        hermes_plan = "No Hermes strategic plan available."
        if "hermes" in self._agents:
            log.info("Running Hermes Planner Agent (Project Head)...")
            specialist_insights = "\n\n".join([
                f"[{out.agent_role.value} Agent] Direction: {out.direction.value}, Confidence: {out.confidence}\nAnalysis: {out.analysis}"
                for out in agent_outputs
            ])
            lessons = self.trade_memory.get_lessons(limit=10)
            hermes_agent = self._agents["hermes"]
            hermes_output = hermes_agent.analyze(
                snapshot,
                indicators,
                correlation_id=cid,
                specialist_insights=specialist_insights,
                lessons=lessons
            )
            # Append Hermes planner output to agent_outputs so it participates in decision synthesis
            agent_outputs.append(hermes_output)
            hermes_plan = hermes_output.analysis

        # Step 4.5: Run Bull vs Bear Debate Loop (TauricResearch/TradingAgents pattern)
        debate_history = []
        if config.max_debate_rounds > 0:
            log.info(f"Starting Bull/Bear debate loop ({config.max_debate_rounds} rounds) evaluating the Hermes plan")
            bull_agent = BullAgent()
            bear_agent = BearAgent()

            # Compile updated insights including Hermes plan
            specialist_insights = "\n\n".join([
                f"[{out.agent_role.value} Agent] Direction: {out.direction.value}, Confidence: {out.confidence}\nAnalysis: {out.analysis}"
                for out in agent_outputs
            ])

            last_bull_argument = "No bull argument yet."
            last_bear_argument = "No bear argument yet."

            for round_idx in range(1, config.max_debate_rounds + 1):
                log.info(f"Debate round {round_idx}/{config.max_debate_rounds}")
                
                # Format history for prompt
                history_str = "\n".join([f"{item['role']}: {item['content']}" for item in debate_history])

                # Bull Analyst turn
                bull_out = bull_agent.analyze(
                    snapshot,
                    indicators,
                    correlation_id=cid,
                    specialist_insights=specialist_insights,
                    hermes_plan=hermes_plan,
                    debate_history=history_str,
                    last_bear_argument=last_bear_argument
                )
                last_bull_argument = bull_out.analysis
                debate_history.append({"role": "Bull Analyst", "content": last_bull_argument})

                # Bear Analyst turn
                bear_out = bear_agent.analyze(
                    snapshot,
                    indicators,
                    correlation_id=cid,
                    specialist_insights=specialist_insights,
                    hermes_plan=hermes_plan,
                    debate_history=history_str + f"\nBull Analyst: {last_bull_argument}",
                    last_bull_argument=last_bull_argument
                )
                last_bear_argument = bear_out.analysis
                debate_history.append({"role": "Bear Analyst", "content": last_bear_argument})

        # Step 5: Decision engine (receives debate transcript as additional context)
        decision = self.decision_engine.decide(agent_outputs, snapshot, cid, debate_history=debate_history)

        # Step 6: Policy check
        policy_ctx = {
            "trades_today": self.portfolio.trade_count,
            "portfolio_value": self.portfolio.total_value,
            "position_value": self.portfolio.positions.get(ticker, 0) * snapshot.current_price,
        }
        policy_result = self.policy_engine.evaluate(decision, policy_ctx)

        duration_ms = int((time.time() - start_time) * 1000)
        log.info(
            f"Pipeline complete for {ticker} in {duration_ms}ms — "
            f"{decision.direction.value} @ {decision.confidence:.2f} "
            f"[{policy_result.decision.value}]",
            extra={
                "ticker": ticker,
                "duration_ms": duration_ms,
                "correlation_id": cid,
            },
        )

        return {
            "snapshot": snapshot,
            "indicators": indicators,
            "enriched_df": enriched_df,
            "agent_outputs": agent_outputs,
            "debate_history": debate_history,
            "decision": decision,
            "policy_result": policy_result,
            "news": news,
            "duration_ms": duration_ms,
        }

    def _run_agents(
        self,
        agents_dict: Dict[str, BaseAgent],
        snapshot: MarketSnapshot,
        indicators: Dict[str, Any],
        news: List,
        fundamentals: Dict,
        correlation_id: str,
    ) -> List[AgentOutput]:
        """Dispatch agents — parallel execution with thread pool."""
        outputs: List[AgentOutput] = []

        def _run_single(name: str, agent: BaseAgent) -> AgentOutput:
            kwargs = {}
            if name == "sentiment":
                kwargs["news"] = news
            if name == "fundamental":
                kwargs["fundamentals"] = fundamentals
            if name == "macro":
                kwargs["fundamentals"] = fundamentals
                # Pass macro indicators if available
                macro_indicators = {}
                for key in ["vix", "dxy", "yield_10y_2y", "fed_funds_rate",
                            "cpi_yoy", "unemployment_rate"]:
                    if key in indicators:
                        macro_indicators[key] = indicators[key]
                kwargs["macro_indicators"] = macro_indicators
            if name == "risk":
                kwargs["portfolio"] = self.portfolio

            output = agent.analyze(snapshot, indicators, correlation_id=correlation_id, **kwargs)
            output.metadata["weight"] = agent.weight
            return output

        if not agents_dict:
            return []

        # Run agents in parallel
        with ThreadPoolExecutor(max_workers=len(agents_dict)) as executor:
            futures = {
                executor.submit(_run_single, name, agent): name
                for name, agent in agents_dict.items()
            }
            for future in as_completed(futures):
                name = futures[future]
                try:
                    result = future.result(timeout=config.llm_timeout_seconds)
                    outputs.append(result)
                except Exception as e:
                    log.error(f"Agent {name} failed: {e}", extra={"agent": name})

        return outputs

    def screen(
        self,
        tickers: Optional[List[str]] = None,
    ) -> List[Dict[str, Any]]:
        """Run analysis on multiple tickers (watchlist screening)."""
        tickers = tickers or config.default_watchlist
        results = []
        for ticker in tickers:
            try:
                result = self.analyze(ticker)
                results.append(result)
            except Exception as e:
                log.error(f"Failed to analyze {ticker}: {e}")
        return results
