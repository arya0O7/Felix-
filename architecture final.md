# OmniTrader — Production Architecture (v7)
### Canonical modular architecture | Safe paper trading first | Controlled live rollout

---

## 0. Master Flow (Canonical)

```mermaid
flowchart TD
    U["👤 Users"]

    subgraph INTERFACES["🚪 Interfaces"]
        CLI2["CLI"]
        DASH2["Dashboard"]
        API2["🌐 FastAPI\nREST · WebSocket"]
        MCP2["🧩 MCP Server"]
    end

    SCHED["⏱️ Scheduler\nAPScheduler + durable job store\nMorning scans · Reports"]
    ORCH["🧠 Orchestrator"]
    EB["📨 Event Bus\nRedis Streams + outbox"]
    CAL["📅 Market Calendar\nHolidays · FOMC · CPI · Earnings"]

    subgraph DATA_SIGNAL["📡 Data → Signal Pipeline"]
        DL["Data Layer\nOpenBB · FRED · Reddit"]
        FS["🗄️ Feature Store"]
        INDIC["📏 Indicators\nRSI · MACD · 30+"]
        SIG["🔀 Signal Layer\nGenerated signals\nreused by all strategies"]
        STRAT["📚 Strategy Plugins\nMomentum · Breakout · Pairs"]
    end

    AR["🗂️ Agent Registry"]
    AI["🤖 AI Agents (6 specialists)"]
    VMEM["🧬 Advisory Vector Memory\npgvector production · Chroma dev\nNever an execution or policy authority"]
    FM["🔮 Forecast Models\nKronos · Hermes · Router"]

    subgraph RISK_BLOCK["⚠️ Risk & Decision"]
        SBOX["🧪 Market Validation\nPoint-in-time checks only"]
        RS["Risk Simulation\nMonte Carlo · Stress"]
        PO["Portfolio Optimizer"]
        DE["⚡ Decision Engine\n+ Explainability"]
        PE["🛂 Policy Engine\nApprove · Reject · Modify · Defer"]
    end

    EE["🚀 Execution Engine\nIdempotent order lifecycle\nReconciliation + kill switches"]
    BRK["🏦 Brokers\nMT5 · IB · Alpaca"]

    subgraph ML_BLOCK["🧠 ML Pipeline"]
        TRAIN["Training Pipeline"]
        MREG["Model Registry\nVersioned models"]
        INFER["Inference Pipeline"]
    end

    VREG["📂 Version Registry\nPrompts · Strategies\nModels · Config"]
    TRACE["🔍 Distributed Tracing\nOpenTelemetry"]
    MON["📊 Monitoring\nPrometheus · Grafana"]
    REPO["🗄️ Repository Layer\nPydantic schemas\nPostgreSQL + pgvector prod · SQLite dev"]
    JRN["📓 Journal + Learning Loop"]
    DELIV["📬 Delivery\nTelegram · Discord · WhatsApp"]
    RESEARCH["🔬 Research Module\nSignal lab · Factor discovery\nA/B testing"]

    U --> INTERFACES
    SCHED --> ORCH
    INTERFACES --> ORCH
    ORCH --> EB
    CAL --> PE
    CAL --> EB
    EB --> DL --> FS --> INDIC --> SIG --> STRAT
    STRAT --> AR --> AI
    AI --> VMEM
    AI --> FM
    FM --> SBOX --> RS --> PO --> DE --> PE
    PE -->|APPROVED| EE --> BRK
    PE -->|REJECTED| JRN
    PE -->|MODIFIED| EE
    PE -->|DEFERRED| ORCH
    EE --> TRACE --> MON
    EE --> REPO
    TRAIN --> MREG --> INFER --> FM
    DE --> JRN --> DELIV
    JRN -.->|redacted, validated learning data| VMEM
    REPO --> AI & EE & JRN
    VREG --> FM & STRAT
    RESEARCH -.->|discoveries| INDIC
```

---

---

## 🆕 Additions from Round 3 (11 New Modules)

---

### A1. Market Calendar Service

```mermaid
flowchart LR
    subgraph CAL_SRC["📅 Calendar Data Sources"]
        direction TB
        CS1["NYSE / NASDAQ\nHolidays + Half-days"]
        CS2["Federal Reserve\nFOMC dates"]
        CS3["BLS / BEA\nCPI · PPI · PCE · NFP"]
        CS4["Earnings Whispers\nEarnings calendar"]
        CS5["CBOE\nOptions expiration dates"]
        CS6["Custom user events\nPersonal blackout dates"]
    end

        subgraph CAL_ENGINE["📅 Market Calendar Service"]
        QUERY["Query API\nis_market_open(dt)\nis_half_day(dt)\nnext_event(ticker)\nevents_today()\nblackout_window(event, minutes)"]

        subgraph EVENT_TYPES["Event Types Tracked"]
            direction LR
            E_HOL["🌄 Market Holiday\nFull close"]
            E_HALF["⏰ Half Day\nExchange-local early close"]
            E_EARN["📈 Earnings\nPre/Post market"]
            E_FOMC["🏦 FOMC Decision\n14:00 ET"]
            E_CPI["📊 CPI Release\n08:30 ET"]
            E_NFP["💼 NFP Report\n08:30 ET 1st Friday"]
            E_OPEX["📅 OpEx\nMonthly options expiry"]
            E_QUAD["📅 Quad Witching\nQuarterly expiry"]
        end

            BLACKOUT["Blackout Window Calculator\nAll timestamps timezone-aware\nCPI: block 2h before\nFOMC: block 1h before + 30min after\nEarnings: block 24h before\nOpEx: reduce size 50%"]
    end

    subgraph CONSUMERS["Who Uses the Calendar"]
        POLICY_E["🛂 Policy Engine\nEvent-based rules"]
        ORCH_E["🧠 Orchestrator\nSchedule scan windows"]
        SCHED_E["⏱️ Scheduler\nTrigger morning scans"]
        AGENT_E["Macro Agent\nFOMC stance analysis"]
    end

    CAL_SRC --> CAL_ENGINE
    CAL_ENGINE --> CONSUMERS
```

---

### A2. Semantic Vector Memory

Vector memory is advisory context only. It cannot approve, size, modify, or execute an order. Retrieved content is treated as untrusted data, filtered by tenant/account and timestamp, redacted before embedding, and excluded from executable policy context.

```mermaid
flowchart TD
    subgraph OLD_MEM["❌ Before: JSON-only Memory"]
        J1["decisions.json"]
        J2["Linear scan to find similar setups"]
        J3["Exact keyword match only"]
        J4["Slow with >1000 entries"]
    end

    subgraph NEW_MEM["✅ After: Vector Memory (Semantic Retrieval)"]

        subgraph EMBED["Embedding Layer"]
            E1["Each memory entry embedded:\nsetup context + agent reports\n+ regime + outcome"]
            E2["Embedding model:\nOpenAI text-embedding-3-small\nor local all-MiniLM-L6-v2\nVersion and redact before storage"]
        end

        subgraph VDB["Vector Database Options"]
            direction LR
            PG["pgvector\n(recommended production)\nPostgreSQL + vectors\nOne source of truth"]
            CH["Chroma\nDev/test only\nZero setup"]
            QD["Qdrant\nOptional future scale-out\nSeparate operational store"]
            FA["FAISS\nOffline experiments only\nNot authoritative"]
        end

        subgraph RETRIEVAL["Semantic Retrieval"]
            QUERY_V["Query: 'RSI oversold + positive earnings + bull regime'"]
            SEARCH["ANN search\nTop-K most similar setups"]
            RESULT["Results ranked by\nsimilarity + recency + outcome"]
            INJECT["Inject into Hermes prompt:\n'Found 5 similar past setups:\n3 won avg +4.1%, 2 lost avg -1.8%'"]
        end
    end

    OLD_MEM -.->|"replaced by"| NEW_MEM
    EMBED --> VDB
    VDB --> RETRIEVAL
```

---

### A3. Version Registry — Version Everything

```mermaid
flowchart LR
    subgraph VR["📂 Version Registry"]

        subgraph VERSIONED["What gets versioned"]
            VP["Prompts\nprompt_v1.2.3.yaml\nHash + changelog"]
            VS["Strategies\nmomentum_v2.1.0.py\nParam snapshot"]
            VM2["Models\nkronos_v3.pt\nKronos · Hermes"]
            VI["Indicators\nrsi_14_v1 vs rsi_21_v2"]
            VC["Config\nconfig_prod_v4.yaml"]
            VR2["Risk Rules\npolicies_v2.1.yaml"]
        end

        subgraph OPS["Version Operations"]
            BUMP["bump_version(component, type)\ntype: major | minor | patch"]
            COMPARE["compare(v1, v2)\nPerformance diff"]
            ROLLBACK["rollback(component, version)\nInstant restore"]
            PROMOTE["promote(version, env)\nstaging → production"]
        end

        subgraph BENEFITS["Why this matters"]
            B1["A/B test prompts:\nprompt_v1 vs prompt_v2"]
            B2["Rollback bad strategy\nin seconds"]
            B3["Trace exactly which model\nproduced which trade"]
            B4["Audit compliance:\nwhat config was live when"]
        end
    end
```

---

### A4. Market Validation and Historical Replay

```mermaid
flowchart TD
    SIG_IN["⚡ Signal: BUY AAPL · 40 shares"]

    subgraph VALIDATE["🧪 Point-in-Time Market Validation"]
        SNAP["Freeze decision snapshot\nOnly data available at decision time"]
        FRESH["Check data freshness\nprice · spread · volume · news"]
        LIQ["Validate liquidity\nspread, depth, participation limit"]
        STALE["Reject or defer\nif required data is stale/missing"]
        PASS["✅ Validation passed\nContinue to risk and policy gates"]
    end

    subgraph REPLAY["🕰️ Historical Replay (offline only)"]
        HIST["Replay an event using\npoint-in-time historical data"]
        COSTS["Apply historical spread,\nslippage, fees, latency, impact"]
        LEAK["Leakage checks\nNo future bars, labels, or revisions"]
        BACKTEST["Produce backtest result\nNever authorize a live order"]
    end

    SIG_IN --> SNAP --> FRESH --> LIQ --> PASS
    FRESH --> STALE
    LIQ --> STALE
    HIST --> COSTS --> LEAK --> BACKTEST
```

The live and paper paths must never inspect future prices, future volume, future news, or the eventual low/high of the current session. Historical replay is an offline evaluation tool only. It does not transition automatically from paper trading to live trading.

---

### A5. Separated Signal Layer

