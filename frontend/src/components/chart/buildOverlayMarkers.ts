/* Overlay marker construction — extracted from ChartCanvas. */

import type { CandlestickData, SeriesMarker, Time, UTCTimestamp } from "lightweight-charts";

export interface OverlayToggles {
  structure: boolean;
  smartMoney: boolean;
  evidence: boolean;
  scenarios: boolean;
  decisions: boolean;
  positions: boolean;
}

const MARKER_COLORS = {
  structure: "#C39BD3",
  smartMoney: "#00d4ff",
  evidence: "#ff6600",
  scenario: "#ffcc00",
  decision: "#00ff88",
} as const;

/**
 * Build the demo overlay markers shown while a scan is active.
 * Markers are illustrative HUD annotations pinned at spread-out candles.
 */
export function buildOverlayMarkers(
  candles: CandlestickData<UTCTimestamp>[],
  overlays: OverlayToggles
): SeriesMarker<Time>[] {
  if (candles.length < 5) return [];

  const markers: SeriesMarker<Time>[] = [];
  const step = Math.floor(candles.length / 5);
  const last = candles.length - 1;

  if (overlays.structure && step > 0) {
    markers.push({
      time: candles[Math.min(step, last)].time,
      position: "aboveBar",
      color: MARKER_COLORS.structure,
      shape: "circle",
      text: "HH",
    });
    markers.push({
      time: candles[Math.min(step * 3, last)].time,
      position: "belowBar",
      color: MARKER_COLORS.structure,
      shape: "circle",
      text: "LL",
    });
  }
  if (overlays.smartMoney && step > 0) {
    markers.push({
      time: candles[Math.min(step * 2, last)].time,
      position: "aboveBar",
      color: MARKER_COLORS.smartMoney,
      shape: "square",
      text: "OB [Bullish]",
    });
  }
  if (overlays.evidence && step > 0) {
    markers.push({
      time: candles[Math.min(step * 4, last)].time,
      position: "belowBar",
      color: MARKER_COLORS.evidence,
      shape: "circle",
      text: "EVID: +82%",
    });
  }
  if (overlays.scenarios && candles.length > 2) {
    markers.push({
      time: candles[last - 2].time,
      position: "aboveBar",
      color: MARKER_COLORS.scenario,
      shape: "arrowUp",
      text: "EXPANSION ↑",
    });
  }
  if (overlays.decisions && candles.length > 2) {
    markers.push({
      time: candles[last - 1].time,
      position: "belowBar",
      color: MARKER_COLORS.decision,
      shape: "arrowUp",
      text: "BUY Candidate",
    });
  }
  if (overlays.positions && candles.length > 1) {
    markers.push({
      time: candles[last].time,
      position: "belowBar",
      color: MARKER_COLORS.decision,
      shape: "arrowUp",
      text: "ENTRY BUY",
    });
  }

  return markers.sort((a, b) => (a.time as number) - (b.time as number));
}
