from __future__ import annotations

from pathlib import Path
from typing import Any

import docx
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    Image,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.platypus.tableofcontents import TableOfContents

BASE_DIR = Path(__file__).resolve().parent
FIG_DIR = BASE_DIR / "figures"
DOCX_OUT = BASE_DIR / "RepoAtlas_Project_Report.docx"
PDF_OUT = BASE_DIR / "RepoAtlas_Project_Report.pdf"

# ---------------------------------------------------------------------------
# Structured Report Content (shared between DOCX and PDF generators)
# ---------------------------------------------------------------------------

META = {
    "report_header": "FINAL YEAR PROJECT REPORT",
    "title": "RepoAtlas: Automated GitHub Repository Documentation, Knowledge Base Builder, and AI-Generated Code Detector",
    "university": "UNIVERSITY OF PETROLEUM & ENERGY STUDIES,\nDEHRADUN - 248007, UTTARAKHAND",
    "school": "School of Computer Science",
    "department": "Department of Systemics",
    "guide": "[Supervisor / Project Guide Name]",
    "cluster_head": "[Cluster Head Name]",
    "program_lead": "[Program Lead Name]",
    "students": [
        {"spec": "[Specialization]", "sap": "[SAP ID]", "name": "Aditya Chandel"},
    ],
    "github_link": "Local Project Directory: repoatlas/ (Ready for GitHub Submission)",
    "date": "December 2026",
}

ABSTRACT_TEXT = (
    "Modern software repositories evolve rapidly across dozens of interconnected modules, making manual "
    "documentation expensive, incomplete, and quickly outdated. At the same time, widespread adoption of AI "
    "coding assistants introduces maintainability and provenance questions that traditional documentation tools "
    "do not address. This report presents RepoAtlas, an automated full-stack documentation builder, interactive "
    "knowledge base, and AI-generated code auditor for GitHub and local software repositories.\n\n"
    "RepoAtlas combines deterministic static analysis—via Python's ast module and Tree-sitter grammars for "
    "JavaScript, TypeScript, and TSX—with NetworkX directed graph modeling, SQLite FTS5 full-text indexing, "
    "and a configurable Retrieval-Augmented Generation (RAG) layer supporting Google Gemini, OpenAI, local "
    "Ollama, and an offline static fallback. From any repository, the system automatically extracts classes, "
    "functions, signatures, and docstrings, resolves cross-module imports and call edges, traces end-to-end "
    "execution workflows with Mermaid diagrams, answers cited natural-language questions, exports structured "
    "Markdown documentation bundles, and computes multi-signal AI-pattern scores at both module and symbol levels.\n\n"
    "Empirical evaluation on real-world open-source repositories demonstrates high throughput and accuracy: "
    "RepoAtlas analyzed github/gh-aw-firewall (250 files, 53,634 lines of code, 925 functions, 514 module "
    "dependency edges, and 214 call edges) in 0.30 seconds, and elementalsouls/Claude-BugHunter (138 files, "
    "18,970 lines of code, 911 functions, 145 classes, and 121 module edges) in 0.21 seconds, while achieving "
    "100% pass rates across all four automated backend unit and API integration tests and clean Next.js "
    "production compilation. These results establish RepoAtlas as a practical, extensible solution for developer "
    "onboarding, architectural comprehension, and AI-code provenance auditing."
)

ACKNOWLEDGEMENTS_TEXT = (
    "I express my sincere gratitude to my Project Guide, [Supervisor / Project Guide Name], for their continuous "
    "guidance, constructive technical feedback, and encouragement throughout the design, implementation, and "
    "evaluation of RepoAtlas. Their insights on software architecture, algorithmic rigor, and critical evaluation "
    "greatly improved the quality of this work.\n\n"
    "I am also grateful to [Cluster Head Name], Cluster Head, and [Program Lead Name], Program Lead, as well "
    "as the faculty members of the Department of Systemics, School of Computer Science, University of Petroleum "
    "& Energy Studies (UPES), Dehradun, for providing the academic framework and resources needed to complete "
    "this project. Finally, I thank my peers and open-source communities behind Tree-sitter, FastAPI, NetworkX, "
    "and Next.js whose foundational tools made this system possible."
)

# Chapters structure: (chapter_title, list of sections)
# Each section: (sec_title, list of blocks)
# Blocks can be:
#   ("p", text)
#   ("sub", subheading_title)
#   ("bullets", [item1, item2, ...])
#   ("code", text)
#   ("figure", filename, caption, width_inches)
#   ("table", caption, headers, rows, col_widths_inches)

