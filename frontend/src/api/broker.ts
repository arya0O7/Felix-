/* Broker API client (Phase 21). */

import { fetchJson } from "../lib/http";

const BASE = "/api/v1/broker";

export async function getStatus() {
  return fetchJson<{
    state: string;
    uptime_seconds: number;
    reconnect_count: number;
    symbols_available: number;
    last_error: string | null;
  }>(`${BASE}/status`);
}

export async function getAccount() {
  return fetchJson<{
    login: number;
    server?: string;
    balance: number;
    equity: number;
    margin: number;
    margin_free: number;
    margin_level: number;
    profit: number;
    currency: string;
    leverage: number;
    is_demo: boolean;
  }>(`${BASE}/account`);
}

export async function getPositions() {
  return fetchJson<Array<{
    ticket: number;
    symbol: string;
    side: string;
    volume: number;
    profit: number;
    price_open: number;
    price_current: number;
  }>>(`${BASE}/positions`);
}

export async function getMetrics() {
  return fetchJson<{
    connection_state: string;
    uptime_hours: number;
    reconnect_count: number;
    total_orders: number;
    successful_orders: number;
    failed_orders: number;
    tick_count: number;
    avg_spread: number;
  }>(`${BASE}/metrics`);
}

export async function reconnect() {
  return fetchJson<{ status: string }>(`${BASE}/reconnect`, { method: "POST" });
}

export async function resync() {
  return fetchJson<{ status: string }>(`${BASE}/resync`, { method: "POST" });
}
