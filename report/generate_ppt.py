from __future__ import annotations

from pathlib import Path
from PIL import Image as PILImage
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

BASE_DIR = Path(__file__).resolve().parent
FIG_DIR = BASE_DIR / "figures"
PPT_OUT = BASE_DIR / "RepoAtlas_Presentation.pptx"

# Widescreen 16:9
SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)

# Color Palette (Clean Academic Dark-Navy + Crisp Slate + Indigo/Cyan/Rose accents)
NAVY = RGBColor(15, 23, 42)        # #0F172A
INDIGO = RGBColor(67, 56, 202)     # #4338CA
CYAN = RGBColor(8, 145, 178)       # #0891B2
ROSE = RGBColor(190, 18, 60)       # #BE123C
EMERALD = RGBColor(4, 120, 87)     # #047857
AMBER = RGBColor(180, 83, 9)       # #B45309
BG_LIGHT = RGBColor(248, 250, 252) # #F8FAFC
CARD_BG = RGBColor(255, 255, 255)
CARD_ALT = RGBColor(238, 242, 255) # #EEF2FF
BORDER = RGBColor(203, 213, 225)   # #CBD5E1
TEXT_DARK = RGBColor(15, 23, 42)
TEXT_MUTED = RGBColor(71, 85, 105)
WHITE = RGBColor(255, 255, 255)
LIGHT_CYAN = RGBColor(165, 243, 252)


def new_prs() -> Presentation:
    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H
    return prs


def blank_slide(prs: Presentation):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = BG_LIGHT
    return slide


def add_header(slide, title: str, subtitle: str, slide_num: int) -> None:
    # Top accent bar
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), SLIDE_W, Inches(0.10))
    bar.fill.solid()
    bar.fill.fore_color.rgb = INDIGO
    bar.line.fill.background()

    # Title
    tb = slide.shapes.add_textbox(Inches(0.6), Inches(0.24), Inches(11.4), Inches(0.55))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = title
    r.font.name = "Calibri"
    r.font.size = Pt(25)
    r.font.bold = True
    r.font.color.rgb = NAVY

    # Subtitle
    sb = slide.shapes.add_textbox(Inches(0.6), Inches(0.75), Inches(11.4), Inches(0.32))
    stf = sb.text_frame
    stf.word_wrap = True
    sp = stf.paragraphs[0]
    sr = sp.add_run()
    sr.text = subtitle
    sr.font.name = "Calibri"
    sr.font.size = Pt(13)
    sr.font.color.rgb = TEXT_MUTED

    # Divider line
    line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.6), Inches(1.10), Inches(12.13), Inches(0.02))
    line.fill.solid()
    line.fill.fore_color.rgb = BORDER
    line.line.fill.background()

    # Footer
    ft = slide.shapes.add_textbox(Inches(0.6), Inches(7.12), Inches(9.0), Inches(0.28))
    fp = ft.text_frame.paragraphs[0]
    fr = fp.add_run()
    fr.text = "RepoAtlas — Final Year Project Presentation  |  UPES School of Computer Science"
    fr.font.name = "Calibri"
    fr.font.size = Pt(10)
    fr.font.color.rgb = TEXT_MUTED

    pg = slide.shapes.add_textbox(Inches(11.8), Inches(7.12), Inches(0.95), Inches(0.28))
    pp = pg.text_frame.paragraphs[0]
    pp.alignment = PP_ALIGN.RIGHT
    pr = pp.add_run()
    pr.text = f"{slide_num} / 14"
    pr.font.name = "Calibri"
    pr.font.size = Pt(10)
    pr.font.bold = True
    pr.font.color.rgb = INDIGO


def add_card(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    title: str,
    bullets: list[str],
    accent: RGBColor = INDIGO,
    bg_color: RGBColor = CARD_BG,
    title_size: int = 14,
    body_size: int = 11.5,
) -> None:
    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    card.adjustments[0] = 0.04
    card.fill.solid()
    card.fill.fore_color.rgb = bg_color
    card.line.color.rgb = BORDER
    card.line.width = Pt(1)

    # Left accent stripe
    stripe = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y + 0.08), Inches(0.07), Inches(h - 0.16))
    stripe.fill.solid()
    stripe.fill.fore_color.rgb = accent
    stripe.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(x + 0.18), Inches(y + 0.12), Inches(w - 0.30), Inches(h - 0.22))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.TOP

    p0 = tf.paragraphs[0]
    p0.space_after = Pt(5)
    r0 = p0.add_run()
    r0.text = title
    r0.font.name = "Calibri"
    r0.font.size = Pt(title_size)
    r0.font.bold = True
    r0.font.color.rgb = accent

    for b in bullets:
        p = tf.add_paragraph()
        p.space_after = Pt(4)
        r = p.add_run()
        r.text = f"• {b}"
        r.font.name = "Calibri"
        r.font.size = Pt(body_size)
        r.font.color.rgb = TEXT_DARK


