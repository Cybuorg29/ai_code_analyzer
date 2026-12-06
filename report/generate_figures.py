from __future__ import annotations

from pathlib import Path
import matplotlib.pyplot as plt
import matplotlib.patches as patches

OUT_DIR = Path(__file__).resolve().parent / "figures"
OUT_DIR.mkdir(parents=True, exist_ok=True)

plt.rcParams["font.family"] = "DejaVu Serif"


def _box(
    ax: plt.Axes,
    x: float,
    y: float,
    w: float,
    h: float,
    text: str,
    fc: str = "#EFF6FF",
    ec: str = "#1D4ED8",
    fontsize: float = 9.0,
    bold: bool = False,
) -> None:
    rect = patches.FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle="round,pad=0.02,rounding_size=0.02",
        facecolor=fc,
        edgecolor=ec,
        linewidth=1.4,
    )
    ax.add_patch(rect)
    ax.text(
        x + w / 2,
        y + h / 2,
        text,
        ha="center",
        va="center",
        fontsize=fontsize,
        fontweight="bold" if bold else "normal",
        color="#0F172A",
    )


def _arrow(ax: plt.Axes, x1: float, y1: float, x2: float, y2: float, label: str = "") -> None:
    ax.annotate(
        "",
        xy=(x2, y2),
        xytext=(x1, y1),
        arrowprops=dict(arrowstyle="-|>", color="#334155", lw=1.3, shrinkA=2, shrinkB=2),
    )
    if label:
        ax.text(
            (x1 + x2) / 2,
            (y1 + y2) / 2 + 0.02,
            label,
            ha="center",
            va="bottom",
            fontsize=7.5,
            color="#334155",
            bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.85),
        )