```mermaid
flowchart TD
    subgraph BEFORE["❌ Before: Tightly Coupled"]
        B_STRAT["Strategy"]
        B_COMP["Computes its own indicators"]
        B_SIG["Generates its own signals"]
        B_DEC["Sends to Decision"]
        B_STRAT --> B_COMP --> B_SIG --> B_DEC
        B_NOTE["Problem: RSI recomputed\nby every strategy independently"]
    end

    subgraph AFTER["✅ After: Separated Signal Layer"]
        RAW["Raw OHLCV\nfrom Feature Store"]

        subgraph INDICATORS["📏 Indicator Layer\n(computed ONCE, shared)"]
            I_RSI["RSI(14) RSI(21)"]
            I_MACD["MACD(12,26,9)"]
            I_BB["Bollinger(20,2)"]
            I_ATR["ATR(14)"]
            I_VOL["Volume profile"]
            I_MORE["...30+ more"]
        end

        subgraph SIGNAL_LAYER["🔀 Signal Layer\n(derived from indicators)"]
            S1["RSI_oversold = RSI < 30"]
            S2["MACD_bullish_cross"]
            S3["BB_squeeze"]
            S4["Volume_spike > 2x"]
            S5["Golden_cross_200MA"]
            S6["...N signals"]
        end

        subgraph STRAT_LAYER["📚 Strategy Layer\n(consumes signals, not indicators)"]
            ST1["Momentum Strategy\nuses: RSI_oversold + MACD_bullish + Volume_spike"]
            ST2["Breakout Strategy\nuses: BB_squeeze + Volume_spike"]
            ST3["Mean Reversion Strategy\nuses: RSI_oversold + BB lower band"]
            ST4["Future Strategy\nuses: same signals, no recompute"]
        end

        DE_BOX["⚡ Decision Engine"]

        RAW --> INDICATORS
        INDICATORS --> SIGNAL_LAYER
        SIGNAL_LAYER --> ST1 & ST2 & ST3 & ST4
        ST1 & ST2 & ST3 & ST4 --> DE_BOX
    end
```

---

### A6. Research Module

```mermaid
flowchart LR
    subgraph RESEARCH["🔬 Research Module\n(Isolated from production)"]

        subgraph LABS["Research Notebooks / Scripts"]
            FL["feature_testing.py\nTest if a new indicator\nhas predictive power"]
            FD["factor_discovery.py\nSearch for new alpha factors\nin historical data"]
            SL["signal_lab.py\nInteractive signal builder\nBacktest any combination"]
            WF["walk_forward.py\nRobustness testing\nRolling windows"]
            AB["ab_testing.py\nCompare strategy A vs B\non same data"]
            HM["hypothesis_manager.py\nTrack research hypotheses\nLog results + conclusions"]
        end

        subgraph RESEARCH_FLOW["Research → Production Flow"]
            HYPO["New hypothesis\n'Does Reddit volume spike\npredict next-day returns?'"]
            BACKTEST_R["Backtest in isolation\nNever touches live data"]
            VALIDATE["Walk-forward validation\nOut-of-sample check"]
            APPROVE_R["Research team approves"]
            PROMOTE_R["Promote to production\nvia Version Registry"]
        end
    end

    HYPO --> BACKTEST_R --> VALIDATE --> APPROVE_R --> PROMOTE_R
    PROMOTE_R -.->|"new signal/indicator"| PROD_IND["📏 Production Indicators"]
```

---

### A7. API Layer (FastAPI)

```mermaid
flowchart TD
    subgraph API["🌐 OmniTrader API Layer (FastAPI)"]

        subgraph REST["REST Endpoints"]
            direction LR
            R1["GET  /health"]
            R2["POST /analyze/{ticker}"]
            R3["GET  /signal/{ticker}"]
            R4["GET  /portfolio"]
            R5["POST /orders\nIdempotency-Key required"]
            R6["GET  /performance"]
            R7["GET  /screener"]
            R8["POST /backtest"]
            R9["GET  /policies"]
            R10["GET  /memory/similar"]
            R11["GET  /calendar/events"]
            R12["GET  /versions"]
            R13["GET  /health/ready"]
        end

        subgraph WS["WebSocket Channels"]
            WS1["ws://host/stream/prices\nLive price feed"]
            WS2["ws://host/stream/signals\nReal-time signals"]
            WS3["ws://host/stream/portfolio\nLive P&L"]
            WS4["ws://host/stream/alerts\nPush notifications"]
        end

        subgraph AUTH["Security"]
            JWT["OIDC/OAuth2 + short-lived tokens\nMFA for live scope"]
            RATE["Rate limiting\n100 req/min default"]
            SCOPE["Scopes:\nread · paper_trade · live_trade · admin"]
        end

        SCHEMA["Pydantic schemas\nRequest + Response types\nOpenAPI docs in non-production only"]
    end

    subgraph CLIENTS["Clients"]
        direction LR
        WEB_UI["React Web UI"]
        MOBILE["Mobile App"]
        N8N["n8n Automation"]
        MCP_C["Approved MCP clients\nvia scoped tools"]
        CLI_C["CLI"]
    end

    CLIENTS --> API
    API --> OMNI_CORE["🧠 OmniTrader Core"]
```

---

### A8. Scheduler

```mermaid
flowchart TD
    subgraph SCHED_SYS["⏱️ Scheduler (APScheduler)"]

        subgraph DAILY["Daily Jobs"]
            D1["06:00 — Cache refresh\nPre-fetch all watchlist data"]
            D2["07:00 — Morning scan\nRun screener on 500 tickers"]
            D3["09:25 — Pre-market brief\nDeliver signal summary"]
            D4["16:30 — EOD report\nPortfolio snapshot + P&L"]
            D5["20:00 — Outcome scoring\nScore yesterday's predictions"]
            D6["23:00 — Memory update\nExtract patterns from today"]
        end

        subgraph WEEKLY["Weekly Jobs"]
            W1["Sunday 08:00 — Eval report\nBenchmark all strategies"]
            W2["Sunday 09:00 — Agent calibration\nRecalibrate confidence weights"]
            W3["Monday 06:30 — Watchlist review\nAdd/remove tickers"]
        end

        subgraph MONTHLY["Monthly Jobs"]
            M1["1st of month — Walk-forward test\nRe-validate all strategies"]
            M2["1st of month — Model retraining\nKronos fine-tune if needed"]
            M3["1st of month — API key rotation\nSecurity: rotate credentials"]
        end

        subgraph HEALTH_JOBS["Health Jobs"]
            H1["Every 5min — API health check\nPing all data sources"]
            H2["Every 1h — Portfolio sync\nReconcile with broker"]
        end
    end
```

---

### A9. Distributed Tracing (Observability)

```mermaid
flowchart LR
    subgraph TRACE_SYS["🔍 Distributed Tracing (OpenTelemetry)"]

        subgraph SPANS["Trace Spans — One per Request"]
            SP1["Span: request_received\nlatency: 0ms"]
            SP2["Span: orchestrator.plan\nlatency: 12ms\nagents_selected: ['tech','fund','sent']"]
            SP3["Span: data.fetch\nlatency: 340ms\nsources: openbb,fred"]
            SP4["Span: agent.technical\nlatency: 1,200ms\nmodel: gpt-4o-mini\ntokens: 842"]
            SP5["Span: agent.fundamental\nlatency: 2,100ms\nmodel: gpt-4o-mini\ntokens: 1,203"]
            SP6["Span: kronos.forecast\nlatency: 890ms"]
            SP7["Span: decision.engine\nlatency: 45ms\nconfidence: 77.7%"]
            SP8["Span: policy.evaluate\nlatency: 8ms\nresult: APPROVED"]
            SP9["Span: execution.place_order\nlatency: 210ms\nbroker: alpaca"]
        end

        subgraph METRICS["What You Can See"]
            M_LAT["End-to-end latency\nper ticker per run"]
            M_SLOW["Slowest agent\n'Fundamental was bottleneck'"]
            M_COST["Token cost per decision\n'$0.024 per AAPL analysis'"]
            M_ERR["Error traces\n'FRED API timed out at step 3'"]
        end

        BACKEND["Tracing Backend\nJaeger · Tempo\n(Grafana integrated)"]
    end

    SP1-->SP2-->SP3-->SP4
    SP3-->SP5
    SP4 & SP5-->SP6-->SP7-->SP8-->SP9
    SPANS --> METRICS --> BACKEND
```

---

### A10. Separate Training and Inference

```mermaid
flowchart TD
    subgraph TRAINING["🏋️ Training Pipeline (offline)"]
        T_DATA["Historical data\n5+ years OHLCV + macro"]
        T_FEAT["Feature engineering\nSame as production pipeline"]
        T_TRAIN["Model training\nKronos fine-tune\nOn GPU / cloud"]
        T_EVAL["Evaluation\nOut-of-sample metrics\nSharpe · accuracy"]
        T_DATA --> T_FEAT --> T_TRAIN --> T_EVAL
    end

    subgraph MODEL_REG["🗂️ Model Registry"]
        MR1["kronos_v1.0 — 2024-01 — Sharpe 1.2"]
        MR2["kronos_v1.1 — 2024-06 — Sharpe 1.4"]
        MR3["kronos_v2.0 — 2025-01 — Sharpe 1.7 ★ PROD"]
        MR4["hermes_v3.2 — 2025-03 — PROD"]
        STATUS["Metadata per model:\nmetrics · training data range\nwho promoted it · when"]
    end

    subgraph INFERENCE["⚡ Inference Pipeline (production)"]
        I_LOAD["Load PROD model\nfrom registry"]
        I_CACHE["Warm model cache\nin memory"]
        I_SERVE["Serve predictions\n< 100ms latency"]
            I_MONITOR["Monitor drift\nFeature, prediction, calibration,\nlatency and cost drift"]
        I_LOAD --> I_CACHE --> I_SERVE --> I_MONITOR
    end

    T_EVAL -->|"passes threshold"| MODEL_REG
    MODEL_REG -->|"promote to prod"| INFERENCE
    I_MONITOR -->|"drift detected"| TRAINING
```

---

### A11. Core Package + Pydantic Schema Layer

