"""Hoist function-level imports whose module is in TARGETS to module top (after the last top-level import).
usage: hoist_imports.py <file>...   prints what moved; a removed import leaves `pass` only if the body would be empty."""
import ast, pathlib, sys
TARGETS = {
    ("app.services.projects.studio", "document"), ("app.services.projects.studio", "tracks"),
    ("app.models.asset", None), ("app.models.billing", None), ("app.models.studio", None),
    ("app.models.project", None), ("app.application.media_access", None),
}
def wanted(n):
    return any(n.module == m and (name is None or all(a.name == name for a in n.names)) for m, name in TARGETS)
for path in sys.argv[1:]:
    p = pathlib.Path(path); src = p.read_text(encoding="utf-8"); tree = ast.parse(src)
    lines = src.splitlines(keepends=True)
    top = {(n.module, a.name, a.asname) for n in tree.body if isinstance(n, ast.ImportFrom) for a in n.names}
    remove, add = [], []
    for fn in ast.walk(tree):
        if not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        for n in ast.walk(fn):
            if isinstance(n, ast.ImportFrom) and wanted(n):
                remove.append(n)
                for a in n.names:
                    key = (n.module, a.name, a.asname)
                    if key not in top and key not in add:
                        add.append(key)
    if not remove:
        continue
    # parent bodies: make sure we never empty one
    parents = {}
    for node in ast.walk(tree):
        for field in ("body", "orelse", "finalbody"):
            value = getattr(node, field, None)
            for child in (value if isinstance(value, list) else []):
                parents[child] = (node, field)
    for n in sorted(remove, key=lambda n: -n.lineno):
        node, field = parents[n]
        siblings = getattr(node, field)
        indent = lines[n.lineno - 1][: len(lines[n.lineno - 1]) - len(lines[n.lineno - 1].lstrip())]
        alive = [s for s in siblings if s not in remove]
        repl = [indent + "pass\n"] if not alive and n is siblings[0] else []
        lines[n.lineno - 1 : n.end_lineno] = repl
    out = "".join(lines)
    t2 = ast.parse(out)
    last = max(n.end_lineno for n in t2.body if isinstance(n, (ast.Import, ast.ImportFrom)))
    new = [f"from {m} import {a}" + (f" as {al}" if al else "") + "\n" for m, a, al in add]
    ol = out.splitlines(keepends=True); ol[last:last] = new
    p.write_text("".join(ol), encoding="utf-8")
    print(f"{path}: removed {len(remove)} lazy, added {len(new)} top: {[l.strip() for l in new]}")
