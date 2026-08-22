/* TradingView widget embedding — extracted from ChartCanvas. */

import { useEffect, type RefObject } from "react";

declare global {
  interface Window {
    TradingView?: {
      widget: new (options: Record<string, unknown>) => unknown;
    };
  }
}

const TV_SCRIPT_SRC = "https://s3.tradingview.com/tv.js";

export const TV_SYMBOL_MAP: Record<string, string> = {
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

export const TIMEFRAME_MAP: Record<string, string> = {
  M1: "1",
  M5: "5",
  M15: "15",
  M30: "30",
  H1: "60",
  H4: "240",
  D1: "D",
  W1: "W",
};

function initTradingViewWidget(
  containerId: string,
  tvSymbol: string,
  interval: string
): void {
  if (!window.TradingView) return;
  new window.TradingView.widget({
    autosize: true,
    symbol: tvSymbol,
    interval,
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

/**
 * Embed a TradingView chart widget into `containerRef.current`.
 * Loads the tv.js script once; re-renders on symbol/timeframe changes.
 */
export function useTradingViewWidget(
  containerRef: RefObject<HTMLDivElement | null>,
  active: boolean,
  symbol: string,
  timeframe: string
): void {
  const containerId = `tv_chart_${symbol.replace(/[^a-zA-Z0-9]/g, "")}`;

  useEffect(() => {
    const tvNode = containerRef.current;
    if (!active || !tvNode) return;

    tvNode.innerHTML = "";
    const widgetDiv = document.createElement("div");
    widgetDiv.id = containerId;
    widgetDiv.style.width = "100%";
    widgetDiv.style.height = "100%";
    tvNode.appendChild(widgetDiv);

    const tvSymbol = TV_SYMBOL_MAP[symbol.toUpperCase()] || `FX:${symbol.replace("/", "")}`;
    const interval = TIMEFRAME_MAP[timeframe] || "15";
    const initWidget = () => initTradingViewWidget(containerId, tvSymbol, interval);

    if (!window.TradingView) {
      const script = document.createElement("script");
      script.src = TV_SCRIPT_SRC;
      script.async = true;
      script.onload = initWidget;
      document.head.appendChild(script);
    } else {
      initWidget();
    }

    return () => {
      tvNode.innerHTML = "";
    };
  }, [active, symbol, timeframe, containerId, containerRef]);
}
