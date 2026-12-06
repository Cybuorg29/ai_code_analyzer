from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path
from typing import Any

from app.llm.providers import LLMClient, LLMError
from app.models.schemas import (
    AIAuditItem,
    AIAuditSummary,
    AIDetectionResult,
    LLMConfig,
    ModuleDoc,
    SymbolDoc,
)

# Explicit AI attribution patterns in code or comments
EXPLICIT_AI_PATTERNS = [
    re.compile(
        r"\b(generated\s+(by|with|using)\s+(chatgpt|gpt-?4|gpt-?3\.5|claude|copilot|github\s+copilot|gemini|cursor|ai|llm))\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(co-authored-by:\s*.*(copilot|claude|cursor|gemini|openai|anthropic))\b",
        re.IGNORECASE,
    ),
    re.compile(r"\b(ai-generated\s+code|written\s+by\s+(chatgpt|claude|copilot|gemini))\b", re.IGNORECASE),
]

# Step-by-step instructional comments common in LLM output
STEP_COMMENT_RE = re.compile(
    r"^\s*(?:#|//|/\*|\*)\s*(?:step\s*\d+[:.\-\s]|\d+\.\s+[A-Z])",
    re.IGNORECASE,
)

# Narration comments explaining obvious imperative operations
NARRATION_COMMENT_RE = re.compile(
    r"^\s*(?:#|//)\s*(?:"
    r"initialize\s+(?:the\s+)?|validate\s+(?:the\s+)?|check\s+if\s+|"
    r"ensure\s+(?:that\s+)?|handle\s+(?:any\s+)?errors?|return\s+(?:the\s+)?result|"
    r"define\s+(?:the\s+)?|create\s+(?:a\s+new\s+)?|loop\s+through\s+|"
    r"iterate\s+over\s+|convert\s+(?:the\s+)?to\s+|fetch\s+(?:the\s+)?from\s+|"
    r"parse\s+(?:the\s+)?|extract\s+(?:the\s+)?|set\s+up\s+(?:the\s+)?|"
    r"import\s+(?:necessary|required)\s+|helper\s+function\s+to\s+|"
    r"main\s+function\s+to\s+|example\s+usage"
    r")\b",
    re.IGNORECASE,
)

# Divider banners like # ===== Helper Functions ===== or // --- Section ---
BANNER_COMMENT_RE = re.compile(r"^\s*(?:#|//)\s*(?:[=\-*]{4,}.*|[A-Za-z0-9\s]{3,}[=\-*]{4,})$")

# Placeholder / stub patterns common in AI-generated scaffolds
PLACEHOLDER_RE = re.compile(
    r"(?:#|//)\s*(?:TODO:\s*(?:implement|replace|add)|replace\s+with\s+actual|placeholder\s+(?:logic|implementation)|for\s+demonstration\s+purposes)",
    re.IGNORECASE,
)

# Classic LLM phrasing in docstrings and prose
LLM_PHRASES = [
    "ensures that",
    "gracefully",
    "robust",
    "seamless",
    "seamlessly",
    "comprehensive",
    "leveraging",
    "utilizes",
    "orchestrates",
    "facilitates",
    "streamlines",
    "in a production environment",
    "this function is responsible for",
    "this method is responsible for",
    "this class represents",
]

GENERIC_PARAM_NAMES = {"data", "result", "response", "payload", "item", "items", "input_data", "output", "temp"}


