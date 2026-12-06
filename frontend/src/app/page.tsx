"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { api, LLMConfig, ProviderType, RepoSummary } from "@/lib/api";
import {
  BookOpen,
  GitBranch,
  Loader2,
  Trash2,
  ArrowRight,
  FolderGit2,
  Sparkles,
  CheckCircle2,
  AlertCircle,
} from "lucide-react";

const SAMPLE_REPOS = [
  "https://github.com/pallets/click",
  "https://github.com/tiangolo/fastapi",
  "https://github.com/expressjs/express",
];

export default function HomePage() {
  const router = useRouter();
  const [source, setSource] = useState("");
  const [branch, setBranch] = useState("");
  const [provider, setProvider] = useState<ProviderType>("static");
  const [apiKey, setApiKey] = useState("");
  const [model, setModel] = useState("");
  const [showAdvanced, setShowAdvanced] = useState(false);

  const [repos, setRepos] = useState<RepoSummary[]>([]);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  const fetchRepos = async () => {
    try {
      const list = await api.listRepos();
      setRepos(list);
    } catch {
      // backend may still be starting
    }
  };

  useEffect(() => {
    fetchRepos();
  }, []);

  // Poll while any repo is actively processing
  useEffect(() => {
    const hasActive = repos.some((r) => !["ready", "failed"].includes(r.status));
    if (!hasActive) return;
    const timer = setInterval(fetchRepos, 1500);
    return () => clearInterval(timer);
  }, [repos]);

  const handleIngest = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!source.trim() || submitting) return;
    setError("");
    setSubmitting(true);

    const llm: LLMConfig = {
      provider,
      ...(model.trim() ? { model: model.trim() } : {}),
      ...(apiKey.trim() ? { api_key: apiKey.trim() } : {}),
    };

    try {
      const created = await api.ingestRepo({
        source: source.trim(),
        ...(branch.trim() ? { branch: branch.trim() } : {}),
        max_files: 250,
        llm,
      });
      setSource("");
      await fetchRepos();
      if (created.status === "ready") {
        router.push(`/repos/${created.id}`);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to start repository analysis");
    } finally {
      setSubmitting(false);
    }
  };

  const handleDelete = async (id: string) => {
    try {
      await api.deleteRepo(id);
      setRepos((prev) => prev.filter((r) => r.id !== id));
    } catch {
      // ignore
    }
  };

  return (
    <main className="min-h-screen bg-[#090d16] text-slate-100">
      {/* Top Navbar */}
      <header className="border-b border-slate-800/80 bg-[#0b101d]/80 backdrop-blur sticky top-0 z-20">
        <div className="max-w-6xl mx-auto px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-lg bg-indigo-600/20 border border-indigo-500/40 flex items-center justify-center">
              <BookOpen className="w-4 h-4 text-indigo-400" />
            </div>
            <div>
              <span className="font-bold tracking-tight text-slate-100">RepoAtlas</span>
              <span className="ml-2 text-xs text-slate-400 hidden sm:inline">
                GitHub Documentation & Knowledge Base Builder
              </span>
            </div>
          </div>
          <span className="text-xs px-2.5 py-1 rounded-full bg-slate-800/80 border border-slate-700 text-slate-300">
            Python • JS • TypeScript
          </span>
        </div>
      </header>

      <div className="max-w-6xl mx-auto px-6 py-10 space-y-10">
        {/* Hero + Ingest Card */}
        <section className="rounded-2xl border border-slate-800 bg-gradient-to-br from-slate-900/90 via-[#0d1425] to-indigo-950/30 p-6 sm:p-8 space-y-6 shadow-xl">
          <div className="max-w-3xl space-y-2">
            <h1 className="text-2xl sm:text-3xl font-bold tracking-tight text-white">
              Turn any GitHub repository into an interactive knowledge base
            </h1>
            <p className="text-sm text-slate-300 leading-relaxed">
              Automatically extract AST function & class documentation, map module dependencies, trace end-to-end execution workflows with Mermaid diagrams, and ask grounded questions over the codebase.
            </p>
          </div>

          <form onSubmit={handleIngest} className="space-y-4">
            <div className="flex flex-col sm:flex-row gap-3">
              <div className="relative flex-1">
                <FolderGit2 className="w-4 h-4 text-slate-500 absolute left-3.5 top-3.5" />
                <input
                  value={source}
                  onChange={(e) => setSource(e.target.value)}
                  placeholder="https://github.com/owner/repo  or  owner/repo  or  /local/path"
                  className="w-full pl-10 pr-4 py-3 rounded-xl bg-slate-950/90 border border-slate-700 text-sm text-slate-100 placeholder:text-slate-500 focus:outline-none focus:border-indigo-500"
                />
              </div>
              <button
                type="submit"
                disabled={submitting || !source.trim()}
                className="px-6 py-3 rounded-xl bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-sm font-semibold text-white inline-flex items-center justify-center gap-2 transition shrink-0"
              >
                {submitting ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4" />}
                Build Knowledge Base
              </button>
            </div>

            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex flex-wrap items-center gap-2 text-xs">
                <span className="text-slate-500">Try sample:</span>
                {SAMPLE_REPOS.map((sample) => (
                  <button
                    key={sample}
                    type="button"
                    onClick={() => setSource(sample)}
                    className="px-2.5 py-1 rounded-md bg-slate-900 hover:bg-slate-800 border border-slate-800 text-slate-300 font-mono text-[11px] transition"
                  >
                    {sample.replace("https://github.com/", "")}
                  </button>
                ))}
              </div>

              <button
                type="button"
                onClick={() => setShowAdvanced((v) => !v)}
                className="text-xs text-indigo-400 hover:text-indigo-300"
              >
                {showAdvanced ? "Hide AI & Branch Options" : "Configure AI Provider / Branch"}
              </button>
            </div>

            {showAdvanced && (
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 pt-2 border-t border-slate-800/80">
                <div>
                  <label className="block text-[11px] text-slate-400 mb-1">Documentation Provider</label>
                  <select
                    value={provider}
                    onChange={(e) => setProvider(e.target.value as ProviderType)}
                    className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-xs text-slate-200"
                  >
                    <option value="static">Static AST + Graph (Offline, Instant)</option>
                    <option value="gemini">Google Gemini</option>
                    <option value="openai">OpenAI</option>
                    <option value="ollama">Local Ollama</option>
                  </select>
                </div>

                <div>
                  <label className="block text-[11px] text-slate-400 mb-1">Branch (Optional)</label>
                  <input
                    value={branch}
                    onChange={(e) => setBranch(e.target.value)}
                    placeholder="main"
                    className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-xs text-slate-200"
                  />
                </div>

                {provider !== "static" && (
                  <>
                    <div>
                      <label className="block text-[11px] text-slate-400 mb-1">Model Name (Optional)</label>
                      <input
                        value={model}
                        onChange={(e) => setModel(e.target.value)}
                        placeholder={
                          provider === "gemini"
                            ? "gemini-2.5-flash"
                            : provider === "openai"
                            ? "gpt-4o-mini"
                            : "qwen2.5-coder:7b"
                        }
                        className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-xs text-slate-200"
                      />
                    </div>
                    {provider !== "ollama" && (
                      <div>
                        <label className="block text-[11px] text-slate-400 mb-1">API Key (or use .env)</label>
                        <input
                          type="password"
                          value={apiKey}
                          onChange={(e) => setApiKey(e.target.value)}
                          placeholder="Paste API key..."
                          className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-xs text-slate-200"
                        />
                      </div>
                    )}
                  </>
                )}
              </div>
            )}

            {error && (
              <div className="p-3 rounded-lg bg-red-950/50 border border-red-800 text-xs text-red-300">
                {error}
              </div>
            )}
          </form>
        </section>

        {/* Indexed Repositories */}
        <section className="space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-semibold text-slate-100">
              Knowledge Bases ({repos.length})
            </h2>
          </div>

          {repos.length === 0 ? (
            <div className="rounded-xl border border-dashed border-slate-800 bg-slate-900/30 p-12 text-center space-y-2">
              <p className="text-sm text-slate-300">No repositories indexed yet.</p>
              <p className="text-xs text-slate-500">
                Paste a GitHub repository URL or a local project path above to generate its full documentation.
              </p>
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {repos.map((repo) => {
                const isReady = repo.status === "ready";
                const isFailed = repo.status === "failed";
                return (
                  <div
                    key={repo.id}
                    className="rounded-xl border border-slate-800 bg-slate-900/50 p-5 space-y-4 flex flex-col justify-between"
                  >
                    <div className="space-y-2">
                      <div className="flex items-start justify-between gap-3">
                        <div className="min-w-0">
                          <div className="flex items-center gap-2">
                            <GitBranch className="w-4 h-4 text-indigo-400 shrink-0" />
                            <h3 className="font-semibold text-slate-100 truncate">{repo.name}</h3>
                          </div>
                          <p className="text-xs font-mono text-slate-500 truncate mt-0.5">{repo.source}</p>
                        </div>

                        <button
                          onClick={() => handleDelete(repo.id)}
                          className="p-1.5 rounded-lg text-slate-500 hover:text-red-400 hover:bg-slate-800 transition"
                          title="Delete knowledge base"
                        >
                          <Trash2 className="w-4 h-4" />
                        </button>
                      </div>

                      {!isReady && !isFailed && (
                        <div className="space-y-1.5 pt-1">
                          <div className="flex items-center justify-between text-xs text-indigo-300">
                            <span className="inline-flex items-center gap-1.5">
                              <Loader2 className="w-3.5 h-3.5 animate-spin" />
                              {repo.stage_message || repo.status}
                            </span>
                            <span>{repo.progress}%</span>
                          </div>
                          <div className="h-1.5 rounded-full bg-slate-800 overflow-hidden">
                            <div
                              className="h-full bg-indigo-500 transition-all duration-300"
                              style={{ width: `${repo.progress}%` }}
                            />
                          </div>
                        </div>
                      )}

                      {isFailed && (
                        <div className="flex items-start gap-2 text-xs text-red-300 bg-red-950/40 border border-red-900/60 rounded-lg p-2.5">
                          <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
                          <span>{repo.error || "Analysis failed"}</span>
                        </div>
                      )}

                      {isReady && (
                        <div className="flex flex-wrap gap-2 text-xs text-slate-300 pt-1">
                          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-emerald-500/10 text-emerald-300 border border-emerald-500/20">
                            <CheckCircle2 className="w-3 h-3" /> Ready
                          </span>
                          <span className="px-2 py-0.5 rounded bg-slate-800">{repo.stats.files} files</span>
                          <span className="px-2 py-0.5 rounded bg-slate-800">{repo.stats.functions} functions</span>
                          <span className="px-2 py-0.5 rounded bg-slate-800">{repo.stats.workflows} workflows</span>
                        </div>
                      )}
                    </div>

                    {isReady && (
                      <Link
                        href={`/repos/${repo.id}`}
                        className="w-full inline-flex items-center justify-center gap-2 px-4 py-2 rounded-lg bg-slate-800 hover:bg-indigo-600 text-xs font-semibold text-slate-100 transition"
                      >
                        Open Knowledge Base
                        <ArrowRight className="w-3.5 h-3.5" />
                      </Link>
                    )}
                  </div>
                );
              })}
            </div>
          )}
        </section>
      </div>
    </main>
  );
}
