/* D3.js Force-Directed Graph Visualization (Phase 18). */

import { useRef, useEffect, useState } from "react";
import type { GraphNode, GraphRelationship } from "../../types/knowledge-graph";

interface Props {
  nodes: GraphNode[];
  relationships: GraphRelationship[];
  selectedNodeId: string | null;
  onSelectNode: (nodeId: string) => void;
  width?: number;
  height?: number;
}

// Color palette by domain
const DOMAIN_COLORS: Record<string, string> = {
  market_data: "#4ECDC4",
  market_structure: "#45B7D1",
  smart_money: "#F7DC6F",
  market_context: "#A3D9A5",
  evidence: "#FF6B6B",
  scenarios: "#C39BD3",
  decision: "#F0B27A",
  risk: "#E74C3C",
  strategy: "#3498DB",
  digital_twin: "#9B59B6",
  audit: "#95A5A6",
  execution: "#2ECC71",
  paper: "#82E0AA",
  research: "#1ABC9C",
  mission_control: "#E67E22",
};

// Node size by type
const NODE_RADIUS: Record<string, number> = {
  instrument: 20,
  candle: 6,
  decision: 16,
  scenario: 14,
  evidence_item: 10,
  strategy: 14,
  risk_approval: 12,
  position: 12,
  execution_order: 10,
  order_block: 8,
  fvg: 8,
  structure_snapshot: 8,
  market_context: 8,
  smart_money_snapshot: 8,
  liquidity_sweep: 8,
  system_alert: 10,
};

export default function GraphCanvas({
  nodes,
  relationships,
  selectedNodeId,
  onSelectNode,
  width = 800,
  height = 600,
}: Props) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [hoveredNode, setHoveredNode] = useState<string | null>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    // High-DPI support
    const dpr = window.devicePixelRatio || 1;
    canvas.width = width * dpr;
    canvas.height = height * dpr;
    ctx.scale(dpr, dpr);

    // Clear
    ctx.fillStyle = "#1a1a2e";
    ctx.fillRect(0, 0, width, height);

    if (nodes.length === 0) {
      ctx.fillStyle = "#666";
      ctx.font = "14px sans-serif";
      ctx.textAlign = "center";
      ctx.fillText("No graph data — load nodes to visualize", width / 2, height / 2);
      return;
    }

    // Simple force-directed layout (in-place, no d3-force dependency)
    const positions = forceLayout(nodes, relationships, width, height);

    // Draw edges
    ctx.lineWidth = 0.5;
    for (const rel of relationships) {
      const from = positions.get(rel.source_node_id);
      const to = positions.get(rel.target_node_id);
      if (!from || !to) continue;

      ctx.strokeStyle = rel.relationship_type === "CONTAINS" ? "#444" : "#555";
      ctx.globalAlpha = 0.4;
      ctx.beginPath();
      ctx.moveTo(from.x, from.y);
      ctx.lineTo(to.x, to.y);
      ctx.stroke();
    }
    ctx.globalAlpha = 1;

    // Draw nodes
    for (const node of nodes) {
      const pos = positions.get(node.id);
      if (!pos) continue;

      const color = DOMAIN_COLORS[node.domain] ?? "#888";
      const radius = NODE_RADIUS[node.node_type] ?? 8;
      const isSelected = node.id === selectedNodeId;
      const isHovered = node.id === hoveredNode;

      // Glow for selected
      if (isSelected || isHovered) {
        ctx.shadowColor = color;
        ctx.shadowBlur = 12;
      }

      ctx.fillStyle = color;
      ctx.beginPath();
      ctx.arc(pos.x, pos.y, isSelected ? radius + 3 : radius, 0, Math.PI * 2);
      ctx.fill();

      // Border for selected
      if (isSelected) {
        ctx.strokeStyle = "#fff";
        ctx.lineWidth = 2;
        ctx.stroke();
      }

      ctx.shadowBlur = 0;

      // Label for larger nodes
      if (radius >= 12 || isSelected) {
        ctx.fillStyle = "#fff";
        ctx.font = "10px sans-serif";
        ctx.textAlign = "center";
        ctx.fillText(node.label.slice(0, 20), pos.x, pos.y + radius + 14);
      }
    }
  }, [nodes, relationships, selectedNodeId, hoveredNode, width, height]);

  // Click handler
  const handleClick = (e: React.MouseEvent<HTMLCanvasElement>) => {
    const rect = canvasRef.current?.getBoundingClientRect();
    if (!rect) return;
    const x = e.clientX - rect.left;
    const y = e.clientY - rect.top;

    // Find closest node
    let closest: string | null = null;
    let minDist = 30;
    for (const node of nodes) {
      const pos = forceLayout(nodes, relationships, width, height).get(node.id);
      if (!pos) continue;
      const dist = Math.hypot(pos.x - x, pos.y - y);
      if (dist < minDist) {
        minDist = dist;
        closest = node.id;
      }
    }
    if (closest) onSelectNode(closest);
  };

  // Hover handler
  const handleMouseMove = (e: React.MouseEvent<HTMLCanvasElement>) => {
    const rect = canvasRef.current?.getBoundingClientRect();
    if (!rect) return;
    const x = e.clientX - rect.left;
    const y = e.clientY - rect.top;

    let closest: string | null = null;
    let minDist = 20;
    for (const node of nodes) {
      const pos = forceLayout(nodes, relationships, width, height).get(node.id);
      if (!pos) continue;
      const dist = Math.hypot(pos.x - x, pos.y - y);
      if (dist < minDist) {
        minDist = dist;
        closest = node.id;
      }
    }
    setHoveredNode(closest);
  };

  return (
    <canvas
      ref={canvasRef}
      style={{ width, height, cursor: hoveredNode ? "pointer" : "default" }}
      onClick={handleClick}
      onMouseMove={handleMouseMove}
      onMouseLeave={() => setHoveredNode(null)}
    />
  );
}