def add_image_fit(slide, img_name: str, x: float, y: float, max_w: float, max_h: float, caption: str = "") -> None:
    path = FIG_DIR / img_name
    with PILImage.open(path) as im:
        iw, ih = im.size
    ratio = iw / ih
    w = max_w
    h = w / ratio
    if h > max_h:
        h = max_h
        w = h * ratio
    px = x + (max_w - w) / 2
    py = y + (max_h - h) / 2
    slide.shapes.add_picture(str(path), Inches(px), Inches(py), width=Inches(w), height=Inches(h))
    if caption:
        cb = slide.shapes.add_textbox(Inches(x), Inches(y + max_h + 0.03), Inches(max_w), Inches(0.28))
        cp = cb.text_frame.paragraphs[0]
        cp.alignment = PP_ALIGN.CENTER
        cr = cp.add_run()
        cr.text = caption
        cr.font.name = "Calibri"
        cr.font.size = Pt(10)
        cr.font.italic = True
        cr.font.color.rgb = TEXT_MUTED


def add_styled_table(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    headers: list[str],
    rows: list[list[str]],
    col_ratios: list[float],
    font_size: int = 10,
) -> None:
    tbl_shape = slide.shapes.add_table(1 + len(rows), len(headers), Inches(x), Inches(y), Inches(w), Inches(h))
    tbl = tbl_shape.table
    for idx, r in enumerate(col_ratios):
        tbl.columns[idx].width = Inches(w * r)

    for c_idx, hdr in enumerate(headers):
        cell = tbl.cell(0, c_idx)
        cell.fill.solid()
        cell.fill.fore_color.rgb = NAVY
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = cell.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.LEFT
        run = p.add_run()
        run.text = hdr
        run.font.name = "Calibri"
        run.font.size = Pt(font_size)
        run.font.bold = True
        run.font.color.rgb = WHITE

    for r_idx, row in enumerate(rows):
        for c_idx, val in enumerate(row):
            cell = tbl.cell(r_idx + 1, c_idx)
            cell.fill.solid()
            cell.fill.fore_color.rgb = CARD_BG if r_idx % 2 == 0 else RGBColor(241, 245, 249)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT
            run = p.add_run()
            run.text = val
            run.font.name = "Calibri"
            run.font.size = Pt(font_size)
            run.font.bold = c_idx == 0
            run.font.color.rgb = TEXT_DARK


