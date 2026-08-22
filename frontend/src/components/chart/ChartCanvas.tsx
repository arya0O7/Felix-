import { useRef, useEffect, useState } from "react";
import {
  createChart,
  CandlestickSeries,
  LineSeries,
  AreaSeries,
  CrosshairMode,
  ColorType,
  type IChartApi,
  type ISeriesApi,
  type SeriesType,
  type UTCTimestamp,
  type CandlestickData,
} from "lightweight-charts";
import { getHistorical, createLiveStream, type RealtimeQuote } from "../../api/realtime";
import { useHermesStore } from "../../store/hermesStore";
import { useTradingViewWidget } from "./useTradingViewWidget";
import { buildOverlayMarkers, type OverlayToggles } from "./buildOverlayMarkers";

type ChartType = "candle" | "line" | "area" | "heikin_ashi";

interface Props {
  mode: "canvas" | "tv";
  symbol: string;
  chartType: ChartType;
  timeframe: string;
  overlays: OverlayToggles;
}

function toUtcSeconds(isoTimestamp: string): UTCTimestamp {
  return Math.floor(new Date(isoTimestamp).getTime() / 1000) as UTCTimestamp;
}

function calculateHeikinAshi(data: CandlestickData<UTCTimestamp>[]): CandlestickData<UTCTimestamp>[] {
  if (data.length === 0) return [];
  const haData: CandlestickData<UTCTimestamp>[] = [];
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

const CHART_OPTIONS = {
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
} as const;

export default function ChartCanvas({ mode, symbol, chartType, timeframe, overlays }: Props) {
  const containerRef = useRef<HTMLDivElement>(null);
  const tvContainerRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<IChartApi | null>(null);
  const seriesRef = useRef<ISeriesApi<SeriesType> | null>(null);
  const candleDataRef = useRef<CandlestickData<UTCTimestamp>[]>([]);
  const [loading, setLoading] = useState(true);

  // --- TRADINGVIEW WIDGET RENDER ---
  useTradingViewWidget(tvContainerRef, mode === "tv", symbol, timeframe);

  // --- HUD CANVAS (LIGHTWEIGHT-CHARTS) RENDER ---
  useEffect(() => {
    if (mode !== "canvas" || !containerRef.current) return;

    const chart = createChart(containerRef.current, CHART_OPTIONS);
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
            time: toUtcSeconds(d.timestamp),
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
            const time = Math.floor(Date.now() / 1000) as UTCTimestamp;
            if (chartType === "candle" || chartType === "heikin_ashi") {
              seriesRef.current.update({ time, open: tick.bid, high: tick.bid, low: tick.bid, close: tick.bid });
            } else {
              seriesRef.current.update({ time, value: tick.bid });
            }
          } catch {
            // Series type mismatch on transition — ignore the tick.
          }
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

    const legacy = seriesRef.current as unknown as {
      setMarkers?: (m: ReturnType<typeof buildOverlayMarkers>) => void;
    };
    // setMarkers was removed in lightweight-charts v5; markers are best-effort.
    legacy.setMarkers?.(
      isScanning ? buildOverlayMarkers(candleDataRef.current, overlays) : []
    );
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
