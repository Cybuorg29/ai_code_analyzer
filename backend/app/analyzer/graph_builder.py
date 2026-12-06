from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Optional

import networkx as nx

from app.analyzer.ast_parser import ParsedModule, ParsedSymbol
from app.models.schemas import (
    GraphData,
    GraphEdge,
    GraphNode,
    ModuleDoc,
    SymbolDoc,
    WorkflowDoc,
    WorkflowStep,
)


def make_id(prefix: str, *parts: str) -> str:
    raw = "::".join([prefix, *parts])
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:16]


def _mermaid_id(raw: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_]", "_", raw)
    if not cleaned or cleaned[0].isdigit():
        cleaned = f"n_{cleaned}"
    return cleaned


def _safe_label(text: str) -> str:
    return text.replace('"', "'").replace("`", "'")


def _resolve_python_import(current_file: str, imp: str, file_set: set[str]) -> Optional[str]:
    current_dir = Path(current_file).parent

    # Handle relative imports: .foo, ..bar.baz
    if imp.startswith("."):
        dots = len(imp) - len(imp.lstrip("."))
        rest = imp.lstrip(".")
        base = current_dir
        for _ in range(dots - 1):
            base = base.parent
        rel_mod = rest.replace(".", "/") if rest else ""
        candidates = []
        if rel_mod:
            candidates.append((base / f"{rel_mod}.py").as_posix())
            candidates.append((base / rel_mod / "__init__.py").as_posix())
        else:
            candidates.append((base / "__init__.py").as_posix())
        for c in candidates:
            norm = Path(c).as_posix().lstrip("./")
            if norm in file_set:
                return norm
        return None

    # Absolute import: app.db.store -> app/db/store.py or backend/app/db/store.py or src/app/db/store.py
    mod_path = imp.replace(".", "/")
    prefixes = ["", "src/", "backend/", "app/"]
    for pref in prefixes:
        for suffix in (f"{mod_path}.py", f"{mod_path}/__init__.py"):
            cand = f"{pref}{suffix}".lstrip("/")
            if cand in file_set:
                return cand
    # Partial prefix match (e.g. from pkg.sub import item where pkg is nested)
    parts = mod_path.split("/")
    for i in range(len(parts)):
        sub = "/".join(parts[i:])
        for f in file_set:
            if f.endswith(f"/{sub}.py") or f == f"{sub}.py" or f.endswith(f"/{sub}/__init__.py"):
                return f
    return None


def _resolve_js_import(current_file: str, imp: str, file_set: set[str]) -> Optional[str]:
    exts = ("", ".ts", ".tsx", ".js", ".jsx", ".mjs", "/index.ts", "/index.tsx", "/index.js", "/index.jsx")
    bases: list[Path] = []

    if imp.startswith("."):
        bases.append((Path(current_file).parent / imp))
    elif imp.startswith("@/"):
        sub = imp[2:]
        bases.extend([Path("src") / sub, Path(sub), Path("frontend/src") / sub])
    else:
        return None

    for base in bases:
        # Normalize .. segments manually via posixpath-like resolution
        parts: list[str] = []
        for part in base.as_posix().split("/"):
            if part in ("", "."):
                continue
            if part == "..":
                if parts:
                    parts.pop()
            else:
                parts.append(part)
        norm_base = "/".join(parts)
        for ext in exts:
            cand = f"{norm_base}{ext}"
            if cand in file_set:
                return cand
    return None


def resolve_import(current_file: str, language: str, imp: str, file_set: set[str]) -> Optional[str]:
    if language == "python":
        return _resolve_python_import(current_file, imp, file_set)
    return _resolve_js_import(current_file, imp, file_set)


