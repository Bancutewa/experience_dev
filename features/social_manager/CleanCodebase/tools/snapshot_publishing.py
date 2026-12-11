"""Snapshot the publishing response JSON for a set of jobs.

Usage (from backend/): python <this> before|after <out.json>
before: old presenter in the router; after: job_view DTO + dto_response.
"""
import datetime as dt
import json
import os
import sys

sys.path.insert(0, os.getcwd())

from fastapi.encoders import jsonable_encoder  # noqa: E402

from app.compute_services.infra import storage_factory  # noqa: E402
from app.models.publishing import PublishJob  # noqa: E402


class _Storage:
    def presign_get(self, key, ttl):
        return f"https://signed/{key}?ttl={ttl}"


storage_factory.get_asset_storage = lambda: _Storage()

T = dt.datetime(2026, 12, 11, 7, 30, 15, 123456)


def jobs():
    base = dict(user_id=1, caption="", status="scheduled")
    return [
        PublishJob(id=1, platform="facebook_page", page_name="Page", social_account_id=5, video_key="publish-uploads/u/a.mp4",
                   post_type="video", image_keys=None, caption="hi", status="published", remote_permalink="https://fb/p/1",
                   error_code=None, scheduled_at=None, created_at=T, published_at=T + dt.timedelta(minutes=3), platform_options=None, user_id=1),
        PublishJob(id=2, platform="instagram_account", page_name=None, social_account_id=None, video_key=None, post_type="photo",
                   image_keys=["publish-uploads/u/1.jpg", "publish-uploads/u/2.jpg"], scheduled_at=T, created_at=T,
                   published_at=None, platform_options={}, error_code="rejected", **base),
        PublishJob(id=3, platform="threads_profile", page_name="@me", social_account_id=9, video_key=None, post_type="text",
                   image_keys=[], scheduled_at=T, created_at=T, published_at=None,
                   platform_options={"topic_tag": "news", "thread": [
                       {"text": "two", "image_keys": ["publish-uploads/u/x.png"]},
                       {"text": "three", "video_key": "publish-uploads/u/v.mp4"},
                       {"video_key": None},
                   ]}, error_code=None, **base),
        PublishJob(id=4, platform="threads_profile", page_name="@me", social_account_id=9, video_key=None, post_type="text",
                   image_keys=None, scheduled_at=None, created_at=T, published_at=None,
                   platform_options={"topic_tag": None}, error_code=None, **base),
    ]


def before():
    from app.api.publishing import publishing as r
    r.get_asset_storage = lambda: _Storage()
    js = jobs()
    return {
        "jobs": [jsonable_encoder(r.job_json(j)) for j in js],
        "status": jsonable_encoder({"jobs": [r.job_status_json(j) for j in js]}),
        "list": jsonable_encoder({"jobs": [r.job_json(j) for j in js]}),
    }


def after():
    from app.api._utils import dto_response
    from app.services.publishing import job_view
    job_view.get_asset_storage = lambda: _Storage()
    js = jobs()
    body = lambda resp: json.loads(resp.body)  # noqa: E731
    return {
        "jobs": [body(dto_response(job_view.job_response(j))) for j in js],
        "status": body(dto_response(job_view.job_status_list(js))),
        "list": body(dto_response(job_view.job_list(js))),
    }


if __name__ == "__main__":
    out = before() if sys.argv[1] == "before" else after()
    with open(sys.argv[2], "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1, sort_keys=False)
    print("ok", len(out["jobs"]))
