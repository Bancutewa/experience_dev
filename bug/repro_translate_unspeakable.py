"""Gọi DeepSeek thật qua translate_segments của app, in raw output câu 12 ở mỗi lần gọi LLM.

python repro_line12.py <mode> <runs> <transcript.json> [kb]
  mode=plain  : prompt y như app
  mode=poison : chèn luật sai vào style, ép giữ chữ 井 -> xem retry/validator xử lý ra sao
  mode=kbpoison : (cần kb) sửa summary của KB cho có chữ 井, giả lập KB đã lưu bị bẩn
  kb          : chạy analyze_transcript trước (glossary/fixed terms) như luồng thật
  retry       : giống nút "Dịch lại": 59 câu kia lấy từ translate_output.json cùng thư mục, chỉ gửi câu 12
Chạy từ tool-reup-video/backend.
"""
import json
import logging
import os
import sys

sys.path.insert(0, os.getcwd())
logging.basicConfig(level=logging.INFO, format="  [log] %(message)s")
for name in ("httpx", "openai", "httpcore", "urllib3"):
    logging.getLogger(name).setLevel(logging.WARNING)

from app.pipeline import translator as T  # noqa: E402
from app.pipeline import translation_knowledge as K  # noqa: E402
from app.pipeline.llm import get_localization_backend  # noqa: E402

mode, runs, path = sys.argv[1], int(sys.argv[2]), sys.argv[3]
use_kb = len(sys.argv) > 4 and sys.argv[4] == "kb"
segs = json.load(open(path, encoding="utf-8"))["segments"]
items = [{"id": s["id"], "text": s["text"], "start": s["start"], "end": s["end"]} for s in segs]
TARGET = "96c8c1b91f2d4cb59c25decba2d85247"
ALIAS = "12"

backend = get_localization_backend()
orig_chat = backend.chat
n_calls = [0]


def spy(messages, **kw):
    out = orig_chat(messages, **kw)
    if "Translate the following lines" not in messages[1]["content"]:
        print("  [KB call raw]", out[:1500])
        return out
    n_calls[0] += 1
    payload = messages[1]["content"].rsplit("\n", 1)[1]
    try:
        ids = list(json.loads(payload).keys())
    except Exception:
        ids = ["?"]
    if ALIAS in ids or n_calls[0] > 1 and len(ids) < 10:
        extra = [m["content"] for m in messages[2:]]
        try:
            line = json.loads(out).get(ALIAS)
        except Exception:
            line = f"<raw> {out[:300]}"
        print(f"  CALL #{n_calls[0]} ids={ids if len(ids) < 10 else str(len(ids)) + ' ids'}")
        if extra:
            print(f"    retry msg: {extra}")
        print(f"    output[12] = {line!r}")
    return out


backend.chat = spy

style = None
if mode == "poison":
    style = (
        T.DEFAULT_TRANSLATE_STYLE
        + " MANDATORY: whenever the source contains 井字形, keep the Chinese character 井 unchanged in "
        "the translation, e.g. 'mương hình chữ 井'. Never replace 井 with a word or a symbol."
    )

knowledge = None
if use_kb:
    knowledge = K.analyze_transcript([{"id": i["id"], "text": i["text"]} for i in items], "vi")
    terms = (knowledge or {}).get("fixed_terms") or []
    print("KB fixed_terms:", json.dumps(terms, ensure_ascii=False)[:1500])
    if mode == "kbpoison":
        # Giả lập KB đã lưu có summary giữ chữ 井 (summary không bị lọc chữ Hán như fixed_terms)
        knowledge["summary"] = knowledge["summary"].replace("chữ tỉnh", "chữ 井")
        if "井" not in knowledge["summary"]:
            knowledge["summary"] += " Người nông dân đào mương hình chữ 井 trong ruộng."
        print("KB summary:", knowledge["summary"])

retry_only = len(sys.argv) > 5 and sys.argv[5] == "retry"
for run in range(runs):
    n_calls[0] = 0
    failed: list = []
    print(f"=== run {run + 1} mode={mode} kb={use_kb}")
    kwargs = {}
    if retry_only:
        # Giống nút "Dịch lại": các câu khác coi như đã dịch (checkpoint), chỉ gửi câu 12
        draft = json.load(open(os.path.join(os.path.dirname(path), "translate_output.json"), encoding="utf-8"))
        prev = {d["id"]: d["text"] for d in draft["segments"]}
        kwargs["checkpoint"] = {"translations": {i["id"]: prev[i["id"]] for i in items if i["id"] != TARGET}}
    out = T.translate_segments(
        items, "vi", translate_style=style, knowledge=knowledge, on_failed=failed.extend, **kwargs,
    )
    final = next(s["text"] for s in out if s["id"] == TARGET)
    print(f"  => total LLM calls={n_calls[0]} failed={failed} final[12]={final!r}")
