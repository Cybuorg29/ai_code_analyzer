from __future__ import annotations

import json
import re
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from app.config import settings

SUPPORTED_EXTENSIONS: dict[str, str] = {
    ".py": "python",
    ".js": "javascript",
    ".jsx": "javascript",
    ".mjs": "javascript",
    ".cjs": "javascript",
    ".ts": "typescript",
    ".tsx": "tsx",
}

SKIP_DIRS: set[str] = {
    ".git",
    ".hg",
    ".svn",
    "node_modules",
    ".next",
    "dist",
    "build",
    "out",
    ".venv",
    "venv",
    "env",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    "coverage",
    ".turbo",
    ".cache",
    "vendor",
}


@dataclass
class LoadedRepo:
    repo_id: str
    name: str
    root_path: Path
    source: str
    source_type: str  # "github" | "local"
    files: list[tuple[Path, str]]  # (relative_path, language)
    readme_text: str = ""
    tech_stack: list[str] = field(default_factory=list)


def normalize_source(source: str) -> tuple[str, str, str]:
    """Return (normalized_source, source_type, repo_name)."""
    raw = source.strip()
    if not raw:
        raise ValueError("Repository source cannot be empty.")

    # Check if local directory
    candidate = Path(raw).expanduser()
    if candidate.exists() and candidate.is_dir():
        resolved = candidate.resolve()
        return str(resolved), "local", resolved.name

    # Support owner/repo shorthand
    if re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", raw):
        raw = f"https://github.com/{raw}"

    # Strictly allow https://github.com/owner/repo(.git)
    match = re.match(
        r"^https://github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+?)(?:\.git)?/?$",
        raw,
    )
    if not match:
        raise ValueError(
            "Invalid source. Provide a valid https://github.com/<owner>/<repo> URL or an existing local directory path."
        )

    owner, repo = match.group(1), match.group(2)
    clean_url = f"https://github.com/{owner}/{repo}.git"
    return clean_url, "github", f"{owner}/{repo}"


def clone_or_open_repo(repo_id: str, source: str, branch: Optional[str] = None) -> tuple[Path, str, str, str]:
    """Clone a GitHub repo into data/repos/<repo_id> or validate local directory."""
    normalized, source_type, name = normalize_source(source)

    if source_type == "local":
        return Path(normalized), normalized, source_type, name

    target_dir = settings.repos_dir / repo_id
    if target_dir.exists():
        shutil.rmtree(target_dir)

    cmd = ["git", "clone", "--depth", "1"]
    if branch:
        cmd.extend(["--branch", branch])
    cmd.extend([normalized, str(target_dir)])

    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=180,
        check=False,
    )
    if proc.returncode != 0:
        err = proc.stderr.strip() or proc.stdout.strip() or "git clone failed"
        raise RuntimeError(f"Failed to clone repository: {err}")

    return target_dir, normalized, source_type, name


def detect_tech_stack(root: Path, files: list[tuple[Path, str]]) -> list[str]:
    stack: list[str] = []
    langs = {lang for _, lang in files}
    if "python" in langs:
        stack.append("Python")
    if "typescript" in langs or "tsx" in langs:
        stack.append("TypeScript")
    if "javascript" in langs:
        stack.append("JavaScript")

    pkg_json = root / "package.json"
    if pkg_json.exists():
        try:
            data = json.loads(pkg_json.read_text(encoding="utf-8", errors="ignore"))
            deps = {**data.get("dependencies", {}), **data.get("devDependencies", {})}
            dep_map = {
                "next": "Next.js",
                "react": "React",
                "express": "Express",
                "fastify": "Fastify",
                "nestjs": "NestJS",
                "@nestjs/core": "NestJS",
                "vue": "Vue",
                "tailwindcss": "Tailwind CSS",
                "prisma": "Prisma",
            }
            for key, label in dep_map.items():
                if key in deps and label not in stack:
                    stack.append(label)
        except Exception:
            pass

    for req_name in ("requirements.txt", "pyproject.toml"):
        req_file = root / req_name
        if req_file.exists():
            txt = req_file.read_text(encoding="utf-8", errors="ignore").lower()
            py_map = {
                "fastapi": "FastAPI",
                "django": "Django",
                "flask": "Flask",
                "sqlalchemy": "SQLAlchemy",
                "pydantic": "Pydantic",
                "pytest": "Pytest",
                "langchain": "LangChain",
                "torch": "PyTorch",
                "pandas": "Pandas",
                "networkx": "NetworkX",
            }
            for key, label in py_map.items():
                if key in txt and label not in stack:
                    stack.append(label)

    return stack


def discover_files(root: Path, max_files: int = 250) -> LoadedRepo:
    discovered: list[tuple[Path, str]] = []

    def walk(current: Path) -> None:
        if len(discovered) >= max_files:
            return
        try:
            entries = sorted(current.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
        except OSError:
            return

        for entry in entries:
            if len(discovered) >= max_files:
                return
            if entry.is_dir():
                if entry.name in SKIP_DIRS or entry.name.startswith("."):
                    continue
                walk(entry)
            elif entry.is_file():
                if entry.name.endswith(".min.js") or entry.name.endswith(".d.ts"):
                    continue
                lang = SUPPORTED_EXTENSIONS.get(entry.suffix.lower())
                if not lang:
                    continue
                try:
                    if entry.stat().st_size > 400_000:
                        continue
                except OSError:
                    continue
                discovered.append((entry.relative_to(root), lang))

    walk(root)

    readme_text = ""
    for candidate in ("README.md", "readme.md", "README.rst", "README.txt"):
        p = root / candidate
        if p.exists() and p.is_file():
            readme_text = p.read_text(encoding="utf-8", errors="ignore")[:8000]
            break

    tech_stack = detect_tech_stack(root, discovered)

    return LoadedRepo(
        repo_id="",
        name=root.name,
        root_path=root,
        source=str(root),
        source_type="local",
        files=discovered,
        readme_text=readme_text,
        tech_stack=tech_stack,
    )