```mermaid
flowchart LR
    subgraph CORE["🧩 core/ — Shared Utilities"]
        direction TB
        C1["config.py\nSettings loader\n(env vars + yaml)"]
        C2["types.py\nShared enums:\nAssetClass · Direction\nRegime · OrderType"]
            C3["logging_config.py\nStructured logger\nJSON output"]
        C4["constants.py\nMagic numbers\nin one place"]
        C5["exceptions.py\nCustom exceptions\nper subsystem"]
    end

    subgraph SCHEMAS["📝 Pydantic Schema Layer\n(Type-safe contracts between components)"]
        direction TB
        PS1["AgentOutput\nsignal: Direction\nconfidence: float [0,1]\nreasoning: str\nevidence: list[str]\nrisk_score: float\nmodel + prompt + data provenance"]
        PS2["TradeSignal\nsignal_id + revision\naccount_id + mode\nticker: str\ndirection: Direction\nquantity: Decimal\nentry/stop/target: Decimal\nconfidence: float\nas_of: datetime"]
        PS3["PolicyResult\nstatus: APPROVED|REJECTED|MODIFIED|DEFERRED\npolicy snapshot + evaluations\nreason + audit_id\nmodified signal + defer_until"]
        PS4["MarketEvent\nevent_type: EventType\nticker: str | None\nas_of: datetime + timezone\nsource + revision + quality"]
        PS5["MemoryEntry\nembedding version + vector\nredacted context\noutcome: float | None\ntimestamp + retention class"]
    end

    subgraph REPO["🗄️ Repository Layer (persistence/)"]
        direction TB
            R1["TradeRepository\nCRUD + immutable decision links"]
            R2["MemoryRepository\nSQL + pgvector queries"]
        R3["PortfolioRepository\nPositions + history"]
        R4["PolicyRepository\nLoad + save rules"]
            R5["DB Backend\nPostgreSQL + pgvector (prod)\nSQLite (dev/test only)"]
    end

    CORE --> SCHEMAS
    SCHEMAS --> REPO
```

---

## 🏗️ Canonical File Structure (v7)

```
omnitrader/
│
├── main.py
├── orchestrator.py                 ← Request orchestration and workflow entrypoint
├── requirements.txt
├── docker-compose.yml
├── Dockerfile
├── .github/workflows/deploy.yml
│
├── core/                          ← 🆕 Shared utilities
│   ├── config.py
│   ├── types.py                    ← Enums: Direction, AssetClass, Regime
│   ├── logging_config.py             ← Structured logging; avoids stdlib shadowing
│   ├── constants.py
│   └── exceptions.py
│
├── schemas/                       ← 🆕 Pydantic type contracts
│   ├── agent.py                    ← AgentOutput schema
│   ├── signal.py                   ← TradeSignal schema
│   ├── policy.py                   ← PolicyResult schema
│   ├── market.py                   ← MarketEvent schema
│   ├── memory.py                   ← MemoryEntry schema
│   └── order.py                    ← Order, Fill, Reservation schemas
│
├── api/                           ← 🆕 FastAPI layer
│   ├── app.py                      ← FastAPI app + router
│   ├── routes/
│   │   ├── analysis.py             ← POST /analyze
│   │   ├── portfolio.py            ← GET /portfolio
│   │   ├── signals.py              ← GET /signal
│   │   ├── policies.py             ← GET/POST /policies
│   │   ├── orders.py                ← POST /orders; paper/live scope checks
│   │   ├── backtest.py             ← POST /backtest
│   │   └── calendar.py             ← GET /calendar
│   ├── websocket.py                ← WS: prices, signals, alerts
│   └── auth.py                     ← JWT + scopes
│
├── scheduler/                     ← 🆕 APScheduler jobs
│   ├── scheduler.py                ← Job definitions + cron expressions
│   ├── job_store.py                ← Durable job state and misfire handling
│   ├── leader_election.py          ← One active scheduler leader
│   └── jobs/
│       ├── morning_scan.py
│       ├── eod_report.py
│       ├── cache_refresh.py
│       ├── outcome_scoring.py
│       └── health_check.py
│
├── market_calendar/                ← 🆕 Market Calendar Service
│   ├── service.py                  ← is_market_open, next_event, blackout
│   ├── sources/
│   │   ├── nyse_calendar.py
│   │   ├── earnings_calendar.py
│   │   ├── fomc_calendar.py
│   │   ├── economic_calendar.py    ← CPI, NFP, PCE, PPI
│   │   ├── options_expiry.py
│   │   └── __init__.py
│
├── events/                         Durable event contracts and transport
│   ├── bus.py
│   ├── topics.py
│   ├── schemas.py
│   ├── handlers.py
│   └── outbox.py
│
├── registry/                      Agent Registry
│   └── agent_registry.py
│
├── data/
│   ├── openbb_hub.py
│   ├── alpha_vantage.py
│   ├── fred_client.py
│   ├── reddit_client.py
│   ├── news_client.py
│   ├── live_stream.py
│   ├── normalizer.py
│   ├── enricher.py
│   ├── feature_store.py
│   └── cache.py
│
├── indicators/                    ← 🆕 Separated Indicator Layer
│   ├── momentum.py                 ← RSI, MACD, ROC
│   ├── volatility.py               ← BB, ATR, IV
│   ├── trend.py                    ← MA, ADX, DMI
│   └── volume.py                   ← OBV, VWAP, MFI
│
├── signals/                       ← 🆕 Separated Signal Layer
│   ├── generator.py                ← Derives signals from indicators
│   └── catalog.py                  ← All signal definitions
│
├── agents/
│   ├── base_agent.py
│   ├── fundamental.py
│   ├── technical.py
│   ├── sentiment.py
│   ├── macro.py
│   ├── risk.py
│   ├── portfolio.py
│   └── plugins/
│       ├── options_agent.py
│       ├── crypto_agent.py
│       └── volatility_agent.py
│
├── memory/
│   ├── vector_store.py             ← pgvector production; Chroma dev/test
│   ├── embedder.py                 ← 🆕 Embed memory entries
│   ├── trade_memory.py
│   ├── conversation_memory.py
│   ├── regime_memory.py
│   ├── failure_memory.py
│   ├── execution_memory.py
│   └── prompt_memory.py
│
├── models/
│   ├── kronos.py
│   ├── hermes.py
│   ├── model_router.py
│   └── model_registry.py          ← 🆕 Versioned model store
│
├── training/                      ← 🆕 Training Pipeline
│   ├── pipeline.py                 ← Kronos fine-tune workflow
│   ├── feature_engineer.py
│   ├── trainer.py
│   ├── evaluator.py
│   └── drift_detector.py           ← Alert when model degrades
│
├── versioning/                    ← 🆕 Version Registry
│   ├── registry.py                 ← bump/compare/rollback/promote
│   ├── versions/                   ← Version snapshots
│   │   ├── prompts/
│   │   ├── strategies/
│   │   ├── models/
│   │   ├── indicators/
│   │   ├── configs/
│   │   └── risk_rules/
│   └── changelog.yaml
│
├── regime/
│   └── controller.py
│
├── strategies/
│   ├── base_strategy.py
│   ├── momentum.py
│   ├── mean_reversion.py
│   ├── trend_following.py
│   ├── pairs_trading.py
│   ├── breakout.py
│   └── macro_driven.py
│
├── screener/
│   └── market_screener.py
│
├── confidence/
│   └── calibrator.py
│
├── risk/
│   ├── monte_carlo.py
│   ├── historical_analog.py
│   └── stress_test.py
│
├── simulator/                     ← 🆕 Simulation Sandbox
│   └── validation.py               ← Point-in-time live/paper checks
│
├── portfolio_optimizer/
│   ├── mean_variance.py
│   ├── risk_parity.py
│   ├── kelly.py
│   └── black_litterman.py
│
├── decision/
│   ├── engine.py
│   └── explainer.py
│
├── policy/
│   ├── engine.py
│   ├── registry.py
│   ├── evaluator.py
│   ├── actions.py
│   ├── audit.py
│   └── policies/
│       └── policies.yaml
│
├── backtesting/
│   ├── engine.py                   ← Point-in-time historical replay
│   └── walk_forward.py             ← Purged walk-forward evaluation
│
├── execution/
│   ├── nautilus_engine.py
│   ├── paper_trader.py
│   ├── live_trader.py
│   ├── order_state.py              ← Order lifecycle state machine
│   ├── idempotency.py              ← Duplicate-order protection
│   ├── reconciler.py               ← Broker/account reconciliation
│   └── kill_switch.py              ← Account and strategy shutdown
│
├── brokers/
│   ├── mt5_adapter.py
│   ├── ib_adapter.py
│   └── alpaca_adapter.py
│
├── mcp/
│   ├── server.py
│   ├── tools.py
│   └── openclaw_gateway.py
│
├── research/                      ← 🆕 Research Module
│   ├── feature_testing.py
│   ├── factor_discovery.py
│   ├── signal_lab.py
│   ├── walk_forward.py
│   ├── ab_testing.py
│   └── hypothesis_manager.py
│
├── tracing/                       ← 🆕 Distributed Tracing
│   ├── otel.py                     ← OpenTelemetry setup
│   └── spans.py                    ← Span definitions per component
│
├── persistence/                   ← 🆕 Repository Layer
│   ├── database.py                 ← SQLite/PostgreSQL connection
│   ├── order_repo.py
│   ├── fill_repo.py
│   ├── reservation_repo.py
│   ├── trade_repo.py
│   ├── memory_repo.py
│   ├── portfolio_repo.py
│   └── policy_repo.py

├── deployment/                    ← Runtime topology and operations
│   ├── services.yaml
│   ├── migrations/
│   └── runbooks/
│
├── delivery/
│   ├── router.py
│   ├── telegram_bot.py
│   ├── whatsapp.py
│   ├── discord_bot.py
│   └── email_digest.py
│
├── logging_/                       ← Decision audit records; avoids stdlib clash
│   └── decision_logger.py
│
├── security/
│   ├── secrets_manager.py
│   ├── credential_store.py
│   └── audit_logger.py
│
├── evaluation/
│   ├── benchmarker.py
│   └── metrics.py
│
├── monitoring/
│   ├── prometheus_metrics.py
│   └── grafana/dashboard.json

├── tests/
│   ├── unit/
│   ├── integration/
│   ├── contract/
│   ├── policy/
│   ├── execution/
│   ├── replay/
│   ├── security/
│   └── performance/
│
├── ui/
│   └── dashboard.py
│
└── storage/                       ← Dev/test data only; never the prod ledger
    ├── omnitrader.db               ← SQLite (dev/test only)
    ├── cache/
    └── vector_db/                  ← Chroma dev/test files only
```

---

## 📊 Architecture Stats (v7)

| Category | Count |
|---|---|
| Top-level packages | **~31** |
| Total files (initial target) | **~75–100** |
| Estimated LOC (initial target) | **~9,000–14,000** |
| Data sources | **9** |
| AI Agents (core) | **6 + 3 plugins** |
| Strategy plugins | **6** |
| Execution modes | **3 isolated modes** (backtest/paper/live) |
| Broker connectors | **3** |
| Memory types | **6** |
| Policy rule categories | **6** |
| Delivery channels | **4** |
| Scheduler jobs | **12** |
| API endpoints | **13 REST + 4 WS** |
| Tracing spans | **At least 9 per request; variable by workflow** |

