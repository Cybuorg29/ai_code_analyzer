from __future__ import annotations

import asyncio
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.analyzer.ast_parser import parse_file
from app.analyzer.graph_builder import build_graphs_and_docs
from app.analyzer.pipeline import create_ingestion_job, run_ingestion_pipeline
from app.analyzer.repo_loader import discover_files, normalize_source
from app.db.store import KnowledgeStore
from app.main import app
from app.models.schemas import IngestRequest, LLMConfig


def _create_sample_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "sample_app"
    (repo / "src" / "services").mkdir(parents=True)
    (repo / "web").mkdir(parents=True)

    (repo / "README.md").write_text("# Sample App\n\nA multi-module order processing service.", encoding="utf-8")
    (repo / "requirements.txt").write_text("fastapi\npydantic\n", encoding="utf-8")

    (repo / "src" / "main.py").write_text(
        '''"""Application entrypoint."""
from src.services.order_service import process_order


def app_get_decorator(path: str):
    return lambda fn: fn


@app_get_decorator("/orders")
def create_order_endpoint(user_id: str, amount: float) -> dict:
    """Handle incoming order creation requests."""
    return process_order(user_id, amount)
''',
        encoding="utf-8",
    )

    (repo / "src" / "services" / "__init__.py").write_text("", encoding="utf-8")
    (repo / "src" / "services" / "order_service.py").write_text(
        '''"""Order processing business logic."""


class OrderValidator:
    """Validates incoming order payloads."""

    def validate(self, amount: float) -> bool:
        return amount > 0


def process_order(user_id: str, amount: float) -> dict:
    """Process and confirm a customer order."""
    validator = OrderValidator()
    if not validator.validate(amount):
        raise ValueError("Invalid amount")
    return {"user_id": user_id, "amount": amount, "status": "confirmed"}
''',
        encoding="utf-8",
    )

    (repo / "web" / "client.ts").write_text(
        '''import { formatPrice } from "./utils";

/**
 * Submit an order to the backend API.
 */
export async function submitOrder(amount: number): Promise<string> {
  const formatted = formatPrice(amount);
  return formatted;
}
''',
        encoding="utf-8",
    )

    (repo / "web" / "utils.ts").write_text(
        '''export const formatPrice = (amount: number): string => {
  return `$${amount.toFixed(2)}`;
};
''',
        encoding="utf-8",
    )
    return repo


def test_normalize_source(tmp_path: Path) -> None:
    url, stype, name = normalize_source("https://github.com/tiangolo/fastapi")
    assert stype == "github"
    assert name == "tiangolo/fastapi"
    assert url == "https://github.com/tiangolo/fastapi.git"

    url2, stype2, name2 = normalize_source("pallets/flask")
    assert stype2 == "github"
    assert name2 == "pallets/flask"

    local_src, ltype, lname = normalize_source(str(tmp_path))
    assert ltype == "local"
    assert lname == tmp_path.name
    assert Path(local_src) == tmp_path.resolve()

    with pytest.raises(ValueError):
        normalize_source("not-a-valid-source-url")


def test_ast_and_graph_builder(tmp_path: Path) -> None:
    repo = _create_sample_repo(tmp_path)
    loaded = discover_files(repo)
    assert len(loaded.files) == 5
    assert "Python" in loaded.tech_stack
    assert "FastAPI" in loaded.tech_stack

    parsed = [parse_file(repo, rel, lang) for rel, lang in loaded.files]
    modules, mod_graph, call_graph, workflows, arch_mermaid, _ = build_graphs_and_docs("test123", parsed)

    mod_by_path = {m.file_path: m for m in modules}
    assert "src/services/order_service.py" in mod_by_path["src/main.py"].resolved_imports
    assert "web/utils.ts" in mod_by_path["web/client.ts"].resolved_imports

    assert any(e.source == "src/main.py" and e.target == "src/services/order_service.py" for e in mod_graph.edges)
    assert any(e.source == "web/client.ts" and e.target == "web/utils.ts" for e in mod_graph.edges)
    assert len(call_graph.edges) >= 2
    assert len(workflows) >= 1
    assert "flowchart TD" in arch_mermaid