def _inspect_git_ai_metadata(root_path: Path) -> tuple[list[str], dict[str, list[str]]]:
    """Check git history (if available) for AI co-author trailers or explicit AI commit messages."""
    if not (root_path / ".git").exists():
        return [], {}

    try:
        proc = subprocess.run(
            ["git", "log", "-n", "100", "--name-only", "--format=@@COMMIT@@%h|%s|%b"],
            cwd=str(root_path),
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        if proc.returncode != 0:
            return [], {}
    except Exception:
        return [], {}

    ai_commits: list[str] = []
    file_commits: dict[str, list[str]] = {}
    ai_commit_re = re.compile(
        r"(co-authored-by:\s*.*(?:copilot|claude|cursor|gemini|openai|anthropic)|generated\s+(?:with|by)\s+(?:ai|claude|copilot|cursor|chatgpt|gemini))",
        re.IGNORECASE,
    )

    for block in proc.stdout.split("@@COMMIT@@"):
        block = block.strip()
        if not block:
            continue
        lines = block.splitlines()
        header = lines[0]
        parts = header.split("|", 2)
        sha = parts[0] if len(parts) > 0 else ""
        subject = parts[1] if len(parts) > 1 else ""
        body_and_files = "\n".join(lines[1:])

        if ai_commit_re.search(header + "\n" + body_and_files):
            commit_desc = f"{sha}: {subject}".strip(": ")
            if commit_desc not in ai_commits:
                ai_commits.append(commit_desc)
            for ln in lines[1:]:
                cand = ln.strip()
                if cand and "/" in cand or cand.endswith((".py", ".js", ".jsx", ".ts", ".tsx")):
                    if not cand.lower().startswith("co-authored-by:"):
                        file_commits.setdefault(cand, []).append(commit_desc)

    return ai_commits[:15], file_commits


def _analyze_lines_block(
    lines: list[str],
    start_line_offset: int,
    docstring: str = "",
    params: list[str] | None = None,
) -> tuple[int, list[str], list[int], bool]:
    """Score a block of lines using stylometric and comment-pattern signals."""
    score = 0
    signals: list[str] = []
    flagged_lines: list[int] = []
    explicit_marker = False

    non_empty = [ln for ln in lines if ln.strip()]
    total_non_empty = len(non_empty)

    step_lines: list[int] = []
    narration_lines: list[int] = []
    banner_lines: list[int] = []
    placeholder_lines: list[int] = []
    comment_count = 0

    for idx, ln in enumerate(lines):
        abs_line = start_line_offset + idx
        stripped = ln.strip()
        if not stripped:
            continue

        is_comment = stripped.startswith("#") or stripped.startswith("//") or stripped.startswith("/*") or stripped.startswith("*")
        if is_comment:
            comment_count += 1

        if any(pat.search(ln) for pat in EXPLICIT_AI_PATTERNS):
            explicit_marker = True
            flagged_lines.append(abs_line)
            signals.append(f"Explicit AI attribution marker at L{abs_line}")

        if STEP_COMMENT_RE.match(ln):
            step_lines.append(abs_line)
        elif NARRATION_COMMENT_RE.match(ln):
            narration_lines.append(abs_line)

        if BANNER_COMMENT_RE.match(ln):
            banner_lines.append(abs_line)
        if PLACEHOLDER_RE.search(ln):
            placeholder_lines.append(abs_line)

    if explicit_marker:
        score += 55

    if len(step_lines) >= 2:
        pts = min(30, 12 + len(step_lines) * 6)
        score += pts
        flagged_lines.extend(step_lines)
        signals.append(
            f"Sequential step-numbered comments ({len(step_lines)} lines, e.g. L{step_lines[0]})"
        )
    elif len(step_lines) == 1:
        score += 10
        flagged_lines.extend(step_lines)
        signals.append(f"Step-numbered instructional comment at L{step_lines[0]}")

    if len(narration_lines) >= 2:
        pts = min(26, 10 + len(narration_lines) * 4)
        score += pts
        flagged_lines.extend(narration_lines)
        signals.append(
            f"Instructional narration comments ({len(narration_lines)} lines, e.g. L{narration_lines[0]})"
        )
    elif len(narration_lines) == 1:
        score += 6
        flagged_lines.extend(narration_lines)

    if total_non_empty >= 8:
        density = comment_count / total_non_empty
        if comment_count >= 4 and density >= 0.28:
            score += 16
            signals.append(
                f"High explanatory comment density ({comment_count}/{total_non_empty} lines, {int(density * 100)}%)"
            )
        elif comment_count >= 3 and density >= 0.20:
            score += 8

    if banner_lines:
        score += min(12, len(banner_lines) * 6)
        flagged_lines.extend(banner_lines)
        signals.append(f"Section divider comment banners ({len(banner_lines)} found)")

    if placeholder_lines:
        score += min(18, len(placeholder_lines) * 9)
        flagged_lines.extend(placeholder_lines)
        signals.append(f"AI-style TODO/placeholder scaffold comment at L{placeholder_lines[0]}")

    # Check docstrings & full text for LLM boilerplate vocabulary
    prose_blob = (docstring + "\n" + "\n".join(ln for ln in lines if ln.strip().startswith(("#", "//", "*", '"""', "'''")))).lower()
    matched_phrases = [p for p in LLM_PHRASES if p in prose_blob]
    if len(matched_phrases) >= 2:
        score += min(22, 8 + len(matched_phrases) * 4)
        signals.append(f"LLM-style docstring phrasing ({', '.join(matched_phrases[:4])})")
    elif len(matched_phrases) == 1 and docstring:
        score += 7
        signals.append(f"LLM-style phrasing in docstring ('{matched_phrases[0]}')")

    # Structured Args/Returns/@param in short helpers
    if docstring and total_non_empty <= 22:
        has_structured = ("args:" in docstring.lower() and "returns:" in docstring.lower()) or (
            "@param" in docstring.lower() and "@return" in docstring.lower()
        )
        if has_structured:
            score += 10
            signals.append("Verbose Args/Returns docstring on short function")

    # Generic try/except or try/catch boilerplate on short functions
    block_text = "\n".join(lines)
    if total_non_empty <= 24:
        if re.search(r"try:\s*\n[\s\S]{1,400}\bexcept\s+Exception\s+as\s+\w+:", block_text) or re.search(
            r"try\s*\{[\s\S]{1,400}\}\s*catch\s*\(\s*\w+\s*\)", block_text
        ):
            if any(k in block_text for k in ("print(", "console.error(", "logger.error(")):
                score += 12
                signals.append("Generic try/catch error-logging wrapper around short function")

    # Generic parameter names combined with other signals
    if params and score >= 15:
        clean_params = {p.split(":")[0].split("=")[0].strip().lstrip("*") for p in params} - {"self", "cls"}
        if clean_params and len(clean_params & GENERIC_PARAM_NAMES) >= 2:
            score += 6

    clamped = max(0, min(100, score))
    unique_lines = sorted(set(flagged_lines))[:40]
    return clamped, signals, unique_lines, explicit_marker


def _classify_score(score: int, signal_count: int, explicit_marker: bool) -> tuple[str, str]:
    if score >= 65:
        label = "likely_ai"
    elif score >= 35:
        label = "mixed_or_uncertain"
    else:
        label = "likely_human"

    if explicit_marker or score >= 75 or signal_count >= 4:
        confidence = "high"
    elif score >= 40 or signal_count >= 2:
        confidence = "medium"
    else:
        confidence = "low"
    return label, confidence


def analyze_symbol_ai(sym: SymbolDoc, file_lines: list[str]) -> AIDetectionResult:
    start_idx = max(0, sym.start_line - 1)
    end_idx = min(len(file_lines), sym.end_line)
    sym_lines = file_lines[start_idx:end_idx] if file_lines else sym.code_snippet.splitlines()

    score, signals, flagged_lines, explicit_marker = _analyze_lines_block(
        sym_lines,
        start_line_offset=sym.start_line,
        docstring=sym.docstring,
        params=sym.params,
    )
    label, confidence = _classify_score(score, len(signals), explicit_marker)
    return AIDetectionResult(
        score=score,
        label=label,  # type: ignore[arg-type]
        confidence=confidence,  # type: ignore[arg-type]
        signals=signals,
        flagged_lines=flagged_lines,
        explicit_marker=explicit_marker,
    )


def analyze_module_ai(mod: ModuleDoc, git_commits_for_file: list[str] | None = None) -> AIDetectionResult:
    content = mod.content or ""
    file_lines = content.splitlines()

    for sym in mod.symbols:
        sym.ai_detection = analyze_symbol_ai(sym, file_lines)

    score, signals, flagged_lines, explicit_marker = _analyze_lines_block(
        file_lines,
        start_line_offset=1,
        docstring="",
    )

    # Git co-author / commit metadata signal
    if git_commits_for_file:
        explicit_marker = True
        score = min(100, score + 45)
        signals.insert(0, f"Git commit history references AI assistance ({git_commits_for_file[0]})")

    # Uniformly documented functions across the module
    func_syms = [s for s in mod.symbols if s.kind in ("function", "method")]
    if len(func_syms) >= 4:
        documented = sum(1 for s in func_syms if s.docstring.strip())
        if documented == len(func_syms):
            # Check if any symbol already has AI stylometric signals
            if any((s.ai_detection and s.ai_detection.score >= 25) for s in func_syms):
                score = min(100, score + 10)
                signals.append(f"100% uniform docstrings across all {len(func_syms)} functions")

    # Blend with top flagged symbols in this module so localized AI blocks surface cleanly
    sym_scores = sorted(
        [s.ai_detection.score for s in mod.symbols if s.ai_detection],
        reverse=True,
    )
    if sym_scores:
        top_sym_score = sym_scores[0]
        if top_sym_score > score:
            score = round(0.45 * score + 0.55 * top_sym_score)
        for s in mod.symbols:
            if s.ai_detection and s.ai_detection.flagged_lines:
                flagged_lines.extend(s.ai_detection.flagged_lines)
            if s.ai_detection and s.ai_detection.explicit_marker:
                explicit_marker = True

    score = max(0, min(100, score))
    flagged_lines = sorted(set(flagged_lines))[:60]
    label, confidence = _classify_score(score, len(signals), explicit_marker)

    return AIDetectionResult(
        score=score,
        label=label,  # type: ignore[arg-type]
        confidence=confidence,  # type: ignore[arg-type]
        signals=signals,
        flagged_lines=flagged_lines,
        explicit_marker=explicit_marker,
    )


async def detect_ai_code_in_repo(
    repo_id: str,
    repo_name: str,
    root_path: Path,
    modules: list[ModuleDoc],
    llm_config: LLMConfig,
) -> AIAuditSummary:
    """Run heuristic, stylometric, git-metadata, and optional LLM review for AI-generated code."""
    git_ai_commits, file_commits = _inspect_git_ai_metadata(root_path)

    for mod in modules:
        mod.ai_detection = analyze_module_ai(mod, file_commits.get(mod.file_path))

    # Optional LLM second-opinion on top candidate modules when AI provider is configured
    client = LLMClient(llm_config)
    if client.is_ai_enabled():
        candidates = sorted(
            [m for m in modules if m.ai_detection and m.ai_detection.score >= 30],
            key=lambda m: m.ai_detection.score if m.ai_detection else 0,
            reverse=True,
        )[:6]
        for mod in candidates:
            if not mod.ai_detection:
                continue
            excerpt = (mod.content or "")[:2500]
            prompt = (
                f"Module: {mod.file_path}\n"
                f"Static AI-pattern signals detected: {mod.ai_detection.signals}\n"
                f"Code excerpt:\n```\n{excerpt}\n```\n\n"
                "Evaluate whether this code exhibits AI-generated patterns (repetitive narration comments, "
                "uniform boilerplate, synthetic phrasing) vs human authorship. Return strictly valid JSON:\n"
                '{"ai_likelihood": <int 0-100>, "reasoning": "<1-2 concise sentences>"}'
            )
            try:
                raw = await client.generate(
                    "You are a code forensics reviewer assessing stylometric likelihood of AI-generated code.",
                    prompt,
                    timeout=30.0,
                )
                m = re.search(r"(\{.*?\})", raw, re.DOTALL)
                if m:
                    parsed: dict[str, Any] = json.loads(m.group(1))
                    llm_score = parsed.get("ai_likelihood")
                    reasoning = str(parsed.get("reasoning") or "").strip()
                    if isinstance(llm_score, (int, float)):
                        blended = round(0.6 * mod.ai_detection.score + 0.4 * max(0, min(100, int(llm_score))))
                        mod.ai_detection.score = blended
                        mod.ai_detection.label, mod.ai_detection.confidence = _classify_score(
                            blended, len(mod.ai_detection.signals), mod.ai_detection.explicit_marker
                        )  # type: ignore[assignment]
                    if reasoning:
                        mod.ai_detection.llm_reasoning = reasoning
            except (LLMError, Exception):
                break

    return build_ai_audit_summary(repo_id, repo_name, modules, git_ai_commits)


def build_ai_audit_summary(
    repo_id: str,
    repo_name: str,
    modules: list[ModuleDoc],
    git_ai_commits: list[str] | None = None,
) -> AIAuditSummary:
    mod_items: list[AIAuditItem] = []
    sym_items: list[AIAuditItem] = []

    likely_ai_mods = 0
    mixed_mods = 0
    human_mods = 0
    likely_ai_syms = 0
    mixed_syms = 0
    human_syms = 0
    explicit_count = 0
    weighted_sum = 0
    total_loc = 0

    for mod in modules:
        det = mod.ai_detection or AIDetectionResult()
        loc = max(1, mod.lines_of_code)
        weighted_sum += det.score * loc
        total_loc += loc
        if det.explicit_marker:
            explicit_count += 1

        if det.label == "likely_ai":
            likely_ai_mods += 1
        elif det.label == "mixed_or_uncertain":
            mixed_mods += 1
        else:
            human_mods += 1

        if det.score >= 30 or det.explicit_marker:
            mod_items.append(
                AIAuditItem(
                    kind="module",
                    file_path=mod.file_path,
                    start_line=1,
                    end_line=max(1, mod.lines_of_code),
                    detection=det,
                )
            )

        for sym in mod.symbols:
            sdet = sym.ai_detection or AIDetectionResult()
            if sdet.label == "likely_ai":
                likely_ai_syms += 1
            elif sdet.label == "mixed_or_uncertain":
                mixed_syms += 1
            else:
                human_syms += 1

            if sdet.score >= 30 or sdet.explicit_marker:
                sym_items.append(
                    AIAuditItem(
                        kind="symbol",
                        file_path=sym.file_path,
                        symbol_name=sym.qualified_name,
                        start_line=sym.start_line,
                        end_line=sym.end_line,
                        detection=sdet,
                    )
                )

    mod_items.sort(key=lambda x: x.detection.score, reverse=True)
    sym_items.sort(key=lambda x: x.detection.score, reverse=True)
    overall_score = round(weighted_sum / total_loc) if total_loc > 0 else 0
    total_syms = likely_ai_syms + mixed_syms + human_syms

    return AIAuditSummary(
        repo_id=repo_id,
        repo_name=repo_name,
        overall_ai_score=overall_score,
        total_modules=len(modules),
        likely_ai_modules=likely_ai_mods,
        mixed_modules=mixed_mods,
        likely_human_modules=human_mods,
        total_symbols=total_syms,
        likely_ai_symbols=likely_ai_syms,
        mixed_symbols=mixed_syms,
        likely_human_symbols=human_syms,
        explicit_markers_count=explicit_count,
        git_ai_commits=git_ai_commits or [],
        methodology_note=(
            "Scores combine explicit AI markers/git co-author tags, step-numbered and narration comment patterns, "
            "comment density, LLM docstring phrasing, and structural boilerplate uniformity. Static detection is "
            "probabilistic and highlights AI-like patterns for human review rather than proving authorship."
        ),
        flagged_modules=mod_items[:50],
        flagged_symbols=sym_items[:80],
    )
