"""CI03: chạy analyze_transcript() chính thức trên một transcript (GỌI LLM THẬT, 1 call).

Usage (từ backend/, bằng .venv): python run_analyzer.py <tên transcript> <tag>
Ra: kb_out/<tên>_<tag>.json = {meta, kb}. So với spike_out/ của CI01.
"""
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parents[4] / "tool-reup-video" / "backend"))
sys.stdout.reconfigure(encoding="utf-8")

from app.pipeline import translation_knowledge  # noqa: E402

name, tag = sys.argv[1], sys.argv[2]
segs = json.loads((HERE / "transcripts" / f"{name}.json").read_text(encoding="utf-8"))
started = time.time()
kb = translation_knowledge.analyze_transcript(segs, "vi")
meta = {
    "transcript": name,
    "tag": tag,
    "segments": len(segs),
    "seconds": round(time.time() - started, 1),
    "ok": kb is not None,
}
if kb:
    meta.update({k: len(kb[k]) for k in ("characters", "relationships", "address_rules", "fixed_terms")})
(HERE / "kb_out").mkdir(exist_ok=True)
(HERE / "kb_out" / f"{name}_{tag}.json").write_text(
    json.dumps({"meta": meta, "kb": kb}, ensure_ascii=False, indent=1), encoding="utf-8"
)
print(json.dumps(meta, ensure_ascii=False))
