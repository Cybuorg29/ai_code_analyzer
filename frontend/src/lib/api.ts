export type ProviderType = "static" | "gemini" | "openai" | "ollama";

export interface LLMConfig {
  provider: ProviderType;
  model?: string;
  api_key?: string;
  base_url?: string;
}

export interface RepoStats {
  files: number;
  functions: number;
  classes: number;
  workflows: number;
  module_edges: number;
  call_edges: number;
  lines_of_code: number;
  languages: Record<string, number>;
  ai_score?: number;
  ai_likely_files?: number;
  ai_likely_functions?: number;
}

export interface AIDetectionResult {
  score: number;
  label: "likely_human" | "mixed_or_uncertain" | "likely_ai";
  confidence: "low" | "medium" | "high";
  signals: string[];
  flagged_lines: number[];
  explicit_marker: boolean;
  llm_reasoning: string;
}

export interface AIAuditItem {
  kind: "module" | "symbol";
  file_path: string;
  symbol_name: string;
  start_line: number;
  end_line: number;
  detection: AIDetectionResult;
}

export interface AIAuditSummary {
  repo_id: string;
  repo_name: string;
  overall_ai_score: number;
  total_modules: number;
  likely_ai_modules: number;
  mixed_modules: number;
  likely_human_modules: number;
  total_symbols: number;
  likely_ai_symbols: number;
  mixed_symbols: number;
  likely_human_symbols: number;
  explicit_markers_count: number;
  git_ai_commits: string[];
  methodology_note: string;
  flagged_modules: AIAuditItem[];
  flagged_symbols: AIAuditItem[];
}

export interface RepoSummary {
  id: string;
  name: string;
  source: string;
  source_type: "github" | "local";
  status: "queued" | "cloning" | "parsing" | "analyzing" | "documenting" | "ready" | "failed";
  progress: number;
  stage_message: string;
  error?: string | null;
  provider_used: string;
  created_at: string;
  updated_at: string;
  stats: RepoStats;
}

export interface SymbolDoc {
  id: string;
  repo_id: string;
  file_path: string;
  name: string;
  qualified_name: string;
  kind: "function" | "method" | "class";
  signature: string;
  params: string[];
  return_type: string;
  start_line: number;
  end_line: number;
  docstring: string;
  summary: string;
  calls: string[];
  called_by: string[];
  decorators: string[];
  code_snippet: string;
  ai_detection?: AIDetectionResult | null;
}

export interface ModuleDoc {
  id: string;
  repo_id: string;
  file_path: string;
  language: string;
  lines_of_code: number;
  imports: string[];
  resolved_imports: string[];
  imported_by: string[];
  exports: string[];
  summary: string;
  responsibility: string;
  symbols: SymbolDoc[];
  content?: string | null;
  ai_detection?: AIDetectionResult | null;
}

export interface WorkflowStep {
  step_number: number;
  module_path: string;
  symbol_name: string;
  action: string;
  line: number;
}

export interface WorkflowDoc {
  id: string;
  repo_id: string;
  title: string;
  entry_point: string;
  category: "api" | "cli" | "ui" | "pipeline" | "core";
  summary: string;
  steps: WorkflowStep[];
  mermaid_diagram: string;
}

export interface GraphNode {
  id: string;
  label: string;
  path: string;
  language: string;
  group: string;
  in_degree: number;
  out_degree: number;
  symbol_count: number;
  summary: string;
}

export interface GraphEdge {
  source: string;
  target: string;
  kind: "imports" | "calls";
  label: string;
}

export interface GraphData {
  nodes: GraphNode[];
  edges: GraphEdge[];
}

export interface KnowledgeBaseOverview {
  repo: RepoSummary;
  architecture_summary: string;
  tech_stack: string[];
  entry_points: string[];
  architecture_mermaid: string;
  key_modules: Array<{
    file_path: string;
    responsibility: string;
    summary: string;
    symbol_count: number;
    in_degree: number;
    out_degree: number;
  }>;
  workflows: WorkflowDoc[];
  ai_audit_overview?: Record<string, number>;
}

export interface SearchResult {
  kind: "module" | "symbol" | "workflow";
  id: string;
  title: string;
  subtitle: string;
  file_path: string;
  line: number;
  snippet: string;
}

export interface Citation {
  file_path: string;
  symbol_name: string;
  start_line: number;
  end_line: number;
  excerpt: string;
}

export interface AskResponse {
  answer: string;
  citations: Citation[];
  provider_used: string;
}

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers || {}),
    },
  });
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const data = await res.json();
      if (data?.detail) detail = String(data.detail);
    } catch {
      // ignore parse failure
    }
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}

export const api = {
  listRepos: () => request<RepoSummary[]>("/api/repos"),
  getRepo: (id: string) => request<RepoSummary>(`/api/repos/${id}`),
  deleteRepo: (id: string) => request<{ deleted: boolean }>(`/api/repos/${id}`, { method: "DELETE" }),
  ingestRepo: (payload: { source: string; branch?: string; max_files?: number; llm: LLMConfig }) =>
    request<RepoSummary>("/api/repos/ingest", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  getOverview: (id: string) => request<KnowledgeBaseOverview>(`/api/repos/${id}/overview`),
  getGraphs: (id: string) =>
    request<{ module_graph: GraphData; call_graph: GraphData }>(`/api/repos/${id}/graphs`),
  listModules: (id: string) => request<ModuleDoc[]>(`/api/repos/${id}/modules`),
  getModule: (id: string, path: string) =>
    request<ModuleDoc>(`/api/repos/${id}/module?path=${encodeURIComponent(path)}`),
  listWorkflows: (id: string) => request<WorkflowDoc[]>(`/api/repos/${id}/workflows`),
  getAiAudit: (id: string) => request<AIAuditSummary>(`/api/repos/${id}/ai-audit`),
  searchRepo: (id: string, q: string) =>
    request<SearchResult[]>(`/api/repos/${id}/search?q=${encodeURIComponent(q)}`),
  askRepo: (id: string, question: string, llm: LLMConfig) =>
    request<AskResponse>(`/api/repos/${id}/ask`, {
      method: "POST",
      body: JSON.stringify({ question, llm }),
    }),
  exportUrl: (id: string) => `/api/repos/${id}/export`,
};
