from __future__ import annotations

import ast
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import tree_sitter
import tree_sitter_javascript
import tree_sitter_python
import tree_sitter_typescript


@dataclass
class ParsedSymbol:
    name: str
    qualified_name: str
    kind: str  # "function" | "method" | "class"
    signature: str
    params: list[str] = field(default_factory=list)
    return_type: str = ""
    start_line: int = 1
    end_line: int = 1
    docstring: str = ""
    calls: list[str] = field(default_factory=list)
    decorators: list[str] = field(default_factory=list)
    code_snippet: str = ""


@dataclass
class ParsedModule:
    file_path: str
    language: str
    lines_of_code: int
    imports: list[str] = field(default_factory=list)
    exports: list[str] = field(default_factory=list)
    symbols: list[ParsedSymbol] = field(default_factory=list)
    module_docstring: str = ""
    content: str = ""


_TS_LANGUAGES = {
    "python": tree_sitter.Language(tree_sitter_python.language()),
    "javascript": tree_sitter.Language(tree_sitter_javascript.language()),
    "typescript": tree_sitter.Language(tree_sitter_typescript.language_typescript()),
    "tsx": tree_sitter.Language(tree_sitter_typescript.language_tsx()),
}


def _get_parser(language: str) -> tree_sitter.Parser:
    lang = _TS_LANGUAGES.get(language, _TS_LANGUAGES["javascript"])
    return tree_sitter.Parser(lang)


def _node_text(node: tree_sitter.Node, source_bytes: bytes) -> str:
    return source_bytes[node.start_byte : node.end_byte].decode("utf-8", errors="ignore")


def _extract_snippet(lines: list[str], start_line: int, end_line: int, max_lines: int = 60) -> str:
    start = max(0, start_line - 1)
    end = min(len(lines), end_line)
    if end - start > max_lines:
        return "\n".join(lines[start : start + max_lines]) + "\n# ... (truncated)"
    return "\n".join(lines[start:end])


def _clean_jsdoc(raw: str) -> str:
    raw = raw.strip()
    if raw.startswith("/**") and raw.endswith("*/"):
        inner = raw[3:-2]
        cleaned_lines = [re.sub(r"^\s*\*\s?", "", ln).strip() for ln in inner.splitlines()]
        return "\n".join(ln for ln in cleaned_lines if ln).strip()
    if raw.startswith("//"):
        return "\n".join(re.sub(r"^\s*//\s?", "", ln).strip() for ln in raw.splitlines()).strip()
    return raw


class _PyCallCollector(ast.NodeVisitor):
    def __init__(self) -> None:
        self.calls: list[str] = []

    def visit_Call(self, node: ast.Call) -> None:
        name = self._call_name(node.func)
        if name and name not in self.calls:
            self.calls.append(name)
        self.generic_visit(node)

    def _call_name(self, func: ast.AST) -> str:
        if isinstance(func, ast.Name):
            return func.id
        if isinstance(func, ast.Attribute):
            prefix = self._call_name(func.value)
            return f"{prefix}.{func.attr}" if prefix else func.attr
        return ""


def _parse_python(file_path: str, content: str) -> ParsedModule:
    lines = content.splitlines()
    imports: list[str] = []
    exports: list[str] = []
    symbols: list[ParsedSymbol] = []
    mod_doc = ""

    try:
        tree = ast.parse(content)
        mod_doc = ast.get_docstring(tree) or ""

        for node in tree.body:
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imports.append(alias.name)
            elif isinstance(node, ast.ImportFrom):
                mod = node.module or ""
                prefix = "." * (node.level or 0)
                if mod:
                    imports.append(f"{prefix}{mod}")
                else:
                    for alias in node.names:
                        imports.append(f"{prefix}{alias.name}")
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                sym = _py_func_to_symbol(node, lines, prefix="")
                symbols.append(sym)
                if not node.name.startswith("_"):
                    exports.append(node.name)
            elif isinstance(node, ast.ClassDef):
                cls_doc = ast.get_docstring(node) or ""
                bases = [ast.unparse(b) for b in node.bases] if node.bases else []
                sig = f"class {node.name}({', '.join(bases)})" if bases else f"class {node.name}"
                decs = [f"@{ast.unparse(d)}" for d in node.decorator_list]
                symbols.append(
                    ParsedSymbol(
                        name=node.name,
                        qualified_name=node.name,
                        kind="class",
                        signature=sig,
                        params=bases,
                        start_line=node.lineno,
                        end_line=getattr(node, "end_lineno", node.lineno),
                        docstring=cls_doc,
                        decorators=decs,
                        code_snippet=_extract_snippet(lines, node.lineno, getattr(node, "end_lineno", node.lineno)),
                    )
                )
                if not node.name.startswith("_"):
                    exports.append(node.name)

                for item in node.body:
                    if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        symbols.append(_py_func_to_symbol(item, lines, prefix=node.name))
    except SyntaxError:
        # Fallback to tree-sitter if file has minor Python 2 / partial syntax issues
        return _parse_with_tree_sitter_fallback(file_path, "python", content)

    return ParsedModule(
        file_path=file_path,
        language="python",
        lines_of_code=len(lines),
        imports=list(dict.fromkeys(imports)),
        exports=list(dict.fromkeys(exports)),
        symbols=symbols,
        module_docstring=mod_doc,
        content=content,
    )


