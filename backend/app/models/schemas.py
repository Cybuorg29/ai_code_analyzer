from __future__ import annotations

from typing import Any, Literal, Optional
from pydantic import BaseModel, Field


ProviderType = Literal["static", "gemini", "openai", "ollama"]


class LLMConfig(BaseModel):
    provider: ProviderType = "static"
    model: Optional[str] = None
    api_key: Optional[str] = None
    base_url: Optional[str] = None


class IngestRequest(BaseModel):
    source: str = Field(..., description="GitHub repo URL (https://github.com/owner/repo) or local path")
    branch: Optional[str] = None
    max_files: int = Field(default=250, ge=1, le=1000)
    llm: LLMConfig = Field(default_factory=LLMConfig)


class RepoStats(BaseModel):
    files: int = 0
    functions: int = 0
    classes: int = 0
    workflows: int = 0
    module_edges: int = 0
    call_edges: int = 0
    lines_of_code: int = 0
    languages: dict[str, int] = Field(default_factory=dict)
    ai_score: int = 0
    ai_likely_files: int = 0
    ai_likely_functions: int = 0


class AIDetectionResult(BaseModel):
    score: int = Field(default=0, ge=0, le=100)
    label: Literal["likely_human", "mixed_or_uncertain", "likely_ai"] = "likely_human"
    confidence: Literal["low", "medium", "high"] = "low"
    signals: list[str] = Field(default_factory=list)
    flagged_lines: list[int] = Field(default_factory=list)
    explicit_marker: bool = False
    llm_reasoning: str = ""


class AIAuditItem(BaseModel):
    kind: Literal["module", "symbol"]
    file_path: str
    symbol_name: str = ""
    start_line: int = 1
    end_line: int = 1
    detection: AIDetectionResult


class AIAuditSummary(BaseModel):
    repo_id: str
    repo_name: str
    overall_ai_score: int = 0
    total_modules: int = 0
    likely_ai_modules: int = 0
    mixed_modules: int = 0
    likely_human_modules: int = 0
    total_symbols: int = 0
    likely_ai_symbols: int = 0
    mixed_symbols: int = 0
    likely_human_symbols: int = 0
    explicit_markers_count: int = 0
    git_ai_commits: list[str] = Field(default_factory=list)
    methodology_note: str = ""
    flagged_modules: list[AIAuditItem] = Field(default_factory=list)
    flagged_symbols: list[AIAuditItem] = Field(default_factory=list)


class RepoSummary(BaseModel):
    id: str
    name: str
    source: str
    source_type: Literal["github", "local"]
    status: Literal["queued", "cloning", "parsing", "analyzing", "documenting", "ready", "failed"]
    progress: int = 0
    stage_message: str = ""
    error: Optional[str] = None
    provider_used: str = "static"
    created_at: str
    updated_at: str
    stats: RepoStats = Field(default_factory=RepoStats)


class SymbolDoc(BaseModel):
    id: str
    repo_id: str
    file_path: str
    name: str
    qualified_name: str
    kind: Literal["function", "method", "class"]
    signature: str
    params: list[str] = Field(default_factory=list)
    return_type: str = ""
    start_line: int
    end_line: int
    docstring: str = ""
    summary: str = ""
    calls: list[str] = Field(default_factory=list)
    called_by: list[str] = Field(default_factory=list)
    decorators: list[str] = Field(default_factory=list)
    code_snippet: str = ""
    ai_detection: Optional[AIDetectionResult] = None


class ModuleDoc(BaseModel):
    id: str
    repo_id: str
    file_path: str
    language: str
    lines_of_code: int
    imports: list[str] = Field(default_factory=list)
    resolved_imports: list[str] = Field(default_factory=list)
    imported_by: list[str] = Field(default_factory=list)
    exports: list[str] = Field(default_factory=list)
    summary: str = ""
    responsibility: str = ""
    symbols: list[SymbolDoc] = Field(default_factory=list)
    content: Optional[str] = None
    ai_detection: Optional[AIDetectionResult] = None


class WorkflowStep(BaseModel):
    step_number: int
    module_path: str
    symbol_name: str
    action: str
    line: int = 1


class WorkflowDoc(BaseModel):
    id: str
    repo_id: str
    title: str
    entry_point: str
    category: Literal["api", "cli", "ui", "pipeline", "core"] = "core"
    summary: str = ""
    steps: list[WorkflowStep] = Field(default_factory=list)
    mermaid_diagram: str = ""


class GraphNode(BaseModel):
    id: str
    label: str
    path: str = ""
    language: str = ""
    group: str = "module"
    in_degree: int = 0
    out_degree: int = 0
    symbol_count: int = 0
    summary: str = ""


class GraphEdge(BaseModel):
    source: str
    target: str
    kind: Literal["imports", "calls"] = "imports"
    label: str = ""


class GraphData(BaseModel):
    nodes: list[GraphNode] = Field(default_factory=list)
    edges: list[GraphEdge] = Field(default_factory=list)


class KnowledgeBaseOverview(BaseModel):
    repo: RepoSummary
    architecture_summary: str = ""
    tech_stack: list[str] = Field(default_factory=list)
    entry_points: list[str] = Field(default_factory=list)
    architecture_mermaid: str = ""
    key_modules: list[dict[str, Any]] = Field(default_factory=list)
    workflows: list[WorkflowDoc] = Field(default_factory=list)
    ai_audit_overview: dict[str, Any] = Field(default_factory=dict)


class SearchResult(BaseModel):
    kind: Literal["module", "symbol", "workflow"]
    id: str
    title: str
    subtitle: str
    file_path: str = ""
    line: int = 1
    snippet: str = ""


class Citation(BaseModel):
    file_path: str
    symbol_name: str = ""
    start_line: int = 1
    end_line: int = 1
    excerpt: str = ""


class AskRequest(BaseModel):
    question: str = Field(..., min_length=2)
    llm: LLMConfig = Field(default_factory=LLMConfig)


class AskResponse(BaseModel):
    answer: str
    citations: list[Citation] = Field(default_factory=list)
    provider_used: str
