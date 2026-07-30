/* Market Data API — real tick and candle data from MT5 broker. */

const BASE = "/api/v1/broker";

async function fetchJson<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, init);
  if (!res.ok) throw new Error(`API ${res.status}: ${await res.text()}`);
  return res.json();
}

export interface Tick {
  symbol: string;
  bid: number;
  ask: number;
  last: number;
  volume: number;
  timestamp: string;
  error?: string;
}

export interface Candle {
  symbol: string;
  timeframe: string;
  timestamp: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
}

export async function getTick(symbol: string): Promise<Tick | null> {
  try {
    const data = await fetchJson<Tick>(`${BASE}/tick/${encodeURIComponent(symbol)}`);
    return data.error ? null : data;
  } catch {
    return null;
  }
}

export async function getCandles(
  symbol: string,
  timeframe: number = 15,
  count: number = 100
): Promise<Candle[]> {
  try {
    return await fetchJson<Candle[]>(
      `${BASE}/candles/${encodeURIComponent(symbol)}?timeframe=${timeframe}&count=${count}`
    );
  } catch {
    return [];
  }
}
