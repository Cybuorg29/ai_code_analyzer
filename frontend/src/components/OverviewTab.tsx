"use client";

import React from "react";
import { KnowledgeBaseOverview } from "@/lib/api";
import MermaidDiagram from "./MermaidDiagram";
import { Boxes, FileCode2, FunctionSquare, GitBranch, Layers, ArrowUpRight, Bot } from "lucide-react";

interface Props {
  overview: KnowledgeBaseOverview;
  onOpenModule: (filePath: string) => void;
  onOpenWorkflows: () => void;
  onOpenAiAudit?: () => void;
}

export default function OverviewTab({ overview, onOpenModule, onOpenWorkflows, onOpenAiAudit }: Props) {
  const { repo, architecture_summary, tech_stack, entry_points, architecture_mermaid, key_modules, workflows } =
    overview;

  const statCards = [
    { label: "Source Files", value: repo.stats.files, icon: FileCode2, color: "text-indigo-400" },
    { label: "Functions & Methods", value: repo.stats.functions, icon: FunctionSquare, color: "text-cyan-400" },
    { label: "Classes", value: repo.stats.classes, icon: Boxes, color: "text-emerald-400" },
    { label: "Traced Workflows", value: repo.stats.workflows, icon: GitBranch, color: "text-amber-400" },
    { label: "AI Pattern Score", value: `${repo.stats.ai_score ?? 0}%`, icon: Bot, color: "text-rose-400" },
  ];

  return (
    <div className="space-y-6">
      {/* Metrics */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3">
        {statCards.map((s) => {
          const Icon = s.icon;
          return (
            <div
              key={s.label}
              className="rounded-xl border border-slate-800 bg-slate-900/50 p-4 flex flex-col justify-between"
            >
              <div className="flex items-center justify-between">
                <span className="text-xs text-slate-400">{s.label}</span>
                <Icon className={`w-4 h-4 ${s.color}`} />
              </div>
              <div className="text-2xl font-bold text-slate-100 mt-2">
                {typeof s.value === "number" ? s.value.toLocaleString() : s.value}
              </div>
            </div>
          );
        })}
      </div>

      {/* Summary + Tech Stack */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        <div className="lg:col-span-2 rounded-xl border border-slate-800 bg-slate-900/50 p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-semibold text-slate-100">Architecture & System Summary</h2>
            <span className="text-xs px-2.5 py-0.5 rounded-full bg-indigo-500/15 text-indigo-300 border border-indigo-500/30">
              {repo.provider_used}
            </span>
          </div>
          <div className="text-sm text-slate-300 leading-relaxed whitespace-pre-line">
            {architecture_summary}
          </div>
          {onOpenAiAudit && (
            <div className="pt-2 flex flex-wrap items-center justify-between gap-2 border-t border-slate-800/80 text-xs">
              <span className="text-slate-400">
                AI Code Audit: <strong className="text-slate-200">{repo.stats.ai_likely_files ?? 0}</strong> flagged
                files, <strong className="text-slate-200">{repo.stats.ai_likely_functions ?? 0}</strong> flagged
                functions
              </span>
              <button
                onClick={onOpenAiAudit}
                className="text-rose-300 hover:text-rose-200 inline-flex items-center gap-1"
              >
                Inspect AI Code Audit <ArrowUpRight className="w-3.5 h-3.5" />
              </button>
            </div>
          )}
        </div>

        <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-5 space-y-4">
          <div>
            <h3 className="text-sm font-semibold text-slate-200 mb-2">Detected Tech Stack</h3>
            <div className="flex flex-wrap gap-1.5">
              {tech_stack.length > 0 ? (
                tech_stack.map((tech) => (
                  <span
                    key={tech}
                    className="text-xs px-2.5 py-1 rounded-md bg-slate-800 text-cyan-300 border border-slate-700"
                  >
                    {tech}
                  </span>
                ))
              ) : (
                <span className="text-xs text-slate-500">Not detected</span>
              )}
            </div>
          </div>

          <div>
            <h3 className="text-sm font-semibold text-slate-200 mb-2">Languages Breakdown</h3>
            <div className="space-y-1.5">
              {Object.entries(repo.stats.languages).map(([lang, count]) => (
                <div key={lang} className="flex items-center justify-between text-xs">
                  <span className="text-slate-300 capitalize">{lang}</span>
                  <span className="font-mono text-slate-400">{count} files</span>
                </div>
              ))}
            </div>
          </div>

          <div>
            <h3 className="text-sm font-semibold text-slate-200 mb-2">Detected Entry Points</h3>
            {entry_points.length === 0 ? (
              <p className="text-xs text-slate-500">No explicit HTTP/CLI entry points detected.</p>
            ) : (
              <ul className="space-y-1 max-h-32 overflow-y-auto">
                {entry_points.map((ep) => (
                  <li key={ep} className="text-xs font-mono text-slate-300 truncate">
                    • {ep}
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
      </div>

      {/* Architecture Diagram */}
      {architecture_mermaid && (
        <MermaidDiagram chart={architecture_mermaid} title="Module Architecture Diagram" />
      )}

      {/* Key Modules */}
      <div className="space-y-3">
        <div className="flex items-center justify-between">
          <h2 className="text-base font-semibold text-slate-100">Core Modules & Connections</h2>
          {workflows.length > 0 && (
            <button
              onClick={onOpenWorkflows}
              className="text-xs text-indigo-400 hover:text-indigo-300 inline-flex items-center gap-1"
            >
              Explore {workflows.length} Execution Workflows
              <ArrowUpRight className="w-3.5 h-3.5" />
            </button>
          )}
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
          {key_modules.map((mod) => (
            <button
              key={mod.file_path}
              onClick={() => onOpenModule(mod.file_path)}
              className="text-left rounded-xl border border-slate-800 bg-slate-900/50 hover:border-indigo-500/50 hover:bg-slate-900 p-4 transition space-y-2"
            >
              <div className="flex items-start justify-between gap-2">
                <span className="text-xs font-mono font-semibold text-cyan-300 break-all">
                  {mod.file_path}
                </span>
                <span className="shrink-0 text-[10px] px-2 py-0.5 rounded bg-slate-800 text-slate-300">
                  {mod.responsibility}
                </span>
              </div>
              <p className="text-xs text-slate-400 line-clamp-3 leading-relaxed">{mod.summary}</p>
              <div className="flex items-center gap-3 text-[11px] text-slate-500 pt-1">
                <span>{mod.symbol_count} symbols</span>
                <span>↓ {mod.in_degree} dependents</span>
                <span>↑ {mod.out_degree} imports</span>
              </div>
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
