"use client";

import React, { useEffect, useMemo, useState } from "react";
import { api, ModuleDoc } from "@/lib/api";
import { FileCode2, Folder, Search, Code2, ArrowRight, ArrowLeft, Boxes, FunctionSquare } from "lucide-react";

interface Props {
  repoId: string;
  modules: ModuleDoc[];
  selectedPath: string | null;
  initialShowSource?: boolean;
  onSelectPath: (path: string) => void;
}

function aiBadgeStyle(label?: string): string {
  if (label === "likely_ai") return "bg-rose-500/15 text-rose-300 border-rose-500/35";
  if (label === "mixed_or_uncertain") return "bg-amber-500/15 text-amber-300 border-amber-500/35";
  return "bg-emerald-500/15 text-emerald-300 border-emerald-500/30";
}

function aiLabelText(label?: string): string {
  if (label === "likely_ai") return "Likely AI";
  if (label === "mixed_or_uncertain") return "Mixed AI";
  return "Likely Human";
}

export default function ExplorerTab({
  repoId,
  modules,
  selectedPath,
  initialShowSource = false,
  onSelectPath,
}: Props) {
  const [filter, setFilter] = useState("");
  const [activeDetail, setActiveDetail] = useState<ModuleDoc | null>(null);
  const [loadingSource, setLoadingSource] = useState(false);
  const [showSource, setShowSource] = useState(initialShowSource);

  useEffect(() => {
    if (initialShowSource) setShowSource(true);
  }, [initialShowSource, selectedPath]);

  const currentPath = selectedPath || modules[0]?.file_path || null;

  useEffect(() => {
    let active = true;
    async function load() {
      if (!currentPath) return;
      setLoadingSource(true);
      try {
        const mod = await api.getModule(repoId, currentPath);
        if (active) setActiveDetail(mod);
      } catch {
        // fallback to summary module
        const fallback = modules.find((m) => m.file_path === currentPath) || null;
        if (active) setActiveDetail(fallback);
      } finally {
        if (active) setLoadingSource(false);
      }
    }
    load();
    return () => {
      active = false;
    };
  }, [repoId, currentPath, modules]);

  const filteredModules = useMemo(() => {
    const q = filter.trim().toLowerCase();
    if (!q) return modules;
    return modules.filter(
      (m) =>
        m.file_path.toLowerCase().includes(q) ||
        m.symbols.some((s) => s.qualified_name.toLowerCase().includes(q))
    );
  }, [modules, filter]);

  const groupedByFolder = useMemo(() => {
    const groups = new Map<string, ModuleDoc[]>();
    for (const m of filteredModules) {
      const idx = m.file_path.lastIndexOf("/");
      const folder = idx === -1 ? "/" : m.file_path.slice(0, idx);
      const arr = groups.get(folder) || [];
      arr.push(m);
      groups.set(folder, arr);
    }
    return Array.from(groups.entries());
  }, [filteredModules]);

  return (
    <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
      {/* File Tree */}
      <div className="lg:col-span-4 rounded-xl border border-slate-800 bg-slate-900/50 p-3 flex flex-col max-h-[760px]">
        <div className="relative mb-3">
          <Search className="w-3.5 h-3.5 text-slate-500 absolute left-3 top-2.5" />
          <input
            value={filter}
            onChange={(e) => setFilter(e.target.value)}
            placeholder="Filter files or functions..."
            className="w-full pl-8 pr-3 py-1.5 text-xs rounded-lg bg-slate-950 border border-slate-800 text-slate-200 placeholder:text-slate-500 focus:outline-none focus:border-indigo-500"
          />
        </div>

        <div className="overflow-y-auto space-y-3 pr-1 flex-1">
          {groupedByFolder.map(([folder, mods]) => (
            <div key={folder} className="space-y-1">
              <div className="flex items-center gap-1.5 text-[11px] font-medium text-slate-400 px-1.5">
                <Folder className="w-3.5 h-3.5 text-indigo-400 shrink-0" />
                <span className="truncate font-mono">{folder}</span>
              </div>
              <div className="space-y-0.5 pl-2">
                {mods.map((m) => {
                  const fileName = m.file_path.split("/").pop() || m.file_path;
                  const isActive = m.file_path === currentPath;
                  return (
                    <button
                      key={m.id}
                      onClick={() => onSelectPath(m.file_path)}
                      className={`w-full text-left flex items-center justify-between gap-2 px-2.5 py-1.5 rounded-lg text-xs transition ${
                        isActive
                          ? "bg-indigo-600/20 text-indigo-200 border border-indigo-500/40"
                          : "text-slate-300 hover:bg-slate-800/70"
                      }`}
                    >
                      <span className="flex items-center gap-1.5 truncate font-mono">
                        <FileCode2 className="w-3.5 h-3.5 text-cyan-400 shrink-0" />
                        <span className="truncate">{fileName}</span>
                      </span>
                      <span className="flex items-center gap-1.5 shrink-0">
                        {m.ai_detection && m.ai_detection.score >= 35 && (
                          <span
                            className={`text-[9px] px-1.5 py-0.5 rounded border ${aiBadgeStyle(
                              m.ai_detection.label
                            )}`}
                            title={`AI likelihood: ${m.ai_detection.score}%`}
                          >
                            AI {m.ai_detection.score}%
                          </span>
                        )}
                        <span className="text-[10px] text-slate-500">{m.symbols.length}</span>
                      </span>
                    </button>
                  );
                })}
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Module Documentation Detail */}
      <div className="lg:col-span-8 space-y-4">
        {!activeDetail ? (
          <div className="rounded-xl border border-slate-800 bg-slate-900/40 p-10 text-center text-sm text-slate-400">
            Select a module on the left to inspect its documentation, connections, and functions.
          </div>
        ) : (
          <>
            <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-5 space-y-4">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <div className="text-base font-mono font-semibold text-cyan-300 break-all">
                    {activeDetail.file_path}
                  </div>
                  <div className="flex flex-wrap items-center gap-2 mt-1.5 text-xs text-slate-400">
                    <span className="px-2 py-0.5 rounded bg-slate-800 text-slate-300 capitalize">
                      {activeDetail.language}
                    </span>
                    <span className="px-2 py-0.5 rounded bg-indigo-500/15 text-indigo-300 border border-indigo-500/30">
                      {activeDetail.responsibility}
                    </span>
                    <span>{activeDetail.lines_of_code} lines</span>
                    <span>{activeDetail.symbols.length} symbols</span>
                    {activeDetail.ai_detection && (
                      <span
                        className={`px-2 py-0.5 rounded border ${aiBadgeStyle(
                          activeDetail.ai_detection.label
                        )}`}
                      >
                        {aiLabelText(activeDetail.ai_detection.label)} ({activeDetail.ai_detection.score}%)
                      </span>
                    )}
                  </div>
                </div>

                {activeDetail.content && (
                  <button
                    onClick={() => setShowSource((v) => !v)}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs font-medium text-slate-200 transition"
                  >
                    <Code2 className="w-3.5 h-3.5" />
                    {showSource ? "Hide Source" : "View Source"}
                  </button>
                )}
              </div>

              <p className="text-sm text-slate-300 leading-relaxed">{activeDetail.summary}</p>

              {activeDetail.ai_detection && activeDetail.ai_detection.signals.length > 0 && (
                <div className="rounded-lg bg-slate-950/60 border border-slate-800 p-3 space-y-1">
                  <div className="text-xs font-medium text-amber-300">
                    AI-Pattern Detection Signals ({activeDetail.ai_detection.score}%)
                  </div>
                  <ul className="space-y-0.5 text-xs text-slate-400">
                    {activeDetail.ai_detection.signals.map((sig, i) => (
                      <li key={i}>• {sig}</li>
                    ))}
                  </ul>
                </div>
              )}

              {/* Module Connections */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3 pt-1">
                <div className="rounded-lg bg-slate-950/60 border border-slate-800 p-3">
                  <div className="text-xs font-medium text-slate-300 flex items-center gap-1.5 mb-2">
                    <ArrowRight className="w-3.5 h-3.5 text-indigo-400" />
                    Internal Imports ({activeDetail.resolved_imports.length})
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                    {activeDetail.resolved_imports.length === 0 ? (
                      <span className="text-xs text-slate-500">No internal module imports</span>
                    ) : (
                      activeDetail.resolved_imports.map((imp) => (
                        <button
                          key={imp}
                          onClick={() => onSelectPath(imp)}
                          className="text-[11px] font-mono px-2 py-0.5 rounded bg-slate-800 hover:bg-indigo-600/30 text-cyan-300 transition"
                        >
                          {imp}
                        </button>
                      ))
                    )}
                  </div>
                </div>

                <div className="rounded-lg bg-slate-950/60 border border-slate-800 p-3">
                  <div className="text-xs font-medium text-slate-300 flex items-center gap-1.5 mb-2">
                    <ArrowLeft className="w-3.5 h-3.5 text-emerald-400" />
                    Imported By ({activeDetail.imported_by.length})
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                    {activeDetail.imported_by.length === 0 ? (
                      <span className="text-xs text-slate-500">Top-level / not imported internally</span>
                    ) : (
                      activeDetail.imported_by.map((dep) => (
                        <button
                          key={dep}
                          onClick={() => onSelectPath(dep)}
                          className="text-[11px] font-mono px-2 py-0.5 rounded bg-slate-800 hover:bg-emerald-600/30 text-emerald-300 transition"
                        >
                          {dep}
                        </button>
                      ))
                    )}
                  </div>
                </div>
              </div>
            </div>

            {showSource && activeDetail.content && (
              <div className="rounded-xl border border-slate-800 bg-[#0b101d] overflow-hidden">
                <div className="px-4 py-2 border-b border-slate-800 text-xs text-slate-400 font-mono flex justify-between">
                  <span>{activeDetail.file_path}</span>
                  <span>{loadingSource ? "Loading..." : `${activeDetail.lines_of_code} lines`}</span>
                </div>
                <pre className="p-4 text-xs font-mono text-slate-300 overflow-auto max-h-[420px] leading-relaxed">
                  {activeDetail.content.split("\n").map((ln, idx) => {
                    const lineNo = idx + 1;
                    const isFlagged = activeDetail.ai_detection?.flagged_lines?.includes(lineNo);
                    return (
                      <div
                        key={idx}
                        className={`flex gap-4 px-1 rounded ${
                          isFlagged ? "bg-amber-500/15 border-l-2 border-amber-400" : ""
                        }`}
                        title={isFlagged ? "Flagged AI-pattern indicator line" : undefined}
                      >
                        <span
                          className={`select-none w-8 text-right shrink-0 ${
                            isFlagged ? "text-amber-300 font-semibold" : "text-slate-600"
                          }`}
                        >
                          {lineNo}
                        </span>
                        <span>{ln}</span>
                      </div>
                    );
                  })}
                </pre>
              </div>
            )}

            {/* Symbols / Functions / Classes */}
            <div className="space-y-3">
              <h3 className="text-sm font-semibold text-slate-200">
                Functions, Methods & Classes ({activeDetail.symbols.length})
              </h3>
              {activeDetail.symbols.length === 0 ? (
                <div className="rounded-xl border border-slate-800 bg-slate-900/40 p-6 text-xs text-slate-400">
                  No top-level functions or classes parsed in this file.
                </div>
              ) : (
                activeDetail.symbols.map((sym) => (
                  <div
                    key={sym.id}
                    className="rounded-xl border border-slate-800 bg-slate-900/50 p-4 space-y-2.5"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex items-center gap-2">
                        {sym.kind === "class" ? (
                          <Boxes className="w-4 h-4 text-emerald-400" />
                        ) : (
                          <FunctionSquare className="w-4 h-4 text-indigo-400" />
                        )}
                        <span className="text-sm font-mono font-semibold text-slate-100">
                          {sym.qualified_name}
                        </span>
                        <span className="text-[10px] uppercase px-2 py-0.5 rounded bg-slate-800 text-slate-300">
                          {sym.kind}
                        </span>
                        {sym.ai_detection && sym.ai_detection.score >= 30 && (
                          <span
                            className={`text-[10px] px-2 py-0.5 rounded border ${aiBadgeStyle(
                              sym.ai_detection.label
                            )}`}
                          >
                            {aiLabelText(sym.ai_detection.label)} ({sym.ai_detection.score}%)
                          </span>
                        )}
                      </div>
                      <span className="text-xs font-mono text-slate-500">
                        L{sym.start_line}–L{sym.end_line}
                      </span>
                    </div>

                    <pre className="text-xs font-mono text-cyan-300 bg-slate-950/70 border border-slate-800/80 rounded-lg px-3 py-2 overflow-x-auto">
                      {sym.signature}
                    </pre>

                    <p className="text-xs text-slate-300 leading-relaxed">{sym.summary}</p>

                    {(sym.calls.length > 0 || sym.called_by.length > 0) && (
                      <div className="flex flex-wrap gap-4 pt-1 text-[11px] text-slate-400">
                        {sym.calls.length > 0 && (
                          <div>
                            <span className="text-slate-500 mr-1.5">Calls:</span>
                            {sym.calls.slice(0, 6).map((c) => (
                              <code key={c} className="mr-1.5 px-1.5 py-0.5 rounded bg-slate-800 text-slate-300">
                                {c}
                              </code>
                            ))}
                          </div>
                        )}
                        {sym.called_by.length > 0 && (
                          <div>
                            <span className="text-slate-500 mr-1.5">Called by:</span>
                            {sym.called_by.slice(0, 4).map((cb) => (
                              <code key={cb} className="mr-1.5 px-1.5 py-0.5 rounded bg-slate-800 text-emerald-300">
                                {cb}
                              </code>
                            ))}
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                ))
              )}
            </div>
          </>
        )}
      </div>
    </div>
  );
}
