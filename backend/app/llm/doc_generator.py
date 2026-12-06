from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from app.llm.providers import LLMClient, LLMError
from app.models.schemas import LLMConfig, ModuleDoc, RepoStats, SymbolDoc, WorkflowDoc


def _heuristic_symbol_summary(sym: SymbolDoc) -> str:
    if sym.docstring:
        first = sym.docstring.strip().splitlines()[0].strip()
        if first:
            return first

    if sym.kind == "class":
        bases = f" extending {', '.join(sym.params)}" if sym.params else ""
        return f"Defines the `{sym.name}` class{bases}."

    parts: list[str] = []
    if sym.decorators:
        parts.append(f"Decorated with {', '.join(sym.decorators[:2])}.")
    params_clean = [p.split(":")[0].strip() for p in sym.params if p not in ("self", "cls")]
    if params_clean:
        parts.append(f"Accepts `{', '.join(params_clean[:5])}`.")
    if sym.return_type:
        parts.append(f"Returns `{sym.return_type}`.")
    if sym.calls:
        parts.append(f"Invokes {', '.join(f'`{c}`' for c in sym.calls[:4])}.")
    if not parts:
        return f"Implements `{sym.qualified_name}`."
    return " ".join(parts)


def _heuristic_module_summary(mod: ModuleDoc) -> tuple[str, str]:
    funcs = [s for s in mod.symbols if s.kind in ("function", "method")]
    classes = [s for s in mod.symbols if s.kind == "class"]

    role = "Core Module"
    lower = mod.file_path.lower()
    if any(k in lower for k in ("route", "api", "controller", "endpoint")):
        role = "API / Routing Layer"
    elif any(k in lower for k in ("model", "schema", "entity")):
        role = "Data Models & Schemas"
    elif any(k in lower for k in ("db", "store", "repo", "prisma", "migration")):
        role = "Persistence & Storage"
    elif any(k in lower for k in ("component", "page", "ui", "view", "layout")):
        role = "UI / Presentation Component"
    elif any(k in lower for k in ("test", "spec")):
        role = "Automated Tests"
    elif any(k in lower for k in ("config", "setting", "env")):
        role = "Configuration"
    elif any(k in lower for k in ("util", "helper", "lib", "common")):
        role = "Shared Utilities"

    if mod.summary:
        return mod.summary, role

    summary_parts = [f"{role} in `{mod.file_path}` ({mod.lines_of_code} lines)."]
    if classes:
        summary_parts.append(f"Defines {len(classes)} class(es): {', '.join(c.name for c in classes[:4])}.")
    if funcs:
        summary_parts.append(f"Contains {len(funcs)} function(s)/method(s).")
    if mod.resolved_imports:
        summary_parts.append(f"Depends on {len(mod.resolved_imports)} internal module(s).")
    return " ".join(summary_parts), role


def _heuristic_architecture_summary(
    repo_name: str,
    stats: RepoStats,
    tech_stack: list[str],
    modules: list[ModuleDoc],
    workflows: list[WorkflowDoc],
    readme_text: str,
) -> str:
    stack_str = ", ".join(tech_stack) if tech_stack else "Python / JavaScript"
    top_mods = sorted(modules, key=lambda m: len(m.imported_by) + len(m.symbols), reverse=True)[:5]
    top_names = ", ".join(f"`{m.file_path}`" for m in top_mods)

    readme_lead = ""
    if readme_text:
        for line in readme_text.splitlines():
            clean = line.strip().lstrip("#").strip()
            if len(clean) > 25 and not clean.startswith("![") and not clean.startswith("[!"):
                readme_lead = clean
                break

    lines = [
        f"**{repo_name}** is structured across **{stats.files} source files** ({stats.lines_of_code:,} lines of code) using **{stack_str}**.",
    ]
    if readme_lead:
        lines.append(readme_lead)
    lines.append(
        f"The codebase defines **{stats.classes} classes** and **{stats.functions} functions/methods**, connected by **{stats.module_edges} module dependencies** and **{stats.call_edges} resolved function calls**."
    )
    if top_names:
        lines.append(f"Key hub modules include {top_names}.")
    if workflows:
        lines.append(f"Static and call-graph analysis identified **{len(workflows)} primary execution workflow(s)**.")
    return "\n\n".join(lines)


def _extract_json_block(text: str) -> dict[str, Any]:
    cleaned = text.strip()
    m = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", cleaned, re.DOTALL)
    if m:
        cleaned = m.group(1)
    try:
        return json.loads(cleaned)
    except Exception:
        return {}