def build_graphs_and_docs(
    repo_id: str,
    parsed_modules: list[ParsedModule],
) -> tuple[list[ModuleDoc], GraphData, GraphData, list[WorkflowDoc], str, list[str]]:
    """Build module & symbol models, dependency/call graphs, workflows, and architecture diagram."""
    file_set = {m.file_path for m in parsed_modules}

    mod_graph = nx.DiGraph()
    call_graph = nx.DiGraph()

    # Track symbol lookup: (file_path, name) -> SymbolDoc & global name -> list[SymbolDoc]
    symbols_by_file_and_name: dict[tuple[str, str], SymbolDoc] = {}
    symbols_by_name: dict[str, list[SymbolDoc]] = {}
    module_docs_map: dict[str, ModuleDoc] = {}

    for pm in parsed_modules:
        mod_id = make_id("mod", repo_id, pm.file_path)
        resolved: list[str] = []
        for imp in pm.imports:
            target = resolve_import(pm.file_path, pm.language, imp, file_set)
            if target and target != pm.file_path and target not in resolved:
                resolved.append(target)

        sym_docs: list[SymbolDoc] = []
        for ps in pm.symbols:
            sym_id = make_id("sym", repo_id, pm.file_path, ps.qualified_name, str(ps.start_line))
            sd = SymbolDoc(
                id=sym_id,
                repo_id=repo_id,
                file_path=pm.file_path,
                name=ps.name,
                qualified_name=ps.qualified_name,
                kind=ps.kind,  # type: ignore[arg-type]
                signature=ps.signature,
                params=ps.params,
                return_type=ps.return_type,
                start_line=ps.start_line,
                end_line=ps.end_line,
                docstring=ps.docstring,
                summary=ps.docstring.splitlines()[0].strip() if ps.docstring else "",
                calls=ps.calls,
                called_by=[],
                decorators=ps.decorators,
                code_snippet=ps.code_snippet,
            )
            sym_docs.append(sd)
            symbols_by_file_and_name[(pm.file_path, ps.qualified_name)] = sd
            symbols_by_file_and_name.setdefault((pm.file_path, ps.name), sd)
            symbols_by_name.setdefault(ps.name, []).append(sd)
            symbols_by_name.setdefault(ps.qualified_name, []).append(sd)

        mod_doc = ModuleDoc(
            id=mod_id,
            repo_id=repo_id,
            file_path=pm.file_path,
            language=pm.language,
            lines_of_code=pm.lines_of_code,
            imports=pm.imports,
            resolved_imports=resolved,
            imported_by=[],
            exports=pm.exports,
            summary=pm.module_docstring.splitlines()[0].strip() if pm.module_docstring else "",
            responsibility="",
            symbols=sym_docs,
            content=pm.content,
        )
        module_docs_map[pm.file_path] = mod_doc
        mod_graph.add_node(pm.file_path, language=pm.language, symbol_count=len(sym_docs))

    # Populate module graph edges & imported_by
    for path, mod in module_docs_map.items():
        for target in mod.resolved_imports:
            if target in module_docs_map:
                mod_graph.add_edge(path, target, kind="imports")
                if path not in module_docs_map[target].imported_by:
                    module_docs_map[target].imported_by.append(path)

    # Resolve call edges across symbols
    # Key each call graph node by f"{file_path}::{qualified_name}"
    sym_node_map: dict[str, SymbolDoc] = {}
    for mod in module_docs_map.values():
        for sym in mod.symbols:
            if sym.kind == "class":
                continue
            node_key = f"{sym.file_path}::{sym.qualified_name}"
            sym_node_map[node_key] = sym
            call_graph.add_node(node_key, file_path=sym.file_path, name=sym.qualified_name)

    for node_key, sym in sym_node_map.items():
        mod = module_docs_map[sym.file_path]
        candidate_files = [sym.file_path, *mod.resolved_imports]

        for raw_call in sym.calls:
            short = raw_call.split(".")[-1]
            target_sym: Optional[SymbolDoc] = None

            # 1) Same file or directly imported modules
            for cf in candidate_files:
                if (cf, raw_call) in symbols_by_file_and_name:
                    target_sym = symbols_by_file_and_name[(cf, raw_call)]
                    break
                if (cf, short) in symbols_by_file_and_name:
                    target_sym = symbols_by_file_and_name[(cf, short)]
                    break

            # 2) Unique global match fallback
            if target_sym is None and short in symbols_by_name and len(symbols_by_name[short]) == 1:
                target_sym = symbols_by_name[short][0]

            if target_sym and target_sym.kind != "class":
                target_key = f"{target_sym.file_path}::{target_sym.qualified_name}"
                if target_key != node_key and target_key in sym_node_map:
                    call_graph.add_edge(node_key, target_key, kind="calls")
                    caller_label = f"{sym.file_path}:{sym.qualified_name}"
                    if caller_label not in target_sym.called_by:
                        target_sym.called_by.append(caller_label)

    # Build serializable GraphData for module_graph
    mod_nodes: list[GraphNode] = []
    for path, mod in module_docs_map.items():
        group = path.split("/")[0] if "/" in path else "root"
        mod_nodes.append(
            GraphNode(
                id=path,
                label=Path(path).name,
                path=path,
                language=mod.language,
                group=group,
                in_degree=mod_graph.in_degree(path),
                out_degree=mod_graph.out_degree(path),
                symbol_count=len(mod.symbols),
                summary=mod.summary,
            )
        )
    mod_edges = [
        GraphEdge(source=u, target=v, kind="imports", label="imports")
        for u, v in mod_graph.edges()
    ]
    module_graph_data = GraphData(nodes=mod_nodes, edges=mod_edges)

    # Build serializable GraphData for call_graph (limit to connected/key nodes up to 160 for crisp UI)
    connected_call_nodes = [n for n in call_graph.nodes() if call_graph.degree(n) > 0][:160]
    call_subgraph = call_graph.subgraph(connected_call_nodes)
    call_nodes = [
        GraphNode(
            id=n,
            label=sym_node_map[n].qualified_name,
            path=sym_node_map[n].file_path,
            language=module_docs_map[sym_node_map[n].file_path].language,
            group=sym_node_map[n].file_path.split("/")[0] if "/" in sym_node_map[n].file_path else "root",
            in_degree=call_subgraph.in_degree(n),
            out_degree=call_subgraph.out_degree(n),
            symbol_count=1,
            summary=sym_node_map[n].summary,
        )
        for n in call_subgraph.nodes()
    ]
    call_edges = [
        GraphEdge(source=u, target=v, kind="calls", label="calls")
        for u, v in call_subgraph.edges()
    ]
    call_graph_data = GraphData(nodes=call_nodes, edges=call_edges)

    # Detect entry points & trace workflows
    workflows, entry_points = _trace_workflows(
        repo_id=repo_id,
        modules=list(module_docs_map.values()),
        mod_graph=mod_graph,
        call_graph=call_graph,
        sym_node_map=sym_node_map,
    )

    arch_mermaid = _build_architecture_mermaid(list(module_docs_map.values()), mod_graph)

    return (
        list(module_docs_map.values()),
        module_graph_data,
        call_graph_data,
        workflows,
        arch_mermaid,
        entry_points,
    )


