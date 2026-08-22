/* XM MT5 Broker Dashboard (Phase 21). */

import { useState, useEffect, useCallback } from "react";
import {
  getStatus, getAccount, getPositions, getMetrics,
  reconnect, resync,
} from "../api/broker";

type Tab = "overview" | "positions" | "metrics";

type Status = Awaited<ReturnType<typeof getStatus>>;
type Account = Awaited<ReturnType<typeof getAccount>>;
type Position = Awaited<ReturnType<typeof getPositions>>[number];
type Metrics = Awaited<ReturnType<typeof getMetrics>>;

export default function BrokerDashboard() {
  const [tab, setTab] = useState<Tab>("overview");
  const [status, setStatus] = useState<Status | null>(null);
  const [account, setAccount] = useState<Account | null>(null);
  const [positions, setPositions] = useState<Position[]>([]);
  const [metrics, setMetrics] = useState<Metrics | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [actionMsg, setActionMsg] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [s, a, p, m] = await Promise.all([
        getStatus(), getAccount(), getPositions(), getMetrics(),
      ]);
      setStatus(s);
      setAccount(a);
      setPositions(p);
      setMetrics(m);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  const handleReconnect = async () => {
    setActionMsg("Reconnecting...");
    await reconnect();
    await load();
    setActionMsg("Reconnected");
    setTimeout(() => setActionMsg(null), 2000);
  };

  const handleResync = async () => {
    setActionMsg("Resyncing...");
    await resync();
    await load();
    setActionMsg("Synced");
    setTimeout(() => setActionMsg(null), 2000);
  };

  const stateColor = (s: string) => {
    const colors: Record<string, string> = {
      connected: "#4ECDC4", disconnected: "#E74C3C",
      reconnecting: "#F7DC6F", connecting: "#45B7D1",
      authentication_failed: "#E74C3C", initializing: "#888",
    };
    return colors[s] || "#888";
  };

  const fmtTime = (s: number) => {
    const h = Math.floor(s / 3600);
    const m = Math.floor((s % 3600) / 60);
    return `${h}h ${m}m`;
  };

  return (
    <div style={{ padding: 20, maxWidth: 900, margin: "0 auto", color: "#eee" }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 20 }}>
        <h2 style={{ margin: 0 }}>🔌 XM MT5 Broker</h2>

        {/* Connection indicator */}
        {status && (
          <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <div style={{ width: 10, height: 10, borderRadius: "50%", background: stateColor(status.state) }} />
            <span style={{ fontSize: 13, textTransform: "capitalize" }}>{status.state}</span>
            {status.state === "connected" && (
              <span style={{ color: "#888", fontSize: 12 }}>· {fmtTime(status.uptime_seconds)} uptime</span>
            )}
          </div>
        )}
      </div>

      {/* Tab bar */}
      <div style={{ display: "flex", gap: 8, marginBottom: 16 }}>
        {(["overview", "positions", "metrics"] as Tab[]).map((t) => (
          <button key={t} onClick={() => setTab(t)}
            style={{
              padding: "6px 16px", borderRadius: 4, border: "none",
              background: tab === t ? "#4ECDC4" : "#333",
              color: tab === t ? "#111" : "#888", cursor: "pointer",
              textTransform: "capitalize",
            }}
          >{t}</button>
        ))}
        <div style={{ flex: 1 }} />
        <button onClick={handleReconnect}
          style={{ padding: "6px 12px", borderRadius: 4, border: "none", background: "#45B7D1", color: "#111", cursor: "pointer", fontSize: 12 }}
        >Reconnect</button>
        <button onClick={handleResync}
          style={{ padding: "6px 12px", borderRadius: 4, border: "none", background: "#F7DC6F", color: "#111", cursor: "pointer", fontSize: 12 }}
        >Resync</button>
      </div>

      {actionMsg && (
        <div style={{ padding: "6px 12px", background: "#16213e", borderRadius: 4, marginBottom: 12, fontSize: 13, color: "#4ECDC4" }}>
          {actionMsg}
        </div>
      )}

      {error && (
        <div style={{ padding: "12px 16px", background: "#2c1a1a", borderRadius: 6, marginBottom: 12, color: "#E74C3C", fontSize: 13 }}>
          {error}
        </div>
      )}

      {loading && !error && (
        <div style={{ color: "#888", padding: 20, textAlign: "center" }}>Loading...</div>
      )}

      {/* Overview tab */}
      {tab === "overview" && account && (
        <>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 12, marginBottom: 16 }}>
            <StatCard label="Balance" value={(account.balance ?? 0).toLocaleString()} sub={`${account.currency ?? ""}`} color="#4ECDC4" />
            <StatCard label="Equity" value={(account.equity ?? 0).toLocaleString()} sub={`${account.currency ?? ""}`} color="#45B7D1" />
            <StatCard label="Free Margin" value={(account.margin_free ?? 0).toLocaleString()} color="#F7DC6F" />
            <StatCard label="Profit" value={`${(account.profit ?? 0) >= 0 ? "+" : ""}${(account.profit ?? 0).toFixed(2)}`} color={(account.profit ?? 0) >= 0 ? "#2ECC71" : "#E74C3C"} />
          </div>

          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12 }}>
            <div style={{ background: "#16213e", padding: 12, borderRadius: 6 }}>
              <div style={{ color: "#888", fontSize: 11, textTransform: "uppercase", marginBottom: 8 }}>Account</div>
              <InfoRow label="Login" value={`${account.login ?? 0}`} />
              <InfoRow label="Server" value={account.server || "—"} />
              <InfoRow label="Leverage" value={`1:${account.leverage ?? 100}`} />
              <InfoRow label="Type" value={account.is_demo ? "Demo" : "Real"} />
              <InfoRow label="Currency" value={account.currency ?? "USD"} />
            </div>

            <div style={{ background: "#16213e", padding: 12, borderRadius: 6 }}>
              <div style={{ color: "#888", fontSize: 11, textTransform: "uppercase", marginBottom: 8 }}>Margin</div>
              <InfoRow label="Used Margin" value={(account.margin ?? 0).toFixed(2)} />
              <InfoRow label="Free Margin" value={(account.margin_free ?? 0).toFixed(2)} />
              <InfoRow label="Margin Level" value={`${(account.margin_level ?? 0).toFixed(2)}%`} />
            </div>
          </div>
        </>
      )}

      {/* Positions tab */}
      {tab === "positions" && (
        <div>
          {positions.length === 0 ? (
            <div style={{ color: "#888", padding: 20, textAlign: "center" }}>No open positions</div>
          ) : (
            <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 13 }}>
              <thead>
                <tr style={{ borderBottom: "1px solid #333", color: "#888" }}>
                  <th style={{ padding: "8px 4px", textAlign: "left" }}>Symbol</th>
                  <th style={{ padding: "8px 4px", textAlign: "left" }}>Side</th>
                  <th style={{ padding: "8px 4px", textAlign: "right" }}>Volume</th>
                  <th style={{ padding: "8px 4px", textAlign: "right" }}>Entry</th>
                  <th style={{ padding: "8px 4px", textAlign: "right" }}>Current</th>
                  <th style={{ padding: "8px 4px", textAlign: "right" }}>Profit</th>
                </tr>
              </thead>
              <tbody>
                {positions.map((p, i) => (
                  <tr key={p.ticket || i} style={{ borderBottom: "1px solid #222" }}>
                    <td style={{ padding: "8px 4px" }}>{p.symbol}</td>
                    <td style={{ padding: "8px 4px", textTransform: "uppercase", color: p.side === "buy" ? "#4ECDC4" : "#E74C3C" }}>{p.side}</td>
                    <td style={{ padding: "8px 4px", textAlign: "right" }}>{p.volume}</td>
                    <td style={{ padding: "8px 4px", textAlign: "right" }}>{p.price_open?.toFixed(5)}</td>
                    <td style={{ padding: "8px 4px", textAlign: "right" }}>{p.price_current?.toFixed(5)}</td>
                    <td style={{ padding: "8px 4px", textAlign: "right", color: (p.profit || 0) >= 0 ? "#2ECC71" : "#E74C3C" }}>
                      {(p.profit || 0).toFixed(2)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}

      {/* Metrics tab */}
      {tab === "metrics" && metrics && (
        <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 12 }}>
          <StatCard label="Orders (total)" value={metrics.total_orders} color="#4ECDC4" />
          <StatCard label="Successful" value={metrics.successful_orders} color="#2ECC71" />
          <StatCard label="Failed" value={metrics.failed_orders} color={metrics.failed_orders > 0 ? "#E74C3C" : "#888"} />
          <StatCard label="Ticks Received" value={metrics.tick_count?.toLocaleString()} color="#45B7D1" />
          <StatCard label="Reconnects" value={metrics.reconnect_count} color={metrics.reconnect_count > 0 ? "#F7DC6F" : "#888"} />
          <StatCard label="Uptime" value={`${metrics.uptime_hours?.toFixed(1)}h`} color="#C39BD3" />
        </div>
      )}
    </div>
  );
}

function StatCard({ label, value, sub, color }: { label: string; value: string | number; sub?: string; color: string }) {
  return (
    <div style={{ background: "#16213e", padding: "12px 16px", borderRadius: 6, borderLeft: `3px solid ${color}` }}>
      <div style={{ color: "#888", fontSize: 10, textTransform: "uppercase", marginBottom: 4 }}>{label}</div>
      <div style={{ color: "#eee", fontSize: 18, fontWeight: 700 }}>{value}</div>
      {sub && <div style={{ color: "#666", fontSize: 11 }}>{sub}</div>}
    </div>
  );
}

function InfoRow({ label, value }: { label: string; value: string }) {
  return (
    <div style={{ display: "flex", justifyContent: "space-between", padding: "3px 0", fontSize: 12 }}>
      <span style={{ color: "#888" }}>{label}</span>
      <span style={{ color: "#ddd" }}>{value}</span>
    </div>
  );
}
