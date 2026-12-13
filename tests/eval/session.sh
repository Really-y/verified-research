#!/usr/bin/env bash
# Bir real sessiya, TƏMİZ mühitdə: istifadəçi ayarları (qlobal hook-lar, başqa plugin-lər) və ana sessiyanın
# plugin/skill/CLAUDE.md sinxronizasiyası yüklənmir; yalnız bu plugin. İstifadə: session.sh <qovluq> "<sual>"
d="$1"; q="$2"; P="${PLUGIN:-$(cd "$(dirname "$0")/../.." && pwd)}"; mkdir -p "$d/logs"; cd "$d"
# ölçmə hansı plugin versiyası ilə aparılıb: commit + işçi ağacda commit olunmamış dəyişiklik varmı (müqayisə yalnız eyni versiyada etibarlıdır)
{ git -C "$P" rev-parse HEAD; git -C "$P" status --porcelain | grep -q . && echo dirty || echo clean; } > logs/plugin_version.txt 2>/dev/null
env -u CLAUDE_CODE_SYNC_PLUGINS -u CLAUDE_CODE_SYNC_SKILLS -u CLAUDE_CODE_ADDITIONAL_DIRECTORIES_CLAUDE_MD -u CLAUDE_ADDITIONAL_DIRECTORIES \
timeout 5400 claude -p "$q" --plugin-dir "$P" --setting-sources project,local \
  --permission-mode acceptEdits --permission-prompts none \
  --allowedTools "WebSearch" "WebFetch" "Read" "Write" "Edit" "Glob" "Grep" "Skill" "Agent" \
    "Bash(python3 $P/scripts/*)" "Bash(python3 *)" "Bash(mkdir *)" "Bash(ls *)" "Bash(cat *)" "Bash(head *)" "Bash(grep *)" \
  --max-turns 250 --output-format stream-json --verbose < /dev/null > logs/session.jsonl 2> logs/stderr.txt
echo "exit $?" > logs/done.txt
