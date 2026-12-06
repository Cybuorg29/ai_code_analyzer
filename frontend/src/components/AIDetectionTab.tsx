"use client";

import React, { useMemo, useState } from "react";
import { AIAuditItem, AIAuditSummary } from "@/lib/api";
import { Bot, FileCode2, FunctionSquare, ShieldAlert, Info, GitCommit, ExternalLink } from "lucide-react";

interface Props {
  audit: AIAuditSummary;
  onOpenModule: (filePath: string, showSource?: boolean) => void;
}

const LABEL_BADGE: Record<string, { text: string; cls: string }> = {
  likely_ai: {
    text: "Likely AI",
    cls: "bg-rose-500/15 text-rose-300 border-rose-500/35",
  },
  mixed_or_uncertain: {
    text: "Mixed / Uncertain",
    cls: "bg-amber-500/15 text-amber-300 border-amber-500/35",
  },
  likely_human: {
    text: "Likely Human",
    cls: "bg-emerald-500/15 text-emerald-300 border-emerald-500/35",
  },
};

export default function AIDetectionTab({ audit, onOpenModule }: Props) {
  const [viewMode, setViewMode] = useState<"symbols" | "modules">("symbols");
  const [labelFilter, setLabelFilter] = useState<"all" | "likely_ai" | "mixed_or_uncertain">("all");

  const items: AIAuditItem[] = useMemo(() => {
    const base = viewMode === "symbols" ? audit.flagged_symbols : audit.flagged_modules;
    if (labelFilter === "all") return base;
    return base.filter((item) => item.detection.label === labelFilter);
  }, [audit, viewMode, labelFilter]);

  const totalMods = Math.max(1, audit.total_modules);
  const aiPct = Math.round((audit.likely_ai_modules / totalMods) * 100);
  const mixedPct = Math.round((audit.mixed_modules / totalMods) * 100);
  const humanPct = Math.max(0, 100 - aiPct - mixedPct);

  return (
    <div className="space-y-6">
      {/* Top Metrics */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
        <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-4 space-y-1">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Repo AI-Pattern Score</span>
            <Bot className="w-4 h-4 text-rose-400" />
          </div>
          <div className="text-2xl font-bold text-slate-100">{audit.overall_ai_score}%</div>
          <div className="text-[11px] text-slate-500">LOC-weighted module score</div>
        </div>

        <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-4 space-y-1">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Flagged Modules</span>
            <FileCode2 className="w-4 h-4 text-amber-400" />
          </div>
          <div className="text-2xl font-bold text-slate-100">
            {audit.likely_ai_modules + audit.mixed_modules}
            <span className="text-sm font-normal text-slate-500"> / {audit.total_modules}</span>
          </div>
          <div className="text-[11px] text-slate-500">
            {audit.likely_ai_modules} likely AI • {audit.mixed_modules} mixed
          </div>
        </div>

        <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-4 space-y-1">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Flagged Functions</span>
            <FunctionSquare className="w-4 h-4 text-indigo-400" />
          </div>
          <div className="text-2xl font-bold text-slate-100">
            {audit.likely_ai_symbols + audit.mixed_symbols}
            <span className="text-sm font-normal text-slate-500"> / {audit.total_symbols}</span>
          </div>
          <div className="text-[11px] text-slate-500">
            {audit.likely_ai_symbols} likely AI • {audit.mixed_symbols} mixed
          </div>
        </div>

        <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-4 space-y-1">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Explicit AI Markers</span>
            <ShieldAlert className="w-4 h-4 text-cyan-400" />
          </div>
          <div className="text-2xl font-bold text-slate-100">{audit.explicit_markers_count}</div>
          <div className="text-[11px] text-slate-500">Co-author tags & attribution comments</div>
        </div>
      </div>

      {/* Distribution Bar + Methodology */}
      <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-sm font-semibold text-slate-100">Module Classification Breakdown</h2>
          <div className="flex items-center gap-4 text-xs text-slate-400">
            <span className="inline-flex items-center gap-1.5">
              <span className="w-2.5 h-2.5 rounded-full bg-rose-500" /> Likely AI ({audit.likely_ai_modules})
            </span>
            <span className="inline-flex items-center gap-1.5">
              <span className="w-2.5 h-2.5 rounded-full bg-amber-500" /> Mixed ({audit.mixed_modules})
            </span>
            <span className="inline-flex items-center gap-1.5">
              <span className="w-2.5 h-2.5 rounded-full bg-emerald-500" /> Likely Human ({audit.likely_human_modules})
            </span>
          </div>
        </div>

        <div className="h-3 rounded-full bg-slate-800 overflow-hidden flex">
          {aiPct > 0 && <div className="bg-rose-500 h-full" style={{ width: `${aiPct}%` }} />}
          {mixedPct > 0 && <div className="bg-amber-500 h-full" style={{ width: `${mixedPct}%` }} />}
          {humanPct > 0 && <div className="bg-emerald-500 h-full" style={{ width: `${humanPct}%` }} />}
        </div>

        <div className="flex items-start gap-2.5 text-xs text-slate-400 bg-slate-950/60 border border-slate-800 rounded-lg p-3">
          <Info className="w-4 h-4 text-indigo-400 shrink-0 mt-0.5" />
          <p className="leading-relaxed">{audit.methodology_note}</p>
        </div>

        {audit.git_ai_commits.length > 0 && (
          <div className="space-y-1.5 pt-1">
            <div className="text-xs font-medium text-slate-300 flex items-center gap-1.5">
              <GitCommit className="w-3.5 h-3.5 text-cyan-400" />
              Git Commits Referencing AI Tools
            </div>
            <div className="flex flex-wrap gap-1.5">
              {audit.git_ai_commits.map((c, idx) => (
                <span
                  key={idx}
                  className="text-[11px] font-mono px-2 py-0.5 rounded bg-slate-800 text-cyan-300 border border-slate-700"
                >
                  {c}
                </span>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Controls */}
      <div className="flex flex-wrap items-center justify-between gap-3 bg-slate-900/60 border border-slate-800 rounded-xl p-3">
        <div className="flex items-center gap-2">
          <button
            onClick={() => setViewMode("symbols")}
            className={`px-3 py-1.5 rounded-lg text-xs font-medium transition ${
              viewMode === "symbols"
                ? "bg-indigo-600 text-white"
                : "bg-slate-800 text-slate-300 hover:bg-slate-700"
            }`}
          >
            Functions & Classes ({audit.flagged_symbols.length})
          </button>
          <button
            onClick={() => setViewMode("modules")}
            className={`px-3 py-1.5 rounded-lg text-xs font-medium transition ${
              viewMode === "modules"
                ? "bg-indigo-600 text-white"
                : "bg-slate-800 text-slate-300 hover:bg-slate-700"
            }`}
          >
            Modules ({audit.flagged_modules.length})
          </button>
        </div>

        <select
          value={labelFilter}
          onChange={(e) => setLabelFilter(e.target.value as "all" | "likely_ai" | "mixed_or_uncertain")}
          className="px-3 py-1.5 rounded-lg bg-slate-950 border border-slate-700 text-xs text-slate-200 focus:outline-none focus:border-indigo-500"
        >
          <option value="all">All Flagged (≥30%)</option>
          <option value="likely_ai">Likely AI Only (≥65%)</option>
          <option value="mixed_or_uncertain">Mixed / Uncertain (35–64%)</option>
        </select>
      </div>

      {/* Flagged Items List */}
      {items.length === 0 ? (
        <div className="rounded-xl border border-slate-800 bg-slate-900/40 p-10 text-center text-sm text-slate-400">
          No {viewMode} crossed the detection threshold for this filter.
        </div>
      ) : (
        <div className="space-y-3">
          {items.map((item, idx) => {
            const badge = LABEL_BADGE[item.detection.label] || LABEL_BADGE.likely_human;
            return (
              <div
                key={`${item.kind}-${item.file_path}-${item.symbol_name}-${idx}`}
                className="rounded-xl border border-slate-800 bg-slate-900/50 p-4 space-y-3"
              >
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div className="space-y-1 min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="text-sm font-mono font-semibold text-cyan-300 break-all">
                        {item.symbol_name ? `${item.file_path} :: ${item.symbol_name}` : item.file_path}
                      </span>
                      <span className={`text-[10px] px-2 py-0.5 rounded border ${badge.cls}`}>
                        {badge.text} ({item.detection.score}%)
                      </span>
                      <span className="text-[10px] uppercase px-2 py-0.5 rounded bg-slate-800 text-slate-400">
                        {item.detection.confidence} confidence
                      </span>
                    </div>
                    <div className="text-xs font-mono text-slate-500">
                      Lines L{item.start_line}–L{item.end_line}
                      {item.detection.flagged_lines.length > 0 && (
                        <span className="ml-3 text-amber-400/90">
                          Highlighted lines: {item.detection.flagged_lines.slice(0, 8).map((l) => `L${l}`).join(", ")}
                        </span>
                      )}
                    </div>
                  </div>

                  <button
                    onClick={() => onOpenModule(item.file_path, true)}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-indigo-600 text-xs font-medium text-slate-100 transition shrink-0"
                  >
                    <ExternalLink className="w-3.5 h-3.5" />
                    Inspect Code
                  </button>
                </div>

                {item.detection.signals.length > 0 && (
                  <ul className="space-y-1 text-xs text-slate-300 bg-slate-950/60 border border-slate-800/80 rounded-lg p-3">
                    {item.detection.signals.map((sig, sIdx) => (
                      <li key={sIdx} className="flex items-start gap-2">
                        <span className="text-amber-400 mt-0.5">•</span>
                        <span>{sig}</span>
                      </li>
                    ))}
                  </ul>
                )}

                {item.detection.llm_reasoning && (
                  <p className="text-xs text-indigo-200 bg-indigo-950/30 border border-indigo-500/30 rounded-lg p-2.5">
                    <span className="font-semibold">AI Reviewer Note:</span> {item.detection.llm_reasoning}
                  </p>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
