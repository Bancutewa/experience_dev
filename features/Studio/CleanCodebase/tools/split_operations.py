"""Step 4: split services/projects/studio/operations.py into the operations/ package.

Top-level blocks are copied verbatim (with their leading comments), in source order.
Each part gets the original import header (pruned later) plus explicit
`from .<part> import ...` for names defined in a lower part.
usage: python split_operations.py <backend_dir>
"""
import ast, pathlib, sys

ROOT = pathlib.Path(sys.argv[1])
PKG = ROOT / "app/services/projects/studio/operations"
SRC = ROOT / "app/services/projects/studio/operations.py"
text = SRC.read_text(encoding="utf-8")
lines = text.splitlines(keepends=True)
tree = ast.parse(text)

ORDER = ["inputs", "knowledge", "render_plan", "billing", "dispatch", "runner", "service"]
RANGES = [(96, "billing"), (466, "knowledge"), (799, "billing"), (1090, "inputs"), (1495, "dispatch"),
          (1828, "render_plan"), (2195, "service"), (2449, "runner"), (3444, "service")]
OVERRIDE = {n: "inputs" for n in (
    "_bound_session_factory", "_automation_denied", "_resolve_effective_translate_style", "_is_visual_ocr",
    "_ocr_job_config", "_whisper_user_config", "_whisper_job_config", "subtitle_region_job_config", "translate_mode")}
DOCS = {
    "inputs": "What an operation reads before it runs: request validation, the operation it depends on,\nits stored output, dub segments, S3 asset refs, compute job configs, DB session helper.",
    "knowledge": "Translation knowledge: dialogue analysis, speaker context, overrides fingerprint.",
    "render_plan": "Render layers: which tracks/clips go into the render, and the render compute job.",
    "billing": "Credits for Studio operations: quantity, quote resolution, reserve/settle/release,\nand which Automation Plan step may authorize a charge.",
    "dispatch": "Hand an operation to the compute plane (RabbitMQ): job configs per node, publish, failure paths.",
    "runner": "Run an operation: background thread, per-node execution, progress, cancel watch, failure persistence.",
    "service": "Studio operation use-cases called by routers: create, import, delete, startup recovery.",
}

def part_of(line):
    p = None
    for start, name in RANGES:
        if line >= start:
            p = name
    return p

def names_of(n):
    if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        return [n.name]
    if isinstance(n, ast.Assign):
        return [t.id for t in n.targets if isinstance(t, ast.Name)]
    if isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name):
        return [n.target.id]
    return []

body = tree.body
first = next(i for i, n in enumerate(body) if n.lineno >= 96)
# header: everything before the first block, minus the module docstring and the logger line
header_lines = lines[: body[first - 1].end_lineno]
header = "".join(header_lines)
doc = ast.get_docstring(tree)
assert header.startswith('"""')
header = header.split('"""', 2)[2].lstrip("\n")

segs = {p: [] for p in ORDER}
owner = {}
prev_end = body[first - 1].end_lineno
for n in body[first:]:
    nms = names_of(n)
    p = part_of(n.lineno)
    if nms and nms[0] in OVERRIDE:
        p = OVERRIDE[nms[0]]
    for nm in nms:
        owner[nm] = p
    segs[p].append((n, "".join(lines[prev_end: n.end_lineno])))
    prev_end = n.end_lineno
assert not "".join(lines[prev_end:]).strip(), "trailing code"

PKG.mkdir(parents=True, exist_ok=True)
for p in ORDER:
    used = set()
    for n, _ in segs[p]:
        used |= {x.id for x in ast.walk(n) if isinstance(x, ast.Name)}
    deps = {}
    for nm in sorted(used):
        o = owner.get(nm)
        if o and o != p:
            assert ORDER.index(o) < ORDER.index(p), (p, nm, o)
            deps.setdefault(o, []).append(nm)
    sib = ""
    for o in ORDER:
        if o in deps:
            names = deps[o]
            one = f"from .{o} import {', '.join(names)}\n"
            sib += one if len(one) <= 101 else f"from .{o} import (\n" + "".join(f"    {x},\n" for x in names) + ")\n"
    code = "".join(s for _, s in segs[p]).lstrip("\n")
    out = f'"""{DOCS[p]}"""\n' + header.rstrip("\n") + "\n" + sib + "\n\n" + code.rstrip("\n") + "\n"
    (PKG / f"{p}.py").write_text(out, encoding="utf-8")
    print(f"{p:12} {len(segs[p]):3} blocks, imports from {sorted(deps)}")
import json
json.dump(owner, open(sys.argv[2], "w"), indent=0, sort_keys=True)
