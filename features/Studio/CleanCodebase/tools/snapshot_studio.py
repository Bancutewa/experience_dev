"""Snapshot the HTTP responses of the routes touched by the refactor.

Run from backend/ (uses the suite's fixtures, nothing is added to the repo):

    SNAPSHOT_OUT=<file.json> python -m pytest -p tests.conftest <this file> -q -p no:cacheprovider

The output is compared before/after: same requests, same status + body.
Volatile values (ids, timestamps, signed query strings) are normalised.
"""
from __future__ import annotations

import json
import os
import re

from app.core.config import settings
from app.models.studio import StudioOperation
from app.storage.project_files import ProjectFiles

_TS = re.compile(r"^\d{4}-\d{2}-\d{2}T[\d:.+\-Z]+$")


def _norm(value, ids, key=""):
    if isinstance(value, dict):
        return {k: _norm(v, ids, k) for k, v in sorted(value.items())}
    if isinstance(value, list):
        return [_norm(v, ids, key) for v in value]
    if isinstance(value, str):
        if _TS.match(value):
            return "<ts>"
        value = re.sub(r"(?<=/projects/)(\d+)", lambda m: ids.get(m.group(1), m.group(1)), value)
        return re.sub(r"\?[^\"\s]*", "?<q>", value) if value.startswith("http") else value
    if isinstance(value, int) and not isinstance(value, bool) and (key == "id" or key.endswith("_id")):
        return ids.get(str(value), "<id>")
    return value


def test_snapshot(authed_client, project_factory, db_session):
    project = project_factory(workflow_type="studio", status="ready", stage="ready", duration_seconds=42)
    other = project_factory(workflow_type="studio", status="ready", stage="ready", duration_seconds=10)
    ids = {str(project.id): "<pid>", str(other.id): "<pid2>"}
    pid = project.id

    files = ProjectFiles(settings.storage_dir, pid).ensure()
    files.write_json("studio/transcript.json", {
        "language": "en",
        "segments": [{"id": "a", "start": 0, "end": 1, "text": "Hello"}, {"id": "b", "start": 1, "end": 2, "text": "World"}],
    })
    files.write_json("studio/translate.json", {
        "target_language": "vi", "source_operation_id": "op_whisper",
        "segments": [{"id": "a", "start": 0, "end": 1, "text": "Xin chao"}, {"id": "b", "start": 1, "end": 2, "text": "The gioi"}],
    })
    db_session.add_all([
        StudioOperation(id="op_whisper", project_id=pid, node="whisper", status="done", stage="completed",
                        output_json={"segments": 2}),
        StudioOperation(id="op_translate", project_id=pid, node="translate", status="done", stage="completed",
                        input_operation_id="op_whisper"),
        StudioOperation(id="op_tts", project_id=pid, node="tts", status="done", stage="completed",
                        output_json={"segments": []}),
        StudioOperation(id="op_failed", project_id=pid, node="render", status="failed", stage="failed",
                        error_code="render_failed", error_message="boom"),
    ])
    db_session.commit()

    base = f"/api/projects/{pid}"
    calls = [
        ("GET", "/api/projects", None),
        ("GET", "/api/projects/retention", None),
        ("GET", base, None),
        ("PATCH", base, {"title": "Renamed"}),
        ("GET", f"{base}/studio", None),
        ("GET", f"{base}/studio?tab=transcript", None),
        ("GET", f"{base}/studio?tab=translate", None),
        ("GET", f"{base}/studio?tab=bogus", None),
        ("PATCH", f"{base}/studio", {"base_revision": 0, "active_tool": "subtitles", "active_asset_id": None,
                                     "document": {"tracks": [], "dubSegments": [], "selected_segment_id": None,
                                                  "inspector": {"flipHorizontal": True}}}),
        ("PATCH", f"{base}/studio", {"base_revision": 0, "active_tool": "subtitles", "document": None}),
        ("GET", f"{base}/studio", None),
        ("PUT", f"{base}/studio/subtitle-region/mode", {"mode": "speech"}),
        ("POST", f"{base}/studio/automation/resume", None),
        ("POST", f"{base}/studio/automation/cancel", None),
        ("GET", f"{base}/studio/operations", None),
        ("GET", f"{base}/studio/operations/op_tts", None),
        ("GET", f"{base}/studio/operations/op_failed", None),
        ("GET", f"{base}/studio/operations/missing", None),
        ("GET", f"{base}/studio/operations/op_failed/artifact", None),
        ("GET", f"{base}/studio/operations/op_failed/artifact-url", None),
        ("GET", f"{base}/studio/operations/op_failed/segments-pack", None),
        ("GET", f"{base}/studio/preview-mix/nokey", None),
        ("GET", f"{base}/studio/export-zip", None),
        ("DELETE", f"{base}/studio/operations/missing", None),
        ("POST", f"{base}/studio/media-uploads/missing-token/parts", {"part_numbers": [1]}),
        ("POST", f"{base}/studio/media-uploads/missing-token/complete", None),
        ("DELETE", f"{base}/studio/media-uploads/missing-token", None),
        ("POST", f"{base}/studio/media-uploads/init", {"filename": "x.exe", "size_bytes": 10}),
        ("POST", f"{base}/studio/media-imports/quote", {"source_project_id": 999999}),
        ("POST", f"{base}/studio/profile-logos", {"profile_id": 999999}),
        ("GET", f"{base}/assets/missing.png", None),
        ("GET", f"{base}/studio/speakers", None),
        ("GET", f"{base}/studio/translation-context", None),
        ("GET", "/api/studio-profiles", None),
        ("GET", "/api/roi-preview/missing", None),
        ("GET", "/api/studio/transcript-languages", None),
        ("GET", "/api/studio/target-languages", None),
        ("GET", "/api/studio/visual-ocr-defaults", None),
        ("GET", "/api/tts/personas", None),
        ("GET", "/api/tts/personas?language=vi", None),
        ("GET", f"/api/projects/{other.id}", None),
        ("POST", f"{base}/retry", None),
        ("POST", f"{base}/pause", None),
        ("POST", f"{base}/resume", None),
        ("GET", f"{base}/poster", None),
        ("GET", f"{base}/download.zip", None),
        ("POST", f"{base}/highlights", {"start_seconds": 0, "end_seconds": 5}),
        ("GET", f"{base}/background-audio", None),
        ("GET", "/api/localization-variants/999999/voice-preview", None),
        ("POST", "/api/outputs/999999/retry", None),
    ]
    out = []
    for method, url, body in calls:
        response = authed_client.request(method, url, json=body)
        try:
            payload = response.json()
        except ValueError:
            payload = {"<non-json>": response.headers.get("content-type"), "len": len(response.content)}
        out.append({"call": f"{method} {_norm(url, ids)}", "status": response.status_code, "body": _norm(payload, ids)})
    with open(os.environ["SNAPSHOT_OUT"], "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
