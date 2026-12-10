"""Move top-level blocks of app/models/schemas.py verbatim into app/schemas/projects/."""
import ast, pathlib, re, sys

ROOT = pathlib.Path(sys.argv[1])
SRC = ROOT / "app/models/schemas.py"
text = SRC.read_text(encoding="utf-8")
lines = text.splitlines(keepends=True)
tree = ast.parse(text)

DOC_OPS = {"STUDIO_OPERATION_NODES", "validate_studio_operation_json", "StudioPreviewMixCreate",
           "StudioPreviewMixResponse", "StudioArtifactUrlResponse", "StudioOperationCreate",
           "StudioOperationResponse", "StudioShortenLine", "StudioShortenRequest"}
PROJECTS = {"validate_project_transcript_config", "AutomationTranslatePlan", "AutomationDubPlan",
            "AutomationSubtitleRegionPlan", "AutomationPlan", "build_automation_state",
            "StudioAudioMixInput", "ProjectCreate", "FolderCreate", "FolderPatch", "ProjectPatch",
            "ProjectBulkDelete", "RerunRequest"}
LEGACY_FIRST = "HighlightPatch"  # everything from here on stays, except PROJECTS / document names

def name_of(n):
    if hasattr(n, "name"):
        return n.name
    tg = n.targets[0] if isinstance(n, ast.Assign) else getattr(n, "target", None)
    return getattr(tg, "id", None)

body = tree.body
first_def = next(i for i, n in enumerate(body) if name_of(n) == "STUDIO_TOOLS")
header = "".join(lines[: body[first_def].lineno - 1])  # imports, kept for every module then pruned
dest = {"document": [], "operations": [], "projects": [], "keep": []}
prev_end = body[first_def - 1].end_lineno
seen_legacy = False
for n in body[first_def:]:
    nm = name_of(n)
    seg = "".join(lines[prev_end: n.end_lineno])
    prev_end = n.end_lineno
    seen_legacy = seen_legacy or nm == LEGACY_FIRST
    if nm in DOC_OPS:
        dest["operations"].append(seg)
    elif nm in PROJECTS:
        dest["projects"].append(seg)
    elif nm == "StudioSubtitleRegionModeUpdate" or not seen_legacy:
        dest["document"].append(seg)
    else:
        dest["keep"].append(seg)
tail = "".join(lines[prev_end:])

DOCSTR = {
    "document": '"""Studio document DTOs: segments, regions, tracks, draft body and patch."""\n',
    "operations": '"""Studio operation DTOs: create/response, preview mix, artifact URL, shorten."""\n',
    "projects": '"""Project DTOs: create/patch, folders, rerun, automation plan."""\n',
}
cross = {
    "operations": "from app.schemas.projects.studio.document import STUDIO_MAX_TRACKS\n",
    "document": "", "projects": "",
}
out = {
    "document": ROOT / "app/schemas/projects/studio/document.py",
    "operations": ROOT / "app/schemas/projects/studio/operations.py",
    "projects": ROOT / "app/schemas/projects/projects.py",
}
for key, path in out.items():
    path.parent.mkdir(parents=True, exist_ok=True)
    h = header.rstrip("\n") + "\n" + cross[key]
    path.write_text(DOCSTR[key] + h + "".join(dest[key]).rstrip("\n") + "\n", encoding="utf-8")
SRC.write_text(header + "".join(dest["keep"]).lstrip("\n") + tail, encoding="utf-8")
for k, v in dest.items():
    print(k, len(v), "blocks")