---

> [!NOTE]
> This is a production target architecture. Implementation must be phased. No live trading is enabled until the execution, reconciliation, policy, security, and evaluation gates are proven in paper trading.
> **Phase 1:** Domain schemas, repositories, data quality, indicators, signals, realistic historical replay, and automated tests.
> **Phase 2:** Broker abstraction, idempotent order lifecycle, reconciliation, kill switches, Policy Engine, audit log, and paper trading only.
> **Phase 3:** API, scheduler, calendar, notifications, observability, and durable event transport.
> **Phase 4:** Agents, confidence calibration, vector memory, regime controller, portfolio optimization, and model routing.
> **Phase 5:** Research, training, version promotion, shadow mode, canary rollout, and controlled live trading.

---



### What it is
A **declarative rule guard layer** that sits between the Decision Engine and Execution Engine. Every trade signal must pass through the Policy Engine before execution. Supported rules are defined in a schema-validated, versioned YAML DSL; unsupported behavior requires code changes.

### Where it fits in the pipeline
```
Agents → Risk Simulation → Portfolio Optimizer → Decision Engine
                                                         │
                                                🛂 Policy Engine
                                           /        |       |        \
                                      APPROVE   REJECT  MODIFY   DEFERRED
                                         │         │       │         │
                                      Reserve   Log &   Re-evaluate  Queue with
                                      and send  notify  bounded pass  expiry
```

---

### Policy Engine — Internal Architecture

```mermaid
flowchart TD
    SIGNAL_IN["⚡ Signal from Decision Engine\nBUY AAPL · 40 shares · $175.20\nconfidence: 77.7%"]

    subgraph PE["🛂 Policy Engine"]

        subgraph REGISTRY["Policy Registry"]
            PR["Versioned active snapshot\nSchema-validated + signed\nAtomic reload only"]
        end

        subgraph EVAL["Policy Evaluator"]
            LOAD["Load immutable snapshot\nunique priority; lowest first"]
            RUN["Evaluate each policy\nagainst signal + snapshot"]
            FIRST_FAIL["REJECT is terminal\nDEFER has expiry and retry"]
            ALL_PASS["All APPROVED\n→ proceed"]
        end

    subgraph OUTCOMES["Outcomes"]
            APPROVE["✅ APPROVED\nPass signal to execution"]
            REJECT["❌ REJECTED\nReason logged\nNotification sent"]
            MODIFY["✏️ MODIFIED\nNew signal revision\nmax 3 passes, then reject"]
            DEFER["⏳ DEFERRED\nQueue with expiry\nRe-evaluate from fresh snapshot"]
        end

        subgraph AUDIT["Policy Audit Log"]
            AL["Every policy evaluation:\n• Policy name + version\n• Input signal snapshot\n• Result: PASS / FAIL\n• Timestamp\n• Reason string"]
        end
    end

    SIGNAL_IN --> LOAD --> RUN
    RUN --> FIRST_FAIL --> REJECT
    RUN --> ALL_PASS --> APPROVE
        RUN --> MODIFY
        RUN -->|"DEFER"| DEFER
        REJECT & APPROVE & MODIFY & DEFER --> AL
```

---

### Policy Rule Types

```mermaid
flowchart LR
    subgraph RULE_TYPES["6 Policy Rule Categories"]

        subgraph TIME["⏰ Time-Based Rules"]
            T1["No leverage on Fridays"]
            T2["No crypto after midnight"]
            T3["No trades first 30min market open"]
            T4["US session only (9:30–16:00 EST)"]
            T5["No trading on major holidays"]
        end

        subgraph EVENT["📅 Event-Based Rules"]
            E1["No new trades in configured earnings window\nExisting positions handled separately"]
            E2["No trades 2h before CPI release"]
            E3["No trades 1h before FOMC"]
            E4["No trades day before NFP"]
            E5["Reduce size 50% during earnings week"]
        end

        subgraph PORTFOLIO["💼 Portfolio Rules"]
            P1["Max 5 new entries per day\nExits and risk-reducing orders exempt"]
            P2["Max 3 trades per ticker per week"]
            P3["Max 10% portfolio in single position"]
            P4["Max 25% in any one sector"]
            P5["Min 15% available cash reserve\nDefine treatment of margin and unsettled funds"]
            P6["Max 2 correlated positions (r>0.8)"]
        end

        subgraph CONFIDENCE["🎯 Confidence Rules"]
            C1["Only trade when confidence >75%"]
            C2["Require 3+ agents to agree"]
            C3["Skip if macro agent dissents >60%"]
            C4["Require Kronos forecast to align"]
        end

        subgraph MARKET["📊 Market Condition Rules"]
            M1["No new longs when VIX >35"]
            M2["No shorts in parabolic melt-up"]
            M3["Halve size when ATR >2x avg"]
            M4["No new entries when spread >0.5%\nExits remain risk-controlled"]
            M5["Pause new entries if drawdown >10%\nAllow exits and emergency de-risking"]
        end

        subgraph ASSET["🏷️ Asset-Specific Rules"]
            A1["No leverage on crypto"]
            A2["Max 2% size on penny stocks"]
            A3["No short-selling on ex-div day"]
            A4["Options only for hedging, not speculation"]
            A5["Forex: no trades during weekend gaps"]
        end
    end
```

---

### Policy Definition — YAML DSL

Rules are written in a simple YAML file. No code changes needed.

```yaml
# policies/policies.yaml
# Conditions are evaluated against a frozen, point-in-time context.
# All active policy priorities must be unique; lower numbers run first.

policies:

  # ─── TIME-BASED ───────────────────────────────────────
  - name: no_leverage_on_friday
    enabled: true
    priority: 1
    category: time
    description: "No leveraged positions opened on Fridays"
    condition:
      day_of_week: Friday
      signal.leverage: { gt: 1.0 }
    action: REJECT
    message: "Leverage blocked on Friday. Weekend gap risk."

  - name: no_crypto_after_midnight
    enabled: true
    priority: 2
    category: time
    description: "No new crypto trades between 00:00–06:00 UTC"
    condition:
      hour_utc: { gte: 0, lte: 6 }
      signal.asset_class: crypto
    action: DEFER
    defer_until: time_window_end
    message: "Crypto blocked during low-liquidity hours."

  # ─── EVENT-BASED ──────────────────────────────────────
  - name: no_trade_on_earnings_day
    enabled: true
    priority: 3
    category: event
    description: "Avoid trading on earnings announcement day"
    condition:
      calendar.earnings_within_hours: { lte: 24 }
    action: DEFER
    defer_until: event_window_end
    message: "Earnings day. IV crush risk. Trade blocked."

  - name: no_trade_before_cpi
    enabled: true
    priority: 4
    category: event
    description: "Block trades 2 hours before CPI release"
    condition:
      calendar.cpi_within_minutes: { lte: 120 }
    action: DEFER
    defer_until: event_window_end
    message: "CPI release imminent. Macro uncertainty."

  - name: no_trade_before_fomc
    enabled: true
    priority: 5
    category: event
    description: "Block trades 1 hour before FOMC decision"
    condition:
      calendar.fomc_within_minutes: { lte: 60 }
    action: REJECT
    message: "FOMC in < 1 hour. Rate decision risk."

  # ─── PORTFOLIO RULES ──────────────────────────────────
  - name: max_trades_per_day
    enabled: true
    priority: 6
    category: portfolio
    description: "Maximum 5 trades per calendar day"
    condition:
      portfolio.trades_today: { gte: 5 }
    action: REJECT
    message: "Daily trade limit (5) reached."

  - name: min_cash_reserve
    enabled: true
    priority: 7
    category: portfolio
    description: "Always keep 15% cash available"
    condition:
      portfolio.cash_pct_after_trade: { lt: 15 }
    action: MODIFY
    modification:
      reduce_size_to_keep_cash_pct: 15
    message: "Size reduced to maintain 15% cash reserve."

  # ─── CONFIDENCE RULES ─────────────────────────────────
  - name: min_confidence_threshold
    enabled: true
    priority: 8
    category: confidence
    description: "Only trade when weighted confidence > 75%"
    condition:
      signal.confidence: { lt: 0.75 }
    action: REJECT
    message: "Confidence {signal.confidence:.0%} below 75% threshold."

  - name: require_agent_consensus
    enabled: true
    priority: 9
    category: confidence
    description: "At least 3 agents must agree on direction"
    condition:
      signal.agreeing_agents: { lt: 3 }
    action: REJECT
    message: "Only {signal.agreeing_agents}/6 agents agree. Need 3+."

  # ─── MARKET CONDITION RULES ───────────────────────────
  - name: no_longs_high_vix
    enabled: true
    priority: 10
    category: market
    description: "No new long positions when VIX > 35"
    condition:
      market.vix: { gt: 35 }
      signal.direction: BUY
    action: REJECT
    message: "VIX={market.vix}. High fear. Long blocked."

  - name: pause_on_drawdown
    enabled: true
    priority: 0  # lowest number is evaluated first
    category: portfolio
    description: "Pause ALL trading if portfolio drawdown > 10%"
    condition:
      portfolio.current_drawdown_pct: { gt: 10 }
    action: REJECT
    message: "EMERGENCY PAUSE. Portfolio drawdown {portfolio.current_drawdown_pct:.1f}% > 10%."

  # ─── ASSET-SPECIFIC ───────────────────────────────────
  - name: no_crypto_leverage
    enabled: true
    priority: 11
    category: asset
    description: "Never use leverage on crypto assets"
    condition:
      signal.asset_class: crypto
      signal.leverage: { gt: 1.0 }
    action: MODIFY
    modification:
      set_leverage: 1.0
    message: "Leverage removed for crypto position."
```

---

### Policy Evaluation Flow — Step by Step

