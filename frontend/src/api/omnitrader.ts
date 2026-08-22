/* OmniTrader Bridge API client — proxy to the OmniTrader system. */

import { fetchJson } from "../lib/http";

const BASE = "/api/v1/omnitrader";

export interface OmniTraderHealth {
  connected: boolean;
  upstream?: {
    status: string;
    service: string;
    version: string;
    execution_mode: string;
  };
  error?: string;
}

export interface Portfolio {
  balance: number;
  equity: number;
  positions: Position[];
  total_pnl: number;
  total_trades: number;
}

export interface Position {
  ticker: string;
  quantity: number;
  entry_price: number;
  current_price: number;
  pnl: number;
  pnl_percent: number;
}

export interface JournalEntry {
  timestamp: string;
  ticker: string;
  action: string;
  result: string;
  pnl?: number;
  lessons?: string[];
}

export interface Policy {
  name: string;
  enabled: boolean;
  parameters: Record<string, unknown>;
}

export interface AnalysisResult {
  ticker: string;
  decision?: string;
  confidence?: number;
  [key: string]: unknown;
}

export interface DashboardData {
  portfolio: Portfolio;
  recent_trades: JournalEntry[];
  active_policies: Policy[];
}

export interface AnalysisPreview {
  ticker: string;
  recommendation: string;
  confidence: number;
  agents_polled: string[];
}

export async function checkHealth(): Promise<OmniTraderHealth> {
  return fetchJson<OmniTraderHealth>(`${BASE}/health`);
}

export async function getPortfolio(): Promise<Portfolio> {
  return fetchJson<Portfolio>(`${BASE}/portfolio`);
}

export async function getJournal(limit = 10): Promise<JournalEntry[]> {
  return fetchJson<JournalEntry[]>(`${BASE}/journal?limit=${limit}`);
}

export async function getPolicies(): Promise<Policy[]> {
  return fetchJson<Policy[]>(`${BASE}/policies`);
}

export async function getDashboard(): Promise<DashboardData> {
  return fetchJson<DashboardData>(`${BASE}/dashboard`);
}

export async function previewAnalysis(ticker: string): Promise<AnalysisPreview> {
  return fetchJson<AnalysisPreview>(`${BASE}/preview/${encodeURIComponent(ticker)}`);
}

export async function analyzeTicker(ticker: string): Promise<AnalysisResult> {
  return fetchJson<AnalysisResult>(`${BASE}/analyze/${encodeURIComponent(ticker)}`, {
    method: "POST",
  });
}
