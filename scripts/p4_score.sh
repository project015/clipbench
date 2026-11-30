#!/usr/bin/env bash
# ใช้: bash scripts/p4_score.sh <รอบที่ทำใบตัดทุกหัวข้อ เช่น r10bX> [python]
# subset auto/oracle/all → post → score · พิมพ์แถว dev และรายบรรยาย
set -e
R="$1"; PY="${2:-python}"; cd "$(dirname "$0")/.."
for m in auto oracle all; do "$PY" scripts/p4.py subset "$R" "$m" > /dev/null; done
for s in a o x; do
  "$PY" scripts/run_eval.py post "$R-$s" > /dev/null 2>&1
  echo "== $R-$s"; "$PY" scripts/run_eval.py score "$R-$s" 2>&1 | grep "·final"
done
