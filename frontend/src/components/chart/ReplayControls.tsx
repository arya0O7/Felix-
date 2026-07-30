/* Replay Controls — integrated timeline bar for historical replay. */

import { useState, useEffect } from "react";

export default function ReplayControls() {
  const [isPlaying, setIsPlaying] = useState(false);
  const [speed, setSpeed] = useState(1);
  const [position, setPosition] = useState(85);
  const [timestamp] = useState("2026-07-21 14:30 UTC");

  useEffect(() => {
    if (!isPlaying) return;
    const t = setInterval(() => {
      setPosition((p) => {
        if (p >= 100) { setIsPlaying(false); return 100; }
        return p + speed * 0.5;
      });
    }, 100);
    return () => clearInterval(t);
  }, [isPlaying, speed]);

  return (
    <div style={{
      display: "flex", alignItems: "center", gap: 12, padding: "0 16px",
      background: "rgba(0,15,30,0.6)", height: 44,
      fontFamily: "'Share Tech Mono', monospace",
    }}>
      {/* Play controls */}
      <button onClick={() => setIsPlaying(!isPlaying)}
        style={{ fontSize: 14, background: "none", border: "none", color: "var(--jarvis-cyan)", cursor: "pointer" }}>
        {isPlaying ? "⏸" : "▶"}
      </button>
      <button onClick={() => setPosition(Math.max(0, position - 2))}
        style={{ fontSize: 12, background: "none", border: "none", color: "var(--jarvis-text-dim)", cursor: "pointer" }}>
        ⏮
      </button>
      <button onClick={() => setPosition(Math.max(0, position - 1))}
        style={{ fontSize: 12, background: "none", border: "none", color: "var(--jarvis-text-dim)", cursor: "pointer" }}>
        ◀
      </button>
      <button onClick={() => setPosition(Math.min(100, position + 1))}
        style={{ fontSize: 12, background: "none", border: "none", color: "var(--jarvis-text-dim)", cursor: "pointer" }}>
        ▶
      </button>
      <button onClick={() => setPosition(Math.min(100, position + 2))}
        style={{ fontSize: 12, background: "none", border: "none", color: "var(--jarvis-text-dim)", cursor: "pointer" }}>
        ⏭
      </button>

      {/* Speed */}
      <div style={{ display: "flex", gap: 2 }}>
        {[0.5, 1, 2, 5, 10].map((s) => (
          <button key={s} onClick={() => setSpeed(s)}
            style={{
              padding: "2px 5px", fontSize: 9, border: "1px solid",
              borderColor: speed === s ? "var(--jarvis-cyan)" : "rgba(0,212,255,0.1)",
              background: speed === s ? "rgba(0,212,255,0.1)" : "transparent",
              color: speed === s ? "var(--jarvis-cyan)" : "var(--jarvis-text-dim)",
              cursor: "pointer",
            }}>
            {s}x
          </button>
        ))}
      </div>

      {/* Timeline slider */}
      <div style={{ flex: 1, position: "relative", height: 20 }}>
        <input type="range" min={0} max={100} value={position}
          onChange={(e) => setPosition(Number(e.target.value))}
          style={{
            width: "100%", height: 3, appearance: "none",
            background: `linear-gradient(to right, var(--jarvis-cyan) ${position}%, rgba(0,212,255,0.1) ${position}%)`,
            outline: "none", cursor: "pointer",
          }} />
        {/* Position markers */}
        {[20, 40, 60, 80].map((p) => (
          <div key={p} style={{
            position: "absolute", left: `${p}%`, top: 14,
            width: 1, height: 4, background: "rgba(0,212,255,0.2)",
          }} />
        ))}
      </div>

      {/* Timestamp */}
      <span style={{ fontSize: 10, color: "var(--jarvis-text-dim)", minWidth: 150 }}>
        {timestamp}
      </span>

      {/* Status */}
      <div style={{
        fontSize: 8, padding: "2px 6px",
        border: "1px solid var(--jarvis-green)",
        color: "var(--jarvis-green)", letterSpacing: 1,
      }}>
        {isPlaying ? "REPLAYING" : "PAUSED"}
      </div>
    </div>
  );
}
