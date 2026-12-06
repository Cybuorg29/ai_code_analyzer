from __future__ import annotations

from app.db.store import store
from app.llm.providers import LLMClient, LLMError
from app.models.schemas import AskResponse, Citation, LLMConfig


async def answer_question(repo_id: str, question: str, llm_config: LLMConfig) -> AskResponse:
    overview = store.get_overview(repo_id)
    if not overview:
        raise ValueError("Repository not found.")

    hits = store.search(repo_id, question, limit=8)
    modules = store.list_modules(repo_id, include_content=False)
    mod_by_path = {m.file_path: m for m in modules}
    symbols = store.list_symbols(repo_id)
    sym_by_id = {s.id: s for s in symbols}
    wf_by_id = {w.id: w for w in overview.workflows}

    citations: list[Citation] = []
    context_blocks: list[str] = [
        f"Repository: {overview.repo.name}",
        f"Architecture Summary:\n{overview.architecture_summary}",
        f"Tech Stack: {', '.join(overview.tech_stack)}",
    ]

    if overview.workflows:
        wf_lines = [
            f"- {w.title} ({w.category}): {' -> '.join(f'{s.module_path}:{s.symbol_name}' for s in w.steps[:6])}"
            for w in overview.workflows[:5]
        ]
        context_blocks.append("Key Workflows:\n" + "\n".join(wf_lines))

    seen_cite: set[tuple[str, str]] = set()
    for hit in hits:
        if hit.kind == "symbol" and hit.id in sym_by_id:
            sym = sym_by_id[hit.id]
            context_blocks.append(
                f"Symbol `{sym.qualified_name}` in `{sym.file_path}` (L{sym.start_line}-L{sym.end_line}):\n"
                f"Signature: {sym.signature}\n"
                f"Summary: {sym.summary}\n"
                f"Calls: {', '.join(sym.calls[:10])}\n"
                f"Code:\n{sym.code_snippet[:900]}"
            )
            key = (sym.file_path, sym.qualified_name)
            if key not in seen_cite:
                seen_cite.add(key)
                citations.append(
                    Citation(
                        file_path=sym.file_path,
                        symbol_name=sym.qualified_name,
                        start_line=sym.start_line,
                        end_line=sym.end_line,
                        excerpt=sym.summary or sym.signature,
                    )
                )
        elif hit.kind == "module" and hit.file_path in mod_by_path:
            mod = mod_by_path[hit.file_path]
            context_blocks.append(
                f"Module `{mod.file_path}` ({mod.responsibility}):\n"
                f"Summary: {mod.summary}\n"
                f"Imports: {', '.join(mod.resolved_imports[:10])}\n"
                f"Imported by: {', '.join(mod.imported_by[:10])}\n"
                f"Exports: {', '.join(mod.exports[:12])}"
            )
            key = (mod.file_path, "")
            if key not in seen_cite:
                seen_cite.add(key)
                citations.append(
                    Citation(
                        file_path=mod.file_path,
                        symbol_name="",
                        start_line=1,
                        end_line=max(1, mod.lines_of_code),
                        excerpt=mod.summary,
                    )
                )
        elif hit.kind == "workflow" and hit.id in wf_by_id:
            wf = wf_by_id[hit.id]
            steps_txt = "\n".join(f"  {s.step_number}. {s.module_path}:{s.symbol_name} - {s.action}" for s in wf.steps)
            context_blocks.append(f"Workflow `{wf.title}`:\n{wf.summary}\nSteps:\n{steps_txt}")

    # If search hits were sparse, include top hub modules
    if len(citations) < 2:
        top_mods = sorted(modules, key=lambda m: len(m.imported_by) + len(m.symbols), reverse=True)[:4]
        for mod in top_mods:
            key = (mod.file_path, "")
            if key not in seen_cite:
                seen_cite.add(key)
                citations.append(
                    Citation(
                        file_path=mod.file_path,
                        symbol_name="",
                        start_line=1,
                        end_line=max(1, mod.lines_of_code),
                        excerpt=mod.summary,
                    )
                )
            context_blocks.append(
                f"Hub Module `{mod.file_path}`: {mod.summary} (imports: {', '.join(mod.resolved_imports[:6])})"
            )

    client = LLMClient(llm_config)
    if client.is_ai_enabled():
        prompt = (
            "Answer the user's question about this repository using ONLY the retrieved knowledge base context below.\n"
            "Reference exact file paths and symbol names in backticks.\n\n"
            f"Question: {question}\n\n"
            "Retrieved Context:\n"
            + "\n\n---\n\n".join(context_blocks[:10])
        )
        try:
            answer = await client.generate(
                "You are RepoAtlas AI, a codebase knowledge base assistant. Be concise, technical, and cite exact files and functions.",
                prompt,
                timeout=45.0,
            )
            return AskResponse(
                answer=answer,
                citations=citations[:6],
                provider_used=client.effective_provider_label(),
            )
        except LLMError as exc:
            # Fall back to deterministic grounded answer with note
            fallback = _build_static_answer(question, overview.repo.name, overview.architecture_summary, citations)
            return AskResponse(
                answer=f"> Note: AI provider call failed ({exc}). Showing static knowledge-base synthesis instead.\n\n{fallback}",
                citations=citations[:6],
                provider_used="static (fallback)",
            )

    answer = _build_static_answer(question, overview.repo.name, overview.architecture_summary, citations)
    return AskResponse(answer=answer, citations=citations[:6], provider_used="static")


def _build_static_answer(
    question: str,
    repo_name: str,
    arch_summary: str,
    citations: list[Citation],
) -> str:
    if not citations:
        return (
            f"No direct keyword matches were found for \"{question}\" in **{repo_name}**.\n\n"
            f"### Repository Overview\n{arch_summary}"
        )

    lines = [
        f"Based on static AST & dependency analysis of **{repo_name}**, here are the most relevant matches for *\"{question}\"*:\n"
    ]
    for c in citations[:6]:
        loc = f"`{c.file_path}`"
        if c.symbol_name:
            loc += f" → `{c.symbol_name}` (L{c.start_line}-L{c.end_line})"
        lines.append(f"- {loc}: {c.excerpt}")
    lines.append("\n*Tip: Connect Gemini, OpenAI, or local Ollama in the provider bar for full conversational synthesis.*")
    return "\n".join(lines)
