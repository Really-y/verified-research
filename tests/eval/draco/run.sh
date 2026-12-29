#!/usr/bin/env bash
# run.sh <iş qovluğu> <tapşırıq sayı> <ümumi USD həddi>   Hər tapşırığın dörd qolu eyni vaxtda, eyni həddlə.
# Lazımdır: <iş qovluğu>/tasks (draco.py select), PLUGIN_OURS, PLUGIN_DEERFLOW, PLUGIN_199.
set -u
W="$1"; N="$2"; TOTAL="$3"; H="$(cd "$(dirname "$0")/.." && pwd)"
one(){ arm="$1"; t="$2"; q="$(cat "$W/tasks/$t.question.txt")"; tail=" Save the final report as report.md in the current directory."
  case "$arm" in
    ours) A=plugin; P="$PLUGIN_OURS"; q="/deepsearch-harness:research $q";;
    deerflow) A=plugin; P="$PLUGIN_DEERFLOW"; q="/deerflow:deep-research $q";;
    skill199) A=plugin; P="$PLUGIN_199"; q="/skill199:deep-research $q";;
    plain) A=plain; P="$PLUGIN_OURS";;
  esac
  [ -f "$W/runs/$arm/$t/logs/done.txt" ] && return   # yarımçıq qalan turu davam etdirmək üçün
  s=$(date +%s); PLUGIN="$P" ARM="$A" MAX_USD="$CAP" bash "$H/session.sh" "$W/runs/$arm/$t" "$q$tail"; echo "$(date +%T) $arm $t $(cat "$W/runs/$arm/$t/logs/done.txt") $(( $(date +%s) - s )) s"; }
export W H PLUGIN_OURS PLUGIN_DEERFLOW PLUGIN_199
spent(){ python3 -I - "$W" <<'P'
import glob, json, sys
s = 0.0
for f in glob.glob(sys.argv[1] + "/runs/*/*/logs/session.jsonl"):
    c = [json.loads(l).get("total_cost_usd") or 0 for l in open(f, errors="replace") if '"type":"result"' in l]
    s += max(c, default=0)
print(s)
P
}
i=0
for t in $(echo ${TASKS:-2aac5ef3 ebac60ea e3734e91 939cd89c 8e99d8d2 faeeb64e} | cut -d' ' -f1-"$N"); do
  i=$((i + 1)); S="$(spent)"
  CAP="$(python3 -I -c "print(round(min(${MAXCAP:-6}, ($TOTAL - $S - 12 * ($N - $i)) / 4), 2))")"; export CAP
  echo "$(date +%T) tapşırıq $t: xərclənib $S, sessiya həddi $CAP"
  for a in ours plain deerflow skill199; do one "$a" "$t" & done; wait
done
echo "HAMISI, cəmi $(spent) USD"
