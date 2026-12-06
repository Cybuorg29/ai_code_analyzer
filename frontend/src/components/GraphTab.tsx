"use client";

import React, { useMemo, useState } from "react";
import { GraphData, GraphNode } from "@/lib/api";
import { GitFork, ZoomIn, ZoomOut, RotateCcw, ArrowRight, ExternalLink } from "lucide-react";

interface Props {
  moduleGraph: GraphData;
  callGraph: GraphData;
  onOpenModule: (filePath: string) => void;
}

interface PositionedNode extends GraphNode {
  x: number;
  y: number;
  color: string;
}

const GROUP_COLORS = [
  "#6366f1", // indigo
  "#06b6d4", // cyan
  "#10b981", // emerald
  "#f59e0b", // amber
  "#ec4899", // pink
  "#8b5cf6", // violet
  "#3b82f6", // blue
];

function layoutGraph(graph: GraphData): { nodes: PositionedNode[]; width: number; height: number } {
  const nodes = graph.nodes.slice(0, 90);
  const groups = Array.from(new Set(nodes.map((n) => n.group)));
  const groupColorMap = new Map(groups.map((g, i) => [g, GROUP_COLORS[i % GROUP_COLORS.length]]));

  // Arrange by topological-like columns (out_degree - in_degree) and group rows
  const grouped = new Map<string, GraphNode[]>();
  for (const n of nodes) {
    const arr = grouped.get(n.group) || [];
    arr.push(n);
    grouped.set(n.group, arr);
  }

  const width = 1100;
  const paddingX = 110;
  const paddingY = 75;
  const colSpacing = 220;
  const rowSpacing = 82;

  const positioned: PositionedNode[] = [];
  let currentY = paddingY;

  for (const [grp, grpNodes] of Array.from(grouped.entries())) {
    const sorted = [...grpNodes].sort(
      (a, b) => b.in_degree + b.out_degree - (a.in_degree + a.out_degree)
    );
    const cols = Math.min(4, Math.max(1, sorted.length));
    sorted.forEach((n, idx) => {
      const col = idx % cols;
      const row = Math.floor(idx / cols);
      // Slight stagger so horizontal edges don't overlap straight through labels
      const stagger = (row % 2) * 35;
      positioned.push({
        ...n,
        x: paddingX + col * colSpacing + stagger,
        y: currentY + row * rowSpacing,
        color: groupColorMap.get(grp) || "#6366f1",
      });
    });
    const rowsUsed = Math.ceil(sorted.length / cols);
    currentY += rowsUsed * rowSpacing + 45;
  }

  return {
    nodes: positioned,
    width: Math.max(width, paddingX * 2 + 3 * colSpacing + 120),
    height: Math.max(520, currentY + 40),
  };
}

