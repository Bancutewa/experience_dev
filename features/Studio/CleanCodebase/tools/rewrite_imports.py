"""Point `from app.models.schemas|project import X` at the module that now defines X."""
import ast, pathlib, sys

ROOT = pathlib.Path(sys.argv[1])
NEW = {
    "app.schemas.projects.projects": "app/schemas/projects/projects.py",
    "app.schemas.projects.studio.document": "app/schemas/projects/studio/document.py",
    "app.schemas.projects.studio.operations": "app/schemas/projects/studio/operations.py",
}
home = {}
for mod, f in NEW.items():
    t = ast.parse((ROOT / f).read_text(encoding="utf-8"))
    for n in t.body:
        nm = getattr(n, "name", None)
        if nm is None and isinstance(n, (ast.Assign, ast.AnnAssign)):
            tg = n.targets[0] if isinstance(n, ast.Assign) else n.target
            nm = getattr(tg, "id", None)
        if nm:
            home[nm] = mod

def render(indent, module, aliases):
    parts = [a.name + (f" as {a.asname}" if a.asname else "") for a in aliases]
    one = f"{indent}from {module} import {', '.join(parts)}"
    if len(one) <= 100:
        return one
    return f"{indent}from {module} import (\n" + "".join(f"{indent}    {p},\n" for p in parts) + f"{indent})"

changed = []
for root in ("app", "tests", "scripts"):
    for p in sorted((ROOT / root).rglob("*.py")):
        src = p.read_text(encoding="utf-8")
        tree = ast.parse(src)
        edits = []
        for n in ast.walk(tree):
            if not (isinstance(n, ast.ImportFrom) and n.module in ("app.models.schemas", "app.models.project")):
                continue
            moved = [a for a in n.names if a.name in home]
            if not moved:
                continue
            keep = [a for a in n.names if a.name not in home]
            indent = " " * n.col_offset
            groups = {}
            for a in moved:
                groups.setdefault(home[a.name], []).append(a)
            out = []
            if keep:
                out.append(render(indent, n.module, keep))
            for mod in sorted(groups):
                out.append(render(indent, mod, sorted(groups[mod], key=lambda a: a.name)))
            edits.append((n.lineno, n.end_lineno, "\n".join(out)))
        if not edits:
            continue
        lines = src.splitlines(keepends=True)
        for start, end, new in sorted(edits, reverse=True):
            first = lines[start - 1]
            lines[start - 1: end] = [new + "\n"]
            # keep indentation of the original first line
        p.write_text("".join(lines), encoding="utf-8")
        changed.append(p.relative_to(ROOT).as_posix())
print(len(changed), "files"); print("\n".join(changed))
