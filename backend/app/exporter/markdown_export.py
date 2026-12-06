from __future__ import annotations

import io
import zipfile

from app.db.store import store


def export_markdown_zip(repo_id: str) -> tuple[str, bytes]:
    overview = store.get_overview(repo_id)
    if not overview:
        raise ValueError("Repository not found.")

    modules = store.list_modules(repo_id, include_content=False)
    workflows = overview.workflows
    repo = overview.repo

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        # 1. README.md
        readme_lines = [
            f"# {repo.name} — Knowledge Base Documentation",
            "",
            f"- **Source:** `{repo.source}`",
            f"- **Files:** {repo.stats.files} | **Classes:** {repo.stats.classes} | **Functions:** {repo.stats.functions} | **Workflows:** {repo.stats.workflows}",
            f"- **Tech Stack:** {', '.join(overview.tech_stack) or 'N/A'}",
            f"- **Generator:** RepoAtlas (`{repo.provider_used}`)",
            "",
            "## Architecture Summary",
            "",
            overview.architecture_summary,
            "",
            "## Architecture Diagram",
            "",
            "```mermaid",
            overview.architecture_mermaid or "flowchart TD\n    Empty[No diagram]",
            "```",
            "",
            "## Key Entry Points",
            "",
        ]
        if overview.entry_points:
            readme_lines.extend(f"- `{ep}`" for ep in overview.entry_points)
        else:
            readme_lines.append("- None explicitly detected.")
        zf.writestr("README.md", "\n".join(readme_lines))

        # 2. WORKFLOWS.md
        wf_lines = [f"# {repo.name} — Execution Workflows", ""]
        for wf in workflows:
            wf_lines.extend(
                [
                    f"## {wf.title}",
                    "",
                    f"- **Category:** `{wf.category}`",
                    f"- **Entry Point:** `{wf.entry_point}`",
                    "",
                    wf.summary,
                    "",
                    "### Flow Diagram",
                    "",
                    "```mermaid",
                    wf.mermaid_diagram,
                    "```",
                    "",
                    "### Step-by-Step Trace",
                    "",
                    "| Step | Module | Symbol | Action |",
                    "|---:|---|---|---|",
                ]
            )
            for st in wf.steps:
                wf_lines.append(
                    f"| {st.step_number} | `{st.module_path}:{st.line}` | `{st.symbol_name}` | {st.action.replace('|', '/')} |"
                )
            wf_lines.append("")
        zf.writestr("WORKFLOWS.md", "\n".join(wf_lines))

        # 3. MODULES.md
        idx_lines = [
            f"# {repo.name} — Module Index",
            "",
            "| Module | Language | Role | LOC | Symbols | Imports |",
            "|---|---|---|---:|---:|---:|",
        ]
        for mod in modules:
            idx_lines.append(
                f"| [{mod.file_path}](modules/{mod.file_path}.md) | {mod.language} | {mod.responsibility} | {mod.lines_of_code} | {len(mod.symbols)} | {len(mod.resolved_imports)} |"
            )
        zf.writestr("MODULES.md", "\n".join(idx_lines))

        # 4. Individual module markdown files
        for mod in modules:
            mlines = [
                f"# `{mod.file_path}`",
                "",
                f"- **Language:** {mod.language}",
                f"- **Architectural Role:** {mod.responsibility}",
                f"- **Lines of Code:** {mod.lines_of_code}",
                "",
                "## Summary",
                "",
                mod.summary,
                "",
                "## Module Connections",
                "",
                f"- **Internal Imports ({len(mod.resolved_imports)}):** {', '.join(f'`{i}`' for i in mod.resolved_imports) or 'None'}",
                f"- **Imported By ({len(mod.imported_by)}):** {', '.join(f'`{i}`' for i in mod.imported_by) or 'None'}",
                f"- **Exports:** {', '.join(f'`{e}`' for e in mod.exports) or 'None'}",
                "",
                "## Functions & Classes",
                "",
            ]
            if not mod.symbols:
                mlines.append("_No top-level functions or classes detected._")
            for sym in mod.symbols:
                mlines.extend(
                    [
                        f"### `{sym.qualified_name}` ({sym.kind})",
                        "",
                        f"- **Lines:** L{sym.start_line}–L{sym.end_line}",
                        f"- **Signature:** `{sym.signature}`",
                        f"- **Summary:** {sym.summary}",
                    ]
                )
                if sym.calls:
                    mlines.append(f"- **Calls:** {', '.join(f'`{c}`' for c in sym.calls[:12])}")
                if sym.called_by:
                    mlines.append(f"- **Called By:** {', '.join(f'`{c}`' for c in sym.called_by[:12])}")
                if sym.docstring:
                    mlines.extend(["", "**Docstring:**", "", f"> {sym.docstring.replace(chr(10), chr(10) + '> ')}"])
                mlines.append("")

            zf.writestr(f"modules/{mod.file_path}.md", "\n".join(mlines))

        # 5. AI_AUDIT.md
        audit = store.get_ai_audit(repo_id)
        if audit:
            alines = [
                f"# {repo.name} — AI-Generated Code Audit",
                "",
                f"- **Overall AI-Pattern Score:** {audit.overall_ai_score}%",
                f"- **Modules:** {audit.likely_ai_modules} likely AI / {audit.mixed_modules} mixed / {audit.likely_human_modules} likely human",
                f"- **Symbols:** {audit.likely_ai_symbols} likely AI / {audit.mixed_symbols} mixed / {audit.likely_human_symbols} likely human",
                f"- **Explicit AI Markers:** {audit.explicit_markers_count}",
                "",
                f"> {audit.methodology_note}",
                "",
                "## Flagged Modules",
                "",
                "| Module | Score | Label | Confidence | Key Signals |",
                "|---|---:|---|---|---|",
            ]
            for item in audit.flagged_modules:
                sigs = "; ".join(item.detection.signals[:3]).replace("|", "/")
                alines.append(
                    f"| `{item.file_path}` | {item.detection.score}% | `{item.detection.label}` | {item.detection.confidence} | {sigs} |"
                )
            alines.extend(["", "## Flagged Functions & Classes", "", "| Location | Symbol | Score | Label | Signals |", "|---|---|---:|---|---|"])
            for item in audit.flagged_symbols:
                sigs = "; ".join(item.detection.signals[:3]).replace("|", "/")
                alines.append(
                    f"| `{item.file_path}:{item.start_line}-{item.end_line}` | `{item.symbol_name}` | {item.detection.score}% | `{item.detection.label}` | {sigs} |"
                )
            zf.writestr("AI_AUDIT.md", "\n".join(alines))

    safe_name = repo.name.replace("/", "_")
    return f"{safe_name}-docs.zip", buf.getvalue()
