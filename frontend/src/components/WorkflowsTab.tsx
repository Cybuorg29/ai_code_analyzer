"use client";

import React, { useState } from "react";
import { WorkflowDoc } from "@/lib/api";
import MermaidDiagram from "./MermaidDiagram";
import { GitBranch, ArrowRight, FileCode2 } from "lucide-react";

interface Props {
  workflows: WorkflowDoc[];
  onOpenModule: (filePath: string) => void;
}

const CATEGORY_STYLE: Record<string, string> = {
  api: "bg-cyan-500/15 text-cyan-300 border-cyan-500/30",
  cli: "bg-amber-500/15 text-amber-300 border-amber-500/30",
  ui: "bg-pink-500/15 text-pink-300 border-pink-500/30",
  pipeline: "bg-indigo-500/15 text-indigo-300 border-indigo-500/30",
  core: "bg-emerald-500/15 text-emerald-300 border-emerald-500/30",
};

export default function WorkflowsTab({ workflows, onOpenModule }: Props) {
  const [selectedIdx, setSelectedIdx] = useState(0);
  const active = workflows[selectedIdx] || null;

  if (workflows.length === 0) {
    return (
      <div className="rounded-xl border border-slate-800 bg-slate-900/40 p-10 text-center text-sm text-slate-400">
        No execution workflows detected in this repository.
      </div>
    );
  }

  return (
    <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
      {/* Left workflow list */}
      <div className="lg:col-span-4 space-y-2">
        <div className="text-xs font-semibold uppercase tracking-wider text-slate-400 px-1 mb-2">
          Execution Workflows ({workflows.length})
        </div>
        {workflows.map((wf, idx) => {
          const isSelected = idx === selectedIdx;
          return (
            <button
              key={wf.id}
              onClick={() => setSelectedIdx(idx)}
              className={`w-full text-left rounded-xl border p-3.5 transition space-y-1.5 ${
                isSelected
                  ? "border-indigo-500 bg-indigo-950/30"
                  : "border-slate-800 bg-slate-900/50 hover:border-slate-700"
              }`}
            >
              <div className="flex items-center justify-between gap-2">
                <span className="text-sm font-medium text-slate-100 truncate">{wf.title}</span>
                <span
                  className={`text-[10px] uppercase px-2 py-0.5 rounded border ${
                    CATEGORY_STYLE[wf.category] || CATEGORY_STYLE.core
                  }`}
                >
                  {wf.category}
                </span>
              </div>
              <div className="text-xs font-mono text-slate-400 truncate">{wf.entry_point}</div>
              <div className="text-[11px] text-slate-500">{wf.steps.length} traced steps</div>
            </button>
          );
        })}
      </div>

      {/* Right workflow details */}
      {active && (
        <div className="lg:col-span-8 space-y-4">
          <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-5 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <GitBranch className="w-4 h-4 text-indigo-400" />
                <h2 className="text-base font-semibold text-slate-100">{active.title}</h2>
              </div>
              <span
                className={`text-xs uppercase px-2.5 py-0.5 rounded border ${
                  CATEGORY_STYLE[active.category] || CATEGORY_STYLE.core
                }`}
              >
                {active.category}
              </span>
            </div>
            <p className="text-sm text-slate-300 leading-relaxed">{active.summary}</p>
          </div>

          {active.mermaid_diagram && (
            <MermaidDiagram chart={active.mermaid_diagram} title={`Flow Diagram — ${active.title}`} />
          )}

          <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-5 space-y-3">
            <h3 className="text-sm font-semibold text-slate-200">Step-by-Step Execution Trace</h3>
            <div className="space-y-2.5">
              {active.steps.map((step) => (
                <div
                  key={step.step_number}
                  className="flex items-start gap-3 p-3 rounded-lg bg-slate-950/60 border border-slate-800/80"
                >
                  <div className="w-6 h-6 rounded-full bg-indigo-600/20 border border-indigo-500/40 text-indigo-300 text-xs font-semibold flex items-center justify-center shrink-0 mt-0.5">
                    {step.step_number}
                  </div>
                  <div className="min-w-0 flex-1 space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="text-sm font-mono font-semibold text-cyan-300">
                        {step.symbol_name}
                      </span>
                      <ArrowRight className="w-3.5 h-3.5 text-slate-600" />
                      <button
                        onClick={() => onOpenModule(step.module_path)}
                        className="inline-flex items-center gap-1 text-xs font-mono text-slate-400 hover:text-indigo-300 underline decoration-slate-700"
                      >
                        <FileCode2 className="w-3.5 h-3.5" />
                        {step.module_path}:{step.line}
                      </button>
                    </div>
                    <p className="text-xs text-slate-300 leading-relaxed">{step.action}</p>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