def _py_func_to_symbol(
    node: ast.FunctionDef | ast.AsyncFunctionDef,
    lines: list[str],
    prefix: str,
) -> ParsedSymbol:
    params: list[str] = []
    all_args = list(node.args.posonlyargs) + list(node.args.args) + list(node.args.kwonlyargs)
    for arg in all_args:
        ann = f": {ast.unparse(arg.annotation)}" if arg.annotation else ""
        params.append(f"{arg.arg}{ann}")
    if node.args.vararg:
        params.append(f"*{node.args.vararg.arg}")
    if node.args.kwarg:
        params.append(f"**{node.args.kwarg.arg}")

    ret = ast.unparse(node.returns) if node.returns else ""
    async_kw = "async " if isinstance(node, ast.AsyncFunctionDef) else ""
    ret_part = f" -> {ret}" if ret else ""
    sig = f"{async_kw}def {node.name}({', '.join(params)}){ret_part}"

    collector = _PyCallCollector()
    collector.visit(node)

    decs = [f"@{ast.unparse(d)}" for d in node.decorator_list]
    start_line = node.lineno
    end_line = getattr(node, "end_lineno", node.lineno)

    return ParsedSymbol(
        name=node.name,
        qualified_name=f"{prefix}.{node.name}" if prefix else node.name,
        kind="method" if prefix else "function",
        signature=sig,
        params=params,
        return_type=ret,
        start_line=start_line,
        end_line=end_line,
        docstring=ast.get_docstring(node) or "",
        calls=collector.calls,
        decorators=decs,
        code_snippet=_extract_snippet(lines, start_line, end_line),
    )


def _parse_with_tree_sitter_fallback(file_path: str, language: str, content: str) -> ParsedModule:
    lines = content.splitlines()
    return ParsedModule(
        file_path=file_path,
        language=language,
        lines_of_code=len(lines),
        content=content,
    )


def _ts_collect_calls(node: tree_sitter.Node, source_bytes: bytes) -> list[str]:
    calls: list[str] = []

    def walk(n: tree_sitter.Node) -> None:
        if n.type == "call_expression":
            fn = n.child_by_field_name("function")
            if fn is not None:
                txt = _node_text(fn, source_bytes).strip()
                if txt and len(txt) < 80 and txt not in calls:
                    calls.append(txt)
        for ch in n.children:
            walk(ch)

    walk(node)
    return calls


def _ts_preceding_comment(node: tree_sitter.Node, source_bytes: bytes) -> str:
    prev = node.prev_named_sibling
    if prev and prev.type == "comment":
        # Check proximity (within 2 lines)
        if node.start_point[0] - prev.end_point[0] <= 2:
            return _clean_jsdoc(_node_text(prev, source_bytes))
    return ""


def _ts_params_list(params_node: Optional[tree_sitter.Node], source_bytes: bytes) -> list[str]:
    if params_node is None:
        return []
    params: list[str] = []
    for ch in params_node.named_children:
        if ch.type != "comment":
            params.append(_node_text(ch, source_bytes).strip())
    return params


