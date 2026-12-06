from __future__ import annotations

import shutil
from fastapi import APIRouter, BackgroundTasks, HTTPException, Query
from fastapi.responses import Response

from app.analyzer.pipeline import create_ingestion_job, run_ingestion_pipeline
from app.config import settings
from app.db.store import store
from app.exporter.markdown_export import export_markdown_zip
from app.models.schemas import (
    AIAuditSummary,
    AskRequest,
    AskResponse,
    GraphData,
    IngestRequest,
    KnowledgeBaseOverview,
    ModuleDoc,
    RepoSummary,
    SearchResult,
    WorkflowDoc,
)
from app.rag.qa_engine import answer_question

router = APIRouter(prefix="/api", tags=["repoatlas"])


@router.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "service": "RepoAtlas"}


@router.post("/repos/ingest", response_model=RepoSummary)
async def ingest_repo(req: IngestRequest, background_tasks: BackgroundTasks) -> RepoSummary:
    try:
        summary = create_ingestion_job(req)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    background_tasks.add_task(run_ingestion_pipeline, summary.id, req)
    return summary


@router.get("/repos", response_model=list[RepoSummary])
async def list_repos() -> list[RepoSummary]:
    return store.list_repos()


@router.get("/repos/{repo_id}", response_model=RepoSummary)
async def get_repo(repo_id: str) -> RepoSummary:
    repo = store.get_repo(repo_id)
    if not repo:
        raise HTTPException(status_code=404, detail="Repository not found.")
    return repo


@router.delete("/repos/{repo_id}")
async def delete_repo(repo_id: str) -> dict[str, bool]:
    deleted = store.delete_repo(repo_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Repository not found.")
    cloned_dir = settings.repos_dir / repo_id
    if cloned_dir.exists():
        shutil.rmtree(cloned_dir, ignore_errors=True)
    return {"deleted": True}


@router.get("/repos/{repo_id}/overview", response_model=KnowledgeBaseOverview)
async def get_overview(repo_id: str) -> KnowledgeBaseOverview:
    overview = store.get_overview(repo_id)
    if not overview:
        raise HTTPException(status_code=404, detail="Repository not found.")
    return overview


@router.get("/repos/{repo_id}/graphs", response_model=dict[str, GraphData])
async def get_graphs(repo_id: str) -> dict[str, GraphData]:
    graphs = store.get_graphs(repo_id)
    if not graphs:
        raise HTTPException(status_code=404, detail="Repository not found.")
    return graphs


@router.get("/repos/{repo_id}/modules", response_model=list[ModuleDoc])
async def list_modules(repo_id: str) -> list[ModuleDoc]:
    if not store.get_repo(repo_id):
        raise HTTPException(status_code=404, detail="Repository not found.")
    return store.list_modules(repo_id, include_content=False)


@router.get("/repos/{repo_id}/module", response_model=ModuleDoc)
async def get_module(repo_id: str, path: str = Query(..., min_length=1)) -> ModuleDoc:
    mod = store.get_module(repo_id, path)
    if not mod:
        raise HTTPException(status_code=404, detail="Module not found.")
    return mod


@router.get("/repos/{repo_id}/workflows", response_model=list[WorkflowDoc])
async def list_workflows(repo_id: str) -> list[WorkflowDoc]:
    if not store.get_repo(repo_id):
        raise HTTPException(status_code=404, detail="Repository not found.")
    return store.list_workflows(repo_id)


@router.get("/repos/{repo_id}/ai-audit", response_model=AIAuditSummary)
async def get_ai_audit(repo_id: str) -> AIAuditSummary:
    audit = store.get_ai_audit(repo_id)
    if not audit:
        raise HTTPException(status_code=404, detail="Repository not found.")
    return audit


@router.get("/repos/{repo_id}/search", response_model=list[SearchResult])
async def search_repo(repo_id: str, q: str = Query(..., min_length=1)) -> list[SearchResult]:
    if not store.get_repo(repo_id):
        raise HTTPException(status_code=404, detail="Repository not found.")
    return store.search(repo_id, q)


@router.post("/repos/{repo_id}/ask", response_model=AskResponse)
async def ask_repo(repo_id: str, req: AskRequest) -> AskResponse:
    if not store.get_repo(repo_id):
        raise HTTPException(status_code=404, detail="Repository not found.")
    try:
        return await answer_question(repo_id, req.question, req.llm)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/repos/{repo_id}/export")
async def export_repo_docs(repo_id: str) -> Response:
    try:
        filename, payload = export_markdown_zip(repo_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return Response(
        content=payload,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