def build_presentation() -> None:
    prs = new_prs()

    # -----------------------------------------------------------------------
    # SLIDE 1: TITLE SLIDE
    # -----------------------------------------------------------------------
    s1 = prs.slides.add_slide(prs.slide_layouts[6])
    bg = s1.background.fill
    bg.solid()
    bg.fore_color.rgb = NAVY

    # Decorative side stripe
    s_bar = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(0.28), SLIDE_H)
    s_bar.fill.solid()
    s_bar.fill.fore_color.rgb = CYAN
    s_bar.line.fill.background()

    # Tag pill
    pill = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.9), Inches(0.85), Inches(4.5), Inches(0.42))
    pill.adjustments[0] = 0.5
    pill.fill.solid()
    pill.fill.fore_color.rgb = INDIGO
    pill.line.fill.background()
    pp = pill.text_frame.paragraphs[0]
    pp.alignment = PP_ALIGN.CENTER
    pr = pp.add_run()
    pr.text = "FINAL YEAR PROJECT PRESENTATION"
    pr.font.name = "Calibri"
    pr.font.size = Pt(12)
    pr.font.bold = True
    pr.font.color.rgb = WHITE

    # Main Title
    tbox = s1.shapes.add_textbox(Inches(0.9), Inches(1.55), Inches(11.4), Inches(2.1))
    tf = tbox.text_frame
    tf.word_wrap = True
    p1 = tf.paragraphs[0]
    r1 = p1.add_run()
    r1.text = "RepoAtlas"
    r1.font.name = "Calibri"
    r1.font.size = Pt(46)
    r1.font.bold = True
    r1.font.color.rgb = LIGHT_CYAN

    p2 = tf.add_paragraph()
    p2.space_before = Pt(8)
    r2 = p2.add_run()
    r2.text = "Automated GitHub Repository Documentation, Interactive Knowledge Base Builder, and AI-Generated Code Detector"
    r2.font.name = "Calibri"
    r2.font.size = Pt(24)
    r2.font.bold = True
    r2.font.color.rgb = WHITE

    # Metadata panel
    meta_box = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.9), Inches(4.35), Inches(11.4), Inches(2.2))
    meta_box.adjustments[0] = 0.05
    meta_box.fill.solid()
    meta_box.fill.fore_color.rgb = RGBColor(30, 41, 59)
    meta_box.line.color.rgb = RGBColor(51, 65, 85)

    left_m = s1.shapes.add_textbox(Inches(1.2), Inches(4.55), Inches(5.4), Inches(1.8))
    ltf = left_m.text_frame
    ltf.word_wrap = True
    for idx, line in enumerate([
        "Submitted By: Aditya Chandel",
        "SAP ID: [SAP ID]   |   Specialization: [Specialization]",
        "Department of Systemics, School of Computer Science",
        "University of Petroleum & Energy Studies (UPES), Dehradun",
    ]):
        lp = ltf.paragraphs[0] if idx == 0 else ltf.add_paragraph()
        lp.space_after = Pt(6)
        lr = lp.add_run()
        lr.text = line
        lr.font.name = "Calibri"
        lr.font.size = Pt(13.5 if idx == 0 else 12)
        lr.font.bold = idx == 0
        lr.font.color.rgb = WHITE if idx == 0 else RGBColor(203, 213, 225)

    right_m = s1.shapes.add_textbox(Inches(6.9), Inches(4.55), Inches(5.1), Inches(1.8))
    rtf = right_m.text_frame
    rtf.word_wrap = True
    for idx, line in enumerate([
        "Project Guide / Supervisor: [Supervisor / Project Guide Name]",
        "Cluster Head: [Cluster Head Name]",
        "Tech Stack: FastAPI • Tree-sitter • NetworkX • SQLite FTS5 • Next.js",
        "Date: December 2026",
    ]):
        rp = rtf.paragraphs[0] if idx == 0 else rtf.add_paragraph()
        rp.space_after = Pt(6)
        rr = rp.add_run()
        rr.text = line
        rr.font.name = "Calibri"
        rr.font.size = Pt(12)
        rr.font.color.rgb = LIGHT_CYAN if idx == 2 else RGBColor(203, 213, 225)

    # -----------------------------------------------------------------------
    # SLIDE 2: PROBLEM STATEMENT & MOTIVATION
    # -----------------------------------------------------------------------
    s2 = blank_slide(prs)
    add_header(s2, "Problem Statement & Motivation", "Bridging the gap between automated codebase comprehension and AI-code provenance", 2)

    add_card(
        s2, 0.6, 1.35, 5.9, 3.65,
        "1. Repository Comprehension Bottleneck",
        [
            "Developers joining a project or reviewing open-source repos struggle to see how modules connect.",
            "Manual READMEs and docstrings quickly drift out of sync with code changes.",
            "Tracing end-to-end execution workflows (routes → services → persistence) across files is slow and error-prone.",
            "Existing doc tools fail when source code lacks docstrings.",
        ],
        accent=INDIGO,
    )
    add_card(
        s2, 6.83, 1.35, 5.9, 3.65,
        "2. Rising AI-Code Provenance Challenge",
        [
            "AI assistants (Copilot, ChatGPT, Claude, Cursor) accelerate coding but introduce review risk.",
            "Teams & academic evaluators lack visibility into which modules or functions exhibit AI-generated patterns.",
            "Black-box text detectors fail on short functions and offer no line-level explanation.",
            "Reviewers need transparent stylometric & Git-history signals right beside source code.",
        ],
        accent=ROSE,
    )
    add_card(
        s2, 0.6, 5.25, 12.13, 1.65,
        "Formal Problem Statement",
        [
            "Software teams and academic reviewers lack a unified tool that can automatically convert any GitHub repository into an accurate, workflow-aware knowledge base while simultaneously identifying which modules and functions exhibit AI-generated code patterns.",
        ],
        accent=CYAN,
        bg_color=CARD_ALT,
        body_size=13,
    )

    # -----------------------------------------------------------------------
    # SLIDE 3: LITERATURE REVIEW & GAPS
    # -----------------------------------------------------------------------
    s3 = blank_slide(prs)
    add_header(s3, "Literature Review & Research Gaps", "Synthesizing limitations across existing documentation, static analysis, and AI-detection tools", 3)

    add_styled_table(
        s3, 0.6, 1.35, 12.13, 5.4,
        ["Category / Representative Tools", "Primary Capability", "Observed Limitation / Gap", "RepoAtlas Innovation"],
        [
            [
                "API Doc Generators\n(Sphinx, Doxygen, TypeDoc)",
                "Generates static HTML from docstrings & type hints",
                "Cannot trace runtime workflows, offers no RAG Q&A, poor output on undocumented repos",
                "Synthesizes AST + LLM/static docs, workflows, and cited Q&A",
            ],
            [
                "Chat-with-Repo RAG Tools\n(Vector-chunking assistants)",
                "Embeds raw text chunks for natural-language Q&A",
                "Structural blindness: loses import edges, call hierarchies, and entry-point flows",
                "Combines FTS5 BM25 retrieval with NetworkX module & call graphs",
            ],
            [
                "Standalone Static Analyzers\n(Tree-sitter, AST linters)",
                "Builds syntax trees and dependency metrics",
                "Outputs raw JSON/diagnostics rather than a searchable knowledge base",
                "Renders interactive SVG graphs, Mermaid flows, and Markdown bundles",
            ],
            [
                "Black-Box AI Detectors\n(Perplexity / Watermark tools)",
                "Outputs single opaque probability score",
                "Unexplainable on short snippets; cannot pinpoint specific flagged lines",
                "Multi-signal stylometric + Git trailer audit with exact line highlights",
            ],
        ],
        [0.24, 0.22, 0.27, 0.27],
        font_size=11,
    )

    # -----------------------------------------------------------------------
    # SLIDE 4: PROJECT OBJECTIVES
    # -----------------------------------------------------------------------
    s4 = blank_slide(prs)
    add_header(s4, "Project Objectives", "Five concrete, verifiable engineering deliverables", 4)

    objs = [
        ("Objective 1: Ingestion & AST Parsing", INDIGO, [
            "Ingest public GitHub URLs or local paths via git clone.",
            "Parse Python (ast) and JS/TS/TSX (Tree-sitter) to extract classes, functions, signatures, calls, and docstrings.",
        ]),
        ("Objective 2: Graphs & Workflow Tracing", CYAN, [
            "Resolve internal imports and cross-file symbol calls into NetworkX directed graphs.",
            "Trace entry-point workflows via BFS and auto-generate Mermaid diagrams.",
        ]),
        ("Objective 3: Hybrid Docs & Cited RAG Q&A", EMERALD, [
            "Support Gemini, OpenAI, local Ollama, and an offline deterministic Static fallback.",
            "Ground natural-language Q&A in SQLite FTS5 BM25 hits with file & line citations.",
        ]),
        ("Objective 4: AI-Generated Code Detector", ROSE, [
            "Detect explicit AI markers, Git co-author trailers, step/narration comments, and LLM docstring patterns.",
            "Compute 0–100% module/symbol scores and highlight exact flagged lines.",
        ]),
        ("Objective 5: Knowledge Base UI & Export", AMBER, [
            "Deliver a Next.js 14 workspace (Overview, Workflows, Graph, Explorer, AI Audit, Ask KB).",
            "Export complete Markdown knowledge bases (README, WORKFLOWS, MODULES, AI_AUDIT) as ZIP.",
        ]),
    ]
    coords = [
        (0.6, 1.35, 5.9, 1.72),
        (6.83, 1.35, 5.9, 1.72),
        (0.6, 3.25, 5.9, 1.72),
        (6.83, 3.25, 5.9, 1.72),
        (0.6, 5.15, 12.13, 1.72),
    ]
    for (title, col, buls), (x, y, w, h) in zip(objs, coords):
        add_card(s4, x, y, w, h, title, buls, accent=col, title_size=13.5, body_size=11)

    # -----------------------------------------------------------------------
    # SLIDE 5: SYSTEM ARCHITECTURE
    # -----------------------------------------------------------------------
    s5 = blank_slide(prs)
    add_header(s5, "System Architecture", "Decoupled Next.js 14 frontend, FastAPI REST backend, and SQLite FTS5 knowledge store", 5)

    add_image_fit(s5, "fig1_architecture.png", 0.55, 1.35, 7.65, 5.35, "Figure 1: Layered System Architecture of RepoAtlas")
    add_card(
        s5, 8.40, 1.35, 4.35, 5.45,
        "Architectural Highlights",
        [
            "Presentation Layer: Next.js 14 + React + Tailwind + Mermaid.js + Interactive Pan/Zoom SVG graphs.",
            "REST API Layer: 11 typed FastAPI endpoints with async background task execution & live progress polling.",
            "Analysis Core: Dual parser (Python ast + Tree-sitter), NetworkX graph builder, and AI Code Detector.",
            "Hybrid AI Layer: Configurable Gemini, OpenAI, Ollama, or zero-key Static mode.",
            "Persistence: SQLite WAL + FTS5 virtual table (kb_fts) with automatic schema migration.",
        ],
        accent=INDIGO,
        body_size=11.5,
    )

    # -----------------------------------------------------------------------
    # SLIDE 6: END-TO-END PIPELINE
    # -----------------------------------------------------------------------
    s6 = blank_slide(prs)
    add_header(s6, "End-to-End Documentation & Audit Pipeline", "Deterministic five-stage workflow from repository URL to interactive knowledge base", 6)

    add_image_fit(s6, "fig2_workflow_dfd.png", 0.6, 1.30, 12.13, 3.85, "Figure 2: Five-Stage Ingestion, Graph Analysis, AI Audit, and Knowledge Indexing Pipeline")
    add_card(s6, 0.6, 5.48, 3.85, 1.45, "Stages 1–2: Ingest & Parse", [
        "Clones GitHub URL (--depth 1) or opens local directory; ignores node_modules/.venv.",
        "Extracts modules, imports, exports, classes, and functions.",
    ], accent=INDIGO, title_size=12.5, body_size=10.5)
    add_card(s6, 4.74, 5.48, 3.85, 1.45, "Stages 3–4: Graph & AI Audit", [
        "Builds NetworkX module & call graphs + BFS workflow traces.",
        "Scores every module/symbol for AI-generated patterns & flags lines.",
    ], accent=ROSE, title_size=12.5, body_size=10.5)
    add_card(s6, 8.88, 5.48, 3.85, 1.45, "Stage 5: Docs, Index & Export", [
        "Generates summaries (LLM or Static), indexes kb_fts, and serves UI.",
        "Exports full Markdown ZIP bundle.",
    ], accent=EMERALD, title_size=12.5, body_size=10.5)

    # -----------------------------------------------------------------------
    # SLIDE 7: DATA STRUCTURES & DATABASE SCHEMA (Note #5 Requirement)
    # -----------------------------------------------------------------------
    s7 = blank_slide(prs)
    add_header(s7, "Core Data Structures & Database Schema", "Compiler, graph, and full-text indexing structures powering RepoAtlas", 7)

    add_card(
        s7, 0.6, 1.35, 5.9, 2.55,
        "In-Memory Analytical Data Structures",
        [
            "Abstract Syntax Trees (ASTs): Hierarchical nodes for imports, classes, methods, parameters, decorators, docstrings, and call sites.",
            "Directed Graphs (NetworkX DiGraph): Adjacency-list representation for G_mod=(V_mod, E_imp) and G_call=(V_sym, E_call) enabling O(1) degree metrics & BFS.",
            "Hash Maps & Inverted Lookup Tables: O(1) resolution of (file_path, symbol_name) during cross-module call linking.",
        ],
        accent=INDIGO,
        body_size=11,
    )
    add_card(
        s7, 6.83, 1.35, 5.9, 2.55,
        "Full-Text Search & Serialization Structures",
        [
            "SQLite FTS5 Inverted Index (kb_fts): Tokenized inverted index ranked via BM25 across module paths, symbol signatures, docstrings, and workflows.",
            "Pydantic v2 Typed Schemas: Strict validation contracts (ModuleDoc, SymbolDoc, WorkflowDoc, AIDetectionResult, AIAuditSummary).",
            "Automatic Schema Migration: PRAGMA table_info checks dynamically add new AI-audit columns on startup.",
        ],
        accent=CYAN,
        body_size=11,
    )

    add_styled_table(
        s7, 0.6, 4.12, 12.13, 2.75,
        ["SQLite Table", "Key Columns", "Stored Knowledge & Purpose"],
        [
            ["repos", "id (PK), name, status, progress", "Repository metadata, stats_json, overview_json, module/call graphs, ai_audit_json"],
            ["modules", "id (PK), repo_id (FK), file_path", "Language, LOC, raw/resolved imports, imported_by, summary, source content, ai_detection_json"],
            ["symbols", "id (PK), module_id (FK), kind", "Qualified name, signature, params, line range, docstring, calls/called_by, ai_detection_json"],
            ["workflows", "id (PK), repo_id (FK), category", "Entry point, ordered WorkflowStep trace (steps_json), sanitized Mermaid diagram"],
            ["kb_fts (FTS5)", "repo_id, kind, item_id, title, body", "BM25-ranked full-text search index powering Cmd+K Search and RAG Q&A retrieval"],
        ],
        [0.16, 0.28, 0.56],
        font_size=10,
    )

    # -----------------------------------------------------------------------
    # SLIDE 8: CORE ALGORITHMS (Note #5 Requirement)
    # -----------------------------------------------------------------------
    s8 = blank_slide(prs)
    add_header(s8, "Core Algorithms: AST, Workflow Tracing & RAG", "Deterministic graph algorithms grounded before optional LLM synthesis", 8)

    add_card(
        s8, 0.6, 1.35, 3.85, 5.45,
        "Algorithm 1: AST & Call Extraction",
        [
            "Input: Discovered Python, JS, TS, TSX files.",
            "Python: ast.parse() walks top-level modules, classes, async/sync functions; _PyCallCollector visits every ast.Call node.",
            "JS/TS/TSX: Tree-sitter traverses import_statement, export_statement, arrow/named functions, classes, and call_expression nodes.",
            "Output: Typed ParsedModule & ParsedSymbol objects with exact line spans.",
        ],
        accent=INDIGO,
        body_size=11,
    )
    add_card(
        s8, 4.74, 1.35, 3.85, 5.45,
        "Algorithm 2: Import & BFS Workflow Tracer",
        [
            "Resolves relative imports (../, .foo), package __init__.py, and TypeScript @/ aliases against the repository file set.",
            "Links cross-module function calls prioritizing local + directly imported modules.",
            "Classifies entry points (FastAPI/Express routes, Next.js pages, CLI main(), root orchestrators).",
            "Runs depth-limited BFS (depth <= 4, max 10 steps) to build WorkflowStep traces and Mermaid diagrams.",
        ],
        accent=CYAN,
        body_size=11,
    )
    add_card(
        s8, 8.88, 1.35, 3.85, 5.45,
        "Algorithm 4: FTS5 Graph-Aware RAG",
        [
            "Tokenizes user query into prefix-matched SQLite FTS5 BM25 query.",
            "Retrieves top 8 matching symbols, modules, and workflows.",
            "Augments sparse queries with top hub modules ranked by graph degree.",
            "Prompts Gemini/OpenAI/Ollama (or formats static synthesis) returning grounded answers + exact file/line Citation links.",
        ],
        accent=EMERALD,
        body_size=11,
    )

    # -----------------------------------------------------------------------
    # SLIDE 9: AI-GENERATED CODE DETECTOR (Algorithm 3)
    # -----------------------------------------------------------------------
    s9 = blank_slide(prs)
    add_header(s9, "AI-Generated Code Detector (Algorithm 3)", "Explainable multi-signal stylometric & Git metadata detector with line-level highlights", 9)

    add_image_fit(s9, "fig3_ai_detection.png", 0.55, 1.32, 7.55, 4.45, "Figure 3: Multi-Signal AI-Generated Code Detection Pipeline")

    add_card(
        s9, 8.30, 1.35, 4.45, 2.75,
        "Scoring & Classification Model",
        [
            "Symbol Score (0–100): Sum of explicit markers (+55), step comments (+10–30), narration comments (+6–26), comment density (+16), LLM docstring phrases (+7–22), boilerplate try/catch (+12).",
            "Module Blend: 0.45 × file_score + 0.55 × top_symbol_score.",
            "Labels: >=65% Likely AI | 35–64% Mixed | <35% Likely Human.",
        ],
        accent=ROSE,
        body_size=10.8,
    )
    add_card(
        s9, 8.30, 4.28, 4.45, 2.50,
        "Integration Across RepoAtlas",
        [
            "Dedicated 'AI Code Audit' UI tab with filterable flagged functions & modules.",
            "Inline amber line highlights inside Code Explorer source viewer.",
            "Exported in AI_AUDIT.md inside the Markdown ZIP.",
        ],
        accent=AMBER,
        body_size=10.8,
    )
    add_card(
        s9, 0.6, 5.95, 7.45, 0.90,
        "Transparency Principle",
        [
            "Every score lists exact triggered evidence signals and line numbers; static detection is probabilistic for human review.",
        ],
        accent=INDIGO,
        bg_color=CARD_ALT,
        title_size=12,
        body_size=10.8,
    )

    # -----------------------------------------------------------------------
    # SLIDE 10: PRODUCT CAPABILITIES & UI
    # -----------------------------------------------------------------------
    s10 = blank_slide(prs)
    add_header(s10, "Interactive Knowledge Base UI & Capabilities", "Six cohesive views built in Next.js 14, React, Tailwind CSS, and Mermaid.js", 10)

    ui_cards = [
        ("Overview & Architecture", INDIGO, [
            "Repo metrics, detected tech stack, entry points, AI Pattern Score, and interactive Mermaid module diagram.",
        ]),
        ("Workflows Explorer", CYAN, [
            "API, CLI, UI, and pipeline execution flows with step-by-step traces and Mermaid flowcharts.",
        ]),
        ("Module & Call Graph", EMERALD, [
            "Custom pan/zoom SVG graph with search highlight, direction arrows, and click-to-inspect dependencies.",
        ]),
        ("Code Explorer + AI Highlights", AMBER, [
            "Folder tree, imports/imported-by pills, symbol signatures, callers/callees, and highlighted AI-flagged lines.",
        ]),
        ("AI Code Audit Dashboard", ROSE, [
            "Module/function classification bar, Git co-author commits, confidence badges, and one-click code jump.",
        ]),
        ("Ask KB (RAG) & ZIP Export", INDIGO, [
            "Cmd+K FTS5 search, grounded Q&A with clickable file:line citations, and 1-click Markdown ZIP export.",
        ]),
    ]
    for idx, (t, col, buls) in enumerate(ui_cards):
        col_i = idx % 3
        row_i = idx // 3
        add_card(s10, 0.6 + col_i * 4.12, 1.40 + row_i * 2.75, 3.88, 2.45, t, buls, accent=col, body_size=11.5)

    # -----------------------------------------------------------------------
    # SLIDE 11: RESULTS & QUANTITATIVE EVALUATION
    # -----------------------------------------------------------------------
    s11 = blank_slide(prs)
    add_header(s11, "Testing & Quantitative Evaluation Results", "Benchmarked on real-world JS/TS & Python repositories and automated Pytest suite", 11)

    add_image_fit(s11, "fig5_eval_chart.png", 0.55, 1.30, 7.25, 4.05, "Figure 4: Extracted Code/Graph Artifacts and AI-Pattern Detection Scores")

    add_styled_table(
        s11, 7.95, 1.35, 4.80, 2.65,
        ["Repository / Sample", "Files", "LOC", "Time", "AI Score"],
        [
            ["gh-aw-firewall (JS/TS)", "250", "53,634", "0.30s", "49%"],
            ["Claude-BugHunter (Py)", "138", "18,970", "0.21s", "9%"],
            ["ai_helper.py (Synth AI)", "1", "26", "<0.05s", "100%"],
        ],
        [0.42, 0.12, 0.16, 0.14, 0.16],
        font_size=10,
    )

    add_card(
        s11, 7.95, 4.20, 4.80, 2.65,
        "Verification Summary",
        [
            "Pytest Suite: 4/4 automated tests passed in 0.20s (source validation, AST/graph builder, pipeline/RAG/export, AI code audit).",
            "Frontend Build: npx tsc --noEmit & npm run build passed with 0 errors.",
            "Consistent Extraction: Identified 8 execution workflows on both real repositories.",
        ],
        accent=EMERALD,
        body_size=10.5,
    )
    add_card(
        s11, 0.6, 5.70, 7.15, 1.15,
        "AI-Detector Discrimination Check",
        [
            "Synthetic AI sample (ai_helper.py) scored 100% module / 74% symbol vs. human-style order_service.py scoring significantly lower; GitHub Copilot co-author trailers surfaced in gh-aw-firewall.",
        ],
        accent=ROSE,
        title_size=12,
        body_size=10.5,
    )

    # -----------------------------------------------------------------------
    # SLIDE 12: SWOT ANALYSIS (Note #5 Requirement)
    # -----------------------------------------------------------------------
    s12 = blank_slide(prs)
    add_header(s12, "SWOT Analysis", "Strategic engineering evaluation of RepoAtlas", 12)

    add_card(s12, 0.6, 1.35, 5.9, 2.60, "Strengths", [
        "Works 100% offline in Static AST/Graph mode with sub-second parsing (<0.35s for 250 files).",
        "Unifies documentation, workflow tracing, interactive graphs, RAG Q&A, and AI code audit.",
        "Explainable AI detection flags exact lines and concrete stylometric/Git signals.",
    ], accent=EMERALD, body_size=11)

    add_card(s12, 6.83, 1.35, 5.9, 2.60, "Weaknesses", [
        "Out-of-the-box support covers Python, JS, TS, and TSX (Java/Go/C++ require extra grammars).",
        "Shallow --depth 1 clones compress history, causing tip-commit AI trailers to span all files.",
        "Static AST call resolution cannot resolve dynamic runtime dispatch or reflection.",
    ], accent=ROSE, body_size=11)

    add_card(s12, 0.6, 4.20, 5.9, 2.60, "Opportunities", [
        "Full git-blame integration for precise per-line AI co-author attribution.",
        "Hybrid vector embeddings + FTS5 retrieval for conceptual semantic search.",
        "Packaging as a GitHub Action to auto-publish docs and AI audits on every PR.",
    ], accent=INDIGO, body_size=11)

    add_card(s12, 6.83, 4.20, 5.9, 2.60, "Threats", [
        "Rapidly evolving LLM coding styles may weaken static phrase heuristics over time.",
        "Large enterprise monorepos (>1,000 files) require incremental caching to avoid LLM API rate limits.",
        "Risk of users over-interpreting probabilistic AI scores as definitive proof.",
    ], accent=AMBER, body_size=11)

    # -----------------------------------------------------------------------
    # SLIDE 13: PERT CHART & CRITICAL APPRAISAL
    # -----------------------------------------------------------------------
    s13 = blank_slide(prs)
    add_header(s13, "Project Schedule (PERT Chart) & Critical Appraisal", "16-week execution timeline and honest appraisal of system limitations", 13)

    add_image_fit(s13, "fig4_pert_chart.png", 0.6, 1.30, 12.13, 3.60, "Figure 5: 16-Week PERT Chart Across Seven Project Phases")

    add_card(
        s13, 0.6, 5.28, 12.13, 1.62,
        "Critical Appraisal & Observed Limitations",
        [
            "Shallow Clone Attribution Skew: On gh-aw-firewall, --depth 1 placed a Copilot co-author trailer on the single snapshot commit, flagging all 250 files (49% repo score). Fix: unshallow git-blame per line.",
            "Static Analysis Bounds & Probabilistic AI Scores: Dynamic callbacks/reflection are outside static AST scope, and stylometric AI scores serve as review indicators rather than proof of authorship.",
        ],
        accent=AMBER,
        title_size=12.5,
        body_size=10.5,
    )

    # -----------------------------------------------------------------------
    # SLIDE 14: CONCLUSIONS & FUTURE WORK
    # -----------------------------------------------------------------------
    s14 = blank_slide(prs)
    add_header(s14, "Conclusions & Future Work", "Key takeaways and roadmap toward production deployment", 14)

    add_card(
        s14, 0.6, 1.40, 5.9, 3.80,
        "Key Conclusions",
        [
            "Combining deterministic ASTs with NetworkX graphs yields an accurate, hallucination-resistant architectural backbone.",
            "SQLite FTS5 BM25 + hub-module context enables fast, cited Q&A with optional Gemini, OpenAI, or Ollama synthesis.",
            "Multi-signal stylometric & Git metadata auditing brings transparent, line-level AI-code visibility into developer documentation.",
            "Verified end-to-end across 388 real repository files, 4/4 automated Pytest cases, and production Next.js builds.",
        ],
        accent=INDIGO,
        body_size=11.5,
    )
    add_card(
        s14, 6.83, 1.40, 5.9, 3.80,
        "Future Work Roadmap",
        [
            "Per-Line Git Blame Attribution: Inspect full commit diffs to isolate exact AI-assisted line ranges.",
            "Multi-Language Expansion: Add Tree-sitter grammars for Java, Go, Rust, and C/C++.",
            "Hybrid Vector + FTS5 Retrieval: Pair keyword BM25 with local embeddings (sqlite-vec) for semantic Q&A.",
            "CI/CD GitHub Action: Auto-update knowledge bases and flag high-AI-score PR changes automatically.",
        ],
        accent=CYAN,
        body_size=11.5,
    )

    banner = s14.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.6), Inches(5.45), Inches(12.13), Inches(1.40))
    banner.adjustments[0] = 0.08
    banner.fill.solid()
    banner.fill.fore_color.rgb = NAVY
    banner.line.fill.background()
    btf = banner.text_frame
    btf.word_wrap = True
    btf.vertical_anchor = MSO_ANCHOR.MIDDLE
    bp1 = btf.paragraphs[0]
    bp1.alignment = PP_ALIGN.CENTER
    br1 = bp1.add_run()
    br1.text = "Thank You!  Questions & Live Demo"
    br1.font.name = "Calibri"
    br1.font.size = Pt(22)
    br1.font.bold = True
    br1.font.color.rgb = LIGHT_CYAN

    bp2 = btf.add_paragraph()
    bp2.alignment = PP_ALIGN.CENTER
    bp2.space_before = Pt(4)
    br2 = bp2.add_run()
    br2.text = "RepoAtlas  |  Backend: FastAPI + Tree-sitter + NetworkX + SQLite FTS5  |  Frontend: Next.js 14 + Tailwind + Mermaid.js"
    br2.font.name = "Calibri"
    br2.font.size = Pt(11.5)
    br2.font.color.rgb = RGBColor(203, 213, 225)

    prs.save(str(PPT_OUT))
    print(f"Saved presentation ({len(prs.slides)} slides): {PPT_OUT}")


if __name__ == "__main__":
    build_presentation()