def _classify_entry(sym: SymbolDoc, mod: ModuleDoc) -> Optional[tuple[str, str]]:
    """Return (category, title) if symbol looks like an entry point."""
    decs = " ".join(sym.decorators).lower()
    fname = Path(mod.file_path).name.lower()
    sname = sym.name.lower()

    if any(k in decs for k in ("app.get", "app.post", "app.put", "app.delete", "router.get", "router.post", "router.put", "router.delete", "route(")):
        return "api", f"API Endpoint: {sym.name}"
    if fname in ("route.ts", "route.js") and sname in ("get", "post", "put", "delete", "patch"):
        return "api", f"Route Handler: {mod.file_path} ({sym.name})"
    if fname in ("page.tsx", "page.jsx", "app.tsx", "app.jsx") and sname in ("default", "home", "page", "app"):
        return "ui", f"UI Entry: {mod.file_path}"
    if sname in ("main", "cli", "run_app", "start_server") or fname in ("main.py", "cli.py", "manage.py", "server.py", "index.ts", "index.js"):
        if sname in ("main", "cli", "run", "start", "handler", "serve") or len(sym.calls) >= 2:
            return "cli", f"Entry Flow: {mod.file_path} -> {sym.name}"
    return None


def _trace_workflows(
    repo_id: str,
    modules: list[ModuleDoc],
    mod_graph: nx.DiGraph,
    call_graph: nx.DiGraph,
    sym_node_map: dict[str, SymbolDoc],
) -> tuple[list[WorkflowDoc], list[str]]:
    candidates: list[tuple[int, str, str, str]] = []  # (priority, category, title, node_key)
    entry_points: list[str] = []

    mod_map = {m.file_path: m for m in modules}

    for node_key, sym in sym_node_map.items():
        mod = mod_map[sym.file_path]
        classified = _classify_entry(sym, mod)
        reach = len(nx.descendants(call_graph, node_key)) if node_key in call_graph else 0
        if classified:
            cat, title = classified
            candidates.append((100 + reach, cat, title, node_key))
            entry_points.append(f"{sym.file_path}::{sym.qualified_name}")
        elif call_graph.in_degree(node_key) == 0 and call_graph.out_degree(node_key) >= 2:
            candidates.append((20 + reach, "pipeline", f"Pipeline: {sym.qualified_name}", node_key))

    # Deduplicate and pick top 8 richest workflows
    candidates.sort(key=lambda x: x[0], reverse=True)
    workflows: list[WorkflowDoc] = []
    seen_roots: set[str] = set()

    for _, cat, title, root_key in candidates:
        if root_key in seen_roots:
            continue
        seen_roots.add(root_key)
        if len(workflows) >= 8:
            break

        # BFS up to depth 4, max 10 nodes
        visited_order: list[str] = []
        edges_in_wf: list[tuple[str, str]] = []
        queue: list[tuple[str, int]] = [(root_key, 0)]
        seen_local: set[str] = {root_key}

        while queue and len(visited_order) < 10:
            curr, depth = queue.pop(0)
            visited_order.append(curr)
            if depth >= 4:
                continue
            for nxt in list(call_graph.successors(curr))[:4]:
                edges_in_wf.append((curr, nxt))
                if nxt not in seen_local:
                    seen_local.add(nxt)
                    queue.append((nxt, depth + 1))

        steps: list[WorkflowStep] = []
        for idx, nk in enumerate(visited_order, start=1):
            s = sym_node_map[nk]
            action = s.summary or f"Executes `{s.signature}`"
            steps.append(
                WorkflowStep(
                    step_number=idx,
                    module_path=s.file_path,
                    symbol_name=s.qualified_name,
                    action=action,
                    line=s.start_line,
                )
            )

        # If call graph had only 1 node, fall back to module dependency neighbors for context
        if len(steps) == 1:
            root_sym = sym_node_map[root_key]
            for idx, dep_mod in enumerate(list(mod_graph.successors(root_sym.file_path))[:4], start=2):
                steps.append(
                    WorkflowStep(
                        step_number=idx,
                        module_path=dep_mod,
                        symbol_name=Path(dep_mod).stem,
                        action=f"Delegates to module `{dep_mod}`",
                        line=1,
                    )
                )

        mermaid = _build_workflow_mermaid(visited_order, edges_in_wf, sym_node_map, steps)
        wf_id = make_id("wf", repo_id, root_key)
        workflows.append(
            WorkflowDoc(
                id=wf_id,
                repo_id=repo_id,
                title=title,
                entry_point=root_key,
                category=cat,  # type: ignore[arg-type]
                summary=f"Traces execution starting from `{sym_node_map[root_key].qualified_name}` in `{sym_node_map[root_key].file_path}` across {len(steps)} steps.",
                steps=steps,
                mermaid_diagram=mermaid,
            )
        )

    # Fallback: if no function-level workflows were found, synthesize module-level architecture flow
    if not workflows and modules:
        top_mods = sorted(modules, key=lambda m: mod_graph.out_degree(m.file_path), reverse=True)[:5]
        steps = [
            WorkflowStep(
                step_number=i,
                module_path=m.file_path,
                symbol_name=m.exports[0] if m.exports else Path(m.file_path).stem,
                action=m.summary or f"Processes module `{m.file_path}`",
                line=1,
            )
            for i, m in enumerate(top_mods, start=1)
        ]
        lines = ["flowchart LR"]
        for i in range(len(steps) - 1):
            a = _mermaid_id(steps[i].module_path)
            b = _mermaid_id(steps[i + 1].module_path)
            lines.append(f'    {a}["{_safe_label(steps[i].module_path)}"] --> {b}["{_safe_label(steps[i + 1].module_path)}"]')
        if len(steps) == 1:
            a = _mermaid_id(steps[0].module_path)
            lines.append(f'    {a}["{_safe_label(steps[0].module_path)}"]')
        workflows.append(
            WorkflowDoc(
                id=make_id("wf", repo_id, "core-flow"),
                repo_id=repo_id,
                title="Core Module Flow",
                entry_point=steps[0].module_path,
                category="core",
                summary="High-level flow across primary repository modules.",
                steps=steps,
                mermaid_diagram="\n".join(lines),
            )
        )

    return workflows, list(dict.fromkeys(entry_points))[:12]


