"""Step 3: point imports / dotted strings of Studio use-case modules at services/projects/studio/.

Local bound names are kept (``import ... as <old name>``) so no function body changes.
usage: python move_services.py <backend_dir>   (run after the git mv)
"""
import ast, pathlib, re, sys

ROOT = pathlib.Path(sys.argv[1])
NEW_PKG = "app.services.projects.studio"
MOVES = {  # (old package, old module) -> new module name
    ("app.application", "studio_automation"): "automation",
    ("app.application", "studio_automation_cancel"): "automation_cancel",
    ("app.application", "studio_automation_runner"): "automation_runner",
    ("app.application", "studio_document"): "document",
    ("app.application", "studio_media_upload"): "media_upload",
    ("app.application", "studio_operations"): "operations",
    ("app.application", "studio_preview_mix"): "preview_mix",
    ("app.application", "studio_profile_apply"): "profile_apply",
    ("app.application", "studio_project_import"): "project_import",
    ("app.application", "studio_shorten"): "shorten",
    ("app.application", "studio_shorten_billing"): "shorten_billing",
    ("app.application", "studio_tracks"): "tracks",
    ("app.application", "subtitle_region_apply"): "subtitle_region",
    ("app.services", "studio_nodes"): "nodes",
}
FULL = {f"{pkg}.{mod}": f"{NEW_PKG}.{new}" for (pkg, mod), new in MOVES.items()}
# names re-exported by the removed compat facade app/services/projects.py
FACADE = {}
for mod, names in {
    "app.application.create_project": "create_from_upload create_from_url detect_platform validate_upload",
    "app.application.highlights_render": "create_highlight request_render update_highlight",
    "app.application.project_lifecycle": "PAUSEABLE_STATUSES pause_project rerun_project resume_project retry_project _rerun_analyze",
    "app.application.project_titles": "is_default_like_title maybe_refresh_title_from_metadata resolve_project_title title_from_filename title_from_metadata title_from_url update_project_title",
}.items():
    for n in names.split():
        FACADE[n] = mod


def alias(name, asname):
    return name + (f" as {asname}" if asname else "")


def render(indent, module, parts):
    one = f"{indent}from {module} import {', '.join(parts)}"
    if len(one) <= 100:
        return one
    return f"{indent}from {module} import (\n" + "".join(f"{indent}    {p},\n" for p in parts) + f"{indent})"


def rewrite_node(n, indent):
    out = []
    if isinstance(n, ast.ImportFrom) and n.module == "app.services.projects":
        groups = {}
        for a in n.names:
            groups.setdefault(FACADE[a.name], []).append(alias(a.name, a.asname))
        return [render(indent, m, ps) for m, ps in sorted(groups.items())]
    if isinstance(n, ast.ImportFrom) and n.module in FULL:
        return [render(indent, FULL[n.module], [alias(a.name, a.asname) for a in n.names])]
    if isinstance(n, ast.ImportFrom) and n.module in ("app.application", "app.services"):
        keep, moved = [], []
        for a in n.names:
            new = MOVES.get((n.module, a.name))
            if new:
                moved.append(f"{indent}from {NEW_PKG} import {new} as {a.asname or a.name}")
            else:
                keep.append(alias(a.name, a.asname))
        if not moved:
            return None
        if keep:
            out.append(render(indent, n.module, keep))
        return out + moved
    if isinstance(n, ast.Import) and any(a.name in FULL for a in n.names):
        return [f"{indent}import {FULL.get(a.name, a.name)}" + (f" as {a.asname}" if a.asname else "") for a in n.names]
    return None


DOTTED = re.compile(r"\b(" + "|".join(re.escape(k) for k in sorted(FULL, key=len, reverse=True)) + r")\b")
PATHS = {f"{pkg.split('.')[1]}/{mod}.py": f"services/projects/studio/{new}.py" for (pkg, mod), new in MOVES.items()}
PATHRE = re.compile(r"(?<![\w/])(?:app/)?(" + "|".join(re.escape(k) for k in sorted(PATHS, key=len, reverse=True)) + r")")

changed = []
for root in ("app", "tests", "scripts", "platform_contract"):
    for p in sorted((ROOT / root).rglob("*.py")):
        src = p.read_text(encoding="utf-8")
        try:
            tree = ast.parse(src)
        except SyntaxError:
            continue
        edits = []
        for n in ast.walk(tree):
            if isinstance(n, (ast.Import, ast.ImportFrom)):
                new = rewrite_node(n, " " * n.col_offset)
                if new is not None:
                    edits.append((n.lineno, n.end_lineno, "\n".join(new)))
        lines = src.splitlines(keepends=True)
        for start, end, new in sorted(edits, reverse=True):
            tail = lines[end - 1].rstrip("\r\n")
            assert tail.endswith((")", tail.split()[-1])), (p, start)
            lines[start - 1: end] = [new + "\n"]
        out = "".join(lines)
        out = DOTTED.sub(lambda m: FULL[m.group(1)], out)
        out = PATHRE.sub(lambda m: m.group(0).replace(m.group(1), PATHS[m.group(1)]), out)
        if out != src:
            p.write_text(out, encoding="utf-8")
            changed.append(p.relative_to(ROOT).as_posix())
print(len(changed), "files changed")
