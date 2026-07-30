/* Global state store — Zustand. */

import { create } from "zustand";

export interface Notification {
  id: string;
  category: "ai" | "market" | "broker" | "risk" | "research" | "infra" | "system";
  title: string;
  message: string;
  priority: "low" | "medium" | "high" | "critical";
  read: boolean;
  timestamp: string;
}

export interface PipelineStage {
  id: string;
  label: string;
  health: "healthy" | "processing" | "issue" | "idle";
  latency: number;
  queue: number;
}

export type AIStatus = "idle" | "thinking" | "retrieving" | "analyzing" | "offline";
export type Page = "dashboard" | "knowledge-graph" | "broker" | "copilot" | "charts" | "research";

interface HermesState {
  // Navigation
  page: Page;
  setPage: (p: Page) => void;

  // AI & Scan Status
  aiStatus: AIStatus;
  aiProvider: string;
  aiTool: string | null;
  setAIStatus: (s: AIStatus) => void;

  // Scanning Engine Toggle
  isScanning: boolean;
  setIsScanning: (scanning: boolean) => void;
  toggleScanning: () => void;

  // Symbol
  selectedSymbol: string;
  setSelectedSymbol: (s: string) => void;

  // Pipeline
  pipeline: PipelineStage[];
  updatePipeline: (stages: PipelineStage[]) => void;

  // Notifications
  notifications: Notification[];
  addNotification: (n: Omit<Notification, "id" | "read" | "timestamp">) => void;
  markRead: (id: string) => void;
  unreadCount: () => number;

  // Command palette
  paletteOpen: boolean;
  setPaletteOpen: (v: boolean) => void;

  // AI Dock
  dockExpanded: boolean;
  setDockExpanded: (v: boolean) => void;
}

export const useHermesStore = create<HermesState>((set, get) => ({
  page: "dashboard",
  setPage: (p) => set({ page: p }),

  aiStatus: "idle",
  aiProvider: "Claude",
  aiTool: null,
  setAIStatus: (s) => set({ aiStatus: s }),

  isScanning: false,
  setIsScanning: (scanning) => set({ isScanning: scanning }),
  toggleScanning: () => set((state) => ({ isScanning: !state.isScanning })),

  selectedSymbol: "XAUUSD",
  setSelectedSymbol: (s) => set({ selectedSymbol: s }),

  pipeline: [
    { id: "market", label: "MARKET DATA", health: "healthy", latency: 5, queue: 0 },
    { id: "structure", label: "STRUCTURE", health: "healthy", latency: 12, queue: 2 },
    { id: "smart", label: "SMART MONEY", health: "healthy", latency: 8, queue: 1 },
    { id: "evidence", label: "EVIDENCE", health: "healthy", latency: 6, queue: 3 },
    { id: "scenarios", label: "SCENARIOS", health: "healthy", latency: 10, queue: 1 },
    { id: "decisions", label: "DECISIONS", health: "healthy", latency: 15, queue: 2 },
    { id: "strategy", label: "STRATEGY", health: "processing", latency: 22, queue: 4 },
    { id: "portfolio", label: "PORTFOLIO", health: "healthy", latency: 7, queue: 0 },
    { id: "risk", label: "RISK", health: "healthy", latency: 11, queue: 1 },
    { id: "twin", label: "DIGITAL TWIN", health: "idle", latency: 0, queue: 0 },
    { id: "execution", label: "EXECUTION", health: "healthy", latency: 18, queue: 2 },
    { id: "broker", label: "BROKER", health: "healthy", latency: 12, queue: 0 },
  ],
  updatePipeline: (stages) => set({ pipeline: stages }),

  notifications: [],
  addNotification: (n) =>
    set((state) => ({
      notifications: [
        { ...n, id: `n-${Date.now()}`, read: false, timestamp: new Date().toISOString() },
        ...state.notifications,
      ].slice(0, 100),
    })),
  markRead: (id) =>
    set((state) => ({
      notifications: state.notifications.map((n) => (n.id === id ? { ...n, read: true } : n)),
    })),
  unreadCount: () => get().notifications.filter((n) => !n.read).length,

  paletteOpen: false,
  setPaletteOpen: (v) => set({ paletteOpen: v }),

  dockExpanded: false,
  setDockExpanded: (v) => set({ dockExpanded: v }),
}));