def test_full_pipeline_and_api(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    repo = _create_sample_repo(tmp_path)
    test_store = KnowledgeStore(db_path=tmp_path / "test.db")
    monkeypatch.setattr("app.db.store.store", test_store)
    monkeypatch.setattr("app.analyzer.pipeline.store", test_store)
    monkeypatch.setattr("app.api.routes.store", test_store)
    monkeypatch.setattr("app.rag.qa_engine.store", test_store)
    monkeypatch.setattr("app.exporter.markdown_export.store", test_store)

    req = IngestRequest(source=str(repo), llm=LLMConfig(provider="static"))
    summary = create_ingestion_job(req)
    asyncio.run(run_ingestion_pipeline(summary.id, req))

    client = TestClient(app)
    r = client.get(f"/api/repos/{summary.id}")
    assert r.status_code == 200
    assert r.json()["status"] == "ready"
    assert r.json()["stats"]["files"] == 5

    ov = client.get(f"/api/repos/{summary.id}/overview")
    assert ov.status_code == 200
    assert "architecture_mermaid" in ov.json()

    sr = client.get(f"/api/repos/{summary.id}/search", params={"q": "process_order"})
    assert sr.status_code == 200
    assert any(item["title"] == "process_order" for item in sr.json())

    ask = client.post(
        f"/api/repos/{summary.id}/ask",
        json={"question": "How does process_order work?", "llm": {"provider": "static"}},
    )
    assert ask.status_code == 200
    assert len(ask.json()["citations"]) >= 1

    exp = client.get(f"/api/repos/{summary.id}/export")
    assert exp.status_code == 200
    assert exp.headers["content-type"] == "application/zip"

    audit = client.get(f"/api/repos/{summary.id}/ai-audit")
    assert audit.status_code == 200
    assert audit.json()["total_modules"] == 5


def test_ai_code_detection_and_audit_endpoint(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import io
    import zipfile

    repo = _create_sample_repo(tmp_path)
    # Add an AI-patterned module with explicit marker, step comments, narration comments, and LLM phrasing
    (repo / "src" / "ai_helper.py").write_text(
        '''"""Comprehensive utility that ensures that data processing happens seamlessly and robustly."""
# Generated by ChatGPT


def transform_payload(data: dict, result: dict) -> dict:
    """This function is responsible for gracefully transforming input payloads.

    Args:
        data: Input data dictionary.
        result: Target result dictionary.

    Returns:
        dict: Transformed output.
    """
    # 1. Initialize the output container
    output = {}
    # 2. Validate the incoming data
    if not data:
        return output
    # 3. Return the result gracefully
    try:
        output["value"] = data.get("x") or result.get("x")
    except Exception as e:
        print(f"Error: {e}")
    return output
''',
        encoding="utf-8",
    )

    test_store = KnowledgeStore(db_path=tmp_path / "ai_test.db")
    monkeypatch.setattr("app.db.store.store", test_store)
    monkeypatch.setattr("app.analyzer.pipeline.store", test_store)
    monkeypatch.setattr("app.api.routes.store", test_store)
    monkeypatch.setattr("app.rag.qa_engine.store", test_store)
    monkeypatch.setattr("app.exporter.markdown_export.store", test_store)

    req = IngestRequest(source=str(repo), llm=LLMConfig(provider="static"))
    summary = create_ingestion_job(req)
    asyncio.run(run_ingestion_pipeline(summary.id, req))

    client = TestClient(app)
    audit_resp = client.get(f"/api/repos/{summary.id}/ai-audit")
    assert audit_resp.status_code == 200
    audit = audit_resp.json()

    assert audit["explicit_markers_count"] >= 1
    assert audit["likely_ai_modules"] >= 1
    assert audit["likely_ai_symbols"] >= 1

    flagged_mod = next(m for m in audit["flagged_modules"] if m["file_path"] == "src/ai_helper.py")
    assert flagged_mod["detection"]["label"] == "likely_ai"
    assert flagged_mod["detection"]["score"] >= 65
    assert len(flagged_mod["detection"]["flagged_lines"]) >= 3

    flagged_sym = next(s for s in audit["flagged_symbols"] if s["symbol_name"] == "transform_payload")
    assert flagged_sym["detection"]["score"] >= 50
    assert len(flagged_sym["detection"]["signals"]) >= 2

    # Ensure human-style file scores significantly lower than the AI-patterned file
    order_mod = client.get(f"/api/repos/{summary.id}/module", params={"path": "src/services/order_service.py"})
    assert order_mod.status_code == 200
    assert order_mod.json()["ai_detection"]["score"] < flagged_mod["detection"]["score"]

    # Ensure AI_AUDIT.md is included in exported zip
    exp = client.get(f"/api/repos/{summary.id}/export")
    with zipfile.ZipFile(io.BytesIO(exp.content), "r") as zf:
        assert "AI_AUDIT.md" in zf.namelist()
