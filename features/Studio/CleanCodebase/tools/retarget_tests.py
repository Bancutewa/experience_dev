"""Step 4: point tests at the operations/ file that defines or looks up a name.

- setattr(ops, "X", ...) / patch.object(ops, "X")   -> ops.<file that looks X up>
- ops.<name not exported by operations/__init__>     -> ops.<file that defines it>
- from ...operations import _private                 -> from ...operations.<file> import _private
- "app.services.projects.studio.operations.X..."     -> "...operations.<file>.X..."
usage: python retarget_tests.py <backend_dir> <owner.json>
"""
import ast, json, pathlib, sys, collections

ROOT = pathlib.Path(sys.argv[1])
MOD = "app.services.projects.studio.operations"
PKG = ROOT / "app/services/projects/studio/operations"
owner = json.load(open(sys.argv[2]))
owner = {{"_operation_output": "operation_output", "_release_studio_charge": "release_studio_charge"}.get(k, k): v for k, v in owner.items()}
init = ast.parse((PKG / "__init__.py").read_text(encoding="utf-8"))
exported = {a.asname or a.name for n in init.body if isinstance(n, ast.ImportFrom) for a in n.names}
lookup = collections.defaultdict(set); bound = collections.defaultdict(set)
for f in PKG.glob("*.py"):
    if f.name == "__init__.py": continue
    t = ast.parse(f.read_text(encoding="utf-8"))
    for n in ast.walk(t):
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load): lookup[n.id].add(f.stem)
    for n in t.body:
        if isinstance(n, (ast.Import, ast.ImportFrom)):
            for a in n.names: bound[(a.asname or a.name).split(".")[0]].add(f.stem)
PATCH_SITE = {"_bound_session_factory": "runner"}  # the test targets _persist_failure (runner)

def patch_site(name):
    if name in PATCH_SITE: return PATCH_SITE[name]
    sites = sorted(lookup[name] & (bound[name] | {owner.get(name)}))
    assert len(sites) == 1, (name, sites)
    return sites[0]

def home(name):
    if name in owner: return owner[name]
    sites = sorted(bound[name]); assert sites, name
    return sites[0]

changed, notes = [], collections.Counter()
for p in sorted((ROOT / "tests").rglob("*.py")):
    src = p.read_text(encoding="utf-8")
    t = ast.parse(src)
    aliases = {a.asname or a.name for n in ast.walk(t) if isinstance(n, ast.ImportFrom) and n.module == "app.services.projects.studio" for a in n.names if a.name == "operations"}
    inserts, repl = [], []  # inserts: (line, bytecol, text); repl: (start line, end line, text)
    patch_args = set()
    for n in ast.walk(t):
        if isinstance(n, ast.Call) and len(n.args) >= 2 and isinstance(n.args[0], ast.Name) and n.args[0].id in aliases \
                and isinstance(n.args[1], ast.Constant) and isinstance(n.func, ast.Attribute) and n.func.attr in ("setattr", "object"):
            site = patch_site(n.args[1].value)
            inserts.append((n.args[0].end_lineno, n.args[0].end_col_offset, "." + site)); patch_args.add(id(n.args[0]))
            notes["patch"] += 1
    for n in ast.walk(t):
        if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id in aliases:
            if n.attr in exported or n.attr in ("inputs", "knowledge", "render_plan", "billing", "dispatch", "runner", "service"):
                continue
            inserts.append((n.value.end_lineno, n.value.end_col_offset, "." + home(n.attr))); notes["attr"] += 1
        if isinstance(n, ast.ImportFrom) and n.module == MOD:
            keep = [a for a in n.names if a.name in exported]
            moved = collections.defaultdict(list)
            for a in n.names:
                if a.name not in exported: moved[home(a.name)].append(a.name + (f" as {a.asname}" if a.asname else ""))
            if moved:
                ind = " " * n.col_offset
                out = []
                if keep: out.append(f"{ind}from {MOD} import " + ", ".join(a.name + (f" as {a.asname}" if a.asname else "") for a in keep))
                out += [f"{ind}from {MOD}.{m} import {', '.join(v)}" for m, v in sorted(moved.items())]
                repl.append((n.lineno, n.end_lineno, "\n".join(out))); notes["from-import"] += 1
        if isinstance(n, ast.Constant) and isinstance(n.value, str) and n.value.startswith(MOD + "."):
            name = n.value[len(MOD) + 1:].split(".")[0]
            if name not in ("inputs", "knowledge", "render_plan", "billing", "dispatch", "runner", "service"):
                new = n.value.replace(MOD + ".", f"{MOD}.{patch_site(name)}.", 1)
                inserts.append((n.lineno, None, (n.value, new))); notes["string"] += 1
    if not inserts and not repl: continue
    lines = src.splitlines(keepends=True)
    for ln, col, txt in sorted(inserts, key=lambda x: (x[0], x[1] if x[1] is not None else -1), reverse=True):
        if col is None:
            old, new = txt; assert old in lines[ln - 1]; lines[ln - 1] = lines[ln - 1].replace(old, new, 1); continue
        b = lines[ln - 1].encode("utf-8"); lines[ln - 1] = (b[:col] + txt.encode() + b[col:]).decode("utf-8")
    for s, e, txt in sorted(repl, reverse=True):
        lines[s - 1:e] = [txt + "\n"]
    p.write_text("".join(lines), encoding="utf-8"); changed.append(p.name)
print(len(changed), "test files;", dict(notes))
