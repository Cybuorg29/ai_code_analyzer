from __future__ import annotations

import uuid
from typing import Optional

from app.analyzer.ai_detector import detect_ai_code_in_repo
from app.analyzer.ast_parser import ParsedModule, parse_file
from app.analyzer.graph_builder import build_graphs_and_docs
from app.analyzer.repo_loader import clone_or_open_repo, discover_files, normalize_source
from app.db.store import store
from app.llm.doc_generator import generate_documentation
from app.models.schemas import IngestRequest, RepoStats, RepoSummary


def create_ingestion_job(req: IngestRequest) -> RepoSummary:
    normalized_source, source_type, name = normalize_source(req.source)
    repo_id = uuid.uuid4().hex[:12]
    return store.create_repo(
        repo_id=repo_id,
        name=name,
        source=normalized_source,
        source_type=source_type,
        provider_used=req.llm.provider,
    )


async def run_ingestion_pipeline(repo_id: str, req: IngestRequest) -> None:
    try:
        store.update_repo_status(repo_id, "cloning", 10, "Fetching repository source...")
        root_path, _, _, _ = clone_or_open_repo(repo_id, req.source, branch=req.branch)
        store.update_repo_status(repo_id, "cloning", 25, "Discovering source files...", local_path=str(root_path))

        loaded = discover_files(root_path, max_files=req.max_files)
        if not loaded.files:
            raise RuntimeError("No supported Python, JavaScript, or TypeScript files found in repository.")

        store.update_repo_status(
            repo_id,
            "parsing",
            45,
            f"Parsing AST across {len(loaded.files)} files...",
        )
        parsed_modules: list[ParsedModule] = []
        lang_counts: dict[str, int] = {}
        total_loc = 0
        for rel_path, lang in loaded.files:
            pm = parse_file(root_path, rel_path, lang)
            parsed_modules.append(pm)
            lang_counts[lang] = lang_counts.get(lang, 0) + 1
            total_loc += pm.lines_of_code

        store.update_repo_status(
            repo_id,
            "analyzing",
            65,
            "Building module dependency graph, call graph, and workflows...",
        )
        modules, mod_graph, call_graph, workflows, arch_mermaid, entry_points = build_graphs_and_docs(
            repo_id, parsed_modules
        )

        store.update_repo_status(
            repo_id,
            "analyzing",
            72,
            "Scanning repository for AI-generated code patterns...",
        )
        ai_audit = await detect_ai_code_in_repo(
            repo_id=repo_id,
            repo_name=loaded.name,
            root_path=root_path,
            modules=modules,
            llm_config=req.llm,
        )

        func_count = sum(1 for m in modules for s in m.symbols if s.kind in ("function", "method"))
        class_count = sum(1 for m in modules for s in m.symbols if s.kind == "class")
        stats = RepoStats(
            files=len(modules),
            functions=func_count,
            classes=class_count,
            workflows=len(workflows),
            module_edges=len(mod_graph.edges),
            call_edges=len(call_graph.edges),
            lines_of_code=total_loc,
            languages=lang_counts,
            ai_score=ai_audit.overall_ai_score,
            ai_likely_files=ai_audit.likely_ai_modules,
            ai_likely_functions=ai_audit.likely_ai_symbols,
        )

        store.update_repo_status(
            repo_id,
            "documenting",
            82,
            f"Generating knowledge base documentation ({req.llm.provider})...",
        )
        arch_summary, provider_used = await generate_documentation(
            repo_name=loaded.name,
            stats=stats,
            tech_stack=loaded.tech_stack,
            modules=modules,
            workflows=workflows,
            readme_text=loaded.readme_text,
            llm_config=req.llm,
        )

        key_modules = [
            {
                "file_path": m.file_path,
                "responsibility": m.responsibility,
                "summary": m.summary,
                "symbol_count": len(m.symbols),
                "in_degree": len(m.imported_by),
                "out_degree": len(m.resolved_imports),
            }
            for m in sorted(
                modules,
                key=lambda x: (len(x.imported_by) + len(x.resolved_imports), len(x.symbols)),
                reverse=True,
            )[:12]
        ]

        overview = {
            "architecture_summary": arch_summary,
            "tech_stack": loaded.tech_stack,
            "entry_points": entry_points,
            "architecture_mermaid": arch_mermaid,
            "key_modules": key_modules,
            "ai_audit_overview": {
                "overall_ai_score": ai_audit.overall_ai_score,
                "likely_ai_modules": ai_audit.likely_ai_modules,
                "mixed_modules": ai_audit.mixed_modules,
                "likely_human_modules": ai_audit.likely_human_modules,
                "likely_ai_symbols": ai_audit.likely_ai_symbols,
                "explicit_markers_count": ai_audit.explicit_markers_count,
            },
        }

        store.save_analysis(
            repo_id=repo_id,
            stats=stats,
            overview=overview,
            module_graph=mod_graph,
            call_graph=call_graph,
            modules=modules,
            workflows=workflows,
            provider_used=provider_used,
            ai_audit=ai_audit,
        )
    except Exception as exc:
        store.update_repo_status(
            repo_id,
            "failed",
            100,
            "Analysis failed",
            error=str(exc),
        )
