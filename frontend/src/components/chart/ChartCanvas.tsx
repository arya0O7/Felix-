import { useRef, useEffect, useState } from "react";
import { createChart, CandlestickSeries, LineSeries, AreaSeries, CrosshairMode, ColorType } from "lightweight-charts";
import { getHistorical, createLiveStream, type RealtimeQuote } from "../../api/realtime";
import { useHermesStore } from "../../store/hermesStore";

interface Props {
  mode: "canvas" | "tv";
  symbol: string;
  chartType: "candle" | "line" | "area" | "heikin_ashi";
  timeframe: string;
  overlays: {
    structure: boolean;
    smartMoney: boolean;
    evidence: boolean;
    scenarios: boolean;
    decisions: boolean;
    positions: boolean;
  };
}

const TV_SYMBOL_MAP: Record<string, string> = {
  XAUUSD: "OANDA:XAUUSD",
  "XAU/USD": "OANDA:XAUUSD",
  GOLD: "OANDA:XAUUSD",
  EURUSD: "FX:EURUSD",
  "EUR/USD": "FX:EURUSD",
  GBPUSD: "FX:GBPUSD",
  "GBP/USD": "FX:GBPUSD",
  USDJPY: "FX:USDJPY",
  "USD/JPY": "FX:USDJPY",
  BTCUSD: "BITSTAMP:BTCUSD",
  "BTC/USD": "BITSTAMP:BTCUSD",
  US30: "CURRENCYCOM:US30",
  AUDUSD: "FX:AUDUSD",
  USDCAD: "FX:USDCAD",
  EURGBP: "FX:EURGBP",
  NZDUSD: "FX:NZDUSD",
};

const TIMEFRAME_MAP: Record<string, string> = {
  M1: "1",
  M5: "5",
  M15: "15",
  M30: "30",
  H1: "60",
  H4: "240",
  D1: "D",
  W1: "W",
};

function calculateHeikinAshi(data: { time: number; open: number; high: number; low: number; close: number }[]) {
  if (data.length === 0) return [];
  const haData: typeof data = [];
  let prevHaOpen = data[0].open;
  let prevHaClose = data[0].close;

  for (let i = 0; i < data.length; i++) {
    const d = data[i];
    const haClose = (d.open + d.high + d.low + d.close) / 4;
    const haOpen = i === 0 ? (d.open + d.close) / 2 : (prevHaOpen + prevHaClose) / 2;
    const haHigh = Math.max(d.high, haOpen, haClose);
    const haLow = Math.min(d.low, haOpen, haClose);

    const roundVal = (v: number) => Math.round(v * 10000) / 10000;

    haData.push({
      time: d.time,
      open: roundVal(haOpen),
      high: roundVal(haHigh),
      low: roundVal(haLow),
      close: roundVal(haClose),
    });

    prevHaOpen = haOpen;
    prevHaClose = haClose;
  }
  return haData;
}