/** Simple force-directed layout (iterative). */
function forceLayout(
  nodes: GraphNode[],
  relationships: GraphRelationship[],
  width: number,
  height: number
): Map<string, { x: number; y: number }> {
  const positions = new Map<string, { x: number; y: number }>();

  // Seed positions in a circle
  const n = nodes.length;
  nodes.forEach((node, i) => {
    const angle = (2 * Math.PI * i) / Math.max(n, 1);
    positions.set(node.id, {
      x: width / 2 + (width * 0.35) * Math.cos(angle),
      y: height / 2 + (height * 0.35) * Math.sin(angle),
    });
  });

  // Build adjacency
  const adj = new Map<string, Set<string>>();
  for (const rel of relationships) {
    if (!adj.has(rel.source_node_id)) adj.set(rel.source_node_id, new Set());
    if (!adj.has(rel.target_node_id)) adj.set(rel.target_node_id, new Set());
    adj.get(rel.source_node_id)!.add(rel.target_node_id);
    adj.get(rel.target_node_id)!.add(rel.source_node_id);
  }

  // 30 iterations of force simulation
  const alpha = 0.3;
  for (let iter = 0; iter < 30; iter++) {
    const forces = new Map<string, { fx: number; fy: number }>();
    nodes.forEach((n) => forces.set(n.id, { fx: 0, fy: 0 }));

    // Repulsion (all pairs, capped at 200)
    for (let i = 0; i < n; i++) {
      for (let j = i + 1; j < n; j++) {
        const a = positions.get(nodes[i].id)!;
        const b = positions.get(nodes[j].id)!;
        let dx = a.x - b.x;
        let dy = a.y - b.y;
        let dist = Math.hypot(dx, dy);
        if (dist < 1) { dx = Math.random() - 0.5; dy = Math.random() - 0.5; dist = 1; }
        const force = 200 / (dist * dist);
        const fx = (dx / dist) * force;
        const fy = (dy / dist) * force;
        forces.get(nodes[i].id)!.fx += fx;
        forces.get(nodes[i].id)!.fy += fy;
        forces.get(nodes[j].id)!.fx -= fx;
        forces.get(nodes[j].id)!.fy -= fy;
      }
    }

    // Attraction (edges)
    for (const rel of relationships) {
      const a = positions.get(rel.source_node_id);
      const b = positions.get(rel.target_node_id);
      if (!a || !b) continue;
      const dx = b.x - a.x;
      const dy = b.y - a.y;
      const dist = Math.hypot(dx, dy);
      if (dist < 1) continue;
      const force = dist * 0.01;
      const fx = (dx / dist) * force;
      const fy = (dy / dist) * force;
      forces.get(rel.source_node_id)!.fx += fx;
      forces.get(rel.source_node_id)!.fy += fy;
      forces.get(rel.target_node_id)!.fx -= fx;
      forces.get(rel.target_node_id)!.fy -= fy;
    }

    // Center gravity
    for (const node of nodes) {
      const pos = positions.get(node.id)!;
      forces.get(node.id)!.fx += (width / 2 - pos.x) * 0.01;
      forces.get(node.id)!.fy += (height / 2 - pos.y) * 0.01;
    }

    // Apply forces
    for (const node of nodes) {
      const pos = positions.get(node.id)!;
      const f = forces.get(node.id)!;
      pos.x += f.fx * alpha;
      pos.y += f.fy * alpha;
      // Clamp to bounds
      pos.x = Math.max(20, Math.min(width - 20, pos.x));
      pos.y = Math.max(20, Math.min(height - 20, pos.y));
    }
  }

  return positions;
}
