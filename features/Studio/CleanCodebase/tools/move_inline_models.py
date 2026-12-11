"""Move named top-level classes (verbatim, with leading comments) from a router into a schema module.
usage: python move_inline_models.py <router.py> <schema.py> <dotted schema module> "<docstring>" Class1 Class2 ...
"""
import ast, pathlib, sys
router, schema, dotted, doc, *names = sys.argv[1:]
rp = pathlib.Path(router); text = rp.read_text(encoding="utf-8"); lines = text.splitlines(keepends=True)
tree = ast.parse(text)
body = tree.body
first_code = next(i for i, n in enumerate(body) if not isinstance(n, (ast.Import, ast.ImportFrom, ast.Expr)))
header = "".join(lines[body[0].end_lineno if isinstance(body[0], ast.Expr) else 0: body[first_code - 1].end_lineno])
moved, cut = [], []
for i, n in enumerate(body):
    if getattr(n, "name", None) in names:
        start = body[i - 1].end_lineno  # leading comments/blank lines belong to the class
        moved.append("".join(lines[start:n.end_lineno]).strip("\n"))
        cut.append((start, n.end_lineno))
assert len(moved) == len(names), (names, len(moved))
for s, e in sorted(cut, reverse=True):
    del lines[s:e]
out = "".join(lines)
imp = f"from {dotted} import " + ", ".join(sorted(names)) + "\n"
if len(imp) > 100:
    imp = f"from {dotted} import (\n" + "".join(f"    {n},\n" for n in sorted(names)) + ")\n"
last_imp = max(n.end_lineno for n in ast.parse(out).body if isinstance(n, (ast.Import, ast.ImportFrom)))
ol = out.splitlines(keepends=True); ol.insert(last_imp, imp); rp.write_text("".join(ol), encoding="utf-8")
sp = pathlib.Path(schema)
sp.write_text(f'"""{doc}"""\n' + header.lstrip("\n").rstrip("\n") + "\n\n\n" + "\n\n\n".join(moved) + "\n", encoding="utf-8")
print("moved", names)