export default function ChartCanvas({ mode, symbol, chartType, timeframe, overlays }: Props) {
  const containerRef = useRef<HTMLDivElement>(null);
  const tvContainerRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<any>(null);
  const seriesRef = useRef<any>(null);
  const candleDataRef = useRef<any[]>([]);
  const [loading, setLoading] = useState(true);

  // --- TRADINGVIEW WIDGET RENDER ---
  const containerId = `tv_chart_${symbol.replace(/[^a-zA-Z0-9]/g, "")}`;
  useEffect(() => {
    if (mode !== "tv" || !tvContainerRef.current) return;

    tvContainerRef.current.innerHTML = "";
    const widgetDiv = document.createElement("div");
    widgetDiv.id = containerId;
    widgetDiv.style.width = "100%";
    widgetDiv.style.height = "100%";
    tvContainerRef.current.appendChild(widgetDiv);

    const tvSymbol = TV_SYMBOL_MAP[symbol.toUpperCase()] || `FX:${symbol.replace("/", "")}`;
    const interval = TIMEFRAME_MAP[timeframe] || "15";

    const initWidget = () => {
      if ((window as any).TradingView) {
        new (window as any).TradingView.widget({
          autosize: true,
          symbol: tvSymbol,
          interval: interval,
          timezone: "Etc/UTC",
          theme: "dark",
          style: "1",
          locale: "en",
          toolbar_bg: "#0a0a1a",
          enable_publishing: false,
          allow_symbol_change: true,
          container_id: containerId,
          hide_side_toolbar: false,
          save_image: true,
          backgroundColor: "rgba(10, 10, 26, 1)",
          gridColor: "rgba(0, 212, 255, 0.05)",
          studies: ["STD;EMA", "STD;RSI", "STD;MACD"],
        });
      }
    };

    if (!(window as any).TradingView) {
      const script = document.createElement("script");
      script.src = "https://s3.tradingview.com/tv.js";
      script.async = true;
      script.onload = initWidget;
      document.head.appendChild(script);
    } else {
      initWidget();
    }

    return () => {
      if (tvContainerRef.current) tvContainerRef.current.innerHTML = "";
    };
  }, [mode, symbol, timeframe, containerId]);

  // --- HUD CANVAS (LIGHTWEIGHT-CHARTS) RENDER ---
  useEffect(() => {
    if (mode !== "canvas" || !containerRef.current) return;

    const chart = createChart(containerRef.current, {
      layout: {
        background: { type: ColorType.Solid, color: "#0a0a1a" },
        textColor: "#4a5a7a",
        fontSize: 10,
      },
      grid: {
        vertLines: { color: "rgba(0,212,255,0.04)" },
        horzLines: { color: "rgba(0,212,255,0.04)" },
      },
      crosshair: { mode: CrosshairMode.Normal },
      timeScale: { borderColor: "rgba(0,212,255,0.1)", timeVisible: true },
      rightPriceScale: { borderColor: "rgba(0,212,255,0.1)" },
    });

    chartRef.current = chart;

    const handleResize = () => {
      if (containerRef.current) {
        chart.applyOptions({
          width: containerRef.current.clientWidth,
          height: containerRef.current.clientHeight,
        });
      }
    };
    window.addEventListener("resize", handleResize);
    handleResize();

    return () => {
      window.removeEventListener("resize", handleResize);
      chart.remove();
      chartRef.current = null;
      seriesRef.current = null;
    };
  }, [mode]);

  // Series Type Creation
  useEffect(() => {
    if (mode !== "canvas" || !chartRef.current) return;

    if (seriesRef.current) {
      chartRef.current.removeSeries(seriesRef.current);
      seriesRef.current = null;
    }

    if (chartType === "candle" || chartType === "heikin_ashi") {
      seriesRef.current = chartRef.current.addSeries(CandlestickSeries, {
        upColor: "#00ff88",
        downColor: "#ff0044",
        borderUpColor: "#00ff88",
        borderDownColor: "#ff0044",
        wickUpColor: "#00ff88",
        wickDownColor: "#ff0044",
      });
    } else if (chartType === "line") {
      seriesRef.current = chartRef.current.addSeries(LineSeries, { color: "#00d4ff", lineWidth: 2 });
    } else if (chartType === "area") {
      seriesRef.current = chartRef.current.addSeries(AreaSeries, {
        topColor: "rgba(0,212,255,0.3)",
        bottomColor: "rgba(0,212,255,0.02)",
        lineColor: "#00d4ff",
        lineWidth: 2,
      });
    }
  }, [mode, chartType]);

  // Historical Data Fetching & Setting
  useEffect(() => {
    if (mode !== "canvas" || !seriesRef.current) return;
    let mounted = true;
    setLoading(true);

    const fetchData = async () => {
      try {
        const tfMap: Record<string, string> = { M1: "1min", M5: "5min", M15: "15min", M30: "30min", H1: "1h", H4: "4h", D1: "1d", W1: "1wk" };
        const data = await getHistorical(symbol, tfMap[timeframe] || "15min", 200);
        if (!mounted || data.length === 0) {
          if (mounted) setLoading(false);
          return;
        }

        const seenTimes = new Set<number>();
        const rawChartData = data
          .map((d) => ({
            time: Math.floor(new Date(d.timestamp).getTime() / 1000) as any,
            open: d.open,
            high: d.high,
            low: d.low,
            close: d.close,
          }))
          .filter((d) => {
            if (!d.time || isNaN(d.time)) return false;
            if (seenTimes.has(d.time)) return false;
            seenTimes.add(d.time);
            return true;
          })
          .sort((a, b) => a.time - b.time);

        candleDataRef.current = rawChartData;
        const finalData = chartType === "heikin_ashi" ? calculateHeikinAshi(rawChartData) : rawChartData;

        if (seriesRef.current && finalData.length > 0) {
          seriesRef.current.setData(finalData);
          chartRef.current?.timeScale().fitContent();
        }
        if (mounted) setLoading(false);
      } catch (err) {
        console.error("HUD Chart data error:", err);
        if (mounted) setLoading(false);
      }
    };
    fetchData();
    return () => { mounted = false; };
  }, [mode, symbol, timeframe, chartType]);

  // Live WebSocket Tick Stream
  useEffect(() => {
    if (mode !== "canvas" || !seriesRef.current) return;
    let mounted = true;
    let ws: WebSocket | null = null;

    const connect = () => {
      ws = createLiveStream(
        symbol,
        (tick: RealtimeQuote) => {
          if (!mounted || !seriesRef.current) return;
          try {
            const time = Math.floor(Date.now() / 1000) as any;
            if (chartType === "candle" || chartType === "heikin_ashi") {
              seriesRef.current.update({ time, open: tick.bid, high: tick.bid, low: tick.bid, close: tick.bid });
            } else {
              seriesRef.current.update({ time, value: tick.bid });
            }
          } catch {}
        },
        () => {
          if (mounted) setTimeout(connect, 3000);
        }
      );
    };

    connect();

    return () => {
      mounted = false;
      if (ws) ws.close();
    };
  }, [mode, symbol, chartType]);

  const isScanning = useHermesStore((s) => s.isScanning);

  // Interactive Overlay Markers
  useEffect(() => {
    if (mode !== "canvas" || !seriesRef.current) return;

    if (!isScanning) {
      try { seriesRef.current.setMarkers([]); } catch {}
      return;
    }

    if (candleDataRef.current.length < 5) return;

    const candles = candleDataRef.current;
    const markers: any[] = [];
    const step = Math.floor(candles.length / 5);

    if (overlays.structure && step > 0) {
      const idx1 = Math.min(step, candles.length - 1);
      const idx2 = Math.min(step * 3, candles.length - 1);
      markers.push({ time: candles[idx1].time, position: "aboveBar", color: "#C39BD3", shape: "circle", text: "HH" });
      markers.push({ time: candles[idx2].time, position: "belowBar", color: "#C39BD3", shape: "circle", text: "LL" });
    }
    if (overlays.smartMoney && step > 0) {
      const idx = Math.min(step * 2, candles.length - 1);
      markers.push({ time: candles[idx].time, position: "aboveBar", color: "#00d4ff", shape: "square", text: "OB [Bullish]" });
    }
    if (overlays.evidence && step > 0) {
      const idx = Math.min(step * 4, candles.length - 1);
      markers.push({ time: candles[idx].time, position: "belowBar", color: "#ff6600", shape: "circle", text: "EVID: +82%" });
    }
    if (overlays.scenarios && candles.length > 2) {
      const idx = candles.length - 3;
      markers.push({ time: candles[idx].time, position: "aboveBar", color: "#ffcc00", shape: "arrowUp", text: "EXPANSION ↑" });
    }
    if (overlays.decisions && candles.length > 2) {
      const idx = candles.length - 2;
      markers.push({ time: candles[idx].time, position: "belowBar", color: "#00ff88", shape: "arrowUp", text: "BUY Candidate" });
    }
    if (overlays.positions && candles.length > 1) {
      const idx = candles.length - 1;
      markers.push({ time: candles[idx].time, position: "belowBar", color: "#00ff88", shape: "arrowUp", text: "ENTRY BUY" });
    }

    try {
      markers.sort((a, b) => a.time - b.time);
      seriesRef.current.setMarkers(markers);
    } catch {}
  }, [mode, isScanning, overlays, chartType, timeframe]);

  if (mode === "tv") {
    return (
      <div
        ref={tvContainerRef}
        style={{
          width: "100%",
          height: "100%",
          position: "relative",
          background: "#0a0a1a",
        }}
      />
    );
  }

  return (
    <div style={{ width: "100%", height: "100%", position: "relative" }}>
      {loading && (
        <div
          style={{
            position: "absolute",
            inset: 0,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            zIndex: 10,
            background: "rgba(10,10,26,0.8)",
            color: "var(--jarvis-cyan)",
            fontSize: 12,
            fontFamily: "'Share Tech Mono', monospace",
          }}
        >
          Loading {symbol} HUD canvas from broker...
        </div>
      )}
      <div ref={containerRef} style={{ width: "100%", height: "100%" }} />
    </div>
  );
}