def _build_workflow_mermaid(
    nodes: list[str],
    edges: list[tuple[str, str]],
    sym_node_map: dict[str, SymbolDoc],
    steps: list[WorkflowStep],
) -> str:
    lines = ["flowchart LR"]
    if edges:
        declared: set[str] = set()
        for src, dst in edges[:16]:
            s_id = _mermaid_id(src)
            d_id = _mermaid_id(dst)
            s_sym = sym_node_map[src]
            d_sym = sym_node_map[dst]
            if s_id not in declared:
                lines.append(f'    {s_id}["{_safe_label(s_sym.qualified_name)}\\n({Path(s_sym.file_path).name})"]')
                declared.add(s_id)
            if d_id not in declared:
                lines.append(f'    {d_id}["{_safe_label(d_sym.qualified_name)}\\n({Path(d_sym.file_path).name})"]')
                declared.add(d_id)
            lines.append(f"    {s_id} --> {d_id}")
    else:
        for i, st in enumerate(steps):
            nid = _mermaid_id(f"{st.module_path}_{st.symbol_name}_{i}")
            lines.append(f'    {nid}["{_safe_label(st.symbol_name)}\\n({Path(st.module_path).name})"]')
            if i > 0:
                prev_st = steps[i - 1]
                prev_id = _mermaid_id(f"{prev_st.module_path}_{prev_st.symbol_name}_{i - 1}")
                lines.append(f"    {prev_id} --> {nid}")
    return "\n".join(lines)