def _parse_js_ts(file_path: str, language: str, content: str) -> ParsedModule:
    source_bytes = content.encode("utf-8", errors="ignore")
    lines = content.splitlines()
    parser = _get_parser(language)
    tree = parser.parse(source_bytes)
    root = tree.root_node

    imports: list[str] = []
    exports: list[str] = []
    symbols: list[ParsedSymbol] = []

    def handle_function_node(
        fn_node: tree_sitter.Node,
        name: str,
        class_prefix: str = "",
        comment_anchor: Optional[tree_sitter.Node] = None,
    ) -> None:
        params_node = fn_node.child_by_field_name("parameters")
        params = _ts_params_list(params_node, source_bytes)
        ret_node = fn_node.child_by_field_name("return_type")
        ret = _node_text(ret_node, source_bytes).lstrip(":").strip() if ret_node else ""
        is_async = "async " if _node_text(fn_node, source_bytes).lstrip().startswith("async ") else ""
        ret_part = f": {ret}" if ret else ""
        sig = f"{is_async}function {name}({', '.join(params)}){ret_part}"

        anchor = comment_anchor or fn_node
        doc = _ts_preceding_comment(anchor, source_bytes)
        calls = _ts_collect_calls(fn_node, source_bytes)
        start_line = fn_node.start_point[0] + 1
        end_line = fn_node.end_point[0] + 1

        symbols.append(
            ParsedSymbol(
                name=name,
                qualified_name=f"{class_prefix}.{name}" if class_prefix else name,
                kind="method" if class_prefix else "function",
                signature=sig,
                params=params,
                return_type=ret,
                start_line=start_line,
                end_line=end_line,
                docstring=doc,
                calls=calls,
                code_snippet=_extract_snippet(lines, start_line, end_line),
            )
        )

    def inspect_statement(stmt: tree_sitter.Node, is_exported: bool = False, comment_anchor: Optional[tree_sitter.Node] = None) -> None:
        t = stmt.type
        if t == "import_statement":
            src = stmt.child_by_field_name("source")
            if src is not None:
                mod_name = _node_text(src, source_bytes).strip("'\"")
                if mod_name:
                    imports.append(mod_name)
            return

        if t == "export_statement":
            decl = stmt.child_by_field_name("declaration")
            if decl is not None:
                inspect_statement(decl, is_exported=True, comment_anchor=stmt)
            else:
                # export { foo, bar }
                txt = _node_text(stmt, source_bytes)
                for m in re.findall(r"\b([A-Za-z_][A-Za-z0-9_]*)\b", txt):
                    if m not in {"export", "default", "from", "as", "type"}:
                        exports.append(m)
                src = stmt.child_by_field_name("source")
                if src is not None:
                    imports.append(_node_text(src, source_bytes).strip("'\""))
            return

        if t == "function_declaration":
            name_node = stmt.child_by_field_name("name")
            name = _node_text(name_node, source_bytes) if name_node else "anonymous"
            handle_function_node(stmt, name, comment_anchor=comment_anchor or stmt)
            if is_exported:
                exports.append(name)
            return

        if t in ("lexical_declaration", "variable_declaration"):
            for decl in stmt.named_children:
                if decl.type != "variable_declarator":
                    continue
                name_node = decl.child_by_field_name("name")
                val_node = decl.child_by_field_name("value")
                if not name_node or not val_node:
                    continue
                var_name = _node_text(name_node, source_bytes)
                if val_node.type in ("arrow_function", "function_expression", "function"):
                    handle_function_node(val_node, var_name, comment_anchor=comment_anchor or stmt)
                    if is_exported:
                        exports.append(var_name)
                elif val_node.type == "call_expression":
                    # Check require('...')
                    fn = val_node.child_by_field_name("function")
                    if fn and _node_text(fn, source_bytes) == "require":
                        args = val_node.child_by_field_name("arguments")
                        if args and args.named_child_count > 0:
                            req = _node_text(args.named_children[0], source_bytes).strip("'\"")
                            if req:
                                imports.append(req)
            return

        if t == "class_declaration":
            name_node = stmt.child_by_field_name("name")
            cls_name = _node_text(name_node, source_bytes) if name_node else "AnonymousClass"
            start_line = stmt.start_point[0] + 1
            end_line = stmt.end_point[0] + 1
            doc = _ts_preceding_comment(comment_anchor or stmt, source_bytes)
            symbols.append(
                ParsedSymbol(
                    name=cls_name,
                    qualified_name=cls_name,
                    kind="class",
                    signature=f"class {cls_name}",
                    start_line=start_line,
                    end_line=end_line,
                    docstring=doc,
                    code_snippet=_extract_snippet(lines, start_line, end_line),
                )
            )
            if is_exported:
                exports.append(cls_name)
            body = stmt.child_by_field_name("body")
            if body:
                for member in body.named_children:
                    if member.type == "method_definition":
                        m_name_node = member.child_by_field_name("name")
                        m_name = _node_text(m_name_node, source_bytes) if m_name_node else "method"
                        handle_function_node(member, m_name, class_prefix=cls_name, comment_anchor=member)
            return

    for child in root.named_children:
        inspect_statement(child)

    # Also catch dynamic or nested require(...) calls if any
    if not imports:
        for req_match in re.findall(r"""require\(['"]([^'"]+)['"]\)""", content):
            imports.append(req_match)

    return ParsedModule(
        file_path=file_path,
        language=language,
        lines_of_code=len(lines),
        imports=list(dict.fromkeys(imports)),
        exports=list(dict.fromkeys(exports)),
        symbols=symbols,
        content=content,
    )


def parse_file(root: Path, rel_path: Path, language: str) -> ParsedModule:
    full_path = root / rel_path
    content = full_path.read_text(encoding="utf-8", errors="ignore")
    norm_rel = rel_path.as_posix()

    if language == "python":
        return _parse_python(norm_rel, content)
    return _parse_js_ts(norm_rel, language, content)
