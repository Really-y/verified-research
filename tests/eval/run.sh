#!/usr/bin/env bash
# Keyfiyyət ölçüsü: hər gold sualı üçün real sessiya (PULLU: plugin ilə ~10-15 USD/sual), sonra score.py.
# İstifadə: bash tests/eval/run.sh <sandbox qovluğu> [qid ...]   (REPEAT=3: hər sual 3 dəfə; sessiya təmiz mühitdə, session.sh)
# ARMS="plugin plain prompt": eyni suallar hər qolda işləyir, sonda qollar müqayisə olunur (standart: yalnız plugin).
# MAX_USD=5: hər sessiyanın xərc həddi. Sessiya sayı = sual x REPEAT x qol.
set -e
SB="$1"; shift; HERE="$(cd "$(dirname "$0")" && pwd)"; TAG="eval-$(date +%m%d%H%M%S)-$$"   # saniyə + proses nömrəsi: iki çağırış toqquşmur
ARMS="${ARMS:-${ARM:-plugin}}"; seen=" "
for a in $ARMS; do   # yanlış qol ilk pullu sessiyadan ƏVVƏL tutulur; təkrarlanan qol eyni qovluğa yazardı
  case "$a" in plugin|plain|prompt) ;; *) echo "ARMS yanlışdır: $a (plugin, plain, prompt)" >&2; exit 2;; esac
  case "$seen" in *" $a "*) echo "ARMS-da təkrar qol: $a" >&2; exit 2;; esac
  seen="$seen$a "
done
QIDS="${*:-$(python3 -c "import json;print(' '.join(q['id'] for q in json.load(open('$HERE/gold.json'))['questions']))")}"
for q in $QIDS; do
  Q=$(python3 -c "import json,sys;print(next(x['question'] for x in json.load(open('$HERE/gold.json'))['questions'] if x['id']=='$q'))")
  for r in $(seq 1 "${REPEAT:-1}"); do
    for a in $ARMS; do   # qollar növbələşir: yarıda kəsilən ölçü bir qolun xeyrinə olmur
      S="$SB/$TAG-$q-$a-$r"
      ARM="$a" bash "$HERE/session.sh" "$S" "$Q"
      python3 "$HERE/score.py" "$q" "$S" --json > "$S.score.json"
      cp "$S.score.json" "$S/score.json"
      python3 "$HERE/score.py" "$q" "$S" | tee -a "$SB/$TAG.txt"
    done
  done
done
if [ "$(wc -w <<< "$ARMS")" -gt 1 ]; then python3 "$HERE/score.py" --compare "$SB/$TAG"-*.score.json | tee -a "$SB/$TAG.txt"; fi
