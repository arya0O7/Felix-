/* Hermes X — JARVIS HUD v2.0 — Full integration. */

import { lazy, Suspense, useState, useEffect, useCallback } from "react";
import HudShell from "./components/hud/HudShell";
import JarvisPrompt from "./components/hud/JarvisPrompt";
import CommandPalette from "./components/hud/CommandPalette";
import AIDock from "./components/hud/AIDock";
import NotificationCenter from "./components/hud/NotificationCenter";
import { useHermesStore } from "./store/hermesStore";

// Route-level code splitting — each page loads on first visit.
const JarvisDashboard = lazy(() => import("./components/hud/JarvisDashboard"));
const ChartWorkspace = lazy(() => import("./components/chart/ChartWorkspace"));
const ResearchLab = lazy(() => import("./pages/ResearchLab"));
const KnowledgeExplorer = lazy(() => import("./pages/KnowledgeExplorer"));
const BrokerDashboard = lazy(() => import("./pages/BrokerDashboard"));
const CopilotChat = lazy(() => import("./pages/copilot/CopilotChat"));

function PageFallback() {
  return (
    <div
      style={{
        height: "100%",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        color: "var(--jarvis-cyan)",
        fontSize: 12,
        fontFamily: "'Share Tech Mono', monospace",
      }}
    >
      LOADING MODULE...
    </div>
  );
}

function App() {
  const page = useHermesStore((s) => s.page);
  const setPage = useHermesStore((s) => s.setPage);
  const [paletteOpen, setPaletteOpen] = useState(false);
  const [notifsOpen, setNotifsOpen] = useState(false);

  const handleCommand = useCallback((cmd: string) => {
    const cmdMap: Record<string, string> = {
      dashboard: "dashboard",
      situation: "dashboard",
      charts: "charts",
      market: "dashboard",
      knowledge: "knowledge-graph",
      decisions: "knowledge-graph",
      portfolio: "dashboard",
      risk: "dashboard",
      broker: "broker",
      research: "research",
      copilot: "copilot",
      workflows: "dashboard",
      notifications: "dashboard",
      mission: "dashboard",
      diagnostics: "dashboard",
    };
    if (cmd === "palette:toggle") {
      setPaletteOpen((v) => !v);
      return;
    }
    const target = cmdMap[cmd];
    if (target) {
      setPage(target as "dashboard" | "knowledge-graph" | "broker" | "copilot");
    }
    setPaletteOpen(false);
  }, [setPage]);

  useEffect(() => {
    const handleKey = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key === "k") {
        e.preventDefault();
        setPaletteOpen((v) => !v);
      }
    };
    window.addEventListener("keydown", handleKey);
    return () => window.removeEventListener("keydown", handleKey);
  }, []);

  return (
    <HudShell currentPage={page}>
      <CommandPalette open={paletteOpen} onClose={() => setPaletteOpen(false)} onCommand={handleCommand} />
      <NotificationCenter open={notifsOpen} onClose={() => setNotifsOpen(false)} />
      <AIDock />
      <JarvisPrompt visible={page === "copilot"} />

      <div style={{ paddingRight: 48, height: "100%", overflow: "hidden" }}>
        <Suspense fallback={<PageFallback />}>
          {page === "dashboard" && <JarvisDashboard />}
          {page === "charts" && <ChartWorkspace />}
          {page === "research" && <ResearchLab />}
          {page === "knowledge-graph" && <KnowledgeExplorer />}
          {page === "broker" && <BrokerDashboard />}
          {page === "copilot" && <CopilotChat />}
        </Suspense>
      </div>
    </HudShell>
  );
}

export default App;
