"""Names of services.projects.studio.operations used from outside, split by app/tests and access kind."""
import ast, pathlib, collections, json, sys
MOD = "app.services.projects.studio.operations"
use = collections.defaultdict(lambda: collections.defaultdict(set))  # name -> kind -> files
for root in ("app", "tests", "scripts"):
    for p in pathlib.Path(root).rglob("*.py"):
        rel = p.as_posix()
        if rel.startswith("app/services/projects/studio/operations"): continue
        try: t = ast.parse(p.read_text(encoding="utf-8"))
        except Exception: continue
        aliases = set()
        for n in ast.walk(t):
            if isinstance(n, ast.ImportFrom) and n.module == "app.services.projects.studio":
                for a in n.names:
                    if a.name == "operations": aliases.add(a.asname or a.name)
            if isinstance(n, ast.ImportFrom) and n.module == MOD:
                for a in n.names: use[a.name]["from-import"].add(rel)
        side = "app" if rel.startswith(("app/", "scripts/")) else "tests"
        for n in ast.walk(t):
            if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id in aliases:
                use[n.attr][f"{side}:attr"].add(rel)
            if isinstance(n, ast.Call) and getattr(n.func, "attr", getattr(n.func, "id", "")) in ("setattr", "object") and len(n.args) >= 2:
                tgt, nm = n.args[0], n.args[1]
                if isinstance(tgt, ast.Name) and tgt.id in aliases and isinstance(nm, ast.Constant):
                    use[nm.value][f"{side}:patch"].add(rel)
            if isinstance(n, ast.Constant) and isinstance(n.value, str) and n.value.startswith(MOD + "."):
                use[n.value[len(MOD) + 1:].split(".")[0]][f"{side}:patch-str"].add(rel)
out = {k: {kk: sorted(vv) for kk, vv in v.items()} for k, v in use.items()}
json.dump(out, open(sys.argv[1], "w"), indent=1, sort_keys=True)
for k in sorted(out):
    print(f"{k:42} " + "  ".join(f"{kk}={len(vv)}" for kk, vv in sorted(out[k].items())))
