"""Slice top-level defs/classes/assignments out of a module, verbatim.

usage: python split_router.py <source.py> <out.py> <header.txt> name [name ...]
Writes header, then each named top-level node (with decorators and the
comment lines directly above it) in source order, separated by two blank lines.
"""
import ast
import sys
from pathlib import Path

src_path, out_path, header_path, *names = sys.argv[1:]
source = Path(src_path).read_text(encoding="utf-8")
lines = source.splitlines()
tree = ast.parse(source)

def node_names(node):
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        return [node.name]
    if isinstance(node, ast.Assign):
        return [t.id for t in node.targets if isinstance(t, ast.Name)]
    if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
        return [node.target.id]
    return []

wanted = set(names)
found = set()
chunks = []
for node in tree.body:
    hit = [n for n in node_names(node) if n in wanted]
    if not hit:
        continue
    found.update(hit)
    start = min([node.lineno] + [d.lineno for d in getattr(node, "decorator_list", [])]) - 1
    # include contiguous comment lines right above
    while start > 0 and lines[start - 1].lstrip().startswith("#"):
        start -= 1
    end = node.end_lineno
    chunks.append("\n".join(lines[start:end]))

missing = wanted - found
if missing:
    sys.exit(f"missing: {sorted(missing)}")

header = Path(header_path).read_text(encoding="utf-8").rstrip("\n")
Path(out_path).write_text(header + "\n\n\n" + "\n\n\n".join(chunks) + "\n", encoding="utf-8")
print(f"{out_path}: {len(chunks)} blocks")
