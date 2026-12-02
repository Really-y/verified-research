#!/usr/bin/env bash
# Keyfiyyət ölçüsü: hər gold sualı üçün real sessiya (PULLU: ~10-15 USD/sual), sonra score.py.
# İstifadə: bash tests/eval/run.sh <sandbox qovluğu, run.sh ilə> [qid ...]
set -e
SB="$1"; shift; HERE="$(cd "$(dirname "$0")" && pwd)"; TAG="eval-$(date +%m%d%H%M)"
QIDS="${*:-$(python3 -c "import json;print(' '.join(q['id'] for q in json.load(open('$HERE/gold.json'))['questions']))")}"
for q in $QIDS; do
  Q=$(python3 -c "import json,sys;print(next(x['question'] for x in json.load(open('$HERE/gold.json'))['questions'] if x['id']=='$q'))")
  bash "$SB/run.sh" "$TAG-$q" "$Q"
  python3 "$HERE/score.py" "$q" "$SB/$TAG-$q" | tee -a "$SB/$TAG.txt"
done