export default function GraphTab({ moduleGraph, callGraph, onOpenModule }: Props) {
  const [mode, setMode] = useState<"module" | "call">("module");
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [filter, setFilter] = useState("");
  const [zoom, setZoom] = useState(1);

  const activeGraph = mode === "module" ? moduleGraph : callGraph;
  const { nodes, width, height } = useMemo(() => layoutGraph(activeGraph), [activeGraph]);
  const nodeMap = useMemo(() => new Map(nodes.map((n) => [n.id, n])), [nodes]);

  const selectedNode = selectedId ? nodeMap.get(selectedId) || null : null;

  const matchingIds = useMemo(() => {
    const q = filter.trim().toLowerCase();
    if (!q) return null;
    return new Set(
      nodes
        .filter((n) => n.label.toLowerCase().includes(q) || n.path.toLowerCase().includes(q))
        .map((n) => n.id)
    );
  }, [nodes, filter]);

  const relatedIds = useMemo(() => {
    if (!selectedId) return null;
    const set = new Set<string>([selectedId]);
    for (const e of activeGraph.edges) {
      if (e.source === selectedId) set.add(e.target);
      if (e.target === selectedId) set.add(e.source);
    }
    return set;
  }, [selectedId, activeGraph.edges]);

  const incoming = useMemo(
    () => (selectedId ? activeGraph.edges.filter((e) => e.target === selectedId) : []),
    [selectedId, activeGraph.edges]
  );
  const outgoing = useMemo(
    () => (selectedId ? activeGraph.edges.filter((e) => e.source === selectedId) : []),
    [selectedId, activeGraph.edges]
  );

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3 bg-slate-900/60 border border-slate-800 rounded-xl p-3">
        <div className="flex items-center gap-2">
          <button
            onClick={() => {
              setMode("module");
              setSelectedId(null);
            }}
            className={`px-3 py-1.5 rounded-lg text-xs font-medium transition ${
              mode === "module"
                ? "bg-indigo-600 text-white"
                : "bg-slate-800 text-slate-300 hover:bg-slate-700"
            }`}
          >
            Module Dependencies ({moduleGraph.nodes.length} nodes / {moduleGraph.edges.length} edges)
          </button>
          <button
            onClick={() => {
              setMode("call");
              setSelectedId(null);
            }}
            className={`px-3 py-1.5 rounded-lg text-xs font-medium transition ${
              mode === "call"
                ? "bg-indigo-600 text-white"
                : "bg-slate-800 text-slate-300 hover:bg-slate-700"
            }`}
          >
            Function Call Graph ({callGraph.nodes.length} nodes / {callGraph.edges.length} edges)
          </button>
        </div>

        <div className="flex items-center gap-2">
          <input
            value={filter}
            onChange={(e) => setFilter(e.target.value)}
            placeholder="Highlight node..."
            className="px-3 py-1.5 text-xs rounded-lg bg-slate-950 border border-slate-700 text-slate-200 placeholder:text-slate-500 focus:outline-none focus:border-indigo-500"
          />
          <button
            onClick={() => setZoom((z) => Math.min(1.8, +(z + 0.15).toFixed(2)))}
            className="p-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300"
            title="Zoom in"
          >
            <ZoomIn className="w-4 h-4" />
          </button>
          <button
            onClick={() => setZoom((z) => Math.max(0.5, +(z - 0.15).toFixed(2)))}
            className="p-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300"
            title="Zoom out"
          >
            <ZoomOut className="w-4 h-4" />
          </button>
          <button
            onClick={() => {
              setZoom(1);
              setSelectedId(null);
              setFilter("");
            }}
            className="p-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300"
            title="Reset view"
          >
            <RotateCcw className="w-4 h-4" />
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="lg:col-span-2 rounded-xl border border-slate-800 bg-[#0b101d] overflow-auto max-h-[620px]">
          {nodes.length === 0 ? (
            <div className="p-12 text-center text-slate-400 text-sm">
              No graph edges detected for this view.
            </div>
          ) : (
            <svg
              width={width * zoom}
              height={height * zoom}
              viewBox={`0 0 ${width} ${height}`}
              className="select-none"
            >
              <defs>
                <marker
                  id="arrow"
                  viewBox="0 0 10 10"
                  refX="9"
                  refY="5"
                  markerWidth="6"
                  markerHeight="6"
                  orient="auto-start-reverse"
                >
                  <path d="M 0 1 L 10 5 L 0 9 z" fill="#64748b" />
                </marker>
                <marker
                  id="arrow-active"
                  viewBox="0 0 10 10"
                  refX="9"
                  refY="5"
                  markerWidth="6"
                  markerHeight="6"
                  orient="auto-start-reverse"
                >
                  <path d="M 0 1 L 10 5 L 0 9 z" fill="#38bdf8" />
                </marker>
              </defs>

              {activeGraph.edges.map((edge, idx) => {
                const src = nodeMap.get(edge.source);
                const dst = nodeMap.get(edge.target);
                if (!src || !dst) return null;
                const isHighlighted =
                  selectedId && (edge.source === selectedId || edge.target === selectedId);
                const dimmed = selectedId && !isHighlighted;
                const mx = (src.x + dst.x) / 2;
                const my = (src.y + dst.y) / 2 - 22;
                return (
                  <path
                    key={`${edge.source}-${edge.target}-${idx}`}
                    d={`M ${src.x} ${src.y} Q ${mx} ${my} ${dst.x} ${dst.y}`}
                    fill="none"
                    stroke={isHighlighted ? "#38bdf8" : "#334155"}
                    strokeWidth={isHighlighted ? 2.2 : 1.2}
                    strokeOpacity={dimmed ? 0.15 : isHighlighted ? 0.95 : 0.55}
                    markerEnd={isHighlighted ? "url(#arrow-active)" : "url(#arrow)"}
                  />
                );
              })}

              {nodes.map((node) => {
                const isSelected = node.id === selectedId;
                const dimmed =
                  (relatedIds && !relatedIds.has(node.id)) ||
                  (matchingIds && !matchingIds.has(node.id));
                const boxW = Math.min(180, Math.max(105, node.label.length * 7.4 + 24));
                return (
                  <g
                    key={node.id}
                    transform={`translate(${node.x}, ${node.y})`}
                    onClick={() => setSelectedId(node.id === selectedId ? null : node.id)}
                    className="cursor-pointer"
                    opacity={dimmed ? 0.22 : 1}
                  >
                    <rect
                      x={-boxW / 2}
                      y={-18}
                      width={boxW}
                      height={36}
                      rx={8}
                      fill={isSelected ? "#1e293b" : "#0f172a"}
                      stroke={isSelected ? "#38bdf8" : node.color}
                      strokeWidth={isSelected ? 2.5 : 1.5}
                    />
                    <text
                      textAnchor="middle"
                      dominantBaseline="middle"
                      y={-2}
                      fill="#f1f5f9"
                      fontSize="11.5"
                      fontWeight={600}
                      fontFamily="JetBrains Mono, monospace"
                    >
                      {node.label.length > 20 ? `${node.label.slice(0, 18)}…` : node.label}
                    </text>
                    <text
                      textAnchor="middle"
                      y={11}
                      fill="#94a3b8"
                      fontSize="9"
                    >
                      {node.group} • ↓{node.in_degree} ↑{node.out_degree}
                    </text>
                  </g>
                );
              })}
            </svg>
          )}
        </div>

        <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-4 space-y-4">
          <div className="flex items-center gap-2 text-sm font-semibold text-slate-200">
            <GitFork className="w-4 h-4 text-indigo-400" />
            Node Inspector
          </div>

          {!selectedNode ? (
            <p className="text-xs text-slate-400 leading-relaxed">
              Click any node in the graph to inspect its incoming dependents, outgoing dependencies, and summary.
            </p>
          ) : (
            <div className="space-y-3">
              <div>
                <div className="text-sm font-mono font-semibold text-cyan-300 break-all">
                  {selectedNode.label}
                </div>
                <div className="text-xs text-slate-400 font-mono break-all mt-0.5">
                  {selectedNode.path}
                </div>
              </div>

              {selectedNode.summary && (
                <p className="text-xs text-slate-300 leading-relaxed bg-slate-950/60 p-2.5 rounded-lg border border-slate-800">
                  {selectedNode.summary}
                </p>
              )}

              <button
                onClick={() => onOpenModule(selectedNode.path)}
                className="w-full inline-flex items-center justify-center gap-1.5 px-3 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-xs font-medium text-white transition"
              >
                <ExternalLink className="w-3.5 h-3.5" />
                Open Module in Explorer
              </button>

              <div>
                <div className="text-xs font-medium text-slate-300 mb-1.5">
                  Depends On / Calls ({outgoing.length})
                </div>
                <div className="space-y-1 max-h-36 overflow-y-auto">
                  {outgoing.length === 0 ? (
                    <span className="text-xs text-slate-500">None</span>
                  ) : (
                    outgoing.map((e, i) => (
                      <button
                        key={i}
                        onClick={() => setSelectedId(e.target)}
                        className="w-full text-left flex items-center gap-1.5 text-xs font-mono text-slate-300 hover:text-cyan-300 bg-slate-950/50 px-2 py-1 rounded"
                      >
                        <ArrowRight className="w-3 h-3 text-slate-500 shrink-0" />
                        <span className="truncate">{nodeMap.get(e.target)?.label || e.target}</span>
                      </button>
                    ))
                  )}
                </div>
              </div>

              <div>
                <div className="text-xs font-medium text-slate-300 mb-1.5">
                  Used By / Called By ({incoming.length})
                </div>
                <div className="space-y-1 max-h-36 overflow-y-auto">
                  {incoming.length === 0 ? (
                    <span className="text-xs text-slate-500">None</span>
                  ) : (
                    incoming.map((e, i) => (
                      <button
                        key={i}
                        onClick={() => setSelectedId(e.source)}
                        className="w-full text-left flex items-center gap-1.5 text-xs font-mono text-slate-300 hover:text-cyan-300 bg-slate-950/50 px-2 py-1 rounded"
                      >
                        <ArrowRight className="w-3 h-3 text-slate-500 shrink-0 rotate-180" />
                        <span className="truncate">{nodeMap.get(e.source)?.label || e.source}</span>
                      </button>
                    ))
                  )}
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
