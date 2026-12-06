# RepoAtlas — GitHub Repository Documentation & Knowledge Base Builder

RepoAtlas turns any public GitHub repository (or local codebase) into an interactive software knowledge base containing:

- **Architecture Overview**: Tech stack detection, hub modules, entry points, and Mermaid architecture diagrams.
- **Execution Workflows**: Automatic tracing of API routes, CLI entry points, UI pages, and core pipelines with step-by-step execution traces and Mermaid flowcharts.
- **Module & Function Call Graphs**: Interactive pan/zoom graph visualization showing how modules import each other and how functions call each other.
- **Code & Function Explorer**: File tree, per-module roles, imports/dependents, and AST-extracted documentation for every class, method, and function.
- **AI-Generated Code Audit**: Multi-signal stylometric, comment-pattern, git co-author, and optional LLM review highlighting modules, functions, and exact lines exhibiting AI-generated code patterns.
- **Knowledge Base Q&A & Search**: SQLite FTS5 full-text search (`⌘K`) and grounded RAG question-answering with exact file and line citations.
- **Markdown Export**: One-click `.zip` export (`README.md`, `WORKFLOWS.md`, `MODULES.md`, `AI_AUDIT.md`, and per-module Markdown pages).

## Architecture

- **Backend** (`backend/`): Python 3.13, FastAPI, Tree-sitter + Python `ast`, NetworkX, SQLite + FTS5, configurable LLM provider (`static`, `gemini`, `openai`, `ollama`).
- **Frontend** (`frontend/`): Next.js 14 (React + TypeScript), Tailwind CSS, Lucide Icons, Mermaid.js.

## Quick Start

### 1. Backend
```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --reload --port 8000
```

### 2. Frontend
```bash
cd frontend
npm install
npm run dev
```

Or run both together with `./start.sh`. Open `http://localhost:3000`.
