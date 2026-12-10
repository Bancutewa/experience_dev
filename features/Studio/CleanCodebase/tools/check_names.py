"""Rough pyflakes stand-in: unused imports and possibly-undefined names.

usage: python check_names.py file.py [file.py ...]
"""
import ast
import builtins
import sys
from pathlib import Path

BUILTINS = set(dir(builtins)) | {"__file__", "__name__", "__doc__"}


def check(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    imported: dict[str, int] = {}
    bound: set[str] = set()
    loaded: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            for alias in node.names:
                name = (alias.asname or alias.name).split(".")[0]
                if name != "annotations":
                    imported[name] = node.lineno
                bound.add(name)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            bound.add(node.name)
        elif isinstance(node, ast.arg):
            bound.add(node.arg)
        elif isinstance(node, ast.Name):
            if isinstance(node.ctx, ast.Load):
                loaded.add(node.id)
            else:
                bound.add(node.id)
        elif isinstance(node, ast.ExceptHandler) and node.name:
            bound.add(node.name)
        elif isinstance(node, (ast.Global, ast.Nonlocal)):
            bound.update(node.names)
    # string annotations are not parsed; with `from __future__ import annotations`
    # annotations are still real AST nodes, so they count as loads above.
    problems = []
    for name, line in sorted(imported.items(), key=lambda kv: kv[1]):
        if name not in loaded:
            problems.append(f"{path}:{line}: unused import {name}")
    for name in sorted(loaded - bound - BUILTINS):
        problems.append(f"{path}: undefined name {name}")
    return problems


all_problems = []
for arg in sys.argv[1:]:
    all_problems += check(Path(arg))
print("\n".join(all_problems) or "ok")
