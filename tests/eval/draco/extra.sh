#!/usr/bin/env bash
# extra.sh <iş qovluğu> <qol: hyper|gptr|storm> <tapşırıq> <USD həddi> <port>
W="$1"; arm="$2"; t="$3"; CAP="$4"; PORT="$5"; A=/home/user/vr-arms; d="$W/runs/$arm/$t"; mkdir -p "$d/logs"; cd "$d"; [ -f logs/done.txt ] && exit
q="$(cat "$W/tasks/$t.question.txt")"; s=$(date +%s)
if [ "$arm" = hyper ]; then
  export PATH="$A/venv-hyper/bin:$PATH"; hyperresearch install . --json > logs/install.json 2>&1; sed -i 's/^provider = "crawl4ai"/provider = "builtin"/' .hyperresearch/config.toml
  CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0 env -u CLAUDE_CODE_SYNC_PLUGINS -u CLAUDE_CODE_SYNC_SKILLS -u CLAUDE_CODE_ADDITIONAL_DIRECTORIES_CLAUDE_MD -u CLAUDE_ADDITIONAL_DIRECTORIES \
  timeout 12600 claude -p "/hyperresearch $q Save the final report as report.md in the current directory." --setting-sources project,local --permission-mode acceptEdits --permission-prompts none \
   --allowedTools WebSearch WebFetch Read Write Edit Glob Grep Skill Agent Task "Bash(hyperresearch *)" "Bash($A/venv-hyper/bin/*)" "Bash(python3 *)" "Bash(mkdir *)" "Bash(ls *)" "Bash(cat *)" "Bash(head *)" "Bash(grep *)" "Bash(cp *)" \
   --max-turns 600 --max-budget-usd "$CAP" --output-format stream-json --verbose < /dev/null > logs/session.jsonl 2> logs/stderr.txt; rc=$?
  if [ ! -f report.md ]; then f=$(ls -S research/notes/final_report*.md 2>/dev/null | head -1); [ -n "$f" ] && cp "$f" report.md; fi
else
  [ "$arm" = storm ] && export BRIDGE_MODEL="${STORM_MODEL:?}"   # cari model STORM-un "step by step" tapşırıqlarını rədd edir
  python3 $A/bridge/bridge.py "$PORT" "$d/logs/cost.json" "$CAP" > logs/bridge.txt 2>&1 & B=$!; sleep 2
  if [ "$arm" = gptr ]; then
    export OPENAI_API_KEY=x OPENAI_BASE_URL="http://127.0.0.1:$PORT/v1" FAST_LLM=openai:claude SMART_LLM=openai:claude STRATEGIC_LLM=openai:claude EMBEDDING=huggingface:sentence-transformers/all-MiniLM-L6-v2 \
      RETRIEVER=searx SEARX_URL="http://127.0.0.1:$PORT" USER_AGENT="gpt-researcher/1.0" PYTHONPATH=/home/user/assafelovic/gpt-researcher
    timeout 7200 $A/venv-gptr/bin/python /home/user/assafelovic/gpt-researcher/cli.py "$q" --report_type deep --no-pdf --no-docx > logs/out.txt 2> logs/stderr.txt; rc=$?
    f=$(ls -S outputs/*.md 2>/dev/null | head -1); [ -n "$f" ] && python3 -I -c "import re,sys;t=open(sys.argv[1]).read();open('report.md','w').write(re.sub(r'\A---\n.*?\n---\n','',t,flags=re.S))" "$f"
  else timeout 7200 $A/venv-storm/bin/python $A/storm_run.py "$PORT" "$W/tasks/$t.question.txt" "$d/out" > logs/out.txt 2> logs/stderr.txt; rc=$?; fi
  kill $B; python3 -I -c "import json;c=json.load(open('logs/cost.json'));print(json.dumps({'type':'result','subtype':'success','result':'','total_cost_usd':c['usd'],'calls':c['calls'],'errors':c['errors']}))" > logs/session.jsonl
fi
echo "exit $rc" > logs/done.txt; echo "$(date +%T) $arm $t exit $rc $(( $(date +%s) - s )) s"