```mermaid
sequenceDiagram
    participant DE as ⚡ Decision Engine
    participant PE as 🛂 Policy Engine
    participant CAL as 📅 Calendar API
    participant PDB as 💼 Portfolio State
    participant LOG as 📓 Audit Log
    participant EXEC as 🚀 Execution
    participant NOTIF as 📬 Delivery

    DE->>PE: submit_signal(BUY AAPL, conf=77%, size=40)

    Note over PE: Load all enabled policies sorted by priority
    PE->>CAL: any_events_today(AAPL)?
    CAL-->>PE: earnings in 2 days, CPI in 4 hours

     PE->>PE: Evaluate: no_leverage_on_friday → PASS (not Friday)
    PE->>PE: Evaluate: no_trade_before_cpi → CPI in 240min > 120min → PASS
    PE->>PDB: get portfolio state
    PDB-->>PE: trades_today=2, cash=32%, drawdown=1.2%
    PE->>PE: Evaluate: max_trades_per_day → 2 < 5 → PASS
    PE->>PE: Evaluate: min_confidence → 77% > 75% → PASS
    PE->>PE: Evaluate: no_longs_high_vix → VIX=18 < 35 → PASS
     PE->>PE: Evaluate: min_cash → cash after = 28% > 15% → PASS

     Note over PE: All enabled policies passed for snapshot v42
     PE->>LOG: log_evaluation(signal, policy_snapshot=v42, all_results=PASS)
     PE->>EXEC: APPROVED — reserve then submit idempotently
     EXEC-->>DE: order accepted; fill event follows asynchronously
     PE->>NOTIF: ✅ Trade approved + submitted
```

---

### REJECT example with notification

```mermaid
sequenceDiagram
    participant DE as ⚡ Decision Engine
    participant PE as 🛂 Policy Engine
    participant LOG as 📓 Audit Log
    participant NOTIF as 📬 Delivery

    DE->>PE: submit_signal(BUY BTC, conf=82%, leverage=2x, time=01:30 UTC)

    PE->>PE: Evaluate: no_crypto_after_midnight
    Note over PE: CONDITION MET\nhour=01:30 AND asset=crypto
    PE->>PE: ❌ REJECTED

    PE->>LOG: log_policy_block(\n  policy='no_crypto_after_midnight',\n  signal=BUY BTC,\n  reason='Crypto blocked during low-liquidity hours.',\n  timestamp=01:30 UTC\n)
    PE->>NOTIF: 📱 Send alert\n"⛔ Trade blocked: BTC at 01:30 UTC\nPolicy: no_crypto_after_midnight\nReason: Low-liquidity hours."
    PE-->>DE: PolicyResult(status=REJECTED, policy='no_crypto_after_midnight')
```

---

### MODIFY example — size reduction

```mermaid
flowchart LR
    SIG_IN["Signal: BUY AAPL\n80 shares @ $175\nwould leave 12% cash"]

    POLICY["Policy: min_cash_reserve\nCash after = 12% < 15% threshold\nAction: MODIFY"]

    CALC["Calculate max size\nthat keeps cash ≥ 15%\n→ 60 shares max"]

    SIG_OUT["Modified Signal: BUY AAPL\n60 shares @ $175\n(reduced from 80)\nCash after: 15.2% ✅"]

    NOTE["Modification logged:\n'Size reduced 80→60\nPolicy: min_cash_reserve'"]

    SIG_IN --> POLICY --> CALC --> SIG_OUT --> NOTE
```

---

### CLI — Managing Policies at Runtime

```bash
# List all policies and their status
python main.py policy list

# ┌──────────────────────────┬──────────┬──────────┬──────────┐
# │ Policy Name              │ Category │ Priority │ Status   │
# ├──────────────────────────┼──────────┼──────────┼──────────┤
# │ pause_on_drawdown        │ portfolio│    1     │ ENABLED  │
# │ no_leverage_on_friday    │ time     │    1     │ ENABLED  │
# │ min_confidence_threshold │ confidence│   8     │ ENABLED  │
# │ no_crypto_after_midnight │ time     │    2     │ ENABLED  │
# │ max_trades_per_day       │ portfolio│    6     │ ENABLED  │
# └──────────────────────────┴──────────┴──────────┴──────────┘

# Disable a policy temporarily
python main.py policy disable no_crypto_after_midnight

# Enable it again
python main.py policy enable no_crypto_after_midnight

# Add a new rule (hot reload, no restart)
python main.py policy add --name my_rule --file rules/my_rule.yaml

# Test a hypothetical signal against all policies (dry-run)
python main.py policy test --ticker AAPL --direction BUY --confidence 0.80

# View policy audit log
python main.py policy log --last 50

# View block statistics
python main.py policy stats
# → Most triggered: min_confidence_threshold (23 blocks today)
# → Policy saves: estimated $1,240 in avoided bad trades
```

---

### Updated File Structure — Policy Engine

```
omnitrader/
│
└── policy/                        ← 🆕 Policy Engine
    ├── engine.py                  ← Evaluator: runs all policies in order
    ├── registry.py                ← Load/reload/enable/disable policies
    ├── evaluator.py               ← Per-policy condition evaluation logic
    ├── actions.py                 ← APPROVE / REJECT / MODIFY handlers
    ├── calendar.py                ← Earnings · CPI · FOMC · NFP calendar
    ├── audit.py                   ← Immutable policy evaluation log
    └── policies/
        ├── policies.yaml          ← All rules defined here (no code needed)
        ├── time_rules.yaml        ← Optional: split by category
        ├── event_rules.yaml
        ├── portfolio_rules.yaml
        ├── confidence_rules.yaml
        ├── market_rules.yaml
        └── asset_rules.yaml
```

---

### How it integrates with everything else

```mermaid
flowchart TD
    DE2["⚡ Decision Engine\nFinal signal ready"]
    PE2["🛂 Policy Engine"]
    EXEC2["🚀 Execution Engine"]
    JRN2["📓 Journal"]
    NOTIF2["📬 Delivery"]
    BACK["⏰ Queue for retry\n(if blocked by time rule,\nretry after event passes)"]

    DE2 --> PE2
    PE2 -->|"✅ APPROVED"| EXEC2
    PE2 -->|"✏️ MODIFIED\n(size/leverage adjusted)"| EXEC2
    PE2 -->|"❌ REJECTED\n(event/time/confidence)"| JRN2
    PE2 -->|"⏳ DEFERRED\n(retry after CPI passes)"| BACK
    BACK -->|"Event window passes"| PE2
    JRN2 --> NOTIF2
    EXEC2 --> JRN2
```

> [!IMPORTANT]
> The Policy Engine also introduces a 4th outcome: **DEFERRED** — when a trade is blocked by a time/event rule (e.g. "before CPI"), it is queued and automatically re-evaluated once the event window passes, instead of being permanently rejected.

---

---

## 1. Orchestrator Layer (Highest Priority)

```mermaid
flowchart TD
    subgraph ORCH_DETAIL["🧠 Orchestrator — Central Brain"]

        subgraph INTAKE["Request Intake"]
            REQ["Incoming request\nanalyze('AAPL', timeframe='1D')"]
            CTX["Context builder\nExtract ticker · mode · urgency"]
        end

        subgraph CACHE_CHK["Cache Decision"]
            CC{"Is cached\ndata fresh?"}
            USE_CACHE["Use cached\nfeature store\n(skip API calls)"]
            FETCH_NEW["Schedule fresh\ndata fetch"]
        end

        subgraph AGENT_PLAN["Agent Planning"]
            WHICH{"Which agents\nare needed?"}
            SIMPLE["Simple query →\nTechnical only\n(fast + cheap)"]
            MEDIUM["Normal query →\nTechnical + Fundamental\n+ Sentiment"]
            FULL["Full analysis →\nAll 6 agents\n+ Kronos + Hermes"]
        end

        subgraph PARALLEL["Parallel Execution"]
            PAR["Run selected agents\nwith bounded async workers\nmax_concurrency=6"]
            TIMEOUT["Timeout handler\n30s per agent\nGraceful fallback"]
            RETRY["Retry transient failures only\nExponential backoff + jitter\nFallback data source"]
        end

        subgraph COST["Cost Optimizer"]
            TOKEN_EST["Estimate token cost\nbefore LLM call"]
            MODEL_SEL["Route to cheapest\nmodel sufficient\nfor the task"]
            BUDGET["Atomic budget guard\nPer-request + daily + monthly\nAlert at 80%; hard stop at 100%"]
        end

        REQ --> CTX --> CC
        CC -->|"fresh"| USE_CACHE --> WHICH
        CC -->|"stale"| FETCH_NEW --> WHICH
        WHICH --> SIMPLE & MEDIUM & FULL
        SIMPLE & MEDIUM & FULL --> PAR
        PAR --> TIMEOUT --> RETRY
        RETRY --> TOKEN_EST --> MODEL_SEL --> BUDGET --> OUTPUT["Structured analysis result\nwith confidence, provenance, and trace ID"]
    end
```

---

## 2. Event Bus Architecture

```mermaid
flowchart LR
    subgraph PRODUCERS["Event Producers"]
        MD_PROD["Market Data\nPrice tick events"]
        AGENT_PROD["Agent outputs\nAnalysis events"]
        EXEC_PROD["Execution\nOrder fill events"]
        POLICY_PROD["Policy Engine\nPolicy result events"]
        SCHED_PROD["Scheduler\nTime-based triggers"]
        USER_PROD["User actions\nManual commands"]
    end

    subgraph BUS["📨 Event Bus\n(Redis Streams in production)"]
        TOPIC_MKT["market.tick.*"]
        TOPIC_SIG["signal.generated"]
        TOPIC_AGENT["agent.analysis.*"]
        TOPIC_EXEC["execution.order.*"]
        TOPIC_FILL["execution.fill"]
        TOPIC_POLICY["policy.result"]
        TOPIC_DEAD["dead_letter.*"]
        TOPIC_RISK["risk.alert"]
        TOPIC_SCHED["schedule.trigger"]
    end

    subgraph CONSUMERS["Event Consumers"]
        TECH_CON["Technical Agent\nsubscribes: market.tick.*"]
        RISK_CON["Risk Engine\nsubscribes: signal.generated"]
        EXEC_CON["Execution Engine\nsubscribes: policy.result"]
        DELIVER_CON["Delivery Router\nsubscribes: execution.fill"]
        LOG_CON["Decision Logger\nsubscribes: everything"]
        SCREEN_CON["Screener\nsubscribes: schedule.trigger"]
    end

    PRODUCERS --> BUS
    MD_PROD --> TOPIC_MKT
        AGENT_PROD --> TOPIC_AGENT
        EXEC_PROD --> TOPIC_EXEC
        EXEC_PROD --> TOPIC_FILL
        POLICY_PROD --> TOPIC_POLICY
    SCHED_PROD --> TOPIC_SCHED
    USER_PROD --> TOPIC_SIG

    TOPIC_MKT --> TECH_CON
    TOPIC_SIG --> RISK_CON
    TOPIC_AGENT --> LOG_CON
    TOPIC_EXEC --> LOG_CON
    TOPIC_FILL --> DELIVER_CON & LOG_CON
    TOPIC_POLICY --> EXEC_CON & LOG_CON
    TOPIC_DEAD --> LOG_CON
    TOPIC_RISK --> LOG_CON
    TOPIC_SCHED --> SCREEN_CON
```

