import ast, pathlib, sys, collections
SRC = pathlib.Path("app/services/projects/studio/operations.py")
text = SRC.read_text(encoding="utf-8"); tree = ast.parse(text)
RANGES = [  # (first line, part) - a node goes to the last range starting at or before it
    (96, "billing"), (466, "knowledge"), (799, "billing"), (1090, "inputs"),
    (1495, "dispatch"), (1828, "render_plan"), (2195, "service"), (2449, "runner"), (3444, "service"),
]
def part_of(line):
    p = None
    for start, name in RANGES:
        if line >= start: p = name
    return p
def names_of(n):
    if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)): return [n.name]
    if isinstance(n, ast.Assign): return [t.id for t in n.targets if isinstance(t, ast.Name)]
    if isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name): return [n.target.id]
    return []
owner = {}; nodes = []
for n in tree.body:
    if isinstance(n, (ast.Import, ast.ImportFrom)) or n.lineno < 96: continue
    p = part_of(n.lineno); nodes.append((n, p))
    for nm in names_of(n): owner[nm] = p
edges = collections.defaultdict(lambda: collections.defaultdict(set))
for n, p in nodes:
    for x in ast.walk(n):
        if isinstance(x, ast.Name) and x.id in owner and owner[x.id] != p:
            edges[p][owner[x.id]].add(x.id)
for a in sorted(edges):
    for b in sorted(edges[a]):
        print(f"{a:12} -> {b:12} {sorted(edges[a][b])}")
