#!/usr/bin/env bash
# Bir real sessiya, TƏMİZ mühitdə: istifadəçi ayarları (qlobal hook-lar, başqa plugin-lər) və ana sessiyanın
# plugin/skill/CLAUDE.md sinxronizasiyası yüklənmir; yalnız bu plugin. İstifadə: session.sh <qovluq> "<sual>"
# BG_WAIT_CEILING=0: headless rejim fon subagentlərini son turdan 10 dəq sonra öldürməsin (A/B sx-2 belə öldü).
# ARM: plugin (standart) | plain (plugin yoxdur, sual olduğu kimi) | prompt (plugin yoxdur, suala bir cümlə əlavə olunur).
# Alətlər, tur limiti və mühit bütün qollarda eynidir. MAX_USD: bir sessiyanın xərc həddi (boşdursa hədd yoxdur).
ARM="${ARM:-plugin}"
case "$ARM" in plugin|plain|prompt) ;; *) echo "ARM yanlışdır: $ARM (plugin, plain və ya prompt)" >&2; exit 2;; esac
d="$1"; q="$2"; P="${PLUGIN:-$(cd "$(dirname "$0")/../.." && pwd)}"; mkdir -p "$d/logs"; cd "$d"
PLUG=(--plugin-dir "$P"); CAP=(); rm -f logs/arm.txt   # təkrar işlənən qovluqda əvvəlki qolun adı qalmasın
if [ "$ARM" != plugin ]; then PLUG=(); echo "$ARM" > logs/arm.txt; fi   # score.py qolu buradan oxuyur; fayl yoxdursa plugin
# ingiliscə: suallar bir neçə dildədir, eyni cümlə hamısına əlavə olunur
if [ "$ARM" = prompt ]; then q="$q Give a source link and a verbatim quote from that source for every figure."; fi
if [ -n "${MAX_USD:-}" ]; then CAP=(--max-budget-usd "$MAX_USD"); fi
CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0 env -u CLAUDE_CODE_SYNC_PLUGINS -u CLAUDE_CODE_SYNC_SKILLS -u CLAUDE_CODE_ADDITIONAL_DIRECTORIES_CLAUDE_MD -u CLAUDE_ADDITIONAL_DIRECTORIES \
timeout 5400 claude -p "$q" "${PLUG[@]}" --setting-sources project,local \
  --permission-mode acceptEdits --permission-prompts none \
  --allowedTools "WebSearch" "WebFetch" "Read" "Write" "Edit" "Glob" "Grep" "Skill" "Agent" \
    "Bash(python3 $P/scripts/*)" "Bash(python3 *)" "Bash(mkdir *)" "Bash(ls *)" "Bash(cat *)" "Bash(head *)" "Bash(grep *)" \
  --max-turns 250 "${CAP[@]}" --output-format stream-json --verbose < /dev/null > logs/session.jsonl 2> logs/stderr.txt
echo "exit $?" > logs/done.txt
