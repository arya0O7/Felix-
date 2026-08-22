/* Market Data API — real tick and candle data from MT5 broker. */

import { fetchJson } from "../lib/http";

const BASE = "/api/v1/broker";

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