def draw_architecture() -> None:
    fig, ax = plt.subplots(figsize=(10, 5.6), dpi=220)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    # Presentation layer
    _box(ax, 0.05, 0.80, 0.90, 0.14, "Presentation Layer (Next.js 14 + React + Tailwind + Mermaid.js)\nOverview | Workflows | Module & Call Graph | Code Explorer | AI Code Audit | Ask KB (RAG)", fc="#EEF2FF", ec="#4338CA", fontsize=9.5, bold=True)

    # API layer
    _box(ax, 0.15, 0.60, 0.70, 0.11, "REST API Layer (FastAPI + Pydantic v2)\n/ingest, /overview, /graphs, /modules, /workflows, /ai-audit, /search, /ask, /export", fc="#F0FDFA", ec="#0F766E", fontsize=8.8, bold=True)
    _arrow(ax, 0.50, 0.80, 0.50, 0.71, "HTTP / JSON")

    # Core engines
    _box(ax, 0.04, 0.32, 0.28, 0.19, "AST & Graph Analyzer\n• GitHub / Local Loader\n• Python ast + Tree-sitter\n• NetworkX Dependency &\n  Call Graphs + Workflows", fc="#EFF6FF", ec="#1D4ED8", fontsize=8.3)
    _box(ax, 0.36, 0.32, 0.28, 0.19, "AI Code Detector\n• Explicit & Git Co-Author\n• Step/Narration Comments\n• LLM Phrasing & Structure\n• Optional LLM Review", fc="#FFF1F2", ec="#BE123C", fontsize=8.3)
    _box(ax, 0.68, 0.32, 0.28, 0.19, "Docs, RAG & Export\n• Gemini / OpenAI / Ollama\n  + Static Fallback\n• FTS5 Grounded Q&A\n• Markdown ZIP Exporter", fc="#FEFCE8", ec="#A16207", fontsize=8.3)

    _arrow(ax, 0.30, 0.60, 0.18, 0.51)
    _arrow(ax, 0.50, 0.60, 0.50, 0.51)
    _arrow(ax, 0.70, 0.60, 0.82, 0.51)

    # Storage layer
    _box(ax, 0.10, 0.06, 0.80, 0.15, "Persistence & Full-Text Search Layer\nSQLite (repos, modules, symbols, workflows, ai_audit) + FTS5 Virtual Table (kb_fts)\n+ Cloned Repository Cache (data/repos/)", fc="#F8FAFC", ec="#475569", fontsize=8.8, bold=True)

    _arrow(ax, 0.18, 0.32, 0.32, 0.21)
    _arrow(ax, 0.50, 0.32, 0.50, 0.21)
    _arrow(ax, 0.82, 0.32, 0.68, 0.21)

    fig.tight_layout()
    fig.savefig(OUT_DIR / "fig1_architecture.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)


def draw_pipeline_dfd() -> None:
    fig, ax = plt.subplots(figsize=(10.2, 4.6), dpi=220)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    steps = [
        (0.02, 0.55, 0.16, 0.26, "1. Source\nIngestion\n\nGitHub URL\n(git clone) or\nLocal Path", "#EFF6FF", "#1D4ED8"),
        (0.22, 0.55, 0.16, 0.26, "2. AST\nParsing\n\nPython ast &\nTree-sitter\n(JS/TS/TSX)", "#EEF2FF", "#4338CA"),
        (0.42, 0.55, 0.16, 0.26, "3. Graph &\nWorkflows\n\nImport/Call\nNetworkX BFS\n+ Mermaid", "#F0FDFA", "#0F766E"),
        (0.62, 0.55, 0.16, 0.26, "4. AI Code\nAudit\n\nStylometry,\nMarkers & Git\nLine Flags", "#FFF1F2", "#BE123C"),
        (0.82, 0.55, 0.16, 0.26, "5. Docs &\nKB Index\n\nLLM / Static\nSummaries +\nSQLite FTS5", "#FEFCE8", "#A16207"),
    ]
    for x, y, w, h, txt, fc, ec in steps:
        _box(ax, x, y, w, h, txt, fc=fc, ec=ec, fontsize=8.3)

    for i in range(4):
        x1 = steps[i][0] + steps[i][2]
        x2 = steps[i + 1][0]
        _arrow(ax, x1, 0.68, x2, 0.68)

    # Bottom outputs
    _box(ax, 0.08, 0.10, 0.25, 0.22, "Interactive Explorer &\nDependency Graphs\n(Module & Call SVG + Mermaid)", fc="#F8FAFC", ec="#475569", fontsize=8.2)
    _box(ax, 0.375, 0.10, 0.25, 0.22, "AI-Generated Code Report\n(Module/Function Scores &\nHighlighted Source Lines)", fc="#F8FAFC", ec="#475569", fontsize=8.2)
    _box(ax, 0.67, 0.10, 0.25, 0.22, "RAG Q&A + Markdown ZIP\n(Cited Answers & Exportable\nREADME/WORKFLOWS/AI_AUDIT)", fc="#F8FAFC", ec="#475569", fontsize=8.2)

    _arrow(ax, 0.50, 0.55, 0.205, 0.32)
    _arrow(ax, 0.70, 0.55, 0.50, 0.32)
    _arrow(ax, 0.90, 0.55, 0.795, 0.32)

    fig.tight_layout()
    fig.savefig(OUT_DIR / "fig2_workflow_dfd.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)


def draw_ai_detection() -> None:
    fig, ax = plt.subplots(figsize=(10, 4.8), dpi=220)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    _box(ax, 0.03, 0.35, 0.18, 0.30, "Module Source\n+ AST Symbols\n+ Git Log\nMetadata", fc="#EFF6FF", ec="#1D4ED8", fontsize=8.8, bold=True)

    sigs = [
        (0.28, 0.76, "Signal 1: Explicit AI Attribution & Git Trailers\n(Generated-by comments, Co-authored-by: Copilot/Claude/Cursor)"),
        (0.28, 0.56, "Signal 2: Step-Numbered & Narration Comments\n(# 1. Initialize..., // Step 2:, high comment-to-code density)"),
        (0.28, 0.36, "Signal 3: LLM Docstring Vocabulary & Uniformity\n('ensures that', 'robust', 'seamlessly', 100% uniform Args/Returns)"),
        (0.28, 0.16, "Signal 4: Structural Boilerplate & Optional LLM Judge\n(Short try/except logging wrappers + optional AI second-opinion)"),
    ]
    for x, y, txt in sigs:
        _box(ax, x, y, 0.43, 0.15, txt, fc="#FFF1F2", ec="#BE123C", fontsize=8.0)
        _arrow(ax, 0.21, 0.50, x, y + 0.075)

    _box(ax, 0.77, 0.33, 0.20, 0.34, "Weighted Scorer &\nLine Flagger\n\n• Score: 0–100%\n• Label: Human /\n  Mixed / Likely AI\n• Flagged Line IDs\n• Evidence List", fc="#FEFCE8", ec="#A16207", fontsize=8.3, bold=True)

    for _, y, _ in sigs:
        _arrow(ax, 0.71, y + 0.075, 0.77, 0.50)

    fig.tight_layout()
    fig.savefig(OUT_DIR / "fig3_ai_detection.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)


def draw_pert_chart() -> None:
    fig, ax = plt.subplots(figsize=(10.2, 4.4), dpi=220)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    nodes = [
        (0.03, 0.62, 0.20, 0.24, "T1: Problem Study\n& Literature Survey\nWeeks 1–2 (14d)", "#EFF6FF", "#1D4ED8"),
        (0.28, 0.62, 0.20, 0.24, "T2: Architecture,\nSchemas & DB\nWeeks 3–4 (14d)", "#EFF6FF", "#1D4ED8"),
        (0.53, 0.62, 0.20, 0.24, "T3: AST Parser &\nGraph Tracer\nWeeks 5–7 (21d)", "#EEF2FF", "#4338CA"),
        (0.77, 0.62, 0.20, 0.24, "T4: LLM Docs,\nRAG & Export\nWeeks 8–9 (14d)", "#F0FDFA", "#0F766E"),
        (0.28, 0.15, 0.20, 0.24, "T5: Next.js UI &\nGraph Explorer\nWeeks 10–11 (14d)", "#FEFCE8", "#A16207"),
        (0.53, 0.15, 0.20, 0.24, "T6: AI Code\nDetector Module\nWeeks 12–13 (14d)", "#FFF1F2", "#BE123C"),
        (0.77, 0.15, 0.20, 0.24, "T7: Testing, Eval\n& Final Report\nWeeks 14–16 (21d)", "#ECFDF5", "#047857"),
    ]
    for x, y, w, h, txt, fc, ec in nodes:
        _box(ax, x, y, w, h, txt, fc=fc, ec=ec, fontsize=8.0)

    _arrow(ax, 0.23, 0.74, 0.28, 0.74)
    _arrow(ax, 0.48, 0.74, 0.53, 0.74)
    _arrow(ax, 0.73, 0.74, 0.77, 0.74)
    _arrow(ax, 0.87, 0.62, 0.38, 0.39)
    _arrow(ax, 0.48, 0.27, 0.53, 0.27)
    _arrow(ax, 0.73, 0.27, 0.77, 0.27)

    fig.tight_layout()
    fig.savefig(OUT_DIR / "fig4_pert_chart.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)


def draw_eval_chart() -> None:
    repos = ["gh-aw-firewall\n(JS/TS, 250 files)", "Claude-BugHunter\n(Python, 138 files)"]
    functions = [925, 911]
    mod_edges = [514, 121]
    call_edges = [214, 201]

    x = [0, 1]
    width = 0.24

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 4.0), dpi=220)

    ax1.bar([i - width for i in x], functions, width=width, label="Functions", color="#3B82F6")
    ax1.bar(x, mod_edges, width=width, label="Module Edges", color="#10B981")
    ax1.bar([i + width for i in x], call_edges, width=width, label="Call Edges", color="#6366F1")
    ax1.set_xticks(x)
    ax1.set_xticklabels(repos, fontsize=8.5)
    ax1.set_ylabel("Extracted Count", fontsize=9)
    ax1.set_title("Extracted Code & Graph Artifacts", fontsize=10, fontweight="bold")
    ax1.legend(fontsize=8)
    ax1.grid(axis="y", linestyle="--", alpha=0.35)

    for idx, vals in enumerate(zip(functions, mod_edges, call_edges)):
        for offset, val in zip([-width, 0, width], vals):
            ax1.text(idx + offset, val + 15, str(val), ha="center", va="bottom", fontsize=7.5)

    ai_labels = ["gh-aw-firewall\n(Git Copilot Trailers)", "Claude-BugHunter\n(Human/Minimal Markers)", "Synthetic AI Sample\n(ai_helper.py Module)"]
    ai_scores = [49, 9, 100]
    colors = ["#F59E0B", "#10B981", "#E11D48"]
    bars = ax2.bar([0, 1, 2], ai_scores, width=0.5, color=colors)
    ax2.set_ylim(0, 105)
    ax2.set_xticks([0, 1, 2])
    ax2.set_xticklabels(ai_labels, fontsize=8)
    ax2.set_ylabel("AI-Pattern Score (%)", fontsize=9)
    ax2.set_title("AI-Pattern Detection Scores", fontsize=10, fontweight="bold")
    ax2.axhline(65, color="#E11D48", linestyle="--", linewidth=1, label="Likely AI Threshold (65%)")
    ax2.axhline(35, color="#D97706", linestyle=":", linewidth=1, label="Mixed Threshold (35%)")
    ax2.legend(fontsize=7.5, loc="upper left")
    ax2.grid(axis="y", linestyle="--", alpha=0.35)

    for bar, sc in zip(bars, ai_scores):
        ax2.text(bar.get_x() + bar.get_width() / 2, sc + 2.5, f"{sc}%", ha="center", va="bottom", fontsize=8.5, fontweight="bold")

    fig.tight_layout()
    fig.savefig(OUT_DIR / "fig5_eval_chart.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    draw_architecture()
    draw_pipeline_dfd()
    draw_ai_detection()
    draw_pert_chart()
    draw_eval_chart()
    print("Generated 5 figures in", OUT_DIR)
