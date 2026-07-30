/* Real-time Market Data API — live prices from Twelve Data / Yahoo Finance. */

const BASE = "/api/v1/market";

async function fetchJson<T>(url: string): Promise<T> {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`API ${res.status}`);
  return res.json();
}

export interface RealtimeQuote {
  symbol: string;
  bid: number;
  ask: number;
  last: number;
  volume: number;
  timestamp: string;
  source: string;
  error?: string;
}

export interface HistoricalCandle {
  symbol: string;
  timeframe: string;
  timestamp: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
}

export interface SymbolInfo {
  symbol: string;
  name: string;
  category: string;
}

export async function getRealtimeQuote(symbol: string): Promise<RealtimeQuote | null> {
  try {
    const data = await fetchJson<RealtimeQuote>(`${BASE}/quote/${encodeURIComponent(symbol)}`);
    return data.error ? null : data;
  } catch {
    return null;
  }
}

export async function getHistorical(
  symbol: string,
  timeframe: string = "15min",
  count: number = 200
): Promise<HistoricalCandle[]> {
  try {
    return await fetchJson<HistoricalCandle[]>(
      `${BASE}/history/${encodeURIComponent(symbol)}?timeframe=${timeframe}&count=${count}`
    );
  } catch {
    return [];
  }
}

export async function getRealtimeSymbols(): Promise<SymbolInfo[]> {
  try {
    return await fetchJson<SymbolInfo[]>(`${BASE}/symbols`);
  } catch {
    return [];
  }
}

export function createLiveStream(
  symbol: string,
  onTick: (tick: RealtimeQuote) => void,
  onError?: (error: Event) => void,
): WebSocket {
  const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
  const ws = new WebSocket(`${protocol}//${window.location.host}/api/v1/market/ws/live/${encodeURIComponent(symbol)}`);

  ws.onmessage = (event) => {
    try {
      const data = JSON.parse(event.data);
      if (!data.error) onTick(data);
    } catch {}
  };

  ws.onerror = onError || (() => {});
  return ws;
}
