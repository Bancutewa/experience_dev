"""Old speakers router (saved copy) vs new one: same status, body bytes and ETag."""
from __future__ import annotations

import datetime as dt
import importlib.util
import os

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.application import speaker_overrides, speaker_registry
from app.api.deps import get_owned_project
from app.core.config import settings
from app.core.db import get_db
from app.models.studio import StudioOperation, StudioSpeakerProfile
from app.services.projects.studio import shorten as studio_shorten

OLD = os.environ["OLD_ROUTER"]


def _apps(db, project):
    spec = importlib.util.spec_from_file_location("old_speakers", OLD)
    old = importlib.util.module_from_spec(spec); spec.loader.exec_module(old)
    from app.api.projects.studio import speakers as new
    out = []
    for mod in (old, new):
        app = FastAPI(); app.include_router(mod.router, prefix="/api")
        app.dependency_overrides[get_db] = lambda: db
        app.dependency_overrides[get_owned_project] = lambda: project
        out.append(TestClient(app, raise_server_exceptions=False))
    return out


class _Analysis:
    id = 7; operation_id = "op1"; revision = 3; engine = "pyannote"; model_revision = "m1"
    source_asset_id = None; source_fingerprint = "fp"; created_at = dt.datetime(2026, 1, 2, 3, 4, 5, 6)


@pytest.mark.parametrize("scenario", ["none", "current", "stale", "no_turns"])
def test_same(db_session, project_factory, monkeypatch, scenario):
    monkeypatch.setattr(settings, "studio_speaker_intelligence_enabled", True)
    project = project_factory(workflow_type="studio")
    db_session.add(StudioOperation(id="op1", project_id=project.id, node="diarize", status="done",
                                   output_json={"speaker_count": 2, "turn_count": 5, "x": 1e-05}))
    db_session.commit()
    analysis = None if scenario == "none" else _Analysis()
    monkeypatch.setattr(speaker_registry, "latest_analysis", lambda db, pid: analysis)
    monkeypatch.setattr(speaker_registry, "effective_status", lambda db, a: "stale" if scenario == "stale" else "current")
    rows = [StudioSpeakerProfile(speaker_id="S1", voice_gender="female", gender_confidence=0.75,
                                 gender_sample_count=3, review_required=False, turn_count=4, speech_seconds=12.5)]
    class _Q:
        def filter_by(self, **k): return self
        def order_by(self, *a): return self
        def all(self): return rows
    real_query = db_session.query
    monkeypatch.setattr(db_session, "query", lambda m, *a: _Q() if m is StudioSpeakerProfile else real_query(m, *a))
    monkeypatch.setattr(speaker_registry, "profile_samples", lambda db, a, r: {"S1": [{"start": 1.0, "end": 2.5}]})
    def turns(db, a):
        if scenario == "no_turns":
            raise speaker_registry.TurnsUnavailable
        return [{"start": 0.0, "end": 1.0, "speaker": "S1"}]
    monkeypatch.setattr(speaker_registry, "stored_turns", turns)
    monkeypatch.setattr(speaker_registry, "transcript_spans", lambda pid: [])
    monkeypatch.setattr(speaker_registry, "manual_speaker_maps", lambda *a: ({}, {}))
    monkeypatch.setattr(speaker_registry, "attribute_transcript", lambda *a, **k: [{"id": "l1", "speaker": "S1", "c": 1e-05}])
    monkeypatch.setattr(speaker_overrides, "voice_suggestions", lambda *a: [{"speaker": "S1"}])
    monkeypatch.setattr(speaker_overrides, "list_overrides", lambda *a: ["r"])
    monkeypatch.setattr(speaker_overrides, "override_json", lambda row, rev: {"row": row, "rev": rev})
    monkeypatch.setattr(speaker_overrides, "character_review_json", lambda k: {"characters": []})
    monkeypatch.setattr(studio_shorten, "load_shorten_context", lambda db, p: {"knowledge": None})
    old, new = _apps(db_session, project)
    for path in ("", "/profiles", "/attribution", "/overrides"):
        url = f"/api/projects/{project.id}/studio/speakers{path}"
        a, b = old.get(url), new.get(url)
        assert (a.status_code, a.content, a.headers.get("etag")) == (b.status_code, b.content, b.headers.get("etag")), (scenario, path, a.content, b.content)