def _build_architecture_mermaid(modules: list[ModuleDoc], mod_graph: nx.DiGraph) -> str:
    # Keep top ~22 most connected modules for a readable architecture diagram
    ranked = sorted(
        modules,
        key=lambda m: (mod_graph.degree(m.file_path), len(m.symbols), m.lines_of_code),
        reverse=True,
    )[:22]
    keep = {m.file_path for m in ranked}

    groups: dict[str, list[ModuleDoc]] = {}
    for m in ranked:
        grp = m.file_path.split("/")[0] if "/" in m.file_path else "root"
        groups.setdefault(grp, []).append(m)

    lines = ["flowchart TD"]
    for grp, mods in groups.items():
        grp_id = _mermaid_id(f"grp_{grp}")
        lines.append(f'    subgraph {grp_id}["{_safe_label(grp)}"]')
        for m in mods:
            mid = _mermaid_id(m.file_path)
            lines.append(f'        {mid}["{_safe_label(Path(m.file_path).name)}"]')
        lines.append("    end")

    edge_count = 0
    for u, v in mod_graph.edges():
        if u in keep and v in keep:
            lines.append(f"    {_mermaid_id(u)} --> {_mermaid_id(v)}")
            edge_count += 1
            if edge_count >= 40:
                break

    return "\n".join(lines)
