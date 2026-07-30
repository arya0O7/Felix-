/* Watchlist — symbol monitoring with live prices and favorites. */

import { useState } from "react";
import { useHermesStore } from "../../store/hermesStore";

interface WatchItem {
  symbol: string;
  bid: number;
  ask: number;
  change: number;
  changePct: number;
  volume: number;
  favorite: boolean;
}

const INITIAL: WatchItem[] = [
  { symbol: "XAUUSD", bid: 2412.50, ask: 2412.80, change: 18.30, changePct: 0.76, volume: 142000, favorite: true },
  { symbol: "EURUSD", bid: 1.0842, ask: 1.0844, change: -0.0023, changePct: -0.21, volume: 89000, favorite: true },
  { symbol: "GBPUSD", bid: 1.2715, ask: 1.2717, change: 0.0008, changePct: 0.06, volume: 65000, favorite: false },
  { symbol: "USDJPY", bid: 157.42, ask: 157.44, change: 0.38, changePct: 0.24, volume: 78000, favorite: true },
  { symbol: "BTCUSD", bid: 117842, ask: 117858, change: 1240, changePct: 1.06, volume: 320000, favorite: false },
  { symbol: "US30", bid: 44125, ask: 44128, change: 215, changePct: 0.49, volume: 95000, favorite: true },
  { symbol: "AUDUSD", bid: 0.6512, ask: 0.6514, change: -0.0035, changePct: -0.54, volume: 45000, favorite: false },
  { symbol: "USDCAD", bid: 1.3645, ask: 1.3647, change: 0.0012, changePct: 0.09, volume: 38000, favorite: false },
  { symbol: "EURGBP", bid: 0.8528, ask: 0.8530, change: -0.0015, changePct: -0.18, volume: 32000, favorite: false },
  { symbol: "NZDUSD", bid: 0.5945, ask: 0.5947, change: 0.0008, changePct: 0.13, volume: 22000, favorite: false },
];

export default function Watchlist() {
  const [items, setItems] = useState(INITIAL);
  const [search, setSearch] = useState("");
  const [sort, setSort] = useState<"symbol" | "change">("change");
  const selectedSymbol = useHermesStore((s) => s.selectedSymbol);
  const setSelectedSymbol = useHermesStore((s) => s.setSelectedSymbol);

  const toggleFav = (sym: string) => {
    setItems((prev) => prev.map((i) => i.symbol === sym ? { ...i, favorite: !i.favorite } : i));
  };

  const filtered = items
    .filter((i) => i.symbol.toLowerCase().includes(search.toLowerCase()))
    .sort((a, b) => {
      if (sort === "change") return Math.abs(b.changePct) - Math.abs(a.changePct);
      return a.symbol.localeCompare(b.symbol);
    });

  return (
    <div style={{ display: "flex", flexDirection: "column", height: "100%" }}>
      <div style={{
        padding: "6px 8px", borderBottom: "1px solid rgba(0,212,255,0.1)",
        display: "flex", alignItems: "center", gap: 6,
      }}>
        <span style={{ fontSize: 9, color: "var(--jarvis-text-dim)", letterSpacing: 2, fontFamily: "'Orbitron', sans-serif" }}>
          WATCHLIST
        </span>
        <div style={{ flex: 1 }} />
        <button onClick={() => setSort(sort === "change" ? "symbol" : "change")}
          style={{ fontSize: 8, color: "var(--jarvis-text-dim)", background: "none", border: "none", cursor: "pointer" }}>
          {sort === "change" ? "▼ VOL" : "ABC"}
        </button>
      </div>

      <input value={search} onChange={(e) => setSearch(e.target.value)}
        placeholder="Search..."
        style={{
          margin: "4px 8px", padding: "3px 6px", fontSize: 10,
          background: "rgba(0,10,20,0.5)", border: "1px solid rgba(0,212,255,0.1)",
          color: "var(--jarvis-text)", fontFamily: "'Share Tech Mono', monospace", outline: "none",
        }}
      />

      <div style={{ flex: 1, overflowY: "auto" }}>
        {/* Favorites first */}
        {filtered.filter((i) => i.favorite).length > 0 && (
          <div style={{ padding: "2px 8px", fontSize: 8, color: "var(--jarvis-text-dim)", letterSpacing: 1 }}>
            ★ FAVORITES
          </div>
        )}
        {filtered.filter((i) => i.favorite).map((item) => (
          <WatchRow key={item.symbol} item={item} selected={item.symbol === selectedSymbol}
            onClick={() => setSelectedSymbol(item.symbol)} onToggleFav={() => toggleFav(item.symbol)} />
        ))}

        {filtered.filter((i) => !i.favorite).length > 0 && (
          <div style={{ padding: "2px 8px", fontSize: 8, color: "var(--jarvis-text-dim)", letterSpacing: 1, marginTop: 4 }}>
            ALL
          </div>
        )}
        {filtered.filter((i) => !i.favorite).map((item) => (
          <WatchRow key={item.symbol} item={item} selected={item.symbol === selectedSymbol}
            onClick={() => setSelectedSymbol(item.symbol)} onToggleFav={() => toggleFav(item.symbol)} />
        ))}
      </div>
    </div>
  );
}

function WatchRow({ item, selected, onClick, onToggleFav }: {
  item: WatchItem; selected: boolean; onClick: () => void; onToggleFav: () => void;
}) {
  const color = item.changePct > 0 ? "var(--jarvis-green)" : item.changePct < 0 ? "var(--jarvis-red)" : "var(--jarvis-text-dim)";
  return (
    <div onClick={onClick} style={{
      display: "grid", gridTemplateColumns: "1fr 60px 30px",
      padding: "3px 8px", cursor: "pointer", alignItems: "center",
      background: selected ? "rgba(0,212,255,0.08)" : "transparent",
      borderLeft: selected ? "2px solid var(--jarvis-cyan)" : "2px solid transparent",
    }}>
      <div>
        <span style={{ fontSize: 10, color: "var(--jarvis-text)", fontFamily: "'Share Tech Mono', monospace" }}>
          {item.symbol}
        </span>
        <span style={{ fontSize: 8, color: "var(--jarvis-text-dim)", marginLeft: 4 }}>
          vol:{(item.volume / 1000).toFixed(0)}k
        </span>
      </div>
      <div style={{ textAlign: "right" }}>
        <div style={{ fontSize: 10, color, fontFamily: "'Share Tech Mono', monospace" }}>
          {item.bid.toFixed(item.bid > 100 ? 2 : 4)}
        </div>
        <div style={{ fontSize: 8, color }}>{item.changePct > 0 ? "+" : ""}{item.changePct.toFixed(2)}%</div>
      </div>
      <button onClick={(e) => { e.stopPropagation(); onToggleFav(); }}
        style={{ fontSize: 10, background: "none", border: "none", cursor: "pointer", color: item.favorite ? "var(--jarvis-yellow)" : "var(--jarvis-text-dim)" }}>
        {item.favorite ? "★" : "☆"}
      </button>
    </div>
  );
}
