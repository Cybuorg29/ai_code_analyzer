"use client";

import React, { useEffect, useState } from "react";
import { api, SearchResult } from "@/lib/api";
import { Search, X, FileCode2, FunctionSquare, GitBranch } from "lucide-react";

interface Props {
  repoId: string;
  open: boolean;
  onClose: () => void;
  onSelectResult: (result: SearchResult) => void;
}

export default function SearchModal({ repoId, open, onClose, onSelectResult }: Props) {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<SearchResult[]>([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!open) return;
    const timer = setTimeout(async () => {
      if (!query.trim()) {
        setResults([]);
        return;
      }
      setLoading(true);
      try {
        const res = await api.searchRepo(repoId, query.trim());
        setResults(res);
      } catch {
        setResults([]);
      } finally {
        setLoading(false);
      }
    }, 180);
    return () => clearTimeout(timer);
  }, [query, repoId, open]);

  if (!open) return null;

  return (
    <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-start justify-center pt-20 px-4">
      <div className="w-full max-w-2xl rounded-2xl border border-slate-700 bg-[#0d1322] shadow-2xl overflow-hidden">
        <div className="flex items-center gap-3 px-4 py-3 border-b border-slate-800">
          <Search className="w-4 h-4 text-slate-400" />
          <input
            autoFocus
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search functions, classes, modules, or workflows..."
            className="flex-1 bg-transparent text-sm text-slate-100 placeholder:text-slate-500 focus:outline-none"
          />
          <button onClick={onClose} className="text-slate-400 hover:text-slate-200">
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="max-h-96 overflow-y-auto divide-y divide-slate-800/70">
          {loading ? (
            <div className="p-6 text-center text-xs text-slate-400">Searching knowledge base...</div>
          ) : results.length === 0 ? (
            <div className="p-6 text-center text-xs text-slate-500">
              {query.trim() ? "No matching symbols or modules found." : "Type a keyword to search across the repository."}
            </div>
          ) : (
            results.map((r) => (
              <button
                key={`${r.kind}-${r.id}`}
                onClick={() => {
                  onSelectResult(r);
                  onClose();
                }}
                className="w-full text-left px-4 py-3 hover:bg-slate-800/60 transition flex items-start gap-3"
              >
                <div className="mt-0.5">
                  {r.kind === "symbol" ? (
                    <FunctionSquare className="w-4 h-4 text-indigo-400" />
                  ) : r.kind === "workflow" ? (
                    <GitBranch className="w-4 h-4 text-amber-400" />
                  ) : (
                    <FileCode2 className="w-4 h-4 text-cyan-400" />
                  )}
                </div>
                <div className="min-w-0 flex-1">
                  <div className="flex items-center gap-2">
                    <span className="text-sm font-mono font-medium text-slate-100 truncate">
                      {r.title}
                    </span>
                    <span className="text-[10px] uppercase px-1.5 py-0.5 rounded bg-slate-800 text-slate-400">
                      {r.kind}
                    </span>
                  </div>
                  <div className="text-xs text-slate-400 truncate mt-0.5">{r.subtitle}</div>
                </div>
              </button>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