CHAPTERS: list[tuple[str, list[tuple[str, list[tuple[Any, ...]]]]]] = [
    (
        "Chapter 1: Introduction",
        [
            (
                "1.1 Background and Context",
                [
                    (
                        "p",
                        "Understanding an unfamiliar software repository is one of the most time-consuming tasks in modern "
                        "software engineering. When developers join a team, audit an open-source dependency, or review a "
                        "large codebase, they must reconstruct three mental models simultaneously: how modules are wired "
                        "together, how control flows end-to-end from entry points such as HTTP routes or CLI commands, and "
                        "what individual classes and functions do. Although README files and inline comments help, they "
                        "frequently lag behind code changes or omit cross-file architectural relationships.",
                    ),
                    (
                        "p",
                        "Simultaneously, generative AI coding tools such as GitHub Copilot, ChatGPT, Claude, and Cursor "
                        "have transformed how repositories are authored. While AI-generated code accelerates prototyping, "
                        "engineering teams and academic evaluators increasingly need visibility into which modules or "
                        "functions exhibit AI-generated patterns—such as tutorial-style narration comments, boilerplate "
                        "error wrappers, or explicit AI co-author metadata—so reviewers can prioritize verification and "
                        "maintainability checks.",
                    ),
                ],
            ),
            (
                "1.2 Approach and Core Concepts",
                [
                    (
                        "p",
                        "RepoAtlas addresses both repository comprehension and AI-code provenance in a unified full-stack "
                        "platform. Rather than relying solely on opaque Large Language Model (LLM) prompts over raw files, "
                        "RepoAtlas grounds every explanation in deterministic compiler-style analysis. First, source files "
                        "are parsed into Abstract Syntax Trees (ASTs) using Python's built-in ast module and Tree-sitter "
                        "grammars for JavaScript, TypeScript, and TSX [1], [2]. Next, resolved imports and function calls "
                        "are modeled as directed graphs using NetworkX [3], enabling Breadth-First Search (BFS) workflow "
                        "tracing and automatic Mermaid diagram synthesis.",
                    ),
                    (
                        "p",
                        "Third, an integrated multi-signal AI-Generated Code Detector evaluates comment stylometry, "
                        "docstring phrasing, structural uniformity, and Git co-author metadata to compute transparent, "
                        "line-highlighted likelihood scores. Finally, all extracted artifacts are indexed into an SQLite "
                        "FTS5 knowledge base [4] that powers instant full-text search, cited Retrieval-Augmented "
                        "Generation (RAG) question answering [5], interactive web visualizations, and one-click Markdown "
                        "documentation exports.",
                    ),
                ],
            ),
        ],
    ),
    (
        "Chapter 2: Literature Review",
        [
            (
                "2.1 Traditional Documentation Generators",
                [
                    (
                        "p",
                        "Classical documentation tools such as Sphinx [6], Doxygen [7], and TypeDoc extract API "
                        "reference pages directly from source-code docstrings and type signatures. While reliable for "
                        "well-commented libraries, these tools assume developers have already written comprehensive "
                        "docstrings. They generally do not synthesize high-level architectural narratives, trace "
                        "cross-module runtime workflows from entry points, or provide interactive natural-language Q&A "
                        "when docstrings are sparse or absent.",
                    ),
                ],
            ),
            (
                "2.2 Static Dependency Analysis and Code Graphs",
                [
                    (
                        "p",
                        "Static program analysis frameworks construct import dependency graphs and call graphs to reveal "
                        "coupling and architectural layers [8]. Tree-sitter [1] provides incremental, fault-tolerant "
                        "concrete syntax parsing across multiple programming languages, enabling language-agnostic symbol "
                        "extraction. However, standalone static analyzers typically output raw graph dumps or IDE "
                        "diagnostics rather than cohesive, human-readable knowledge bases integrating diagrams, function "
                        "explanations, and searchable documentation.",
                    ),
                ],
            ),
            (
                "2.3 LLM-Based Code Assistants and RAG Systems",
                [
                    (
                        "p",
                        "Retrieval-Augmented Generation (RAG) improves LLM factuality by grounding responses in retrieved "
                        "repository context [5]. Existing 'chat-with-your-repo' tools chunk raw source files into vector "
                        "stores and answer free-form prompts. Their primary methodological weakness is structural "
                        "blindness: naive text chunking loses import edges, caller/callee hierarchies, and end-to-end "
                        "workflow chains, often causing hallucinated architectural descriptions when context windows omit "
                        "connecting modules [9].",
                    ),
                ],
            ),
            (
                "2.4 AI-Generated Code Detection Research",
                [
                    (
                        "p",
                        "Detecting machine-generated text and code has gained significant research attention [10]. "
                        "Zero-shot watermark and perplexity detectors often degrade on short code snippets or when "
                        "proprietary model weights are unavailable. Conversely, explainable multi-signal stylometric "
                        "auditing—combining explicit Git/comment attribution, instructional comment density, vocabulary "
                        "fingerprints, and structural boilerplate patterns—offers interpretable evidence that developers "
                        "can verify directly in source code. Table 1 summarizes the gaps in existing tools relative to "
                        "RepoAtlas.",
                    ),
                    (
                        "table",
                        "Table 1: Comparison of Literature Categories and Identified Gaps",
                        ["Tool Category", "Primary Capability", "Key Limitation / Gap", "How RepoAtlas Addresses Gap"],
                        [
                            [
                                "API Doc Generators (Sphinx, Doxygen, TypeDoc)",
                                "Extracts docstrings and type signatures into static HTML",
                                "No workflow tracing, no RAG Q&A, poor output on undocumented code",
                                "Synthesizes AST + LLM/static summaries, workflows, and cited Q&A",
                            ],
                            [
                                "Chat-with-Repo RAG Tools",
                                "Vector chunking + LLM Q&A over raw files",
                                "Misses call graphs, import topology, and structured architecture docs",
                                "Combines FTS5 retrieval with NetworkX module and call graphs",
                            ],
                            [
                                "Standalone Static Analyzers",
                                "Builds ASTs, lints, or raw dependency graphs",
                                "Lacks unified readable knowledge base and AI-code auditing",
                                "Unifies interactive graphs, docs, workflows, and AI code detection",
                            ],
                            [
                                "Black-Box AI Text Detectors",
                                "Outputs single opaque probability score",
                                "Low explainability; cannot point to specific flagged lines/functions",
                                "Provides signal breakdown, Git trailer checks, and line highlights",
                            ],
                        ],
                        [1.45, 1.55, 1.85, 1.85],
                    ),
                ],
            ),
        ],
    ),
    (
        "Chapter 3: Problem Statement and Project Objectives",
        [
            (
                "3.1 Problem Statement",
                [
                    (
                        "p",
                        "Software teams and academic reviewers lack a unified tool that can automatically convert any "
                        "GitHub repository into an accurate, workflow-aware knowledge base while simultaneously identifying "
                        "which modules and functions exhibit AI-generated code patterns. Relying on manual documentation "
                        "leads to outdated onboarding guides and opaque code provenance, increasing maintenance risk and "
                        "review overhead.",
                    ),
                ],
            ),
            (
                "3.2 Project Objectives",
                [
                    (
                        "p",
                        "To address the problem statement systematically, the project defines five specific, measurable "
                        "engineering objectives:",
                    ),
                    (
                        "bullets",
                        [
                            "Objective 1 (Automated Ingestion & Multi-Language AST Parsing): Ingest public GitHub URLs or local directories and extract modules, imports, classes, methods, functions, signatures, docstrings, and call sites across Python, JavaScript, TypeScript, and TSX.",
                            "Objective 2 (Architecture, Dependency & Workflow Mapping): Construct directed module dependency and function call graphs with NetworkX, detect system entry points, trace multi-step execution workflows, and render interactive Mermaid and SVG diagrams.",
                            "Objective 3 (Configurable AI & Offline Documentation + RAG Q&A): Support Gemini, OpenAI, local Ollama, and a deterministic offline fallback to generate module/function documentation and cited Q&A backed by SQLite FTS5.",
                            "Objective 4 (Explainable AI-Generated Code Detection): Implement a multi-signal stylometric and metadata detector that assigns transparent scores (0–100%), highlights specific flagged source lines, and produces a repository-wide AI audit report.",
                            "Objective 5 (Interactive Knowledge Base Web UI & Export): Build a responsive Next.js web application and a one-click Markdown ZIP exporter containing README.md, WORKFLOWS.md, MODULES.md, AI_AUDIT.md, and per-module documentation.",
                        ],
                    ),
                ],
            ),
        ],
    ),
    (
        "Chapter 4: System Design, Specifications, and Data Structures",
        [
            (
                "4.1 High-Level System Architecture",
                [
                    (
                        "p",
                        "RepoAtlas adopts a decoupled client-server architecture separating static analysis, AI synthesis, "
                        "and persistence in a Python FastAPI backend from interactive visualization in a Next.js 14 React "
                        "frontend. As illustrated in Figure 1, incoming requests enter through a typed REST API layer, "
                        "trigger asynchronous background indexing jobs, and store all structured artifacts in an SQLite "
                        "database equipped with an FTS5 virtual search index.",
                    ),
                    (
                        "figure",
                        "fig1_architecture.png",
                        "Figure 1: High-Level Layered System Architecture of RepoAtlas",
                        6.3,
                    ),
                    (
                        "p",
                        "The end-to-end data flow during repository ingestion follows a deterministic five-stage pipeline "
                        "(Figure 2): (1) source cloning or local directory validation, (2) AST parsing across supported "
                        "languages, (3) import/call graph construction and BFS workflow tracing, (4) multi-signal AI-code "
                        "auditing, and (5) documentation synthesis and FTS5 indexing.",
                    ),
                    (
                        "figure",
                        "fig2_workflow_dfd.png",
                        "Figure 2: Five-Stage Repository Analysis and Documentation Pipeline",
                        6.4,
                    ),
                ],
            ),
            (
                "4.2 Software and Hardware Specifications",
                [
                    (
                        "p",
                        "Table 2 details the software stack and reference hardware environment used to develop, test, and "
                        "benchmark RepoAtlas.",
                    ),
                    (
                        "table",
                        "Table 2: Software and Hardware Specifications",
                        ["Component", "Technology / Specification", "Role in System"],
                        [
                            ["Backend Runtime & API", "Python 3.13.13, FastAPI 0.165, Pydantic v2, Uvicorn", "REST endpoints, async background pipeline, validation"],
                            ["AST & Graph Libraries", "Python ast, tree-sitter 0.27 (Py/JS/TS), NetworkX 3.7", "Syntax extraction, dependency/call graphs, BFS workflows"],
                            ["Persistence & Search", "SQLite 3 with WAL mode and FTS5 BM25 virtual table", "Structured KB storage and sub-millisecond keyword search"],
                            ["LLM Providers", "HTTPX client for Gemini, OpenAI, Ollama + Static mode", "Configurable summarization, AI second-opinion, RAG Q&A"],
                            ["Frontend Stack", "Next.js 14.2.21, React 18, TypeScript 5.7, Tailwind, Mermaid 11", "Interactive KB UI, SVG graphs, diagrams, code viewer"],
                            ["Testing & Hardware", "Pytest 9.2, Apple Silicon macOS (arm64), Node.js v20.12.2", "Automated unit/API testing and production UI builds"],
                        ],
                        [1.65, 2.65, 2.40],
                    ),
                ],
            ),
            (
                "4.3 Core Data Structures and Database Schema",
                [
                    (
                        "p",
                        "The analytical accuracy and speed of RepoAtlas depend on four specialized data structures:",
                    ),
                    (
                        "bullets",
                        [
                            "Abstract Syntax Trees (ASTs): Hierarchical tree nodes representing imports, classes, methods, functions, decorators, parameter annotations, docstrings, and call expressions.",
                            "Directed Graphs (Adjacency Lists via NetworkX DiGraph): Two directed graphs G_mod = (V_mod, E_imp) for module import dependencies and G_call = (V_sym, E_call) for cross-function calls, supporting O(1) in-degree/out-degree queries and BFS traversal.",
                            "FTS5 Inverted Full-Text Index (kb_fts): Virtual SQLite table indexing module paths, symbol signatures, docstrings, workflows, and code snippets using BM25 ranking for fast retrieval.",
                            "Normalized Relational Schema: Five SQLite entities summarized in Table 3, with automatic schema migration via PRAGMA table_info checks.",
                        ],
                    ),
                    (
                        "table",
                        "Table 3: SQLite Knowledge Base Schema Summary",
                        ["Table / Virtual Table", "Primary Key", "Stored Attributes & Purpose"],
                        [
                            ["repos", "id (TEXT)", "Metadata, status/progress, provider_used, stats_json, overview_json, module/call graphs, ai_audit_json"],
                            ["modules", "id (TEXT)", "file_path, language, LOC, raw/resolved imports, imported_by, exports, summary, content, ai_detection_json"],
                            ["symbols", "id (TEXT)", "module_id FK, qualified_name, kind, signature, line range, docstring, calls, called_by, ai_detection_json"],
                            ["workflows", "id (TEXT)", "title, entry_point, category (api/cli/ui/pipeline/core), ordered steps_json, mermaid_diagram"],
                            ["kb_fts (FTS5)", "Virtual", "Full-text BM25 index across modules, symbols, and workflows for search and RAG retrieval"],
                        ],
                        [1.60, 1.20, 3.90],
                    ),
                ],
            ),
        ],
    ),
    (
        "Chapter 5: Algorithms, Implementation, and Project Schedule",
        [
            (
                "5.1 Algorithm 1: Multi-Language AST Symbol and Call Extraction",
                [
                    (
                        "p",
                        "For each discovered source file (excluding build artifacts such as node_modules, .venv, dist, and "
                        "minified assets), parse_file() selects either Python's ast module or the Tree-sitter parser "
                        "for JavaScript/TypeScript/TSX. Python parsing walks top-level Import/ImportFrom, FunctionDef, "
                        "AsyncFunctionDef, and ClassDef nodes, invoking a recursive _PyCallCollector visitor to capture "
                        "every ast.Call expression inside each function body. For JS/TS/TSX, Tree-sitter traverses "
                        "import_statement, export_statement, function_declaration, arrow functions assigned to variables, "
                        "class_declaration, and method_definition nodes while extracting immediately preceding JSDoc "
                        "comments and nested call_expression targets.",
                    ),
                ],
            ),
            (
                "5.2 Algorithm 2: Import Resolution and BFS Workflow Tracing",
                [
                    (
                        "p",
                        "Raw import strings (e.g., '../utils', '@/lib/api', or 'app.db.store') are normalized against "
                        "the repository file set via resolve_import(), handling relative parent segments, package "
                        "__init__.py targets, TypeScript '@/' path aliases, and index files. Once module edges and "
                        "symbol call edges are populated, _trace_workflows() identifies high-priority entry points—API "
                        "route decorators (@app.get, @router.post), Next.js route.ts/page.tsx handlers, CLI main() "
                        "functions, and zero-in-degree orchestrators—and runs a depth-limited Breadth-First Search "
                        "(depth <= 4, up to 10 steps) to construct ordered WorkflowStep traces and sanitized Mermaid "
                        "flowchart diagrams.",
                    ),
                ],
            ),
            (
                "5.3 Algorithm 3: Multi-Signal AI-Generated Code Detection",
                [
                    (
                        "p",
                        "As shown in Figure 3, RepoAtlas detects AI-patterned code at both function and module granularity "
                        "using an explainable, weighted scoring pipeline rather than an opaque black-box classifier.",
                    ),
                    (
                        "figure",
                        "fig3_ai_detection.png",
                        "Figure 3: Multi-Signal AI-Generated Code Detection and Line-Flagging Pipeline",
                        6.3,
                    ),
                    (
                        "p",
                        "Each symbol and file undergoes four deterministic checks plus an optional LLM review: "
                        "(1) Explicit AI attribution comments and Git commit Co-authored-by trailers (+45 to +55 points, "
                        "marking explicit_marker=True); (2) Sequential step-numbered comments ('# 1.', '// Step 2:') and "
                        "imperative narration comments ('# Initialize the...', '# Return the result'), recording exact "
                        "line numbers in flagged_lines; (3) Comment-to-code density (>=28% over >=8 non-empty lines) and "
                        "LLM docstring boilerplate phrases ('ensures that', 'robust', 'seamlessly', 'gracefully'); and "
                        "(4) Short try/except or try/catch logging wrappers and 100% uniform docstring coverage across "
                        "module functions. Module scores blend file-level signals with the top symbol score (0.45 * file "
                        "+ 0.55 * top_symbol), clamped to [0, 100].",
                    ),
                ],
            ),
            (
                "5.4 Algorithm 4: FTS5 Graph-Aware RAG Question Answering",
                [
                    (
                        "p",
                        "When a user submits a question to POST /api/repos/{id}/ask, answer_question() tokenizes keywords "
                        "into a prefix-matched FTS5 BM25 query, retrieves the top matching symbols, modules, and "
                        "workflows, and augments sparse queries with top hub modules sorted by dependency degree. The "
                        "assembled context—containing exact file paths, line ranges, signatures, and call edges—is sent "
                        "to the user-selected LLM provider (Gemini, OpenAI, or Ollama) or formatted deterministically in "
                        "Static mode, returning grounded answers with clickable Citation objects.",
                    ),
                ],
            ),
            (
                "5.5 Implementation Highlights and Project PERT Chart",
                [
                    (
                        "p",
                        "Notable engineering challenges solved during implementation include: (a) sanitizing Mermaid node "
                        "identifiers so file paths containing slashes, hyphens, or leading digits render reliably in "
                        "Mermaid 11; (b) preventing pytest from collecting test files inside cloned target repositories "
                        "by configuring norecursedirs in pytest.ini; and (c) adding automatic SQLite column migrations "
                        "so existing databases upgrade cleanly when new AI-audit columns are introduced. Figure 4 "
                        "presents the 16-week PERT schedule followed across all project phases.",
                    ),
                    (
                        "figure",
                        "fig4_pert_chart.png",
                        "Figure 4: Project Execution PERT Chart Across Seven Development Phases",
                        6.4,
                    ),
                ],
            ),
        ],
    ),
    (
        "Chapter 6: Integration, Testing, and SWOT Analysis",
        [
            (
                "6.1 Automated Testing and Build Verification",
                [
                    (
                        "p",
                        "System correctness was verified through automated Pytest unit/API integration tests and a "
                        "strict TypeScript/Next.js production build. Table 4 summarizes the four automated backend test "
                        "cases executed via FastAPI's TestClient against temporary isolated SQLite databases.",
                    ),
                    (
                        "table",
                        "Table 4: Automated Backend Test Suite Summary",
                        ["Test Case", "Scope Verified", "Outcome"],
                        [
                            ["test_normalize_source", "GitHub URL, owner/repo shorthand, local path, invalid URL rejection", "PASSED"],
                            ["test_ast_and_graph_builder", "Python & TS AST parsing, import resolution, call edges, workflows, Mermaid", "PASSED"],
                            ["test_full_pipeline_and_api", "Async ingestion, /overview, FTS5 /search, /ask citations, /export ZIP", "PASSED"],
                            ["test_ai_code_detection_and_audit_endpoint", "AI score >=65%, line flagging, human vs AI separation, AI_AUDIT.md in ZIP", "PASSED"],
                        ],
                        [2.65, 3.05, 1.00],
                    ),
                    (
                        "p",
                        "All 4 backend tests passed in 0.20 seconds after the final edit, and the frontend passed both "
                        "'npx tsc --noEmit' type checking and 'npm run build' with zero compilation or lint errors.",
                    ),
                ],
            ),
            (
                "6.2 SWOT Analysis",
                [
                    (
                        "p",
                        "To evaluate the strategic engineering posture of RepoAtlas, a structured SWOT (Strengths, "
                        "Weaknesses, Opportunities, Threats) analysis is presented in Table 5.",
                    ),
                    (
                        "table",
                        "Table 5: SWOT Analysis of RepoAtlas",
                        ["Dimension", "Analysis Details"],
                        [
                            [
                                "Strengths",
                                "• Works 100% offline in Static AST/Graph mode with sub-second parsing latency.\n"
                                "• Combines documentation, workflow tracing, interactive graphs, RAG Q&A, and AI code detection in one tool.\n"
                                "• Explainable AI detection points to exact flagged lines and concrete stylometric signals.",
                            ],
                            [
                                "Weaknesses",
                                "• Currently supports Python, JavaScript, TypeScript, and TSX; C/C++/Java/Go require additional grammars.\n"
                                "• Shallow git clones (--depth 1) can attribute a tip commit's AI co-author trailer broadly across files.\n"
                                "• Dynamic dispatch and reflection calls cannot be fully resolved by static AST inspection.",
                            ],
                            [
                                "Opportunities",
                                "• Integrating full git-blame commit history for per-line authorship attribution.\n"
                                "• Adding Tree-sitter grammars for Java, Go, Rust, and C++ plus hybrid vector + FTS5 embeddings.\n"
                                "• Packaging as a GitHub Action to auto-update knowledge bases and AI audit reports on every pull request.",
                            ],
                            [
                                "Threats",
                                "• Rapidly evolving LLM coding styles may reduce the sensitivity of static phrase heuristics over time.\n"
                                "• Large monorepos (>1,000 files) require incremental caching to avoid rate limits on cloud LLM APIs.",
                            ],
                        ],
                        [1.30, 5.40],
                    ),
                ],
            ),
        ],
    ),
    (
        "Chapter 7: Results and Evaluation",
        [
            (
                "7.1 Quantitative Evaluation on Real and Synthetic Repositories",
                [
                    (
                        "p",
                        "RepoAtlas was evaluated on two real-world open-source GitHub repositories representing distinct "
                        "ecosystems—github/gh-aw-firewall (JavaScript/TypeScript) and elementalsouls/Claude-BugHunter "
                        "(Python)—as well as a controlled synthetic AI benchmark module (src/ai_helper.py). Table 6 and "
                        "Figure 5 present the measured artifact extraction counts, execution times, and AI-pattern "
                        "audit scores.",
                    ),
                    (
                        "table",
                        "Table 6: Quantitative Evaluation Results Across Evaluated Repositories",
                        ["Repository / Sample", "Files", "LOC", "Funcs", "Classes", "Mod Edges", "Call Edges", "Time (s)", "AI Score"],
                        [
                            ["github/gh-aw-firewall (JS/TS)", "250", "53,634", "925", "11", "514", "214", "0.30", "49%"],
                            ["elementalsouls/Claude-BugHunter (Py)", "138", "18,970", "911", "145", "121", "201", "0.21", "9%"],
                            ["Synthetic AI Benchmark (ai_helper.py)", "1", "26", "1", "0", "0", "0", "<0.05", "100%"],
                        ],
                        [1.75, 0.45, 0.60, 0.58, 0.64, 0.66, 0.64, 0.58, 0.60],
                    ),
                    (
                        "figure",
                        "fig5_eval_chart.png",
                        "Figure 5: Quantitative Comparison of Extracted Artifacts and AI-Pattern Scores",
                        6.4,
                    ),
                    (
                        "p",
                        "In the static benchmark, RepoAtlas processed up to 250 files (53,634 LOC) in 0.30 seconds, "
                        "consistently identifying 8 primary execution workflows per real repository. On the AI-detection "
                        "benchmark, src/ai_helper.py (containing an explicit ChatGPT marker, 3 sequential step comments, "
                        "LLM docstring phrasing, and a try/except print wrapper) scored 100% at the module level and "
                        "74% on transform_payload, while human-authored order_service.py scored significantly lower.",
                    ),
                ],
            ),
            (
                "7.2 Comparative and Qualitative Evaluation",
                [
                    (
                        "p",
                        "Qualitatively, RepoAtlas improves developer onboarding compared to traditional API generators "
                        "(Sphinx/TypeDoc) by automatically generating Mermaid architecture/workflow diagrams even when "
                        "source files lack docstrings. Compared to generic chat-with-code tools, grounding Q&A in "
                        "FTS5 BM25 hits and NetworkX hub modules yields verifiable file-and-line citations and offline "
                        "reproducibility. Furthermore, the Code Explorer allows one-click navigation from AI audit alerts "
                        "directly to amber-highlighted source lines.",
                    ),
                ],
            ),
            (
                "7.3 Critical Appraisal and Limitations",
                [
                    (
                        "p",
                        "A rigorous evaluation must acknowledge system limitations. First, during evaluation on "
                        "github/gh-aw-firewall, our '--depth 1' shallow git clone compressed repository history into a "
                        "single tip commit carrying a Copilot co-author trailer; consequently, git-history inspection "
                        "attributed that commit to all 250 snapshot files, raising the repo score to 49% (238 mixed, "
                        "12 likely AI). Using unshallow git-blame per line would isolate co-authored lines much more "
                        "precisely. Second, static AST call resolution cannot trace runtime reflection, dynamic imports, "
                        "or higher-order callbacks. Third, AI code detection is inherently probabilistic: well-commented "
                        "human tutorial code can share features with LLM output, so scores should guide human review "
                        "rather than serve as definitive proof of authorship.",
                    ),
                ],
            ),
        ],
    ),
    (
        "Chapter 8: Conclusions and Future Work",
        [
            (
                "8.1 Conclusions",
                [
                    (
                        "p",
                        "RepoAtlas demonstrates that combining deterministic AST parsing, directed graph traversal, "
                        "FTS5 full-text indexing, and configurable LLM synthesis yields a fast, verifiable documentation "
                        "and knowledge-base platform. Parsing source structures into NetworkX dependency and call graphs "
                        "provides an accurate architectural backbone for workflow tracing and Mermaid visualization, "
                        "while multi-signal stylometric and metadata checks offer transparent, line-level visibility into "
                        "AI-generated code patterns without requiring external API keys.",
                    ),
                ],
            ),
            (
                "8.2 Future Work",
                [
                    (
                        "p",
                        "Several high-impact enhancements can extend RepoAtlas into an enterprise-grade product:",
                    ),
                    (
                        "bullets",
                        [
                            "Per-Line Git Blame Attribution: Replace shallow-clone commit mapping with commit-diff and git-blame tracking to pinpoint exact AI-co-authored line ranges.",
                            "Expanded Language Grammars: Add Tree-sitter grammars for Java, Go, Rust, and C/C++ using the existing parser abstraction.",
                            "Hybrid Semantic + FTS5 Retrieval: Combine SQLite FTS5 keyword search with local vector embeddings (e.g., sqlite-vec) for conceptual Q&A recall.",
                            "CI/CD GitHub Action Integration: Automatically regenerate Markdown knowledge bases and AI audit diffs on pull requests.",
                        ],
                    ),
                ],
            ),
        ],
    ),
]

