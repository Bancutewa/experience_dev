"""List function-level `from app... import` / `import app...` statements under a folder."""
import ast, pathlib, sys, collections
root = pathlib.Path(sys.argv[1])
count = collections.Counter()
for f in sorted(root.rglob("*.py")):
    tree = ast.parse(f.read_text(encoding="utf-8"))
    for fn in ast.walk(tree):
        if not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        for n in ast.walk(fn):
            if isinstance(n, ast.ImportFrom) and (n.module or "").startswith("app"):
                count[(str(f.relative_to(root)), n.module + " :: " + ",".join(a.name for a in n.names))] += 1
            elif isinstance(n, ast.Import):
                for a in n.names:
                    if a.name.startswith("app"):
                        count[(str(f.relative_to(root)), a.name)] += 1
for (f, m), c in sorted(count.items()):
    print(f"{c:3d}  {f}  <-  {m}")
