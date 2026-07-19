
# OmniTrader (v7)

**AI-Powered Multi-Agent Trading System**

OmniTrader is a production-grade, event-driven, multi-agent trading platform that unifies the best architectures from 10 open-source trading systems (TradingAgents, Vibe-Trading, OpenAlice, Hermes Agent, NautilusTrader, AI-Trader, Kronos, QuantDinger, Paperclip, and OpenBB).

It utilizes a team of AI specialist agents (Technical, Fundamental, Sentiment, Risk) to analyze market data, debate their findings, and reach a consensus-weighted trade decision—all governed by a zero-code YAML policy engine and persisted in a self-improving trade memory journal.

## Architecture Highlights

1. **Orchestrator Layer**: Master coordinator that handles data fetching, computes indicators, and dispatches AI agents in parallel.
2. **Multi-Agent Specialists**: Dedicated agents for specific analysis domains, powered by a multi-provider LLM factory (OpenAI, Anthropic, Google, Ollama).
3. **Decision Engine**: Combines agent outputs into a single confidence-weighted trade decision with full explainability cards.
4. **Policy Engine**: YAML-driven rule management (e.g., max trades, concentration limits, VIX circuit breakers). No code changes required to add rules.
5. **Trade Memory Journal**: Hermes-style persistent learning loop that journals every decision and extracts lessons from past outcomes.
6. **Market Data Hub**: Unified data acquisition with fallback chains (yfinance, OpenBB, Alpha Vantage) and integrated RSS news.
7. **Technical Engine**: 30+ momentum, trend, volatility, and volume indicators computed once and cached.
8. **Paper Trading Engine**: Full P&L tracking, position sizing, and state persistence.
9. **Rich UI**: Beautiful terminal dashboards for trade analysis, portfolio state, and market screening.

## Project Structure

```
omnitrader/
├── __init__.py
├── __main__.py               # CLI entry point
├── main.py                   # CLI commands (analyze, screen, portfolio, etc.)
├── agents/                   # AI Specialist Agents
│   ├── base_agent.py
│   ├── technical.py
│   ├── fundamental.py
│   ├── sentiment.py
│   └── risk.py
├── core/                     # Core Subsystem
│   ├── config.py             # Env-var and YAML configuration loader
│   ├── exceptions.py         # Domain-specific error hierarchy
│   ├── logging.py            # Structured JSON & colored terminal logger
│   ├── orchestrator.py       # Master pipeline coordinator
│   └── types.py              # Shared enums and type aliases
├── data/                     # Data Acquisition Layer
│   └── market_data.py        # Market data hub (yfinance + caching)
├── decision/                 # Decision Engine
│   └── engine.py             # Confidence-weighted voting system
├── execution/                # Execution Layer
│   └── paper_trader.py       # Simulated execution and P&L tracking
├── indicators/               # Technical Indicators
│   └── technical.py          # 30+ momentum, trend, volatility, volume factors
├── memory/                   # Learning and Persistence
│   └── trade_memory.py       # Hermes-style trade journal
├── policy/                   # Risk and Policy Engine
│   ├── engine.py             # YAML rule evaluator
│   └── policies/             # Zero-code rule definitions
│       └── policies.yaml
├── schemas/                  # Data Contracts
│   └── models.py             # Pydantic structured output models
├── ui/                       # Terminal Interface
│   └── dashboard.py          # Rich-powered dashboards and trade cards
└── requirements.txt          # Python dependencies
```

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Environment

OmniTrader uses a fallback chain for LLM providers. Export the API key for the provider you wish to use:

```bash
# Set your preferred LLM provider (OpenAI, Anthropic, Google)
export OMNITRADER_OPENAI_API_KEY="sk-..."
# or OMNITRADER_ANTHROPIC_API_KEY="sk-ant-..."
# or OMNITRADER_GOOGLE_API_KEY="AIza..."

# Optional: Override default settings
export OMNITRADER_EXECUTION_MODE="PAPER"
export OMNITRADER_DAILY_BUDGET="10.0"
export OMNITRADER_LOG_LEVEL="INFO"
```

### 3. Run the CLI

OmniTrader features a "one-command" CLI philosophy.

**Analyze a single ticker:**
Runs the full multi-agent pipeline (Data → Indicators → Agents → Decision → Policy) and prints a trade card.
```bash
python -m omnitrader analyze AAPL
```

**Screen a watchlist:**
Analyzes multiple tickers in sequence.
```bash
python -m omnitrader screen AAPL MSFT TSLA NVDA
```

**View your portfolio:**
Displays current cash, positions, realized P&L, and win rate.
```bash
python -m omnitrader portfolio
```

**View active policy rules:**
Displays the rules loaded from `policy/policies/policies.yaml`.
```bash
python -m omnitrader policy
```

**View the trade journal:**
Displays the history of agent decisions and extracted lessons.
```bash
python -m omnitrader journal
```

**View active configuration:**
```bash
python -m omnitrader config
```

## Policy Engine (Zero-Code Rules)

You can manage trading constraints without modifying any Python code. Simply edit `omnitrader/policy/policies/policies.yaml`. 

Example rule:
```yaml
  - name: "VIX Circuit Breaker"
    type: vix_limit
    threshold: 35
    enabled: true
    description: "Pause new positions when VIX exceeds 35"
```
The Policy Engine evaluates these rules against every trade decision. If a rule fails, the trade is rejected, protecting the portfolio.

## Modifying Agents

To tweak an agent's behavior, edit its prompt in `omnitrader/agents/<specialist>.py`. 
Each agent receives a highly customized `build_prompt()` combining real-time market data, technical indicators, and portfolio state.

## Model Context Protocol (MCP) Server

OmniTrader includes a first-class Model Context Protocol (MCP) integration (`omnitrader/api/mcp.py`), inspired by **QuantDinger**. This allows you to expose OmniTrader's active portfolio, trade journal, risk rules, and multi-agent pipeline as tools that any MCP-compliant AI assistant (like Cursor or Claude Desktop) can invoke.

### Registering the MCP Server

Add the following configuration to your AI editor's MCP settings (e.g. `.cursor/mcp.json` or your global Claude Desktop config):

```json
{
  "mcpServers": {
    "omnitrader": {
      "command": "/Library/Frameworks/Python.framework/Versions/3.10/bin/python3",
      "args": ["-m", "omnitrader.api.mcp"],
      "env": {
        "OMNITRADER_API_URL": "http://localhost:8000"
      }
    }
  }
}
```

*Note: The OmniTrader FastAPI backend must be running (`http://localhost:8000`) for the MCP server to communicate with it.*