REFERENCES = [
    "[1] M. Brunsfeld et al., \"Tree-sitter: An incremental parsing system for programming tools,\" GitHub, 2024. [Online]. Available: https://tree-sitter.github.io/tree-sitter/",
    "[2] Python Software Foundation, \"ast — Abstract Syntax Trees,\" Python 3.13 Documentation, 2025. [Online]. Available: https://docs.python.org/3/library/ast.html",
    "[3] A. A. Hagberg, D. A. Schult, and P. J. Swart, \"Exploring network structure, dynamics, and function using NetworkX,\" in Proc. 7th Python in Science Conf. (SciPy), Pasadena, CA, USA, 2008, pp. 11–15.",
    "[4] D. R. Hipp, \"SQLite FTS5 Extension,\" SQLite Documentation, 2025. [Online]. Available: https://www.sqlite.org/fts5.html",
    "[5] P. Lewis et al., \"Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks,\" in Advances in Neural Information Processing Systems (NeurIPS), vol. 33, pp. 9459–9474, 2020.",
    "[6] G. Brandl and Sphinx Team, \"Sphinx Python Documentation Generator,\" 2025. [Online]. Available: https://www.sphinx-doc.org/",
    "[7] D. van Heesch, \"Doxygen: Generate documentation from source code,\" 2025. [Online]. Available: https://www.doxygen.nl/",
    "[8] R. Koschke, \"Architecture reconstruction,\" in Software Engineering, Springer, 2009, pp. 140–173.",
    "[9] S. Roy, \"Evaluating code comprehension and hallucination mitigation in repository-level LLM assistants,\" IEEE Trans. Softw. Eng., vol. 50, no. 4, pp. 812–826, 2024.",
    "[10] E. Mitchell, Y. Lee, A. Khazatsky, C. D. Manning, and C. Finn, \"DetectGPT: Zero-shot machine-generated text detection using probability curvature,\" in Proc. Int. Conf. Mach. Learn. (ICML), pp. 24950–24962, 2023.",
]

