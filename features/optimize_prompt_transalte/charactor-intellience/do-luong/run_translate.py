"""Dịch một transcript bằng translate_segments thật và ghi số đo.

Usage: python run_translate.py <tên transcript> <tag> [style_id]
  tên transcript: file trong transcripts/ (vd daitunhanxung)
  tag:            nhãn lần chạy (vd base1, ci08_1)
Ra: out/<tên>_<tag>.json = {meta, calls, global_context, failed, rows}
Chạy từ backend/ bằng .venv (cần GEMINI_API_KEY như app).
"""
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parents[4] / "tool-reup-video" / "backend"))
sys.stdout.reconfigure(encoding="utf-8")

from app.domain.translate_styles import TRANSLATE_STYLE_PROMPTS  # noqa: E402
from app.pipeline import translator  # noqa: E402

name, tag = sys.argv[1], sys.argv[2]
style_id = sys.argv[3] if len(sys.argv) > 3 else None
segs = json.loads((HERE / "transcripts" / f"{name}.json").read_text(encoding="utf-8"))

calls: list[dict] = []
_real = translator.get_localization_backend


class _Proxy:
    def __init__(self, inner):
        self._inner = inner

    def chat(self, messages, **kwargs):
        start = time.time()
        out = self._inner.chat(messages, **kwargs)
        head = messages[0]["content"][:40].replace("\n", " ")
        calls.append({
            "kind": "extract" if head.startswith("You analyze") else "translate",
            "seconds": round(time.time() - start, 2),
            "prompt_tokens_est": translator._messages_tokens(messages),
            "output_tokens_est": translator._estimate_tokens(out or ""),
        })
        return out


translator.get_localization_backend = lambda: _Proxy(_real())

context: dict = {}
failed: list = []
style = TRANSLATE_STYLE_PROMPTS[style_id] if style_id else None
started = time.time()
out = translator.translate_segments(
    [dict(s) for s in segs],
    "vi",
    translate_style=style,
    on_context=context.update,
    on_failed=failed.extend,
)
total = round(time.time() - started, 1)

extract = [c for c in calls if c["kind"] == "extract"]
meta = {
    "transcript": name,
    "tag": tag,
    "style": style_id or "default",
    "segments": len(segs),
    "total_seconds": total,
    "llm_calls": len(calls),
    "extract_calls": len(extract),
    "extract_seconds": round(sum(c["seconds"] for c in extract), 1),
    "extract_tokens_est": sum(c["prompt_tokens_est"] + c["output_tokens_est"] for c in extract),
    "translate_prompt_tokens_avg": round(
        sum(c["prompt_tokens_est"] for c in calls if c["kind"] == "translate")
        / max(1, len([c for c in calls if c["kind"] == "translate"]))
    ),
    "has_global_context": bool(context),
    "glossary_entries": len(context.get("glossary") or []),
    "failed": len(failed),
}
(HERE / "out").mkdir(exist_ok=True)
(HERE / "out" / f"{name}_{tag}.json").write_text(
    json.dumps({
        "meta": meta,
        "calls": calls,
        "global_context": context,
        "failed": failed,
        "rows": [{"id": s["id"], "src": s["text"], "text": o["text"]} for s, o in zip(segs, out)],
    }, ensure_ascii=False, indent=1),
    encoding="utf-8",
)
print(json.dumps(meta, ensure_ascii=False))
