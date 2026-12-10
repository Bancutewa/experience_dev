"""Drop unused names from top-level import statements (rewrites in place).

usage: python prune_imports.py file.py [...]
Keeps `from __future__ import annotations`. Rewrites each pruned
statement in the same style: one line if short, else parenthesised.
"""
import ast
import sys
from pathlib import Path


def used_names(tree: ast.AST) -> set[str]:
    return {n.id for n in ast.walk(tree) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)}


def render(node, kept) -> str:
    if isinstance(node, ast.Import):
        return "\n".join(
            f"import {a.name}" + (f" as {a.asname}" if a.asname else "") for a in kept
        )
    parts = [a.name + (f" as {a.asname}" if a.asname else "") for a in kept]
    head = f"from {'.' * node.level}{node.module or ''} import "
    one = head + ", ".join(parts)
    if len(one) <= 88:
        return one
    return head + "(\n" + "".join(f"    {p},\n" for p in parts) + ")"


for arg in sys.argv[1:]:
    path = Path(arg)
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    tree = ast.parse(text)
    used = used_names(tree)
    edits = []
    for node in tree.body:
        if not isinstance(node, (ast.Import, ast.ImportFrom)):
            continue
        if isinstance(node, ast.ImportFrom) and node.module == "__future__":
            continue
        kept = [a for a in node.names if (a.asname or a.name).split(".")[0] in used]
        if len(kept) == len(node.names):
            continue
        edits.append((node.lineno - 1, node.end_lineno, render(node, kept) if kept else None))
    for start, end, new in reversed(edits):
        lines[start:end] = [new] if new is not None else []
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{path.name}: pruned {len(edits)} statements")
