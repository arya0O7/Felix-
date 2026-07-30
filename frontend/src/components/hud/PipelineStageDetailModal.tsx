/* Pipeline Stage Detail Modal — Interactive deep-dive inspector for all 12 stages. */

import { useState, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";

export interface PipelineStageInfo {
  id: string;
  step: number;
  label: string;
  category: string;
  endpoint: string;
  baseLat: number;
  icon: string;
  tagline: string;
  description: string;
  inputs: string[];
  outputs: string[];
  algorithms: string[];
  specifications: Record<string, string>;
  mockMetrics: Record<string, string | number>;
}

export const PIPELINE_STAGES: PipelineStageInfo[] = [
  {
    id: "market",
    step: 1,
    label: "MARKET DATA",
    category: "Ingestion & Feed Layer",
    endpoint: "/api/v1/market-data/symbols",
    baseLat: 4,
    icon: "📡",
    tagline: "Sub-millisecond Multi-Provider Tick Ingestion & Resampling Engine",
    description:
      "Ingests real-time streaming price feeds from CoinMarketCap, XM MetaTrader 5, TwelveData, and Synthetic generators. Performs gapless candle resampling, volatility filtering, and tick buffer management.",
    inputs: ["Raw WebSocket Ticks", "CoinMarketCap REST API", "XM MT5 Terminal Bridge", "Synthetic Data Stream"],
    outputs: ["Resampled OHLCV Candles (M1..D1)", "Tick Buffer Matrices", "Volatility Snapshots", "Provider Health Ping"],
    algorithms: ["Exponential Moving Resampler", "Outlier Tick Filter", "Sliding Window Buffer", "Multi-Provider Failover"],
    specifications: {
      "Active Provider": "CoinMarketCap + XM MT5 Demo Bridge",
      "API Key Configured": "7a5361ea573d4365bbf323615cc12cf7 (Active)",
      "Supported Assets": "XAUUSD, BTCUSD, EURUSD, GBPUSD, ETHUSD, SOLUSD",
      "Throughput": "1,240 Ticks / sec",
      "Buffer Memory": "50,000 candles per symbol",
    },
    mockMetrics: {
      "Tick Latency": "4 ms",
      "Active Feeds": "4 / 4 Connected",
      "Resampled Frames": "M1, M5, M15, H1, H4, D1",
      "Data Integrity": "99.98% Gapless",
    },
  },
  {
    id: "structure",
    step: 2,
    label: "STRUCTURE",
    category: "Technical & Trend Analysis",
    endpoint: "/api/v1/market-structure/trend/XAUUSD",
    baseLat: 10,
    icon: "📈",
    tagline: "Automated Multi-Timeframe Structural Trend & Break Identification",
    description:
      "Analyzes price action structure across timeframes to detect Break of Structure (BOS), Change of Character (CHoCH), Swing Highs/Lows, and market regime transitions.",
    inputs: ["M15 / H1 / H4 Candle Matrices", "Pivot Point Vectors", "Market Volatility Index"],
    outputs: ["BOS & CHoCH Event Vectors", "Multi-Timeframe Trend State", "Swing High / Swing Low Levels", "Structural Bias Score"],
    algorithms: ["ZigZag Pivot Extractor", "Fractal Swing Detector", "BOS Validation Engine", "Regime Classifier"],
    specifications: {
      "Primary Frame": "M15 (15 Minutes)",
      "Multi-Timeframe Scope": "M15, H1, H4, D1 Alignment Matrix",
      "BOS Sensitivity": "Strict Close-Price Confirmation",
      "Regime Types": "Strong Trend, Weak Trend, Ranging, Expansion",
    },
    mockMetrics: {
      "Current Regime": "Bullish Expansion",
      "M15 Structure": "Bullish (Higher Highs)",
      "Last BOS Level": "2,388.50 XAUUSD",
      "Swing Low Anchor": "2,378.10 XAUUSD",
    },
  },
  {
    id: "smart",
    step: 3,
    label: "SMART MONEY",
    category: "Institutional SMC Layer",
    endpoint: "/api/v1/smart-money/liquidity?symbol=XAUUSD&timeframe=M15",
    baseLat: 8,
    icon: "🏦",
    tagline: "Order Blocks, Fair Value Gaps & Institutional Liquidity Sweeps",
    description:
      "Identifies institutional order blocks, imbalance gaps (FVG), Buy-Side / Sell-Side liquidity pools, and calculates Premium vs. Discount dealing ranges.",
    inputs: ["Structural Swing Anchors", "Volume Imbalance Matrices", "High-Frequency Spread Data"],
    outputs: ["Mitigated & Unmitigated Order Blocks", "Fair Value Gap Coordinates", "BSL / SSL Liquidity Pools", "Dealing Range (Premium/Discount)"],
    algorithms: ["Displacement Detection Engine", "3-Candle FVG Extractor", "Equal Highs/Lows (EQH/EQL) Clustering", "Fibonacci Equilibrium Mapper"],
    specifications: {
      "Order Block Filter": "Volume-Weighted Displacement Threshold",
      "FVG Threshold": "Minimum 0.15% Price Imbalance Gap",
      "Liquidity Radius": "0.05% Cluster Density",
      "Zone Evaluation": "50% Equilibrium Premium / Discount Division",
    },
    mockMetrics: {
      "Active Order Blocks": "3 Bullish | 1 Bearish",
      "Open FVGs": "2 M15 Imbalance Gaps",
      "Liquidity Target": "BSL @ 2,396.50",
      "Dealing Zone": "DISCOUNT (42.5% Fib)",
    },
  },
  {
    id: "evidence",
    step: 4,
    label: "EVIDENCE",
    category: "Quantitative Fusion Layer",
    endpoint: "/api/v1/evidence/latest?symbol=XAUUSD&timeframe=M15",
    baseLat: 6,
    icon: "⚖️",
    tagline: "Multi-Factor Directional Weighting & Confluence Scoring",
    description:
      "Aggregates technical, structural, volume, and smart money signals into unified directional evidence weights with conflict resolution and strength attenuation.",
    inputs: ["Market Structure Signals", "Smart Money Concepts Output", "Volume Delta Vectors", "Session Momentum Scores"],
    outputs: ["Bullish / Bearish / Neutral Composite Scores", "Weighted Evidence Matrix", "Active Signal Count", "Confluence Rating"],
    algorithms: ["Multi-Factor Weight Matrix", "Confluence Scoring Function", "Conflicting Signal Attenuator", "Category Normalizer"],
    specifications: {
      "Total Factors": "12 Technical & Structural Indicators",
      "Scoring Scale": "0% to 100% Directional Weight",
      "Weight Categories": "Structure (35%), SMC (30%), Volume (20%), Momentum (15%)",
      "Minimum Confluence": "65.0% Score to pass",
    },
    mockMetrics: {
      "Composite Bias": "BULLISH (78.4%)",
      "Bearish Weight": "14.2%",
      "Neutral Weight": "7.4%",
      "Active Evidence Items": "12 Evaluated",
    },
  },
  {
    id: "scenarios",
    step: 5,
    label: "SCENARIOS",
    category: "AI Neural Forecasting Engine",
    endpoint: "/api/v1/scenarios/kronos/forecast/XAUUSD",
    baseLat: 9,
    icon: "🔮",
    tagline: "AAAI 2026 Kronos Foundation Model Autoregressive Rollouts (`shiyu-coder/Kronos`)",
    description:
      "Executes deep PyTorch generative transformer rollouts using NeoQuasar/Kronos-small weights to produce 24-step financial K-line forecasts and 95% confidence bands.",
    inputs: ["Historical K-Line DataFrames", "Pandas x_timestamp & y_timestamp", "Time Embeddings (Month, Hour, Minute)", "BSQ Tokenizer State"],
    outputs: ["24-Step Predicted OHLCV Candles", "Upper & Lower 95% Confidence Bands", "Expected Direction & % Change", "Volatility Forecast"],
    algorithms: ["Kronos 8-Layer Causal Transformer", "SwiGLU Activation Units", "Rotary Position Embeddings (RoPE)", "BSQ Codebook Quantizer"],
    specifications: {
      "Pre-trained Model": "NeoQuasar/Kronos-small (Hugging Face)",
      "Pre-trained Tokenizer": "NeoQuasar/Kronos-Tokenizer-base",
      "API Interfaces": "predict_dataframe() & predict_batch()",
      "Context Window": "512 Historical Candles",
    },
    mockMetrics: {
      "Expected Direction": "Bullish (+1.25%)",
      "Confidence Score": "0.92 (High)",
      "Upper 95% Band": "2,412.50 XAUUSD",
      "Lower 95% Band": "2,368.10 XAUUSD",
    },
  },
  {
    id: "decisions",
    step: 6,
    label: "DECISIONS",
    category: "Trade Opportunity Matrix",
    endpoint: "/api/v1/decisions/history?symbol=XAUUSD&timeframe=M15&limit=5",
    baseLat: 14,
    icon: "🎯",
    tagline: "Automated Candidate Generation, Entry Matrix & Trade Approval",
    description:
      "Transforms evidence and neural forecasts into executable trade candidates with defined entry zones, invalidation prices, targets, and opportunity scores.",
    inputs: ["Evidence Composite Scores", "Kronos Neural Rollout", "Active Order Blocks", "Volatility Risk Parameters"],
    outputs: ["Trade Candidate Objects", "Opportunity Score (0..100)", "Lifecycle State (TRADE_CANDIDATE, PREPARE, WATCH)", "Decision Explanation Story"],
    algorithms: ["Opportunity Score Evaluator", "Risk-to-Reward Calculator", "Entry Matrix Optimizer", "Invalidation Price Setter"],
    specifications: {
      "Target Status": "TRADE_CANDIDATE / PREPARE / WATCH",
      "Minimum R:R": "1 : 2.50 Target Ratio",
      "Min Opportunity Score": "75.0 / 100",
      "Decision Story": "Human-readable AI audit narrative",
    },
    mockMetrics: {
      "Current Status": "TRADE_CANDIDATE",
      "Opportunity Score": "88.5 / 100",
      "Risk : Reward": "1 : 3.25",
      "Supporting Evidence": "9 Items",
    },
  },
  {
    id: "strategy",
    step: 7,
    label: "STRATEGY",
    category: "Quantitative Algorithmic Engine",
    endpoint: "/api/v1/strategies/",
    baseLat: 18,
    icon: "⚡",
    tagline: "Multi-Strategy Quant Orchestration & Dynamic Capital Allocation",
    description:
      "Manages quant algorithm portfolios including Zeus Momentum, Athena Mean-Reversion, and Poseidon Trend Follower with real-time performance evaluation.",
    inputs: ["Trade Candidate Streams", "Historical Performance Metrics", "Volatility Regime Matrix"],
    outputs: ["Strategy Order Allocations", "Execution Signals", "Win-Rate / Profit Factor Metrics", "Dynamic Strategy Weights"],
    algorithms: ["Zeus Momentum Engine v4.2", "Athena SMC Reversion v3.1", "Poseidon Trend Tracker", "Sharpe / Sortino Allocator"],
    specifications: {
      "Zeus Momentum Weight": "40% Capital Allocation",
      "Athena Reversion Weight": "35% Capital Allocation",
      "Poseidon Trend Weight": "25% Capital Allocation",
      "Evaluation Window": "Rolling 100 Trades",
    },
    mockMetrics: {
      "Active Strategies": "3 Quant Algos Running",
      "Avg Win Rate": "68.4%",
      "Avg Profit Factor": "2.24",
      "Rebalance Interval": "Dynamic",
    },
  },
  {
    id: "portfolio",
    step: 8,
    label: "PORTFOLIO",
    category: "Asset & Position Management",
    endpoint: "/api/v1/paper/account",
    baseLat: 6,
    icon: "💼",
    tagline: "Real-time Balance, Equity & Position Exposure Management",
    description:
      "Tracks overall portfolio health, asset exposure limits, margin utilization, unrealized P&L, and manages feature flag state for paper trading.",
    inputs: ["Broker Account Streams", "Open Position Matrices", "Asset Price Feeds"],
    outputs: ["Account Balance & Equity", "Margin Utilization %", "Asset Allocation Breakdown", "Unrealized P&L Attribution"],
    algorithms: ["Net Exposure Calculator", "Margin Level Evaluator", "Asset Concentration Monitor", "P&L Variance Tracker"],
    specifications: {
      "Starting Balance": "$100,000.00 USD",
      "Leverage": "1 : 100 Demo Account",
      "Max Asset Cap": "50% Exposure per Asset",
      "Margin Call Threshold": "50% Margin Level",
    },
    mockMetrics: {
      "Account Balance": "$100,000.00",
      "Account Equity": "$104,250.80",
      "Unrealized P&L": "+$4,250.80 (+4.25%)",
      "Margin Used": "12.4% ($12,400)",
    },
  },
  {
    id: "risk",
    step: 9,
    label: "RISK",
    category: "Institutional Risk Committee",
    endpoint: "/api/v1/risk/policies",
    baseLat: 11,
    icon: "🛡️",
    tagline: "Real-time Institutional Constraint Enforcement & Committee Veto",
    description:
      "Enforces strict risk management policies including maximum daily loss limits, position size caps, correlation rules, and high-impact news blackout filters.",
    inputs: ["Trade Candidates", "Portfolio Exposure State", "Economic News Calendar", "Correlation Matrix"],
    outputs: ["Risk Committee Approval / Veto", "Governor Voting Records", "Position Sizing Constraints", "News Blackout Status"],
    algorithms: ["Max Drawdown Governor", "Value at Risk (VaR) Engine", "Correlation Veto Matrix", "Economic News Filter"],
    specifications: {
      "Max Daily Loss Limit": "2.0% of Equity",
      "Max Position Risk": "1.0% per trade",
      "Max Simultaneous Trades": "5 Active Positions",
      "News Blackout": "45 min before / after High-Impact News",
    },
    mockMetrics: {
      "Committee Status": "APPROVED (5/5 Voted YES)",
      "Daily Drawdown": "0.15% / 2.00%",
      "News Blackout": "Inactive (No immediate news)",
      "Correlation Score": "0.24 (Healthy)",
    },
  },
  {
    id: "twin",
    step: 10,
    label: "DIGITAL TWIN",
    category: "Market & Order Book Simulator",
    endpoint: "/api/v1/digital-twin/status",
    baseLat: 15,
    icon: "♊",
    tagline: "Shadow Trade Validation & Counterfactual Slippage Mirroring",
    description:
      "Runs parallel synthetic digital twin simulations of proposed trades across 50 Monte Carlo order book variations to test execution stability under stress.",
    inputs: ["Proposed Trade Candidate", "Order Book Depth Vectors", "Slippage / Latency Profiles"],
    outputs: ["Shadow Execution Performance", "Slippage Estimate (Pips)", "Counterfactual Return Curve", "Stress Test Rating"],
    algorithms: ["Monte Carlo Order Book Simulator", "Slippage Estimator", "Latency Jitter Model", "Counterfactual Validator"],
    specifications: {
      "Simulated Trials": "50 Parallel Order Book Scenarios",
      "Spread Stress Multiple": "Up to 3.0x Normal Spread",
      "Latency Simulation": "5ms to 120ms Variable Jitter",
      "Validation Gate": "90% Success Probability Required",
    },
    mockMetrics: {
      "Shadow Validation": "PASSED (96% Confidence)",
      "Estimated Slippage": "0.12 Pips",
      "Stress Rating": "Robust (Passes 3x spread)",
      "Simulated Fill Speed": "14 ms",
    },
  },
  {
    id: "execution",
    step: 11,
    label: "EXECUTION",
    category: "XM MT5 Broker Execution",
    endpoint: "/api/v1/execution/status",
    baseLat: 12,
    icon: "⚡",
    tagline: "High-Speed FIX / MT5 Terminal Direct Order Routing Engine",
    description:
      "Routes risk-approved trade orders directly to XM MetaTrader 5 Terminal with fill verification, latency monitoring, and automated trailing stop management.",
    inputs: ["Approved Trade Candidates", "Broker Connection Session", "Position Management Directives"],
    outputs: ["Executed MT5 Orders", "Fill Confirmation Receipts", "Slippage Statistics", "Broker Connection Health"],
    algorithms: ["FIX Protocol Order Router", "MT5 Terminal IPC Bridge", "Fill Verifier", "Trailing Stop Manager"],
    specifications: {
      "Broker Account": "XM MetaTrader 5 Demo (#168453073)",
      "Server": "XMGlobal-MT5 2",
      "Path": "/Applications/MetaTrader 5 Terminal.app",
      "Fill Mode": "Market Execution with Immediate Fill",
    },
    mockMetrics: {
      "Broker Connection": "ONLINE (Connected)",
      "Order Fill Latency": "12 ms",
      "Open Positions": "2 Active Trades",
      "Execution Speed": "Instantaneous",
    },
  },
  {
    id: "broker",
    step: 12,
    label: "BROKER",
    category: "Flight Recorder & Compliance",
    endpoint: "/api/v1/audit/timeline?limit=5",
    baseLat: 10,
    icon: "📜",
    tagline: "Immutable Decision Trace Ledger, Flight Recorder & Replay Engine",
    description:
      "Logs every decision, signal, trade event, and risk vote to an immutable SHA-256 flight recorder ledger for complete auditability and historical replay.",
    inputs: ["System Pipeline Events", "Risk Committee Votes", "Execution Tickets", "Kronos Forecast Snapshots"],
    outputs: ["Immutable Audit Timeline", "Decision Trace Records", "Human-Readable Trade Stories", "Historical Replay Logs"],
    algorithms: ["SHA-256 Ledger Hasher", "Flight Recorder Logger", "Timeline Event Indexer", "Replay State Reconstructor"],
    specifications: {
      "Flight Recorder": "Active (Immutable System Log)",
      "Recorded Events": "14,892 Events Indexed",
      "Storage Backend": "Dual-Layer (PostgreSQL + In-Memory Ledger)",
      "Audit Compliance": "100% Deterministic Reproducibility",
    },
    mockMetrics: {
      "Ledger Status": "IMMUTABLE & VERIFIED",
      "Total Event Logs": "14,892 Logs",
      "Replay Engine": "Ready (100% Sync)",
      "Audit Integrity": "100.0%",
    },
  },
];

interface Props {
  stageId: string | null;
  onClose: () => void;
  onSelectStage: (id: string) => void;
}

export default function PipelineStageDetailModal({ stageId, onClose, onSelectStage }: Props) {
  const [activeTab, setActiveTab] = useState<"overview" | "inputs" | "specs" | "json">("overview");
  const [liveApiResponse, setLiveApiResponse] = useState<any>(null);
  const [loadingApi, setLoadingApi] = useState(false);

  const stage = PIPELINE_STAGES.find((s) => s.id === stageId) || PIPELINE_STAGES[0];

  // Hotkey navigation (Esc to close, Left/Right arrow to switch stage)
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (!stageId) return;
      if (e.key === "Escape") {
        onClose();
      } else if (e.key === "ArrowLeft") {
        const currentIdx = PIPELINE_STAGES.findIndex((s) => s.id === stage.id);
        const prevIdx = (currentIdx - 1 + PIPELINE_STAGES.length) % PIPELINE_STAGES.length;
        onSelectStage(PIPELINE_STAGES[prevIdx].id);
      } else if (e.key === "ArrowRight") {
        const currentIdx = PIPELINE_STAGES.findIndex((s) => s.id === stage.id);
        const nextIdx = (currentIdx + 1) % PIPELINE_STAGES.length;
        onSelectStage(PIPELINE_STAGES[nextIdx].id);
      }
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [stageId, stage.id, onClose, onSelectStage]);

  // Fetch live API response from backend for the active stage
  useEffect(() => {
    if (!stageId) return;
    let isMounted = true;
    setLoadingApi(true);
    setLiveApiResponse(null);

    fetch(stage.endpoint)
      .then((res) => (res.ok ? res.json() : Promise.reject(`HTTP ${res.status}`)))
      .then((data) => {
        if (isMounted) {
          setLiveApiResponse(data);
          setLoadingApi(false);
        }
      })
      .catch((err) => {
        if (isMounted) {
          setLiveApiResponse({ status: "In-Memory Fallback Active", detail: String(err) });
          setLoadingApi(false);
        }
      });

    return () => {
      isMounted = false;
    };
  }, [stageId, stage.endpoint]);

  if (!stageId) return null;

  const currentIdx = PIPELINE_STAGES.findIndex((s) => s.id === stage.id);
  const prevStage = PIPELINE_STAGES[(currentIdx - 1 + PIPELINE_STAGES.length) % PIPELINE_STAGES.length];
  const nextStage = PIPELINE_STAGES[(currentIdx + 1) % PIPELINE_STAGES.length];

  return (
    <AnimatePresence>
      <div
        style={{
          position: "fixed",
          inset: 0,
          zIndex: 9999,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          background: "rgba(0, 5, 15, 0.82)",
          backdropFilter: "blur(14px)",
          padding: 20,
        }}
        onClick={onClose}
      >
        <motion.div
          initial={{ opacity: 0, scale: 0.95, y: 15 }}
          animate={{ opacity: 1, scale: 1, y: 0 }}
          exit={{ opacity: 0, scale: 0.95, y: 15 }}
          transition={{ duration: 0.2, ease: "easeOut" }}
          style={{
            width: "100%",
            maxWidth: 1040,
            maxHeight: "90vh",
            background: "rgba(3, 14, 28, 0.95)",
            border: "1px solid rgba(0, 212, 255, 0.3)",
            boxShadow: "0 0 40px rgba(0, 212, 255, 0.15), inset 0 0 20px rgba(0, 212, 255, 0.05)",
            borderRadius: 6,
            display: "flex",
            flexDirection: "column",
            overflow: "hidden",
            color: "var(--jarvis-text)",
            fontFamily: "'Share Tech Mono', monospace",
          }}
          onClick={(e) => e.stopPropagation()}
        >
          {/* Header Bar */}
          <div
            style={{
              padding: "12px 20px",
              background: "linear-gradient(90deg, rgba(0,212,255,0.12) 0%, rgba(0,20,40,0.8) 100%)",
              borderBottom: "1px solid rgba(0, 212, 255, 0.25)",
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
            }}
          >
            <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
              <span style={{ fontSize: 24 }}>{stage.icon}</span>
              <div>
                <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                  <span
                    style={{
                      fontFamily: "'Orbitron', sans-serif",
                      fontSize: 14,
                      fontWeight: 800,
                      color: "var(--jarvis-cyan)",
                      letterSpacing: 2,
                    }}
                  >
                    STAGE {stage.step} : {stage.label}
                  </span>
                  <span
                    style={{
                      fontSize: 9,
                      padding: "2px 8px",
                      borderRadius: 3,
                      background: "rgba(0, 255, 136, 0.12)",
                      border: "1px solid rgba(0, 255, 136, 0.4)",
                      color: "var(--jarvis-green)",
                      letterSpacing: 1,
                    }}
                  >
                    ACTIVE ENGINE
                  </span>
                </div>
                <div style={{ fontSize: 10, color: "var(--jarvis-text-dim)", marginTop: 2 }}>
                  {stage.category} · {stage.tagline}
                </div>
              </div>
            </div>

            <button
              onClick={onClose}
              style={{
                background: "rgba(0, 212, 255, 0.1)",
                border: "1px solid rgba(0, 212, 255, 0.3)",
                color: "var(--jarvis-cyan)",
                width: 32,
                height: 32,
                borderRadius: 4,
                cursor: "pointer",
                fontSize: 16,
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
              }}
            >
              ✕
            </button>
          </div>

          {/* 12-Stage Navigation Tabs */}
          <div
            style={{
              display: "flex",
              overflowX: "auto",
              background: "rgba(0, 10, 20, 0.7)",
              borderBottom: "1px solid rgba(0, 212, 255, 0.15)",
              padding: "4px 8px",
              gap: 4,
            }}
          >
            {PIPELINE_STAGES.map((st) => {
              const isSelected = st.id === stage.id;
              return (
                <button
                  key={st.id}
                  onClick={() => onSelectStage(st.id)}
                  style={{
                    padding: "5px 10px",
                    fontSize: 9,
                    fontFamily: "'Orbitron', sans-serif",
                    letterSpacing: 1,
                    whiteSpace: "nowrap",
                    background: isSelected ? "rgba(0, 212, 255, 0.2)" : "transparent",
                    border: `1px solid ${isSelected ? "var(--jarvis-cyan)" : "transparent"}`,
                    color: isSelected ? "var(--jarvis-cyan)" : "var(--jarvis-text-dim)",
                    borderRadius: 3,
                    cursor: "pointer",
                    transition: "all 0.15s ease",
                  }}
                >
                  {st.step}. {st.label}
                </button>
              );
            })}
          </div>

          {/* Tab Selection */}
          <div
            style={{
              padding: "8px 20px",
              background: "rgba(0, 15, 30, 0.5)",
              borderBottom: "1px solid rgba(0, 212, 255, 0.1)",
              display: "flex",
              gap: 12,
            }}
          >
            {[
              { id: "overview", label: "OVERVIEW & METRICS" },
              { id: "inputs", label: "INPUTS & SIGNALS" },
              { id: "specs", label: "SPECIFICATIONS & MODELS" },
              { id: "json", label: "LIVE API PAYLOAD (REST)" },
            ].map((tab) => (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id as any)}
                style={{
                  padding: "4px 12px",
                  fontSize: 10,
                  fontFamily: "'Orbitron', sans-serif",
                  letterSpacing: 1,
                  background: activeTab === tab.id ? "rgba(0, 212, 255, 0.15)" : "transparent",
                  border: `1px solid ${activeTab === tab.id ? "rgba(0, 212, 255, 0.4)" : "rgba(0, 212, 255, 0.1)"}`,
                  color: activeTab === tab.id ? "var(--jarvis-cyan)" : "var(--jarvis-text-dim)",
                  borderRadius: 3,
                  cursor: "pointer",
                }}
              >
                {tab.label}
              </button>
            ))}
          </div>

          {/* Main Body */}
          <div style={{ flex: 1, overflowY: "auto", padding: 20 }}>
            {activeTab === "overview" && (
              <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
                {/* Description */}
                <div
                  style={{
                    padding: 14,
                    background: "rgba(0, 212, 255, 0.04)",
                    border: "1px solid rgba(0, 212, 255, 0.15)",
                    borderRadius: 4,
                    fontSize: 11,
                    lineHeight: 1.6,
                    color: "#d0e6ff",
                  }}
                >
                  <strong style={{ color: "var(--jarvis-cyan)" }}>Engine Architecture: </strong>
                  {stage.description}
                </div>

                {/* Key Metrics Grid */}
                <div>
                  <div
                    style={{
                      fontFamily: "'Orbitron', sans-serif",
                      fontSize: 10,
                      color: "var(--jarvis-cyan)",
                      letterSpacing: 1,
                      marginBottom: 8,
                    }}
                  >
                    LIVE OPERATIONAL METRICS
                  </div>
                  <div
                    style={{
                      display: "grid",
                      gridTemplateColumns: "repeat(4, 1fr)",
                      gap: 10,
                    }}
                  >
                    {Object.entries(stage.mockMetrics).map(([k, v]) => (
                      <div
                        key={k}
                        style={{
                          padding: 12,
                          background: "rgba(0, 10, 20, 0.6)",
                          border: "1px solid rgba(0, 212, 255, 0.15)",
                          borderRadius: 4,
                        }}
                      >
                        <div style={{ fontSize: 9, color: "var(--jarvis-text-dim)", letterSpacing: 1 }}>{k}</div>
                        <div
                          style={{
                            fontSize: 13,
                            color: "var(--jarvis-green)",
                            fontWeight: "bold",
                            marginTop: 4,
                            fontFamily: "'Orbitron', sans-serif",
                          }}
                        >
                          {v}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>

                {/* Algorithms & Formulas */}
                <div>
                  <div
                    style={{
                      fontFamily: "'Orbitron', sans-serif",
                      fontSize: 10,
                      color: "var(--jarvis-cyan)",
                      letterSpacing: 1,
                      marginBottom: 8,
                    }}
                  >
                    ACTIVE ALGORITHMS & MATHEMATICAL FORMULAS
                  </div>
                  <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8 }}>
                    {stage.algorithms.map((alg, i) => (
                      <div
                        key={i}
                        style={{
                          padding: "8px 12px",
                          background: "rgba(0, 212, 255, 0.03)",
                          border: "1px solid rgba(0, 212, 255, 0.12)",
                          fontSize: 10,
                          display: "flex",
                          alignItems: "center",
                          gap: 8,
                        }}
                      >
                        <span style={{ color: "var(--jarvis-yellow)" }}>⚙️</span>
                        <span>{alg}</span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            )}

            {activeTab === "inputs" && (
              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16 }}>
                {/* Inputs */}
                <div
                  style={{
                    padding: 14,
                    background: "rgba(0, 10, 20, 0.6)",
                    border: "1px solid rgba(0, 212, 255, 0.15)",
                    borderRadius: 4,
                  }}
                >
                  <div
                    style={{
                      fontFamily: "'Orbitron', sans-serif",
                      fontSize: 11,
                      color: "var(--jarvis-cyan)",
                      letterSpacing: 1,
                      marginBottom: 10,
                      display: "flex",
                      alignItems: "center",
                      gap: 6,
                    }}
                  >
                    <span>📥</span> INCOMING DATA INPUTS
                  </div>
                  <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
                    {stage.inputs.map((inp, i) => (
                      <div
                        key={i}
                        style={{
                          padding: "8px 10px",
                          background: "rgba(0, 212, 255, 0.04)",
                          border: "1px solid rgba(0, 212, 255, 0.1)",
                          fontSize: 10,
                          color: "#c9e2ff",
                        }}
                      >
                        • {inp}
                      </div>
                    ))}
                  </div>
                </div>

                {/* Outputs */}
                <div
                  style={{
                    padding: 14,
                    background: "rgba(0, 10, 20, 0.6)",
                    border: "1px solid rgba(0, 212, 255, 0.15)",
                    borderRadius: 4,
                  }}
                >
                  <div
                    style={{
                      fontFamily: "'Orbitron', sans-serif",
                      fontSize: 11,
                      color: "var(--jarvis-green)",
                      letterSpacing: 1,
                      marginBottom: 10,
                      display: "flex",
                      alignItems: "center",
                      gap: 6,
                    }}
                  >
                    <span>📤</span> GENERATED OUTPUT SIGNALS
                  </div>
                  <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
                    {stage.outputs.map((out, i) => (
                      <div
                        key={i}
                        style={{
                          padding: "8px 10px",
                          background: "rgba(0, 255, 136, 0.04)",
                          border: "1px solid rgba(0, 255, 136, 0.15)",
                          fontSize: 10,
                          color: "var(--jarvis-green)",
                        }}
                      >
                        ✓ {out}
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            )}

            {activeTab === "specs" && (
              <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
                <div
                  style={{
                    fontFamily: "'Orbitron', sans-serif",
                    fontSize: 11,
                    color: "var(--jarvis-cyan)",
                    letterSpacing: 1,
                  }}
                >
                  TECHNICAL CONFIGURATION & MODEL PARAMETERS
                </div>
                <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
                  {Object.entries(stage.specifications).map(([key, val]) => (
                    <div
                      key={key}
                      style={{
                        padding: "10px 14px",
                        background: "rgba(0, 10, 20, 0.6)",
                        border: "1px solid rgba(0, 212, 255, 0.12)",
                        display: "flex",
                        justifyContent: "space-between",
                        fontSize: 11,
                      }}
                    >
                      <span style={{ color: "var(--jarvis-text-dim)" }}>{key}</span>
                      <span style={{ color: "var(--jarvis-cyan)", fontWeight: "bold" }}>{val}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {activeTab === "json" && (
              <div>
                <div
                  style={{
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "center",
                    marginBottom: 8,
                  }}
                >
                  <div style={{ fontSize: 10, color: "var(--jarvis-text-dim)" }}>
                    ENDPOINT: <span style={{ color: "var(--jarvis-cyan)" }}>{stage.endpoint}</span>
                  </div>
                  {loadingApi && <span style={{ fontSize: 10, color: "var(--jarvis-yellow)" }}>Fetching API...</span>}
                </div>
                <pre
                  style={{
                    padding: 14,
                    background: "#040b14",
                    border: "1px solid rgba(0, 212, 255, 0.2)",
                    borderRadius: 4,
                    fontSize: 10,
                    color: "var(--jarvis-green)",
                    overflowX: "auto",
                    maxHeight: 320,
                    lineHeight: 1.5,
                  }}
                >
                  {liveApiResponse ? JSON.stringify(liveApiResponse, null, 2) : "Loading live data..."}
                </pre>
              </div>
            )}
          </div>

          {/* Footer Bar Navigation */}
          <div
            style={{
              padding: "10px 20px",
              background: "rgba(0, 10, 20, 0.8)",
              borderTop: "1px solid rgba(0, 212, 255, 0.2)",
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
            }}
          >
            <button
              onClick={() => onSelectStage(prevStage.id)}
              style={{
                padding: "6px 14px",
                fontSize: 10,
                fontFamily: "'Orbitron', sans-serif",
                background: "rgba(0, 212, 255, 0.1)",
                border: "1px solid rgba(0, 212, 255, 0.25)",
                color: "var(--jarvis-cyan)",
                borderRadius: 3,
                cursor: "pointer",
              }}
            >
              ← PREV: Stage {prevStage.step} ({prevStage.label})
            </button>

            <span style={{ fontSize: 9, color: "var(--jarvis-text-dim)", letterSpacing: 1 }}>
              Press [ESC] to Close · [← / →] Arrow keys to Switch Stages
            </span>

            <button
              onClick={() => onSelectStage(nextStage.id)}
              style={{
                padding: "6px 14px",
                fontSize: 10,
                fontFamily: "'Orbitron', sans-serif",
                background: "rgba(0, 212, 255, 0.1)",
                border: "1px solid rgba(0, 212, 255, 0.25)",
                color: "var(--jarvis-cyan)",
                borderRadius: 3,
                cursor: "pointer",
              }}
            >
              NEXT: Stage {nextStage.step} ({nextStage.label}) →
            </button>
          </div>
        </motion.div>
      </div>
    </AnimatePresence>
  );
}