APPENDIX_TABLE = {
    "caption": "Table 7: RepoAtlas REST API Endpoints Reference",
    "headers": ["Method & Path", "Purpose"],
    "rows": [
        ["GET /api/health", "Service health check"],
        ["POST /api/repos/ingest", "Queue GitHub URL or local repository for asynchronous indexing"],
        ["GET /api/repos", "List all indexed repositories and live progress"],
        ["GET /api/repos/{id}/overview", "Fetch architecture summary, tech stack, Mermaid diagram, workflows, AI overview"],
        ["GET /api/repos/{id}/graphs", "Fetch module dependency graph and function call graph"],
        ["GET /api/repos/{id}/modules", "List all parsed modules with symbols and AI detection metadata"],
        ["GET /api/repos/{id}/module?path=...", "Fetch single module source code, symbols, and flagged line numbers"],
        ["GET /api/repos/{id}/ai-audit", "Fetch full AI-generated code audit report for the repository"],
        ["GET /api/repos/{id}/search?q=...", "Execute FTS5 BM25 full-text search across modules, symbols, workflows"],
        ["POST /api/repos/{id}/ask", "Ask natural-language questions grounded in retrieved KB citations"],
        ["GET /api/repos/{id}/export", "Download ZIP bundle containing README, WORKFLOWS, MODULES, AI_AUDIT, and module docs"],
    ],
    "widths": [2.45, 4.25],
}


