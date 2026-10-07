"""Chấm lệch id project 52 theo NONE / LOCAL / CHAIN. Usage: python grade_lech_id.py out/p52_hellkey_<tag>.json [...]

Chép từ grade52.py (session fb3123ee), chỉ đổi đầu vào là đường dẫn file và chuẩn lấy trong chuan/.
Chuẩn = bản production đúng thứ tự (chuan/52_prompt_vi.json).
"""
import json
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).parent
vi = [s["text"] for s in json.loads((HERE / "chuan" / "52_prompt_vi.json").read_text(encoding="utf-8"))["segments"]]
VERB = re.compile(r"thí nghiệm|thử nghiệm|thực nghiệm|thử")


def w(t):
    return set(re.sub(r"[?!]", " ", t.lower()).split())


def j(a, b):
    a, b = w(a), w(b)
    return len(a & b) / max(1, len(a | b))


def grade(t):
    fw = [i for i in range(len(t) - 1) if j(t[i], vi[i + 1]) > j(t[i], vi[i]) + 0.3 and j(t[i], vi[i + 1]) > 0.5]
    if len(fw) >= 5:
        return "CHAIN", len(fw)
    verb_moved = not VERB.search(t[368].lower())
    if fw or verb_moved:
        return "LOCAL", len(fw)
    return "NONE", 0


counts = {}
for path in sys.argv[1:]:
    t = [x["text"] for x in json.loads(Path(path).read_text(encoding="utf-8"))["rows"]]
    if len(t) != len(vi):
        print(f"{path}: số câu {len(t)} khác chuẩn {len(vi)}, bỏ qua")
        continue
    g, n = grade(t)
    counts[g] = counts.get(g, 0) + 1
    print(f"{path}: {g} ({n}) | [366-368]: {' / '.join(t[366:369])}")
print(counts)
