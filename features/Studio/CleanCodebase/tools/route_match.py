"""For every (method, path) in the app's OpenAPI, which endpoint does routing pick?

usage: python route_match.py <backend_dir> <out.json>
Path params are filled with a sample value so static and dynamic paths that
could collide (e.g. /projects/retention vs /projects/{project_id}) are probed
with the literal text of the other path too.
"""
import json
import re
import sys

sys.path.insert(0, sys.argv[1])
from starlette.routing import Match  # noqa: E402

from app.main import app  # noqa: E402

spec = app.openapi()
templates = [(m.upper(), p) for p, ops in spec["paths"].items() for m in ops]
literal_segments = {seg for _, p in templates for seg in p.split("/") if seg and "{" not in seg}


def concrete(path: str, fill: str) -> str:
    return re.sub(r"\{[^}]+\}", fill, path)


def resolve(method: str, path: str):
    scope = {"type": "http", "method": method, "path": path, "root_path": "", "headers": [], "query_string": b""}
    partial = None
    for route in app.routes:
        match, child = route.matches(scope)
        if match == Match.FULL:
            ep = child.get("endpoint")
            return getattr(ep, "__name__", repr(ep))
        if match == Match.PARTIAL and partial is None:
            partial = child.get("endpoint")
    return f"PARTIAL:{getattr(partial, '__name__', partial)}" if partial else None


probes = set()
for method, path in templates:
    probes.add((method, concrete(path, "123")))
    if "{" not in path:
        continue
    parts = path.split("/")
    for other_method, other in templates:  # literal words of same-shaped paths, in param slots
        other_parts = other.split("/")
        if other_method != method or len(other_parts) != len(parts):
            continue
        filled = [o if ("{" in s and "{" not in o) else (s if "{" not in s else "123") for s, o in zip(parts, other_parts)]
        probes.add((method, "/".join(filled)))
result = {f"{m} {p}": resolve(m, p) for m, p in sorted(probes)}
json.dump(result, open(sys.argv[2], "w", encoding="utf-8"), indent=0, sort_keys=True)
print(len(result), "probes")
