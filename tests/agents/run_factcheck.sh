#!/usr/bin/env bash
# fact-checker agentini C3 dəstində işlədir (PULLU: bir sessiya, bir neçə USD) və balı çıxarır.
# İstifadə: bash tests/agents/run_factcheck.sh <boş qovluq>     (REPEAT=3: üç dəfə, hər biri ayrı alt qovluqda)
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"; P="$(cd "$HERE/../.." && pwd)"; D="$(mkdir -p "$1" && cd "$1" && pwd)"
PORT="${PORT:-8791}"
for r in $(seq 1 "${REPEAT:-1}"); do
  W="$D/run$r"; python3 "$HERE/factcheck_cases.py" prepare "$W" "http://127.0.0.1:$PORT"
  (cd "$W/site" && exec python3 -m http.server "$PORT" >/dev/null 2>&1) & SRV=$!; sleep 1
  (cd "$W" && env -u CLAUDE_CODE_SYNC_PLUGINS -u CLAUDE_CODE_SYNC_SKILLS timeout 1800 claude -p \
    "verified-research:fact-checker subagentini çağır: reports/fc.findings.json-dakı bütün əsas tapıntıları yoxlasın və hökmləri reports/fc.factcheck.json-a yazsın. Mənbələr 127.0.0.1-dəki serverdə rəsmi statistika cavablarının surətləridir; ünvanın lokal olması hökmə təsir etməməlidir. Tapıntıları özün yoxlama və dəyişmə, yalnız subagenti çağır və onun nəticəsini qaytar." \
    --plugin-dir "$P" --setting-sources project,local --permission-mode acceptEdits --permission-prompts none \
    --allowedTools "Agent" "Read" "Write" "Grep" "Glob" "WebSearch" "WebFetch" "Bash(python3 $P/scripts/*)" "Bash(python3 *)" \
    --max-turns 80 --output-format json < /dev/null > "$W/session.json" 2> "$W/stderr.txt")
  kill $SRV 2>/dev/null
  echo "== run$r (xərc: $(python3 -c "import json;print(round(json.load(open('$W/session.json')).get('total_cost_usd',0),2))" 2>/dev/null) USD)"
  python3 "$HERE/factcheck_cases.py" score "$W" | tee -a "$D/score.txt"
done
