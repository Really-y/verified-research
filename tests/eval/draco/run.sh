#!/usr/bin/env bash
# run.sh <iş qovluğu> <tapşırıq sayı> <bir sessiyanın USD həddi>   Dörd qol, eyni vaxtda ən çox 4 sessiya.
# Lazımdır: <iş qovluğu>/tasks (draco.py select), PLUGIN_OURS, PLUGIN_DEERFLOW, PLUGIN_199.
set -u
W="$1"; N="$2"; CAP="$3"; H="$(cd "$(dirname "$0")/.." && pwd)"
one(){ arm="$1"; t="$2"; q="$(cat "$W/tasks/$t.question.txt")"; tail=" Save the final report as report.md in the current directory."
  case "$arm" in
    ours) A=plugin; P="$PLUGIN_OURS"; q="/verified-research:research $q";;
    deerflow) A=plugin; P="$PLUGIN_DEERFLOW"; q="/deerflow:deep-research $q";;
    skill199) A=plugin; P="$PLUGIN_199"; q="/skill199:deep-research $q";;
    plain) A=plain; P="$PLUGIN_OURS";;
  esac
  [ -f "$W/runs/$arm/$t/logs/done.txt" ] && return   # yarımçıq qalan turu davam etdirmək üçün
  s=$(date +%s); PLUGIN="$P" ARM="$A" MAX_USD="$CAP" bash "$H/session.sh" "$W/runs/$arm/$t" "$q$tail"; echo "$(date +%T) $arm $t $(cat "$W/runs/$arm/$t/logs/done.txt") $(( $(date +%s) - s )) s"; }
export -f one; export W CAP H PLUGIN_OURS PLUGIN_DEERFLOW PLUGIN_199
for t in 2aac5ef3 ebac60ea e3734e91 939cd89c 8e99d8d2 faeeb64e; do for a in ours plain deerflow skill199; do echo "$a $t"; done; done | head -n $((N * 4)) | xargs -P 4 -L 1 bash -c 'one "$0" "$1"'
echo HAMISI
