from __future__ import annotations

import json
import re
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from app.config import settings
from app.models.schemas import (
    AIAuditSummary,
    AIDetectionResult,
    GraphData,
    KnowledgeBaseOverview,
    ModuleDoc,
    RepoStats,
    RepoSummary,
    SearchResult,
    SymbolDoc,
    WorkflowDoc,
    WorkflowStep,
)


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class KnowledgeStore:
    """SQLite + FTS5 persistence layer for analyzed repository knowledge bases."""

    def __init__(self, db_path: Optional[Path] = None) -> None:
        self.db_path = db_path or settings.db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=30.0, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.execute("PRAGMA journal_mode = WAL;")
        return conn

    def _init_schema(self) -> None:
        with self._lock, self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS repos (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    source TEXT NOT NULL,
                    source_type TEXT NOT NULL,
                    local_path TEXT NOT NULL DEFAULT '',
                    status TEXT NOT NULL,
                    progress INTEGER NOT NULL DEFAULT 0,
                    stage_message TEXT NOT NULL DEFAULT '',
                    error TEXT,
                    provider_used TEXT NOT NULL DEFAULT 'static',
                    stats_json TEXT NOT NULL DEFAULT '{}',
                    overview_json TEXT NOT NULL DEFAULT '{}',
                    module_graph_json TEXT NOT NULL DEFAULT '{}',
                    call_graph_json TEXT NOT NULL DEFAULT '{}',
                    ai_audit_json TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS modules (
                    id TEXT PRIMARY KEY,
                    repo_id TEXT NOT NULL REFERENCES repos(id) ON DELETE CASCADE,
                    file_path TEXT NOT NULL,
                    language TEXT NOT NULL,
                    lines_of_code INTEGER NOT NULL DEFAULT 0,
                    imports_json TEXT NOT NULL DEFAULT '[]',
                    resolved_imports_json TEXT NOT NULL DEFAULT '[]',
                    imported_by_json TEXT NOT NULL DEFAULT '[]',
                    exports_json TEXT NOT NULL DEFAULT '[]',
                    summary TEXT NOT NULL DEFAULT '',
                    responsibility TEXT NOT NULL DEFAULT '',
                    content TEXT NOT NULL DEFAULT '',
                    ai_detection_json TEXT NOT NULL DEFAULT '{}'
                );

                CREATE INDEX IF NOT EXISTS idx_modules_repo ON modules(repo_id);
                CREATE INDEX IF NOT EXISTS idx_modules_path ON modules(repo_id, file_path);

                CREATE TABLE IF NOT EXISTS symbols (
                    id TEXT PRIMARY KEY,
                    repo_id TEXT NOT NULL REFERENCES repos(id) ON DELETE CASCADE,
                    module_id TEXT NOT NULL REFERENCES modules(id) ON DELETE CASCADE,
                    file_path TEXT NOT NULL,
                    name TEXT NOT NULL,
                    qualified_name TEXT NOT NULL,
                    kind TEXT NOT NULL,
                    signature TEXT NOT NULL,
                    params_json TEXT NOT NULL DEFAULT '[]',
                    return_type TEXT NOT NULL DEFAULT '',
                    start_line INTEGER NOT NULL,
                    end_line INTEGER NOT NULL,
                    docstring TEXT NOT NULL DEFAULT '',
                    summary TEXT NOT NULL DEFAULT '',
                    calls_json TEXT NOT NULL DEFAULT '[]',
                    called_by_json TEXT NOT NULL DEFAULT '[]',
                    decorators_json TEXT NOT NULL DEFAULT '[]',
                    code_snippet TEXT NOT NULL DEFAULT '',
                    ai_detection_json TEXT NOT NULL DEFAULT '{}'
                );

                CREATE INDEX IF NOT EXISTS idx_symbols_repo ON symbols(repo_id);
                CREATE INDEX IF NOT EXISTS idx_symbols_module ON symbols(module_id);

                CREATE TABLE IF NOT EXISTS workflows (
                    id TEXT PRIMARY KEY,
                    repo_id TEXT NOT NULL REFERENCES repos(id) ON DELETE CASCADE,
                    title TEXT NOT NULL,
                    entry_point TEXT NOT NULL,
                    category TEXT NOT NULL DEFAULT 'core',
                    summary TEXT NOT NULL DEFAULT '',
                    steps_json TEXT NOT NULL DEFAULT '[]',
                    mermaid_diagram TEXT NOT NULL DEFAULT ''
                );

                CREATE INDEX IF NOT EXISTS idx_workflows_repo ON workflows(repo_id);

                CREATE VIRTUAL TABLE IF NOT EXISTS kb_fts USING fts5(
                    repo_id UNINDEXED,
                    kind UNINDEXED,
                    item_id UNINDEXED,
                    title,
                    file_path,
                    body
                );
                """
            )
            self._ensure_column(conn, "repos", "ai_audit_json", "TEXT NOT NULL DEFAULT '{}'")
            self._ensure_column(conn, "modules", "ai_detection_json", "TEXT NOT NULL DEFAULT '{}'")
            self._ensure_column(conn, "symbols", "ai_detection_json", "TEXT NOT NULL DEFAULT '{}'")

    def _ensure_column(self, conn: sqlite3.Connection, table: str, column: str, ddl_type: str) -> None:
        cols = {r["name"] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()}
        if column not in cols:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {ddl_type}")

    def create_repo(
        self,
        repo_id: str,
        name: str,
        source: str,
        source_type: str,
        provider_used: str = "static",
    ) -> RepoSummary:
        now = utc_now()
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO repos (
                    id, name, source, source_type, status, progress,
                    stage_message, provider_used, stats_json, created_at, updated_at
                ) VALUES (?, ?, ?, ?, 'queued', 0, 'Queued for analysis', ?, '{}', ?, ?)
                """,
                (repo_id, name, source, source_type, provider_used, now, now),
            )
        return self.get_repo(repo_id)  # type: ignore[return-value]

    def update_repo_status(
        self,
        repo_id: str,
        status: str,
        progress: int,
        stage_message: str,
        error: Optional[str] = None,
        local_path: Optional[str] = None,
        provider_used: Optional[str] = None,
    ) -> None:
        now = utc_now()
        with self._lock, self._connect() as conn:
            fields = ["status = ?", "progress = ?", "stage_message = ?", "error = ?", "updated_at = ?"]
            params: list[Any] = [status, progress, stage_message, error, now]
            if local_path is not None:
                fields.append("local_path = ?")
                params.append(local_path)
            if provider_used is not None:
                fields.append("provider_used = ?")
                params.append(provider_used)
            params.append(repo_id)
            conn.execute(f"UPDATE repos SET {', '.join(fields)} WHERE id = ?", params)

    def save_analysis(
        self,
        repo_id: str,
        stats: RepoStats,
        overview: dict[str, Any],
        module_graph: GraphData,
        call_graph: GraphData,
        modules: list[ModuleDoc],
        workflows: list[WorkflowDoc],
        provider_used: str,
        ai_audit: Optional[AIAuditSummary] = None,
    ) -> None:
        now = utc_now()
        with self._lock, self._connect() as conn:
            # Clear prior child rows in case of re-analysis
            conn.execute("DELETE FROM kb_fts WHERE repo_id = ?", (repo_id,))
            conn.execute("DELETE FROM workflows WHERE repo_id = ?", (repo_id,))
            conn.execute("DELETE FROM symbols WHERE repo_id = ?", (repo_id,))
            conn.execute("DELETE FROM modules WHERE repo_id = ?", (repo_id,))

            conn.execute(
                """
                UPDATE repos
                SET status = 'ready',
                    progress = 100,
                    stage_message = 'Knowledge base ready',
                    error = NULL,
                    provider_used = ?,
                    stats_json = ?,
                    overview_json = ?,
                    module_graph_json = ?,
                    call_graph_json = ?,
                    ai_audit_json = ?,
                    updated_at = ?
                WHERE id = ?
                """,
                (
                    provider_used,
                    stats.model_dump_json(),
                    json.dumps(overview),
                    module_graph.model_dump_json(),
                    call_graph.model_dump_json(),
                    ai_audit.model_dump_json() if ai_audit else "{}",
                    now,
                    repo_id,
                ),
            )

            fts_rows: list[tuple[str, str, str, str, str, str]] = []

            for mod in modules:
                conn.execute(
                    """
                    INSERT INTO modules (
                        id, repo_id, file_path, language, lines_of_code,
                        imports_json, resolved_imports_json, imported_by_json,
                        exports_json, summary, responsibility, content, ai_detection_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        mod.id,
                        repo_id,
                        mod.file_path,
                        mod.language,
                        mod.lines_of_code,
                        json.dumps(mod.imports),
                        json.dumps(mod.resolved_imports),
                        json.dumps(mod.imported_by),
                        json.dumps(mod.exports),
                        mod.summary,
                        mod.responsibility,
                        mod.content or "",
                        mod.ai_detection.model_dump_json() if mod.ai_detection else "{}",
                    ),
                )
                fts_rows.append(
                    (
                        repo_id,
                        "module",
                        mod.id,
                        mod.file_path,
                        mod.file_path,
                        f"{mod.summary}\n{mod.responsibility}\n{' '.join(mod.exports)}\n{(mod.content or '')[:4000]}",
                    )
                )

                for sym in mod.symbols:
                    conn.execute(
                        """
                        INSERT INTO symbols (
                            id, repo_id, module_id, file_path, name, qualified_name,
                            kind, signature, params_json, return_type,
                            start_line, end_line, docstring, summary,
                            calls_json, called_by_json, decorators_json, code_snippet, ai_detection_json
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            sym.id,
                            repo_id,
                            mod.id,
                            sym.file_path,
                            sym.name,
                            sym.qualified_name,
                            sym.kind,
                            sym.signature,
                            json.dumps(sym.params),
                            sym.return_type,
                            sym.start_line,
                            sym.end_line,
                            sym.docstring,
                            sym.summary,
                            json.dumps(sym.calls),
                            json.dumps(sym.called_by),
                            json.dumps(sym.decorators),
                            sym.code_snippet,
                            sym.ai_detection.model_dump_json() if sym.ai_detection else "{}",
                        ),
                    )
                    fts_rows.append(
                        (
                            repo_id,
                            "symbol",
                            sym.id,
                            sym.qualified_name,
                            sym.file_path,
                            f"{sym.signature}\n{sym.summary}\n{sym.docstring}\n{sym.code_snippet[:2000]}",
                        )
                    )

            for wf in workflows:
                conn.execute(
                    """
                    INSERT INTO workflows (
                        id, repo_id, title, entry_point, category, summary, steps_json, mermaid_diagram
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        wf.id,
                        repo_id,
                        wf.title,
                        wf.entry_point,
                        wf.category,
                        wf.summary,
                        json.dumps([s.model_dump() for s in wf.steps]),
                        wf.mermaid_diagram,
                    ),
                )
                steps_text = "\n".join(f"{s.module_path} {s.symbol_name}: {s.action}" for s in wf.steps)
                fts_rows.append(
                    (
                        repo_id,
                        "workflow",
                        wf.id,
                        wf.title,
                        wf.entry_point,
                        f"{wf.summary}\n{steps_text}",
                    )
                )

            conn.executemany(
                "INSERT INTO kb_fts (repo_id, kind, item_id, title, file_path, body) VALUES (?, ?, ?, ?, ?, ?)",
                fts_rows,
            )

    def _row_to_repo(self, row: sqlite3.Row) -> RepoSummary:
        stats_raw = json.loads(row["stats_json"] or "{}")
        return RepoSummary(
            id=row["id"],
            name=row["name"],
            source=row["source"],
            source_type=row["source_type"],
            status=row["status"],
            progress=row["progress"],
            stage_message=row["stage_message"],
            error=row["error"],
            provider_used=row["provider_used"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
            stats=RepoStats(**stats_raw) if stats_raw else RepoStats(),
        )

    def list_repos(self) -> list[RepoSummary]:
        with self._lock, self._connect() as conn:
            rows = conn.execute("SELECT * FROM repos ORDER BY created_at DESC").fetchall()
            return [self._row_to_repo(r) for r in rows]

    def get_repo(self, repo_id: str) -> Optional[RepoSummary]:
        with self._lock, self._connect() as conn:
            row = conn.execute("SELECT * FROM repos WHERE id = ?", (repo_id,)).fetchone()
            return self._row_to_repo(row) if row else None

    def delete_repo(self, repo_id: str) -> bool:
        with self._lock, self._connect() as conn:
            conn.execute("DELETE FROM kb_fts WHERE repo_id = ?", (repo_id,))
            cur = conn.execute("DELETE FROM repos WHERE id = ?", (repo_id,))
            return cur.rowcount > 0

    def get_overview(self, repo_id: str) -> Optional[KnowledgeBaseOverview]:
        with self._lock, self._connect() as conn:
            row = conn.execute("SELECT * FROM repos WHERE id = ?", (repo_id,)).fetchone()
            if not row:
                return None
            repo = self._row_to_repo(row)
            overview = json.loads(row["overview_json"] or "{}")
            workflows = self._get_workflows_conn(conn, repo_id)
            return KnowledgeBaseOverview(
                repo=repo,
                architecture_summary=overview.get("architecture_summary", ""),
                tech_stack=overview.get("tech_stack", []),
                entry_points=overview.get("entry_points", []),
                architecture_mermaid=overview.get("architecture_mermaid", ""),
                key_modules=overview.get("key_modules", []),
                workflows=workflows,
                ai_audit_overview=overview.get("ai_audit_overview", {}),
            )

    def get_ai_audit(self, repo_id: str) -> Optional[AIAuditSummary]:
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT id, name, ai_audit_json FROM repos WHERE id = ?",
                (repo_id,),
            ).fetchone()
            if not row:
                return None
            raw = json.loads(row["ai_audit_json"] or "{}")
            if not raw:
                return AIAuditSummary(repo_id=row["id"], repo_name=row["name"])
            return AIAuditSummary(**raw)

    def get_graphs(self, repo_id: str) -> Optional[dict[str, GraphData]]:
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT module_graph_json, call_graph_json FROM repos WHERE id = ?",
                (repo_id,),
            ).fetchone()
            if not row:
                return None
            mod_raw = json.loads(row["module_graph_json"] or "{}")
            call_raw = json.loads(row["call_graph_json"] or "{}")
            return {
                "module_graph": GraphData(**mod_raw) if mod_raw else GraphData(),
                "call_graph": GraphData(**call_raw) if call_raw else GraphData(),
            }

    def _row_to_symbol(self, row: sqlite3.Row) -> SymbolDoc:
        ai_raw = json.loads(row["ai_detection_json"] or "{}") if "ai_detection_json" in row.keys() else {}
        return SymbolDoc(
            id=row["id"],
            repo_id=row["repo_id"],
            file_path=row["file_path"],
            name=row["name"],
            qualified_name=row["qualified_name"],
            kind=row["kind"],
            signature=row["signature"],
            params=json.loads(row["params_json"] or "[]"),
            return_type=row["return_type"],
            start_line=row["start_line"],
            end_line=row["end_line"],
            docstring=row["docstring"],
            summary=row["summary"],
            calls=json.loads(row["calls_json"] or "[]"),
            called_by=json.loads(row["called_by_json"] or "[]"),
            decorators=json.loads(row["decorators_json"] or "[]"),
            code_snippet=row["code_snippet"],
            ai_detection=AIDetectionResult(**ai_raw) if ai_raw else None,
        )

    def _row_to_module(self, row: sqlite3.Row, symbols: list[SymbolDoc], include_content: bool) -> ModuleDoc:
        ai_raw = json.loads(row["ai_detection_json"] or "{}") if "ai_detection_json" in row.keys() else {}
        return ModuleDoc(
            id=row["id"],
            repo_id=row["repo_id"],
            file_path=row["file_path"],
            language=row["language"],
            lines_of_code=row["lines_of_code"],
            imports=json.loads(row["imports_json"] or "[]"),
            resolved_imports=json.loads(row["resolved_imports_json"] or "[]"),
            imported_by=json.loads(row["imported_by_json"] or "[]"),
            exports=json.loads(row["exports_json"] or "[]"),
            summary=row["summary"],
            responsibility=row["responsibility"],
            symbols=symbols,
            content=row["content"] if include_content else None,
            ai_detection=AIDetectionResult(**ai_raw) if ai_raw else None,
        )

    def list_modules(self, repo_id: str, include_content: bool = False) -> list[ModuleDoc]:
        with self._lock, self._connect() as conn:
            mod_rows = conn.execute(
                "SELECT * FROM modules WHERE repo_id = ? ORDER BY file_path ASC",
                (repo_id,),
            ).fetchall()
            sym_rows = conn.execute(
                "SELECT * FROM symbols WHERE repo_id = ? ORDER BY start_line ASC",
                (repo_id,),
            ).fetchall()
            syms_by_mod: dict[str, list[SymbolDoc]] = {}
            for sr in sym_rows:
                syms_by_mod.setdefault(sr["module_id"], []).append(self._row_to_symbol(sr))
            return [
                self._row_to_module(mr, syms_by_mod.get(mr["id"], []), include_content)
                for mr in mod_rows
            ]

    def get_module(self, repo_id: str, file_path: str) -> Optional[ModuleDoc]:
        with self._lock, self._connect() as conn:
            mr = conn.execute(
                "SELECT * FROM modules WHERE repo_id = ? AND file_path = ?",
                (repo_id, file_path),
            ).fetchone()
            if not mr:
                return None
            sym_rows = conn.execute(
                "SELECT * FROM symbols WHERE module_id = ? ORDER BY start_line ASC",
                (mr["id"],),
            ).fetchall()
            return self._row_to_module(mr, [self._row_to_symbol(sr) for sr in sym_rows], include_content=True)

    def _get_workflows_conn(self, conn: sqlite3.Connection, repo_id: str) -> list[WorkflowDoc]:
        rows = conn.execute("SELECT * FROM workflows WHERE repo_id = ?", (repo_id,)).fetchall()
        result: list[WorkflowDoc] = []
        for r in rows:
            steps = [WorkflowStep(**s) for s in json.loads(r["steps_json"] or "[]")]
            result.append(
                WorkflowDoc(
                    id=r["id"],
                    repo_id=r["repo_id"],
                    title=r["title"],
                    entry_point=r["entry_point"],
                    category=r["category"],
                    summary=r["summary"],
                    steps=steps,
                    mermaid_diagram=r["mermaid_diagram"],
                )
            )
        return result

    def list_workflows(self, repo_id: str) -> list[WorkflowDoc]:
        with self._lock, self._connect() as conn:
            return self._get_workflows_conn(conn, repo_id)

    def list_symbols(self, repo_id: str) -> list[SymbolDoc]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM symbols WHERE repo_id = ? ORDER BY file_path ASC, start_line ASC",
                (repo_id,),
            ).fetchall()
            return [self._row_to_symbol(r) for r in rows]

    def search(self, repo_id: str, query: str, limit: int = 20) -> list[SearchResult]:
        tokens = re.findall(r"[A-Za-z0-9_]+", query)
        if not tokens:
            return []
        fts_query = " OR ".join(f'"{t}"*' for t in tokens[:8])
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                """
                SELECT kind, item_id, title, file_path,
                       snippet(kb_fts, 5, '[', ']', '...', 24) AS snip,
                       bm25(kb_fts, 3.0, 2.0, 1.0) AS rank
                FROM kb_fts
                WHERE repo_id = ? AND kb_fts MATCH ?
                ORDER BY rank ASC
                LIMIT ?
                """,
                (repo_id, fts_query, limit),
            ).fetchall()

            results: list[SearchResult] = []
            for r in rows:
                line = 1
                subtitle = r["file_path"]
                if r["kind"] == "symbol":
                    sym = conn.execute(
                        "SELECT start_line, signature FROM symbols WHERE id = ?",
                        (r["item_id"],),
                    ).fetchone()
                    if sym:
                        line = sym["start_line"]
                        subtitle = f"{r['file_path']}:{line} • {sym['signature']}"
                elif r["kind"] == "workflow":
                    subtitle = f"Workflow • Entry: {r['file_path']}"
                results.append(
                    SearchResult(
                        kind=r["kind"],
                        id=r["item_id"],
                        title=r["title"],
                        subtitle=subtitle,
                        file_path=r["file_path"],
                        line=line,
                        snippet=r["snip"] or "",
                    )
                )
            return results


store = KnowledgeStore()