---

## 3. Agent Registry

```mermaid
flowchart TD
    subgraph REGISTRY["🗂️ Agent Registry"]
        subgraph CORE_API["Registry API"]
            REG["register(agent_cls, name, priority, enabled)"]
            DISC["discover() → list all agents"]
            EN["enable(name) / disable(name)"]
            PRIOR["set_priority(name, value)"]
            QUERY["get_agents(filter='technical')"]
        end

        subgraph AGENT_CARDS["Registered Agent Cards"]
            direction LR
            C1["📊 Fundamental\npriority: 2\nenabled: True\ncost: medium\nlatency: ~3s"]
            C2["📈 Technical\npriority: 1\nenabled: True\ncost: low\nlatency: ~1s"]
            C3["📰 Sentiment\npriority: 3\nenabled: True\ncost: medium\nlatency: ~2s"]
            C4["🌍 Macro\npriority: 4\nenabled: True\ncost: medium\nlatency: ~3s"]
            C5["🛡️ Risk\npriority: 1\nenabled: True\ncost: low\nlatency: ~1s"]
            C6["💼 Portfolio\npriority: 2\nenabled: True\ncost: low\nlatency: ~1s"]
        end

        subgraph PLUGGABLE["Pluggable Future Agents"]
            P1["📉 Options Agent"]
            P2["₿ Crypto Agent"]
            P3["📊 Orderflow Agent"]
            P4["🏛️ ETF Agent"]
            P5["🥇 Commodities Agent"]
            P6["⚡ Volatility Agent"]
        end
    end

    DISC --> C1 & C2 & C3 & C4 & C5 & C6
    REG --> PLUGGABLE
```

---

## 4. Enhanced Memory System (6 Types)

```mermaid
flowchart LR
    subgraph MEM_SYSTEM["🧬 Enhanced Memory System"]

        subgraph TM["📋 Trade Memory"]
            TM1["Every trade: entry, exit, P&L"]
            TM2["Setup context at time of trade"]
            TM3["Agent votes that led to decision"]
        end

        subgraph CM["💬 Conversation Memory"]
            CM1["Session history per user"]
            CM2["Preferences learned over time"]
            CM3["Custom instructions remembered"]
        end

        subgraph RM["🌍 Market Regime Memory"]
            RM1["Regime at each decision point"]
            RM2["What worked in Bull/Bear/Volatile"]
            RM3["Regime transition signals"]
        end

        subgraph FM2["❌ Failure Memory"]
            FM1["Failed API calls + timestamps"]
            FM2["Prediction errors by agent"]
            FM3["Strategies that failed in context X"]
        end

        subgraph EM["⚡ Execution Memory"]
            EM1["Slippage by broker/time"]
            EM2["Fill quality metrics"]
            EM3["Commission costs accumulated"]
        end

        subgraph PM["🧠 Prompt Memory"]
            PM1["Prompts that produced good results"]
            PM2["Token usage by agent/model"]
            PM3["Prompt version history"]
        end
    end

    MEM_SYSTEM -->|"query on each analysis"| HERMES_BOX["☤ Hermes Planner\n(Significantly stronger\nwith rich memory)"]
```

---

## 5. Confidence Calibration — Weighted Voting

```mermaid
flowchart TD
        subgraph AGENT_VOTES["Agent Outputs (Structured; not trusted execution input)"]
        direction LR
        V1["📈 Technical\nsignal: BUY\nconfidence: 92%\nreasoning: MACD crossover\nevidence: RSI=42, above 200MA\nrisk_score: 0.2"]
        V2["🌍 Macro\nsignal: HOLD\nconfidence: 40%\nreasoning: Rate uncertainty\nevidence: Fed hawkish tone\nrisk_score: 0.7"]
        V3["📰 Sentiment\nsignal: BUY\nconfidence: 73%\nreasoning: Positive Reddit + news\nevidence: Score +0.71\nrisk_score: 0.3"]
        V4["📊 Fundamental\nsignal: BUY\nconfidence: 85%\nreasoning: Undervalued vs peers\nevidence: PE=28, EPS+12%\nrisk_score: 0.25"]
    end

    subgraph CALIBRATION["⚡ Confidence Calibration Engine"]
        WEIGHT["Dynamic weight calculation\nbased on:\n• Agent historical accuracy\n• Current regime fit\n• Data quality score\n• Recency adjustment"]

        CALC["Weighted vote:\nTech: 92% × 0.35 = 32.2\nMacro: 40% × 0.15 = 6.0\nSent: 73% × 0.25 = 18.25\nFund: 85% × 0.25 = 21.25\n─────────────────\nTotal: 77.7% confidence"]

        DISSENT["Dissent detector\nMacro disagrees → flag uncertainty\nAuto-reduce position size by 20%"]
    end

    subgraph FINAL_CONF["Final Output"]
            FC["Signal: BUY\nCalibrated probability: 77.7%\nDissent: Macro (HOLD, 40%)\nPosition adjustment: -20%\nFinal size: 80% of max"]
    end

    V1 & V2 & V3 & V4 --> CALIBRATION
    WEIGHT & CALC & DISSENT --> FINAL_CONF
```

---

## 6. Portfolio Optimizer

```mermaid
flowchart TD
    subgraph PO_ENGINE["📐 Portfolio Optimizer"]

        subgraph INPUTS["Inputs"]
            SIGS["Signals from Decision Engine\n{ticker, direction, confidence}"]
            CURRENT["Current portfolio\nexposures + cash"]
            CONSTRAINTS["Constraints\nMax position: 10%\nMax sector: 25%\nMax drawdown: 15%"]
        end

        subgraph METHODS["Optimization Methods"]
            MVO["Mean-Variance\n(Markowitz)\nMax Sharpe / Min Variance"]
            RP["Risk Parity\nEqual risk contribution\nper position"]
            KELLY["Kelly Criterion\nOptimal bet sizing\nbased on edge + odds"]
            BL["Black-Litterman\nBlend market prior\nwith agent views"]
            FACTOR["Factor Exposure\nControl: Value · Growth\nMomentum · Quality · Size"]
        end

        subgraph EXPOSURE["Exposure Controls"]
            SECTOR["Sector Exposure\nMax 25% per sector\nRebalance triggers"]
            CURRENCY["Currency Exposure\nFX risk management\nHedge thresholds"]
            CORR["Correlation Guard\nMax 0.7 between positions\nDiversification enforcer"]
        end

        OUTPUT_PO["Final Allocation\n{AAPL: 4.2%, NVDA: 3.8%\ncash: 12%, ...}"]
    end

    INPUTS --> METHODS
    MVO & RP & KELLY & BL & FACTOR --> EXPOSURE
    SECTOR & CURRENCY & CORR --> OUTPUT_PO
```

---

## 7. Market Regime Controller (Extended)

```mermaid
flowchart TD
    subgraph REGIME_SYS["🌡️ Market Regime Controller"]

        subgraph DETECTORS["Regime Detectors"]
            R_PRICE["Price Action\nTrend · Range · Breakout"]
            R_VOL["Volatility\nVIX level · IV rank\nRV vs HV"]
            R_MACRO["Macro Regime\nFed stance · Yield curve\nDollar strength"]
            R_FLOW["Flow Regime\nRisk-on vs Risk-off\nSector rotation"]
        end

        subgraph REGIMES["11 Regime States"]
            direction LR
            RG1["🐂 Bull\nTrend up"]
            RG2["🐻 Bear\nTrend down"]
            RG3["↔️ Sideways\nRange bound"]
            RG4["💥 Volatile\nVIX > 25"]
            RG5["📈 Trending\nADX > 30"]
            RG6["↩️ Mean Reverting\nLow ADX"]
            RG7["🔥 High Inflation\nCPI > 4%"]
            RG8["✂️ Rate Cuts\nFed dovish"]
            RG9["🏔️ Rate Hikes\nFed hawkish"]
            RG10["⚠️ Risk Off\nFlight to safety"]
            RG11["🚀 Risk On\nAppetite high"]
        end

        subgraph STRATEGY_MAP["Regime → Strategy Mapping"]
            SM1["Bull + Trending → Momentum\nLong equities, growth"]
            SM2["Volatile + Risk Off → Defensive\nCash, bonds, VIX hedge"]
            SM3["Sideways + Mean Rev → Reversion\nOversold bounces"]
            SM4["Rate Cuts + Risk On → Growth\nTech, small-cap, crypto"]
            SM5["High Inflation + Rate Hikes → Commodities\nReal assets, TIPS"]
        end
    end

    DETECTORS --> REGIMES
    REGIMES --> STRATEGY_MAP
    STRATEGY_MAP --> SP_BOX["Strategy Plugin\nAuto-selection"]
```

---

## 8. Multi-Timeframe Analysis

```mermaid
flowchart LR
    subgraph MTF["⏰ Multi-Timeframe Analysis"]

        subgraph TF_DATA["Data per Timeframe"]
            TF1["1m · 5m\nScalp signals\nIntraday momentum"]
            TF2["15m · 1H\nSwing entries\nSession trends"]
            TF3["4H · Daily\nMain trend\nKey S/R levels"]
            TF4["Weekly · Monthly\nMacro trend\nBig picture"]
        end

        subgraph MTF_LOGIC["Timeframe Confluence Engine"]
            ALIGN["Alignment Check\nAre all TFs pointing same direction?"]
            WEIGHT_TF["Weight by timeframe\nHigher TF = more weight\nWeekly > Daily > 4H > 1H"]
            ENTRY_REFINE["Entry Refinement\nHigher TF: direction\nLower TF: precise entry"]
        end

        subgraph MTF_OUTPUT["MTF Signal"]
            STRONG["Strong Signal\nAll TFs aligned\nHighest confidence"]
            WEAK["Weak Signal\nMixed TFs\nSmaller size"]
            WAIT["Wait Signal\nConflicting TFs\nNo trade"]
        end
    end

    TF_DATA --> MTF_LOGIC
    ALIGN & WEIGHT_TF & ENTRY_REFINE --> STRONG & WEAK & WAIT
```

---

## 9. Pre-Decision Risk Simulation (Risk BEFORE Decision)

