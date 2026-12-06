"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { api, AIAuditSummary, GraphData, KnowledgeBaseOverview, ModuleDoc, SearchResult } from "@/lib/api";
import OverviewTab from "@/components/OverviewTab";
import WorkflowsTab from "@/components/WorkflowsTab";
import GraphTab from "@/components/GraphTab";
import ExplorerTab from "@/components/ExplorerTab";
import AIDetectionTab from "@/components/AIDetectionTab";
import AskTab from "@/components/AskTab";
import SearchModal from "@/components/SearchModal";
import {
  ArrowLeft,
  BookOpen,
  Bot,
  Download,
  FileCode2,
  GitBranch,
  Loader2,
  MessageSquare,
  Network,
  Search,
} from "lucide-react";

type TabId = "overview" | "workflows" | "graph" | "explorer" | "ai-audit" | "ask";

export default function RepoKnowledgeBasePage() {
  const params = useParams<{ id: string }>();
  const repoId = params.id;

  const [tab, setTab] = useState<TabId>("overview");
  const [overview, setOverview] = useState<KnowledgeBaseOverview | null>(null);
  const [modules, setModules] = useState<ModuleDoc[]>([]);
  const [graphs, setGraphs] = useState<{ module_graph: GraphData; call_graph: GraphData } | null>(null);
  const [aiAudit, setAiAudit] = useState<AIAuditSummary | null>(null);
  const [selectedModulePath, setSelectedModulePath] = useState<string | null>(null);
  const [openSourceOnExplore, setOpenSourceOnExplore] = useState(false);
  const [searchOpen, setSearchOpen] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    async function load() {
      setLoading(true);
      setError("");
      try {
        const [ov, mods, gr, audit] = await Promise.all([
          api.getOverview(repoId),
          api.listModules(repoId),
          api.getGraphs(repoId),
          api.getAiAudit(repoId),
        ]);
        if (!active) return;
        setOverview(ov);
        setModules(mods);
        setGraphs(gr);
        setAiAudit(audit);
        if (mods.length > 0) setSelectedModulePath(mods[0].file_path);
      } catch (err) {
        if (active) setError(err instanceof Error ? err.message : "Failed to load repository knowledge base");
      } finally {
        if (active) setLoading(false);
      }
    }
    load();
    return () => {
      active = false;
    };
  }, [repoId]);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setSearchOpen((v) => !v);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, []);

  const openModule = (filePath: string, showSource = false) => {
    setSelectedModulePath(filePath);
    setOpenSourceOnExplore(showSource);
    setTab("explorer");
  };

  const handleSearchResult = (res: SearchResult) => {
    if (res.kind === "workflow") {
      setTab("workflows");
    } else if (res.file_path) {
      openModule(res.file_path);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-[#090d16] flex items-center justify-center text-slate-300 text-sm gap-2">
        <Loader2 className="w-5 h-5 animate-spin text-indigo-400" />
        Loading knowledge base...
      </div>
    );
  }

  if (error || !overview) {
    return (
      <div className="min-h-screen bg-[#090d16] flex flex-col items-center justify-center gap-4 p-6 text-center">
        <p className="text-sm text-red-300">{error || "Repository not found."}</p>
        <Link href="/" className="text-xs text-indigo-400 hover:underline">
          ← Back to RepoAtlas Home
        </Link>
      </div>
    );
  }

  const tabs: Array<{ id: TabId; label: string; icon: React.ComponentType<{ className?: string }> }> = [
    { id: "overview", label: "Overview & Architecture", icon: BookOpen },
    { id: "workflows", label: `Workflows (${overview.workflows.length})`, icon: GitBranch },
    { id: "graph", label: "Module & Call Graph", icon: Network },
    { id: "explorer", label: `Code Explorer (${modules.length})`, icon: FileCode2 },
    {
      id: "ai-audit",
      label: `AI Code Audit (${aiAudit ? aiAudit.likely_ai_symbols + aiAudit.mixed_symbols : 0})`,
      icon: Bot,
    },
    { id: "ask", label: "Ask Knowledge Base", icon: MessageSquare },
  ];

  return (
    <div className="min-h-screen bg-[#090d16] text-slate-100">
      {/* Top Bar */}
      <header className="border-b border-slate-800/80 bg-[#0b101d]/90 backdrop-blur sticky top-0 z-20">
        <div className="max-w-7xl mx-auto px-5 py-3 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3 min-w-0">
            <Link
              href="/"
              className="p-1.5 rounded-lg bg-slate-900 border border-slate-800 text-slate-400 hover:text-slate-100 transition"
              title="Back to Repositories"
            >
              <ArrowLeft className="w-4 h-4" />
            </Link>
            <div className="min-w-0">
              <h1 className="text-base font-bold text-slate-100 truncate">{overview.repo.name}</h1>
              <p className="text-[11px] font-mono text-slate-500 truncate">{overview.repo.source}</p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={() => setSearchOpen(true)}
              className="inline-flex items-center gap-2 px-3 py-1.5 rounded-lg bg-slate-900 hover:bg-slate-800 border border-slate-700 text-xs text-slate-300 transition"
            >
              <Search className="w-3.5 h-3.5 text-slate-400" />
              <span>Search Docs</span>
              <kbd className="text-[10px] px-1.5 py-0.5 rounded bg-slate-800 text-slate-400 font-mono">
                ⌘K
              </kbd>
            </button>

            <a
              href={api.exportUrl(repoId)}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-xs font-medium text-white transition"
            >
              <Download className="w-3.5 h-3.5" />
              Export Markdown
            </a>
          </div>
        </div>

        {/* Navigation Tabs */}
        <div className="max-w-7xl mx-auto px-5 flex items-center gap-1 overflow-x-auto">
          {tabs.map((t) => {
            const Icon = t.icon;
            const active = tab === t.id;
            return (
              <button
                key={t.id}
                onClick={() => setTab(t.id)}
                className={`inline-flex items-center gap-1.5 px-3.5 py-2.5 text-xs font-medium border-b-2 transition whitespace-nowrap ${
                  active
                    ? "border-indigo-500 text-indigo-300"
                    : "border-transparent text-slate-400 hover:text-slate-200"
                }`}
              >
                <Icon className="w-3.5 h-3.5" />
                {t.label}
              </button>
            );
          })}
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-5 py-6">
        {tab === "overview" && (
          <OverviewTab
            overview={overview}
            onOpenModule={openModule}
            onOpenWorkflows={() => setTab("workflows")}
            onOpenAiAudit={() => setTab("ai-audit")}
          />
        )}
        {tab === "workflows" && (
          <WorkflowsTab workflows={overview.workflows} onOpenModule={openModule} />
        )}
        {tab === "graph" && graphs && (
          <GraphTab
            moduleGraph={graphs.module_graph}
            callGraph={graphs.call_graph}
            onOpenModule={openModule}
          />
        )}
        {tab === "explorer" && (
          <ExplorerTab
            repoId={repoId}
            modules={modules}
            selectedPath={selectedModulePath}
            initialShowSource={openSourceOnExplore}
            onSelectPath={(path) => {
              setOpenSourceOnExplore(false);
              setSelectedModulePath(path);
            }}
          />
        )}
        {tab === "ai-audit" && aiAudit && (
          <AIDetectionTab audit={aiAudit} onOpenModule={openModule} />
        )}
        {tab === "ask" && (
          <AskTab
            repoId={repoId}
            repoName={overview.repo.name}
            onOpenModule={openModule}
          />
        )}
      </main>

      <SearchModal
        repoId={repoId}
        open={searchOpen}
        onClose={() => setSearchOpen(false)}
        onSelectResult={handleSearchResult}
      />
    </div>
  );
}
