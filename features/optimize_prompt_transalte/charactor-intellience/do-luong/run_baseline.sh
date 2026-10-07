#!/bin/bash
# Ma trận đo: 5 transcript x 2 lần. Chạy: bash run_baseline.sh <tiền tố tag> (vd base). Bỏ qua lần đã có file out/.
D="$(cd "$(dirname "$0")" && pwd)"
cd "$D/../../../../../tool-reup-video/backend" || exit 1
PREFIX=${1:-base}
for n in 1 2; do
  for t in daitunhanxung p44_quanan p48_shinchan p46_tutien p52_hellkey; do
    [ -f "$D/out/${t}_${PREFIX}${n}.json" ] && continue
    PYTHONIOENCODING=utf-8 .venv/Scripts/python "$D/run_translate.py" "$t" "${PREFIX}${n}" 2>&1 | tail -1
  done
done