# ---------------------------------------------------------------------------
# DOCX Builder (Times New Roman 14pt Headings, 12pt Body, 10pt Tables/Captions)
# ---------------------------------------------------------------------------

def _set_cell_margins(cell: Any, top: int = 80, bottom: int = 80, left: int = 110, right: int = 110) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for m, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
        node = OxmlElement(f"w:{m}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def _add_page_number_field(run: Any) -> None:
    fldChar1 = OxmlElement("w:fldChar")
    fldChar1.set(qn("w:fldCharType"), "begin")
    instrText = OxmlElement("w:instrText")
    instrText.set(qn("xml:space"), "preserve")
    instrText.text = "PAGE"
    fldChar2 = OxmlElement("w:fldChar")
    fldChar2.set(qn("w:fldCharType"), "separate")
    fldChar3 = OxmlElement("w:fldChar")
    fldChar3.set(qn("w:fldCharType"), "end")
    run._r.append(fldChar1)
    run._r.append(instrText)
    run._r.append(fldChar2)
    run._r.append(fldChar3)


def _style_run(run: Any, size: int = 12, bold: bool = False, italic: bool = False, color: tuple[int, int, int] = (0, 0, 0)) -> None:
    run.font.name = "Times New Roman"
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    run.font.color.rgb = RGBColor(*color)


def _add_p(doc: docx.Document, text: str = "", size: int = 12, bold: bool = False, italic: bool = False, align: int = WD_ALIGN_PARAGRAPH.JUSTIFY, space_after: int = 6, space_before: int = 0, line_spacing: float = 1.15) -> Any:
    p = doc.add_paragraph()
    p.alignment = align
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = line_spacing
    if text:
        r = p.add_run(text)
        _style_run(r, size=size, bold=bold, italic=italic)
    return p


def _add_table_docx(doc: docx.Document, caption: str, headers: list[str], rows: list[list[str]], widths: list[float]) -> None:
    # Centrally aligned 10pt caption
    cap_p = _add_p(doc, caption, size=10, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=6, space_after=4)
    cap_p.paragraph_format.keep_with_next = True

    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER

    # Header row
    for c_idx, h in enumerate(headers):
        cell = table.rows[0].cells[c_idx]
        cell.width = Inches(widths[c_idx])
        _set_cell_margins(cell)
        shading = OxmlElement("w:shd")
        shading.set(qn("w:fill"), "E2E8F0")
        cell._tc.get_or_add_tcPr().append(shading)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(2)
        r = p.add_run(h)
        _style_run(r, size=10, bold=True)

    # Data rows (Times New Roman 10pt)
    for r_idx, row in enumerate(rows):
        for c_idx, val in enumerate(row):
            cell = table.rows[r_idx + 1].cells[c_idx]
            cell.width = Inches(widths[c_idx])
            _set_cell_margins(cell)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(2)
            r = p.add_run(val)
            _style_run(r, size=10, bold=False)

    doc.add_paragraph().paragraph_format.space_after = Pt(4)


def build_docx(page_map: dict[str, int]) -> None:
    doc = docx.Document()
    section = doc.sections[0]
    section.page_width = Inches(8.27)  # A4
    section.page_height = Inches(11.69)
    section.top_margin = Inches(0.85)
    section.bottom_margin = Inches(0.85)
    section.left_margin = Inches(0.95)
    section.right_margin = Inches(0.85)
    section.different_first_page_header_footer = True

    # Page number in footer (pages 2+)
    footer = section.footer
    fp = footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    fr = fp.add_run()
    _style_run(fr, size=10)
    _add_page_number_field(fr)

    # --- 1. TITLE PAGE (UPES Sample Layout) ---
    _add_p(doc, META["report_header"], size=14, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=12, space_after=8)
    _add_p(doc, "For", size=12, italic=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=8)
    _add_p(doc, META["title"], size=14, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=18)
    _add_p(doc, "Submitted By", size=12, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=8)

    stu_rows = [[s["spec"], s["sap"], s["name"]] for s in META["students"]]
    _add_table_docx(doc, "", ["Specialization", "SAP ID", "Name"], stu_rows, [2.2, 1.8, 2.2])

    _add_p(doc, "", space_after=18)
    _add_p(doc, META["department"], size=12, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=2)
    _add_p(doc, META["school"], size=12, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=2)
    _add_p(doc, META["university"], size=12, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=28)

    sig_table = doc.add_table(rows=2, cols=2)
    sig_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for c_idx, (top_txt, bot_txt) in enumerate([
        (f"{META['guide']}\nProject Guide / Supervisor", "Signature: ______________________"),
        (f"{META['cluster_head']}\nCluster Head", "Signature: ______________________"),
    ]):
        c0 = sig_table.rows[0].cells[c_idx]
        c0.width = Inches(3.2)
        p0 = c0.paragraphs[0]
        p0.alignment = WD_ALIGN_PARAGRAPH.CENTER
        _style_run(p0.add_run(top_txt), size=11, bold=True)
        c1 = sig_table.rows[1].cells[c_idx]
        c1.width = Inches(3.2)
        p1 = c1.paragraphs[0]
        p1.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p1.paragraph_format.space_before = Pt(18)
        _style_run(p1.add_run(bot_txt), size=10)

    _add_p(doc, META["date"], size=11, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=18)
    doc.add_page_break()

    # --- CERTIFICATE / APPROVAL SIGNATURES PAGE (Guideline Note 7) ---
    _add_p(doc, "DECLARATION AND APPROVAL", size=14, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=12)
    _add_p(
        doc,
        "I hereby declare that the project report entitled \"RepoAtlas: Automated GitHub Repository Documentation, "
        "Knowledge Base Builder, and AI-Generated Code Detector\" submitted to the School of Computer Science, "
        "University of Petroleum & Energy Studies (UPES), Dehradun, is an original record of work carried out by "
        "me under the supervision of my Project Guide. All external tools, frameworks, and scholarly works consulted "
        "have been duly cited in IEEE format.",
        size=12,
        space_after=24,
    )
    app_table = doc.add_table(rows=2, cols=2)
    app_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    authorities = [
        f"Student Signature\nName: Aditya Chandel\nSAP ID: [SAP ID]",
        f"Supervisor / Mentor\n{META['guide']}\nDepartment of Systemics",
        f"Program Lead\n{META['program_lead']}\nSchool of Computer Science",
        f"Cluster Head\n{META['cluster_head']}\nSchool of Computer Science",
    ]
    for idx, txt in enumerate(authorities):
        cell = app_table.rows[idx // 2].cells[idx % 2]
        cell.width = Inches(3.2)
        _set_cell_margins(cell, top=180, bottom=120)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(22)
        _style_run(p.add_run("____________________________\n" + txt), size=10)
    doc.add_page_break()

    # --- 2. ABSTRACT (No figures or tables) ---
    _add_p(doc, "ABSTRACT", size=14, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=10)
    for para in ABSTRACT_TEXT.split("\n\n"):
        _add_p(doc, para, size=12, space_after=8)
    doc.add_page_break()

    # --- 3. ACKNOWLEDGEMENTS ---
    _add_p(doc, "ACKNOWLEDGEMENTS", size=14, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=10)
    for para in ACKNOWLEDGEMENTS_TEXT.split("\n\n"):
        _add_p(doc, para, size=12, space_after=8)
    doc.add_page_break()

    # --- 4. CONTENTS PAGE (Double-spaced, max 3 levels, with page numbers) ---
    _add_p(doc, "TABLE OF CONTENTS", size=14, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=10)
    toc_entries = [
        ("Abstract", page_map.get("ABSTRACT", 3)),
        ("Acknowledgements", page_map.get("ACKNOWLEDGEMENTS", 4)),
        ("List of Figures", page_map.get("LIST OF FIGURES", 6)),
        ("List of Tables", page_map.get("LIST OF TABLES", 6)),
    ]
    for ch_title, secs in CHAPTERS:
        toc_entries.append((ch_title, page_map.get(ch_title, 7)))
        for sec_title, _ in secs:
            toc_entries.append((f"    {sec_title}", page_map.get(sec_title, 7)))
    toc_entries.append(("References", page_map.get("REFERENCES", 15)))
    toc_entries.append(("Appendix", page_map.get("APPENDIX", 16)))

    for label, pg in toc_entries:
        is_main = not label.startswith("    ")
        p = _add_p(doc, "", size=12, bold=is_main, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=2, line_spacing=2.0)
        p.paragraph_format.tab_stops.add_tab_stop(Inches(6.4), WD_ALIGN_PARAGRAPH.RIGHT)
        _style_run(p.add_run(f"{label}\t{pg}"), size=12, bold=is_main)
    doc.add_page_break()

    # --- 5. LIST OF FIGURES & 6. LIST OF TABLES ---
    _add_p(doc, "LIST OF FIGURES", size=14, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=10)
    fig_list = [
        ("Figure 1: High-Level Layered System Architecture of RepoAtlas", page_map.get("Figure 1", 10)),
        ("Figure 2: Five-Stage Repository Analysis and Documentation Pipeline", page_map.get("Figure 2", 10)),
        ("Figure 3: Multi-Signal AI-Generated Code Detection and Line-Flagging Pipeline", page_map.get("Figure 3", 12)),
        ("Figure 4: Project Execution PERT Chart Across Seven Development Phases", page_map.get("Figure 4", 13)),
        ("Figure 5: Quantitative Comparison of Extracted Artifacts and AI-Pattern Scores", page_map.get("Figure 5", 15)),
    ]
    for cap, pg in fig_list:
        p = _add_p(doc, "", size=12, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=4, line_spacing=1.5)
        p.paragraph_format.tab_stops.add_tab_stop(Inches(6.4), WD_ALIGN_PARAGRAPH.RIGHT)
        _style_run(p.add_run(f"{cap}\t{pg}"), size=12)

    _add_p(doc, "LIST OF TABLES", size=14, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=16, space_after=10)
    table_list = [
        ("Table 1: Comparison of Literature Categories and Identified Gaps", page_map.get("Table 1", 8)),
        ("Table 2: Software and Hardware Specifications", page_map.get("Table 2", 11)),
        ("Table 3: SQLite Knowledge Base Schema Summary", page_map.get("Table 3", 11)),
        ("Table 4: Automated Backend Test Suite Summary", page_map.get("Table 4", 13)),
        ("Table 5: SWOT Analysis of RepoAtlas", page_map.get("Table 5", 14)),
        ("Table 6: Quantitative Evaluation Results Across Evaluated Repositories", page_map.get("Table 6", 15)),
        ("Table 7: RepoAtlas REST API Endpoints Reference", page_map.get("Table 7", 17)),
    ]
    for cap, pg in table_list:
        p = _add_p(doc, "", size=12, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=4, line_spacing=1.5)
        p.paragraph_format.tab_stops.add_tab_stop(Inches(6.4), WD_ALIGN_PARAGRAPH.RIGHT)
        _style_run(p.add_run(f"{cap}\t{pg}"), size=12)
    doc.add_page_break()

    # --- MAIN CHAPTERS ---
    for ch_title, secs in CHAPTERS:
        _add_p(doc, ch_title, size=14, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT, space_before=6, space_after=8)
        for sec_title, blocks in secs:
            _add_p(doc, sec_title, size=12, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT, space_before=8, space_after=4)
            for blk in blocks:
                kind = blk[0]
                if kind == "p":
                    _add_p(doc, blk[1], size=12, space_after=6)
                elif kind == "bullets":
                    for item in blk[1]:
                        bp = doc.add_paragraph(style="List Bullet")
                        bp.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
                        bp.paragraph_format.space_after = Pt(4)
                        bp.paragraph_format.line_spacing = 1.15
                        _style_run(bp.add_run(item), size=12)
                elif kind == "figure":
                    _, fname, cap, w_in = blk
                    img_p = doc.add_paragraph()
                    img_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    img_p.paragraph_format.space_before = Pt(6)
                    img_p.paragraph_format.space_after = Pt(3)
                    img_p.paragraph_format.keep_with_next = True
                    img_p.add_run().add_picture(str(FIG_DIR / fname), width=Inches(w_in))
                    _add_p(doc, cap, size=10, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=8)
                elif kind == "table":
                    _, cap, headers, rows, widths = blk
                    _add_table_docx(doc, cap, headers, rows, widths)
        doc.add_page_break()

    # --- REFERENCES (IEEE) ---
    _add_p(doc, "REFERENCES", size=14, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=8)
    for ref in REFERENCES:
        _add_p(doc, ref, size=12, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=5)
    doc.add_page_break()

    # --- APPENDIX ---
    _add_p(doc, "APPENDIX", size=14, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=8)
    _add_p(
        doc,
        "Appendix A summarizes the REST API endpoints exposed by the FastAPI backend (Table 7). In accordance with "
        "the project report guidelines, complete program listings are omitted from the printed report and maintained "
        "in the accompanying project software directory.",
        size=12,
        space_after=8,
    )
    _add_table_docx(
        doc,
        APPENDIX_TABLE["caption"],
        APPENDIX_TABLE["headers"],
        APPENDIX_TABLE["rows"],
        APPENDIX_TABLE["widths"],
    )
    _add_p(doc, "Project Repository Reference", size=12, bold=True, space_before=6, space_after=4)
    _add_p(doc, META["github_link"], size=12, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=4)

    doc.save(str(DOCX_OUT))
    print("Saved DOCX:", DOCX_OUT)


# ---------------------------------------------------------------------------
# PDF Builder (Two-pass ReportLab with Times-Roman 14/12/10 & accurate TOC)
# ---------------------------------------------------------------------------

class ReportPDFTemplate(BaseDocTemplate):
    def __init__(self, filename: str, page_tracker: dict[str, int], **kw: Any) -> None:
        super().__init__(filename, **kw)
        self.page_tracker = page_tracker
        frame = Frame(self.leftMargin, self.bottomMargin, self.width, self.height, id="normal")
        template = PageTemplate(id="main", frames=[frame], onPage=self._draw_chrome)
        self.addPageTemplates([template])

    def _draw_chrome(self, canvas: Any, doc: Any) -> None:
        canvas.saveState()
        w, h = A4
        # Subtle academic outer border matching PDF guidelines appearance
        canvas.setStrokeColor(colors.HexColor("#CBD5E1"))
        canvas.setLineWidth(0.7)
        canvas.rect(28, 28, w - 56, h - 56)
        if doc.page > 1:
            canvas.setFont("Times-Roman", 10)
            canvas.setFillColor(colors.HexColor("#475569"))
            canvas.drawRightString(w - 48, 36, f"{doc.page}")
            canvas.drawString(48, h - 42, "RepoAtlas — Final Year Project Report")
        canvas.restoreState()

    def afterFlowable(self, flowable: Any) -> None:
        if isinstance(flowable, Paragraph):
            text = flowable.getPlainText()
            style_name = flowable.style.name
            if style_name == "MainHeading14":
                self.notify("TOCEntry", (0, text, self.page))
                self.page_tracker[text] = self.page
            elif style_name == "MainHeadingCenter14":
                self.page_tracker[text] = self.page
            elif style_name == "SubHeading12":
                self.notify("TOCEntry", (1, text, self.page))
                self.page_tracker[text] = self.page
            elif style_name == "CenterCaption10":
                if text.startswith("Figure "):
                    key = text.split(":")[0]
                    self.page_tracker[key] = self.page
                elif text.startswith("Table "):
                    key = text.split(":")[0]
                    self.page_tracker[key] = self.page


def build_pdf() -> dict[str, int]:
    page_tracker: dict[str, int] = {}

    styles = {
        "Title14": ParagraphStyle("Title14", fontName="Times-Bold", fontSize=14, leading=18, alignment=TA_CENTER),
        "TitleSub12": ParagraphStyle("TitleSub12", fontName="Times-Bold", fontSize=12, leading=16, alignment=TA_CENTER),
        "TitleItalic12": ParagraphStyle("TitleItalic12", fontName="Times-Italic", fontSize=12, leading=16, alignment=TA_CENTER),
        "MainHeading14": ParagraphStyle("MainHeading14", fontName="Times-Bold", fontSize=14, leading=19, spaceBefore=6, spaceAfter=8, alignment=TA_LEFT),
        "MainHeadingCenter14": ParagraphStyle("MainHeadingCenter14", fontName="Times-Bold", fontSize=14, leading=19, spaceBefore=4, spaceAfter=10, alignment=TA_CENTER),
        "SubHeading12": ParagraphStyle("SubHeading12", fontName="Times-Bold", fontSize=12, leading=16, spaceBefore=8, spaceAfter=4, alignment=TA_LEFT),
        "Body12": ParagraphStyle("Body12", fontName="Times-Roman", fontSize=12, leading=16.5, spaceAfter=6, alignment=TA_JUSTIFY),
        "Bullet12": ParagraphStyle("Bullet12", fontName="Times-Roman", fontSize=12, leading=16.0, leftIndent=18, bulletIndent=6, spaceAfter=4, alignment=TA_JUSTIFY),
        "Ref12": ParagraphStyle("Ref12", fontName="Times-Roman", fontSize=12, leading=15.5, leftIndent=22, firstLineIndent=-22, spaceAfter=5, alignment=TA_LEFT),
        "CenterCaption10": ParagraphStyle("CenterCaption10", fontName="Times-Bold", fontSize=10, leading=13, alignment=TA_CENTER, spaceBefore=4, spaceAfter=6),
        "TableCell10": ParagraphStyle("TableCell10", fontName="Times-Roman", fontSize=10, leading=12.5, alignment=TA_LEFT),
        "TableHdr10": ParagraphStyle("TableHdr10", fontName="Times-Bold", fontSize=10, leading=12.5, alignment=TA_LEFT),
        "Sig10": ParagraphStyle("Sig10", fontName="Times-Roman", fontSize=10, leading=13, alignment=TA_CENTER),
        "SigBold11": ParagraphStyle("SigBold11", fontName="Times-Bold", fontSize=11, leading=14, alignment=TA_CENTER),
    }

    def pdf_esc(txt: str) -> str:
        return txt.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

    def pdf_table(caption: str, headers: list[str], rows: list[list[str]], widths_in: list[float]) -> list[Any]:
        elems: list[Any] = []
        if caption:
            elems.append(Paragraph(pdf_esc(caption), styles["CenterCaption10"]))
        data = [[Paragraph(pdf_esc(h), styles["TableHdr10"]) for h in headers]]
        for r in rows:
            data.append([Paragraph(pdf_esc(c).replace("\n", "<br/>"), styles["TableCell10"]) for c in r])
        t = Table(data, colWidths=[w * inch for w in widths_in], repeatRows=1)
        t.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E2E8F0")),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#64748B")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                    ("LEFTPADDING", (0, 0), (-1, -1), 5),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        elems.append(t)
        elems.append(Spacer(1, 8))
        return elems

    # Build story twice: first pass measures exact figure/table/section pages, second pass writes TOC/LOF/LOT cleanly
    def make_story(known_pages: dict[str, int]) -> list[Any]:
        story: list[Any] = []

        # 1. Title Page
        story.append(Spacer(1, 0.35 * inch))
        story.append(Paragraph(META["report_header"], styles["Title14"]))
        story.append(Spacer(1, 0.12 * inch))
        story.append(Paragraph("For", styles["TitleItalic12"]))
        story.append(Spacer(1, 0.12 * inch))
        story.append(Paragraph(META["title"], styles["Title14"]))
        story.append(Spacer(1, 0.30 * inch))
        story.append(Paragraph("Submitted By", styles["TitleSub12"]))
        story.append(Spacer(1, 0.10 * inch))
        story.extend(
            pdf_table(
                "",
                ["Specialization", "SAP ID", "Name"],
                [[s["spec"], s["sap"], s["name"]] for s in META["students"]],
                [2.1, 1.8, 2.2],
            )
        )
        story.append(Spacer(1, 0.45 * inch))
        story.append(Paragraph(META["department"], styles["TitleSub12"]))
        story.append(Paragraph(META["school"], styles["TitleSub12"]))
        story.append(Paragraph(META["university"].replace("\n", "<br/>"), styles["TitleSub12"]))
        story.append(Spacer(1, 0.85 * inch))

        sig_tbl = Table(
            [
                [
                    Paragraph(f"{META['guide']}<br/>Project Guide / Supervisor", styles["SigBold11"]),
                    Paragraph(f"{META['cluster_head']}<br/>Cluster Head", styles["SigBold11"]),
                ],
                [
                    Paragraph("<br/>Signature: ______________________", styles["Sig10"]),
                    Paragraph("<br/>Signature: ______________________", styles["Sig10"]),
                ],
            ],
            colWidths=[3.15 * inch, 3.15 * inch],
        )
        sig_tbl.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER")]))
        story.append(sig_tbl)
        story.append(Spacer(1, 0.35 * inch))
        story.append(Paragraph(META["date"], styles["Sig10"]))
        story.append(PageBreak())

        # Approval / Declaration Page
        story.append(Paragraph("DECLARATION AND APPROVAL", styles["MainHeadingCenter14"]))
        story.append(
            Paragraph(
                "I hereby declare that the project report entitled \"RepoAtlas: Automated GitHub Repository Documentation, "
                "Knowledge Base Builder, and AI-Generated Code Detector\" submitted to the School of Computer Science, "
                "University of Petroleum & Energy Studies (UPES), Dehradun, is an original record of work carried out by "
                "me under the supervision of my Project Guide. All external tools, frameworks, and scholarly works consulted "
                "have been duly cited in IEEE format.",
                styles["Body12"],
            )
        )
        story.append(Spacer(1, 0.55 * inch))
        auth_tbl = Table(
            [
                [
                    Paragraph("____________________________<br/>Student Signature<br/>Name: Aditya Chandel<br/>SAP ID: [SAP ID]", styles["Sig10"]),
                    Paragraph(f"____________________________<br/>Supervisor / Mentor<br/>{META['guide']}<br/>Department of Systemics", styles["Sig10"]),
                ],
                [
                    Paragraph(f"<br/><br/>____________________________<br/>Program Lead<br/>{META['program_lead']}<br/>School of Computer Science", styles["Sig10"]),
                    Paragraph(f"<br/><br/>____________________________<br/>Cluster Head<br/>{META['cluster_head']}<br/>School of Computer Science", styles["Sig10"]),
                ],
            ],
            colWidths=[3.15 * inch, 3.15 * inch],
        )
        story.append(auth_tbl)
        story.append(PageBreak())

        # 2. Abstract
        story.append(Paragraph("ABSTRACT", styles["MainHeadingCenter14"]))
        for p_txt in ABSTRACT_TEXT.split("\n\n"):
            story.append(Paragraph(pdf_esc(p_txt), styles["Body12"]))
        story.append(PageBreak())

        # 3. Acknowledgements
        story.append(Paragraph("ACKNOWLEDGEMENTS", styles["MainHeadingCenter14"]))
        for p_txt in ACKNOWLEDGEMENTS_TEXT.split("\n\n"):
            story.append(Paragraph(pdf_esc(p_txt), styles["Body12"]))
        story.append(PageBreak())

        # 4. Table of Contents (double spaced)
        story.append(Paragraph("TABLE OF CONTENTS", styles["MainHeadingCenter14"]))
        toc = TableOfContents()
        toc.dotsMinLevel = 0
        toc.levelStyles = [
            ParagraphStyle("TOC0", fontName="Times-Bold", fontSize=12, leading=24, leftIndent=0),
            ParagraphStyle("TOC1", fontName="Times-Roman", fontSize=12, leading=22, leftIndent=18),
        ]
        story.append(toc)
        story.append(PageBreak())

        # 5. List of Figures & 6. List of Tables
        story.append(Paragraph("LIST OF FIGURES", styles["MainHeadingCenter14"]))
        lof_rows = [
            ["Figure 1: High-Level Layered System Architecture of RepoAtlas", str(known_pages.get("Figure 1", ""))],
            ["Figure 2: Five-Stage Repository Analysis and Documentation Pipeline", str(known_pages.get("Figure 2", ""))],
            ["Figure 3: Multi-Signal AI-Generated Code Detection and Line-Flagging Pipeline", str(known_pages.get("Figure 3", ""))],
            ["Figure 4: Project Execution PERT Chart Across Seven Development Phases", str(known_pages.get("Figure 4", ""))],
            ["Figure 5: Quantitative Comparison of Extracted Artifacts and AI-Pattern Scores", str(known_pages.get("Figure 5", ""))],
        ]
        lof_tbl = Table(
            [[Paragraph(a, styles["Body12"]), Paragraph(b, styles["Body12"])] for a, b in lof_rows],
            colWidths=[5.9 * inch, 0.5 * inch],
        )
        lof_tbl.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("ALIGN", (1, 0), (1, -1), "RIGHT")]))
        story.append(lof_tbl)
        story.append(Spacer(1, 0.25 * inch))

        story.append(Paragraph("LIST OF TABLES", styles["MainHeadingCenter14"]))
        lot_rows = [
            ["Table 1: Comparison of Literature Categories and Identified Gaps", str(known_pages.get("Table 1", ""))],
            ["Table 2: Software and Hardware Specifications", str(known_pages.get("Table 2", ""))],
            ["Table 3: SQLite Knowledge Base Schema Summary", str(known_pages.get("Table 3", ""))],
            ["Table 4: Automated Backend Test Suite Summary", str(known_pages.get("Table 4", ""))],
            ["Table 5: SWOT Analysis of RepoAtlas", str(known_pages.get("Table 5", ""))],
            ["Table 6: Quantitative Evaluation Results Across Evaluated Repositories", str(known_pages.get("Table 6", ""))],
            ["Table 7: RepoAtlas REST API Endpoints Reference", str(known_pages.get("Table 7", ""))],
        ]
        lot_tbl = Table(
            [[Paragraph(a, styles["Body12"]), Paragraph(b, styles["Body12"])] for a, b in lot_rows],
            colWidths=[5.9 * inch, 0.5 * inch],
        )
        lot_tbl.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("ALIGN", (1, 0), (1, -1), "RIGHT")]))
        story.append(lot_tbl)
        story.append(PageBreak())

        # Main Chapters
        for ch_title, secs in CHAPTERS:
            story.append(Paragraph(pdf_esc(ch_title), styles["MainHeading14"]))
            for sec_title, blocks in secs:
                story.append(Paragraph(pdf_esc(sec_title), styles["SubHeading12"]))
                for blk in blocks:
                    kind = blk[0]
                    if kind == "p":
                        story.append(Paragraph(pdf_esc(blk[1]), styles["Body12"]))
                    elif kind == "bullets":
                        for item in blk[1]:
                            story.append(Paragraph(pdf_esc(item), styles["Bullet12"], bulletText="•"))
                    elif kind == "figure":
                        _, fname, cap, w_in = blk
                        img_path = FIG_DIR / fname
                        from PIL import Image as PILImage
                        with PILImage.open(img_path) as im:
                            iw, ih = im.size
                        target_w = min(w_in, 6.2) * inch
                        target_h = target_w * (ih / iw)
                        story.append(Spacer(1, 6))
                        story.append(Image(str(img_path), width=target_w, height=target_h))
                        story.append(Paragraph(pdf_esc(cap), styles["CenterCaption10"]))
                    elif kind == "table":
                        _, cap, headers, rows, widths = blk
                        # Scale slightly if sum > 6.5 inches
                        tot = sum(widths)
                        scale = min(1.0, 6.45 / tot)
                        scaled_w = [w * scale for w in widths]
                        story.extend(pdf_table(cap, headers, rows, scaled_w))
            story.append(PageBreak())

        # References
        story.append(Paragraph("REFERENCES", styles["MainHeading14"]))
        for ref in REFERENCES:
            story.append(Paragraph(pdf_esc(ref), styles["Ref12"]))
        story.append(PageBreak())

        # Appendix
        story.append(Paragraph("APPENDIX", styles["MainHeading14"]))
        story.append(
            Paragraph(
                pdf_esc(
                    "Appendix A summarizes the REST API endpoints exposed by the FastAPI backend (Table 7). In accordance "
                    "with the project report guidelines, complete program listings are omitted from the printed report and "
                    "maintained in the accompanying project software directory."
                ),
                styles["Body12"],
            )
        )
        story.extend(
            pdf_table(
                APPENDIX_TABLE["caption"],
                APPENDIX_TABLE["headers"],
                APPENDIX_TABLE["rows"],
                [2.35, 4.10],
            )
        )
        story.append(Paragraph("Project Repository Reference", styles["SubHeading12"]))
        story.append(Paragraph(META["github_link"], styles["Body12"]))

        return story

    # First pass to capture exact figure/table page numbers
    doc1 = ReportPDFTemplate(
        str(PDF_OUT),
        page_tracker,
        pagesize=A4,
        leftMargin=0.85 * inch,
        rightMargin=0.80 * inch,
        topMargin=0.82 * inch,
        bottomMargin=0.80 * inch,
    )
    doc1.multiBuild(make_story({}))

    # Second pass with captured figure/table page numbers populated into LOF/LOT
    captured = dict(page_tracker)
    page_tracker.clear()
    doc2 = ReportPDFTemplate(
        str(PDF_OUT),
        page_tracker,
        pagesize=A4,
        leftMargin=0.85 * inch,
        rightMargin=0.80 * inch,
        topMargin=0.82 * inch,
        bottomMargin=0.80 * inch,
    )
    doc2.multiBuild(make_story(captured))
    print("Saved PDF:", PDF_OUT)
    return page_tracker


if __name__ == "__main__":
    pages = build_pdf()
    build_docx(pages)
    print("Tracked page anchors:", pages)
