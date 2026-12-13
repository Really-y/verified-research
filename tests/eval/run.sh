#!/usr/bin/env bash
# Keyfiyyət ölçüsü: hər gold sualı üçün real sessiya (PULLU: ~10-15 USD/sual), sonra score.py və quality.py.
# İstifadə: bash tests/eval/run.sh <sandbox qovluğu> [qid ...]   (REPEAT=3: hər sual 3 dəfə; sessiya təmiz mühitdə, session.sh)
set -e
SB="$1"; shift; HERE="$(cd "$(dirname "$0")" && pwd)"; TAG="eval-$(date +%m%d%H%M)"
QIDS="${*:-$(python3 -c "import json;print(' '.join(q['id'] for q in json.load(open('$HERE/gold.json'))['questions']))")}"
for q in $QIDS; do
  Q=$(python3 -c "import json,sys;print(next(x['question'] for x in json.load(open('$HERE/gold.json'))['questions'] if x['id']=='$q'))")
  for r in $(seq 1 "${REPEAT:-1}"); do
    bash "$HERE/session.sh" "$SB/$TAG-$q-$r" "$Q"
    python3 "$HERE/score.py" "$q" "$SB/$TAG-$q-$r" | tee -a "$SB/$TAG.txt"
    python3 "$HERE/quality.py" "$q" "$SB/$TAG-$q-$r" --json "$SB/$TAG-$q-$r/quality.json" \
      --grader-prompt "$SB/$TAG-$q-$r/grader-prompt.md" | tee -a "$SB/$TAG.txt"
  done
done
