"""Chấm xưng hô theo xung_ho_cases.json. Usage: python grade_xung_ho.py out/daitunhanxung_<tag>.json [...]

Mỗi ca ra: SAI (khớp mẫu sai) / DUNG (khớp mẫu đúng, không khớp mẫu sai) / DOC_TAY (không khớp gì).
Chỉ là chấm theo mẫu chữ: DOC_TAY phải đọc bằng mắt.
"""
import json
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).parent
cases = json.loads((HERE / "xung_ho_cases.json").read_text(encoding="utf-8"))["cases"]


def grade(text: str, case: dict) -> str:
    low = text.lower()
    if re.search(case["sai"], low):
        return "SAI"
    if re.search(case["dung"], low):
        return "DUNG"
    return "DOC_TAY"


for path in sys.argv[1:]:
    rows = {r["id"]: r for r in json.loads(Path(path).read_text(encoding="utf-8"))["rows"]}
    counts = {"DUNG": 0, "SAI": 0, "DOC_TAY": 0}
    print(f"== {path}")
    for case in cases:
        row = rows.get(case["id"])
        text = row["text"] if row else ""
        result = grade(text, case)
        counts[result] += 1
        flag = "*" if case.get("suy_luan") else " "
        print(f"{result:8}{flag} #{case['id']:<4} {case['src']} -> {text}")
    print(f"TONG: DUNG {counts['DUNG']} / SAI {counts['SAI']} / DOC_TAY {counts['DOC_TAY']} (trên {len(cases)} ca; * = ca suy luận)")