```mermaid
flowchart TD
    AGENT_OUT["Agent Analysis Outputs\n+ Kronos Forecast"]

    subgraph RISK_SIM["⚠️ Risk Simulation Layer (BEFORE Decision)"]

        subgraph MC["🎲 Monte Carlo Simulation\n10,000 runs"]
            MC1["Simulate 10,000 price paths\nbased on current volatility"]
            MC2["P&L distribution\n5th percentile = worst case\n95th percentile = best case"]
            MC3["Expected value calculation\nRisk-adjusted return"]
        end

        subgraph HA["📚 Historical Analog"]
            HA1["Find 10 most similar\npast setups in memory"]
            HA2["Actual outcomes from\nthose historical periods"]
            HA3["Base rate win rate\n'This setup won 7/10 times'"]
        end

        subgraph ST["💣 Stress Test"]
            ST1["Crash scenario: -20% market drop"]
            ST2["Volatility spike: VIX to 40"]
            ST3["Liquidity crisis: spread 10x"]
            ST4["Max portfolio impact calculation"]
        end

        RISK_SCORE["Risk Simulation Score\nUse calibrated probabilities, not raw LLM confidence\nGo/No-Go threshold\nPosition size adjustment\nStop level validation"]
    end

    subgraph DECISION_GATE["⚡ Decision Engine (informed by risk)"]
        DG["Risk simulation INFLUENCES\nnot just validates\nthe decision"]
    end

    AGENT_OUT --> RISK_SIM
    MC1 & MC2 & MC3 --> RISK_SCORE
    HA1 & HA2 & HA3 --> RISK_SCORE
    ST1 & ST2 & ST3 & ST4 --> RISK_SCORE
    RISK_SCORE --> DECISION_GATE
```

---

## 10. Explainability Engine

```mermaid
flowchart TD
    subgraph EXPLAIN["💡 Explainability Engine"]

        TRADE_IN["Trade Decision\nBUY AAPL @ $175.20"]

        subgraph POSITIVE["✅ Positive Factors (with weights)"]
            P_BULL["Bullish MACD crossover\nweight: 22%"]
            P_EARN["Positive earnings surprise\nweight: 18%"]
            P_SENT["Strong Reddit + news sentiment\nweight: 15%"]
            P_MACRO["Fed pause expected\nweight: 12%"]
            P_TECH["RSI oversold bounce\nweight: 10%"]
        end

        subgraph NEGATIVE["⚠️ Risk Factors (with weights)"]
            N1["High P/E vs sector average\nrisk: medium"]
            N2["Weak dollar headwind\nrisk: low"]
            N3["Macro uncertainty (Macro Agent 40%)\nrisk: high"]
        end

        subgraph TRADE_CARD["📋 Trade Card Output"]
            TC["━━━━━━━━━━━━━━━━━━━━━━━━━━━
BUY AAPL · 40 shares
━━━━━━━━━━━━━━━━━━━━━━━━━━━
Confidence:  ████████░░  77.7%
Entry:       $175.20
Stop:        $171.50  (-2.1%)
Target:      $182.00  (+3.9%)
Risk/Reward: 1 : 1.86
━━━━━━━━━━━━━━━━━━━━━━━━━━━
Strategy:    Momentum
Regime:      Bull / Trending
Timeframe:   Daily + 4H aligned
━━━━━━━━━━━━━━━━━━━━━━━━━━━
Agent Votes: Tech 92% · Fund 85%
             Sent 73% · Macro 40%
Dissent:     Macro agent disagrees
             Size reduced -20%
━━━━━━━━━━━━━━━━━━━━━━━━━━━
Monte Carlo: 68% chance of profit
Analog:      7/10 similar → profit
Max Loss:    $148 (portfolio -0.4%)"]
        end
    end

    TRADE_IN --> POSITIVE & NEGATIVE
    POSITIVE & NEGATIVE --> TRADE_CARD
```

---

## 11. Model Router

```mermaid
flowchart TD
    subgraph ROUTER["🔀 Model Router — Cost & Latency Optimizer"]
        TASK_IN["Incoming LLM task\n+ complexity score"]

        subgraph CLASSIFY["Task Classifier"]
            CL1["Simple lookup\nIs this cached data?"]
            CL2["Structured extraction\nParse financial numbers"]
            CL3["Complex reasoning\nBull/Bear debate"]
            CL4["Forecasting\nPrice prediction"]
            CL5["Code generation\nStrategy coding"]
            CL6["Deep reasoning\nMacro analysis"]
        end

        subgraph MODELS_MAP["Model Assignments"]
            M1["Simple → approved low-cost model\nModel ID pinned in registry\nCost budgeted"]
            M2["Structured → approved extraction model\nSchema-constrained output\nCost budgeted"]
            M3["Complex → approved reasoning model\nModel ID pinned in registry\nCost budgeted"]
            M4["Forecast → validated Kronos version\nRegistry-controlled artifact\nCost budgeted"]
            M5["Coding/research → sandboxed model\nNever connected to execution\nCost budgeted"]
            M6["Deep reasoning → approved high-quality model\nManual promotion of model version\nCost budgeted"]
        end

        BUDGET_CHECK["Budget check\nAtomic request/daily/monthly limits\nAlert + deterministic fallback if over"]
    end

    TASK_IN --> CLASSIFY
    CL1 --> M1
    CL2 --> M2
    CL3 --> M3
    CL4 --> M4
    CL5 --> M5
    CL6 --> M6
    M1 & M2 & M3 & M4 & M5 & M6 --> BUDGET_CHECK
```

---

## 12. Workflow Engine (with failure recovery)

```mermaid
stateDiagram-v2
    [*] --> MARKET_OPENS : Scheduler trigger
    MARKET_OPENS --> DOWNLOAD_DATA : Start run
    DOWNLOAD_DATA --> DATA_FAILED : API error
    DATA_FAILED --> DOWNLOAD_DATA : Retry max 3
    DATA_FAILED --> USE_CACHED : Retries exhausted
    DOWNLOAD_DATA --> TECHNICAL_ANALYSIS : Fresh data
    USE_CACHED --> TECHNICAL_ANALYSIS : Only if cache within policy
    USE_CACHED --> HALT : Required data unavailable

    TECHNICAL_ANALYSIS --> AGENT_ANALYSIS : Analysis complete
    AGENT_ANALYSIS --> AGENT_TIMEOUT : Agent exceeds deadline
    AGENT_TIMEOUT --> AGENT_ANALYSIS : Retry with bounded fallback
    AGENT_ANALYSIS --> FORECAST : Required agents complete
    FORECAST --> RISK_SIM : Forecast complete
    RISK_SIM --> RISK_REJECTED : Risk limit fails
    RISK_REJECTED --> NOTIFY_SKIP : Log and notify
    RISK_SIM --> POLICY_GATE : Risk approved

    POLICY_GATE --> EXECUTE : APPROVED or MODIFIED
    POLICY_GATE --> DEFERRED : DEFER with expiry
    POLICY_GATE --> NOTIFY_SKIP : REJECTED
    DEFERRED --> POLICY_GATE : Re-evaluate after expiry

    EXECUTE --> ORDER_STATE : Submit with client_order_id
    ORDER_STATE --> EXEC_FAILED : Broker error
    EXEC_FAILED --> RECONCILE : Unknown status or timeout
    RECONCILE --> ORDER_STATE : Broker state confirmed; safe retry
    RECONCILE --> HALT : Ledger mismatch
    ORDER_STATE --> NOTIFY : Filled or terminal state

    NOTIFY --> JOURNAL : Record decision and execution
    JOURNAL --> LEARNING_LOOP : Score outcomes later
    LEARNING_LOOP --> [*] : Complete
    NOTIFY_SKIP --> [*] : Complete
    HALT --> [*] : Manual intervention required
```

---

## 13. Decision Logging (Full Audit Trail)

```mermaid
flowchart LR
    subgraph LOG_SCHEMA["📓 Decision Log Schema (per trade)"]

        subgraph INPUTS_LOG["Inputs Captured"]
            IL1["Timestamp · Ticker · Mode"]
            IL2["All raw data sources used"]
            IL3["Feature store snapshot"]
            IL4["Memory context retrieved"]
        end

        subgraph AGENT_LOG["Agent Outputs Captured"]
            AL1["Each agent: prompt sent"]
            AL2["Each agent: raw LLM response"]
            AL3["Each agent: parsed signal + confidence"]
            AL4["Model used · Token usage · Latency ms"]
            AL5["API sources queried"]
        end

        subgraph DECISION_LOG["Decision Captured"]
            DL1["Weighted vote calculation"]
            DL2["Risk simulation results"]
            DL3["Portfolio optimizer output"]
            DL4["Final signal + reasoning"]
            DL5["Explainability card"]
        end

        subgraph EXEC_LOG["Execution Captured"]
            EL1["Order sent · Time · Broker"]
            EL2["Fill price · Slippage · Commission"]
            EL3["Portfolio state after fill"]
        end

        subgraph OUTCOME_LOG["Outcome (strategy horizon)"]
            OL1["Point-in-time outcome at\nconfigured horizon"]
            OL2["Realized and mark-to-market P&L"]
            OL3["Which agents were right/wrong"]
            OL4["Calibration delta per agent"]
        end
    end
```

---

## 14. Security Layer

```mermaid
flowchart TD
    subgraph SEC["🔐 Security Layer"]

        subgraph SECRETS["Secrets Manager"]
            SM_TOOL["HashiCorp Vault\nor AWS Secrets Manager\n(local encrypted .env: development only)"]
            NO_PLAIN["❌ Zero plaintext secrets\nin code or logs"]
            ROTATE["API key rotation\nScheduled every 30 days"]
        end

        subgraph CREDS["Credential Management"]
            BROKER_ISO["Broker Isolation\nSeparate credentials per\nbroker, paper vs live"]
            PERM["Permission Manager\nANALYST · PAPER_TRADER\nLIVE_TRADER · ADMIN\nMFA for live mode"]
        end

        subgraph AUDIT["Audit System"]
            AUDIT_LOG["Immutable audit logs\nEvery API call and order logged\nTamper-evident hash chain\nTimestamped + signed"]
            RETENTION["Retention and deletion policy\nPII minimization\nAccess to audit log logged"]
            ALERT_SEC["Security alerts\nUnusual order size\nOff-hours execution\nAPI key misuse"]
        end

        subgraph NETWORK["Network Security"]
            NET1["All API calls over HTTPS/TLS"]
            NET2["Broker connections via\nVPN / private endpoints"]
            NET3["Rate limiting\nper-provider throttling\nIP allowlists where supported"]
        end
    end
```

---

## 15. Deployment & Monitoring Layer

