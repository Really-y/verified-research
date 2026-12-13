#!/usr/bin/env bash
# critic agentini C4 dəstində işlədir (PULLU: bir sessiya, 5 subagent) və balı çıxarır.
# İstifadə: bash tests/agents/run_critic.sh <boş qovluq>
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"; P="$(cd "$HERE/../.." && pwd)"; W="$(mkdir -p "$1" && cd "$1" && pwd)"
python3 "$HERE/critic_cases.py" prepare "$W"
(cd "$W" && env -u CLAUDE_CODE_SYNC_PLUGINS -u CLAUDE_CODE_SYNC_SKILLS timeout 2400 claude -p \
  "reports/ qovluğunda 5 hesabat var (weak_delivery, weak_coffee_ge, weak_tech, solid_az_retail, solid_ge_gdp; hər birinin sualı <ad>.question.txt-dədir). Hər hesabat üçün AYRICA verified-research:critic subagentini çağır (paralel, bir mesajda 5 Agent çağırışı), ona yalnız hesabatın yolunu və sualı ver. Hər subagentin qaytardığı critique JSON-unu dəyişmədən reports/<ad>.critique.json-a yaz. Özün etiraz əlavə etmə, silmə və cavab yazma." \
  --plugin-dir "$P" --setting-sources project,local --permission-mode acceptEdits --permission-prompts none \
  --allowedTools "Agent" "Read" "Write" "Grep" "Glob" "WebSearch" "WebFetch" "Bash(python3 $P/scripts/*)" "Bash(python3 *)" \
  --max-turns 80 --output-format json < /dev/null > "$W/session.json" 2> "$W/stderr.txt")
echo "xərc: $(python3 -c "import json;print(round(json.load(open('$W/session.json')).get('total_cost_usd',0),2))" 2>/dev/null) USD"
python3 "$HERE/critic_cases.py" score "$W" | tee "$W/score.txt"