async def generate_documentation(
    repo_name: str,
    stats: RepoStats,
    tech_stack: list[str],
    modules: list[ModuleDoc],
    workflows: list[WorkflowDoc],
    readme_text: str,
    llm_config: LLMConfig,
) -> tuple[str, str]:
    """Enrich modules, symbols, workflows, and architecture summary. Returns (architecture_summary, provider_used)."""
    # 1. Always populate deterministic baseline so nothing is ever blank
    for mod in modules:
        for sym in mod.symbols:
            sym.summary = _heuristic_symbol_summary(sym)
        mod_sum, role = _heuristic_module_summary(mod)
        mod.summary = mod_sum
        mod.responsibility = role

    arch_summary = _heuristic_architecture_summary(
        repo_name, stats, tech_stack, modules, workflows, readme_text
    )

    client = LLMClient(llm_config)
    if not client.is_ai_enabled():
        return arch_summary, "static"

    used_provider = client.effective_provider_label()

    # 2. Enrich top modules (up to 18 largest/most connected) via batched JSON prompts
    ranked_mods = sorted(
        modules,
        key=lambda m: (len(m.imported_by) + len(m.resolved_imports), len(m.symbols)),
        reverse=True,
    )[:18]

    for mod in ranked_mods:
        sym_brief = [
            {
                "qualified_name": s.qualified_name,
                "kind": s.kind,
                "signature": s.signature,
                "calls": s.calls[:8],
                "docstring": s.docstring[:240],
                "snippet": s.code_snippet[:450],
            }
            for s in mod.symbols[:15]
        ]
        user_prompt = (
            f"Repository: {repo_name}\n"
            f"Module: {mod.file_path} ({mod.language})\n"
            f"Imports: {mod.resolved_imports[:12]}\n"
            f"Imported by: {mod.imported_by[:12]}\n"
            f"Symbols:\n{json.dumps(sym_brief, indent=2)}\n\n"
            "Return strictly valid JSON with keys:\n"
            '- "module_summary": 2-3 clear sentences explaining what this module does and how it fits in the repo.\n'
            '- "responsibility": 2-4 word architectural role label.\n'
            '- "symbols": object mapping each symbol qualified_name to a concise 1-2 sentence explanation of what it does.'
        )
        try:
            raw = await client.generate(
                "You are a senior software architect writing clear, accurate developer documentation from AST facts.",
                user_prompt,
                timeout=35.0,
            )
            parsed = _extract_json_block(raw)
            if parsed.get("module_summary"):
                mod.summary = str(parsed["module_summary"]).strip()
            if parsed.get("responsibility"):
                mod.responsibility = str(parsed["responsibility"]).strip()
            sym_map = parsed.get("symbols") or {}
            if isinstance(sym_map, dict):
                for s in mod.symbols:
                    if s.qualified_name in sym_map and sym_map[s.qualified_name]:
                        s.summary = str(sym_map[s.qualified_name]).strip()
        except LLMError:
            # Graceful degradation to heuristic baseline for remaining modules
            used_provider = "static (fallback)"
            break

    # 3. Enrich architecture & workflows in one concise synthesis call
    if used_provider != "static (fallback)":
        mod_overview = [
            {"path": m.file_path, "role": m.responsibility, "summary": m.summary[:220]}
            for m in ranked_mods[:14]
        ]
        wf_overview = [
            {
                "id": w.id,
                "title": w.title,
                "steps": [f"{s.module_path}:{s.symbol_name}" for s in w.steps[:8]],
            }
            for w in workflows
        ]
        arch_prompt = (
            f"Repository: {repo_name}\n"
            f"Tech stack: {tech_stack}\n"
            f"Stats: {stats.model_dump()}\n"
            f"README excerpt:\n{readme_text[:1500]}\n\n"
            f"Key modules:\n{json.dumps(mod_overview, indent=2)}\n\n"
            f"Detected workflows:\n{json.dumps(wf_overview, indent=2)}\n\n"
            "Return strictly valid JSON with:\n"
            '- "architecture_summary": 2-3 crisp markdown paragraphs explaining how the system works, how modules connect, and data/control flow.\n'
            '- "workflow_summaries": object mapping workflow id to a clear 2-3 sentence explanation of that workflow.'
        )
        try:
            raw = await client.generate(
                "You are a principal engineer creating an architectural knowledge base.",
                arch_prompt,
                timeout=40.0,
            )
            parsed = _extract_json_block(raw)
            if parsed.get("architecture_summary"):
                arch_summary = str(parsed["architecture_summary"]).strip()
            wf_map = parsed.get("workflow_summaries") or {}
            if isinstance(wf_map, dict):
                for wf in workflows:
                    if wf.id in wf_map and wf_map[wf.id]:
                        wf.summary = str(wf_map[wf.id]).strip()
        except LLMError:
            pass

    return arch_summary, used_provider