```mermaid
flowchart TD
    subgraph DEPLOY["🚀 Deployment Layer"]

        subgraph CONTAINERS["Containerization"]
            DK["Docker\nEach component containerized\nReproducible builds"]
            DC_COMP["Docker Compose\nLocal dev:\ndocker compose up"]
            K8S["Kubernetes or managed containers\nProduction only when justified\nNo autoscaling for execution without controls"]
        end

        subgraph CICD["CI/CD Pipeline"]
            GHA["CI/CD\nPull request: tests + security scan\nBuild signed image\nStaging + smoke test\nManual production approval\nRollback previous version"]
        end

        subgraph MONITOR["Monitoring Stack"]
            PROM["Prometheus\nMetrics: latency · errors\nAgent accuracy · API costs\nTrade P&L · Uptime"]
            GRAF["Grafana Dashboards\n• Live portfolio P&L\n• Agent performance\n• API cost tracker\n• System health"]
            ALERTS["Alert Manager\nPagerDuty / Slack\nOn: downtime · high errors\nUnusual trades · Budget exceeded"]
        end

        subgraph HEALTH["Health Checks"]
            HC1["API connectivity checks\nevery 5 minutes"]
            HC2["Agent response time SLA\n< 30s per agent"]
            HC3["Data freshness checks\nNo stale cache"]
        end
    end
```

---

## 16. Evaluation Framework

```mermaid
flowchart TD
        subgraph EVAL["📊 Evaluation Framework"]

        subgraph BENCHMARKS["Benchmarks (every strategy measured against)"]
            direction LR
            BM1["S&P 500\nSPY Buy & Hold"]
            BM2["NASDAQ\nQQQ Buy & Hold"]
            BM3["Random\nMonkey dart trading"]
            BM4["Previous model version\nDid we improve?"]
            BM5["Risk-Free Rate\n3-month T-bill"]
        end

        subgraph METRICS["Performance Metrics"]
            direction LR
            MT1["Sharpe Ratio\nReturn / Volatility"]
            MT2["Calmar Ratio\nReturn / Max Drawdown"]
            MT3["Sortino Ratio\nReturn / Downside vol"]
            MT4["Max Drawdown\nPeak to trough"]
            MT5["Expectancy\nAvg win × win% − avg loss × loss%"]
            MT6["Profit Factor\nGross profit / Gross loss"]
            MT7["Alpha\nReturn above benchmark"]
            MT8["Beta\nMarket correlation"]
            MT9["Win Rate\n% profitable trades"]
            MT10["Turnover and costs\nFees · spread · impact"]
            MT11["Confidence intervals\nSample size and uncertainty"]
            MT12["Data leakage checks\nSurvivorship · look-ahead"]
        end

        subgraph AGENT_EVAL["Per-Agent Evaluation"]
            AE1["Accuracy and utility per agent\nover 30/90/365 days"]
            AE2["Calibration score and reliability\n'When calibrated probability is 80%,\nis outcome frequency near 80%?'"]
            AE3["Cost per correct call\n(token cost efficiency)"]
        end

        REPORT_EVAL["Weekly Eval Report\nGenerated every Sunday\nWith confidence intervals, costs,\ndrawdown and sample-size checks"]
    end

            BENCHMARKS & METRICS & AGENT_EVAL --> REPORT_EVAL
```

---

## 17. Architecture Decisions and Operating Contracts

The following contracts are mandatory. A component is not production-ready merely because its package exists in the file structure.

### 17.1 Execution and Order Lifecycle

Every order has a stable `client_order_id` and follows this state machine:

```text
CREATED → VALIDATED → RESERVED → SUBMITTED →
PARTIALLY_FILLED → FILLED
                    │       ├→ CANCEL_PENDING → CANCELLED
                    │       ├→ REJECTED
                    │       └→ EXPIRED
```

- `client_order_id` is idempotent across retries; the same request must never create a duplicate order.
- Cash, buying power, and exposure are atomically reserved before approval is sent to a broker.
- Partial fills update positions and reservations incrementally.
- The reconciler periodically compares broker orders, fills, balances, and positions with the local ledger.
- Reconciliation mismatches pause new live orders and create a high-priority alert.
- Kill switches exist at global, account, broker, strategy, and ticker levels.
- A broker timeout produces `UNKNOWN`, not an automatic retry. The system queries broker state first.

### 17.2 Policy Engine Contract

- Policies are schema-validated and versioned before activation; an invalid or unsigned policy snapshot is rejected.
- Lower numeric priority is evaluated first. Priorities must be unique within a policy set.
- `REJECT` is terminal. `DEFER` stores an expiry and a re-evaluation request. `MODIFY` creates a new signal revision.
- Modifications are bounded to three passes and must strictly change the signal; a loop or conflicting modification becomes `REJECTED`.
    - Live mode fails closed when policy evaluation, portfolio state, calendar data, or required market data is unavailable; exits and emergency risk controls remain separately available.
- Policy changes require an authenticated admin action, an audit record, and an atomic snapshot swap. Hot reload never mutates a snapshot currently being evaluated.
- The evaluator uses a fixed allowlisted operator DSL. It never executes arbitrary YAML, Python, or user-supplied expressions.

### 17.3 Durable Event Contract

Production uses Redis Streams with consumer groups. `AsyncIO Queue` is allowed only for single-process development and tests.

Every event includes:

```text
event_id · event_type · schema_version · occurred_at · producer
correlation_id · causation_id · aggregate_id · payload
```

- Consumers acknowledge only after durable processing.
- Handlers are idempotent and tolerate duplicate delivery.
- Failed events use bounded exponential backoff, then a dead-letter stream.
- Events are ordered per aggregate, not globally.
- The transactional outbox publishes database changes after commit; no critical order or fill event is emitted only from memory.

### 17.4 Data and Backtest Integrity

- All features are point-in-time and carry an `as_of` timestamp, source, revision, and quality status.
- Historical replay excludes future bars, revised macro releases, future corporate actions, delisted-symbol knowledge, and future news labels.
- Prices include corporate-action handling; simulations include spread, slippage, commissions, borrow costs, market impact, latency, and partial fills.
- Backtests use survivorship-bias-controlled universes and explicit data-source licensing.
- Walk-forward evaluation uses purging and an embargo between training and validation windows.
- Missing or stale required data produces `DEFERRED` or `REJECTED`, never a silently substituted value.
- Data sources have precedence, freshness limits, schema checks, and fallback behavior documented in the data layer.

### 17.5 Runtime Deployment Topology

```mermaid
flowchart LR
    CLIENT["Clients\nDashboard · CLI · MCP"] --> API["API service\nFastAPI"]
    API --> ORCH["Orchestrator workers"]
    SCHED["Scheduler"] --> ORCH
    ORCH --> BUS["Redis Streams\nDurable events"]
    ORCH --> DB["PostgreSQL\nLedger · audit · config"]
    ORCH --> VDB["Vector store"]
    ORCH --> DATA["Data providers"]
    BUS --> EXEC["Execution service\nPaper/live isolated"]
    EXEC --> BROKERS["Broker adapters"]
    EXEC --> DB
    API & ORCH & EXEC --> OTEL["OpenTelemetry"]
    OTEL --> OBS["Metrics · traces · alerts"]
    SECRETS["Secret manager"] --> API & ORCH & EXEC
```

- The API, scheduler, workers, and execution service are separate deployable processes even when initially shipped in one repository.
- PostgreSQL is the source of truth for orders, fills, positions, policies, audit records, and configuration versions.
- Redis is transport and cache, not the authoritative portfolio ledger.
- Model artifacts, raw historical data, and large reports use versioned object storage rather than the application database.
- Kubernetes is optional; Docker Compose is the local development topology. Production requires backups, migrations, health checks, and rollback runbooks.

### 17.6 Security and Access Control

- Roles are separated into `ANALYST`, `PAPER_TRADER`, `LIVE_TRADER`, and `ADMIN`; live trading requires MFA and an explicit mode switch.
- Paper and live broker credentials are separate accounts, stored in a production secret manager, and never exposed to analysis agents.
- Secrets, tokens, PII, and raw credentials are redacted before logs, traces, prompts, vector embeddings, and notifications.
- Webhooks are signed and replay-protected. API access uses short-lived tokens, scopes, rate limits, and TLS.
- Database backups are encrypted and tested for restore. Audit records are append-only, tamper-evident, retained according to policy, and access logged.
- Live mode requires an operator approval, a capital limit, a daily loss limit, a maximum order notional, and an emergency shutdown procedure.

### 17.7 Test and Promotion Gates

The `tests/` tree is executed in CI and includes unit, integration, contract, policy, execution, replay, security, and performance tests. Promotion requires:

- Policy boundary, modification-loop, fail-closed, and reload tests.
- Broker adapter contract tests plus duplicate, timeout, partial-fill, cancel/replace, and reconciliation tests.
- Historical replay leakage tests and deterministic seeded simulations.
- Portfolio invariant tests for cash, exposure, leverage, reservations, and drawdown.
- Shadow-mode comparison against the current production version.
- Out-of-sample performance with confidence intervals, drawdown limits, turnover/cost analysis, and a minimum observation period; Sharpe or win rate alone is insufficient.

### 17.8 Rollout and Live-Mode Gate

```text
BACKTEST → RESEARCH REVIEW → SHADOW MODE → PAPER TRADE →
MANUAL APPROVAL → SMALL CAPITAL CANARY → LIMITED LIVE → NORMAL LIVE
```

- Each stage has measurable entry and exit criteria recorded in the Version Registry.
- Failure, drift, reconciliation mismatch, policy outage, or limit breach automatically disables new live orders.
- Live promotion is never an automatic transition from paper trading.

---

## 18. Corrected Improvement Checklist

| Area | Status | Canonical location |
|---|---|---|
| Orchestration and workflow | Defined | `orchestrator.py`, `workflow/` |
| Durable event transport | Defined | `events/`, Redis Streams, outbox |
| Agent and strategy plugins | Defined | `registry/`, `agents/`, `strategies/` |
| Point-in-time data and replay | Defined | `data/`, `simulator/`, `backtesting/` |
| Policy Engine | Defined | `policy/`, schema-validated DSL |
| Order lifecycle and reconciliation | Defined | `execution/`, `brokers/`, `persistence/` |
| Risk, sizing, and portfolio limits | Defined | `risk/`, `portfolio_optimizer/` |
| Memory and model versioning | Defined | `memory/`, `versioning/` |
| Security and access control | Defined | `security/`, deployment contracts |
| Observability and operations | Defined | `tracing/`, `monitoring/`, `deployment/` |
| Testing and promotion gates | Defined | `tests/`, `evaluation/` |
| Controlled live rollout | Defined | Architecture Decisions, section 17.8 |
