#!/usr/bin/env python3
"""PreToolUse hook for Bash: dar qadağa siyahısı ilə təhlükəli/ixrac əmrlərini bloklayır.

Plugin bütün sessiyalarda işlədiyi üçün ağ siyahı deyil: normal inkişaf əmrləri (git, npm,
pytest, curl GET, curl -o, skriptlər, cat README) sükutla keçir. Yalnız açıq-aşkar təhlükəli
şablonlar rədd olunur. Söndürmək üçün: VERIFIED_RESEARCH_GUARD=off.
"""
import json
import os
import re
import sys

HOME_PATH = r"(?:~|\$HOME|\$\{HOME\}|/root|/home/[^/\s'\"]+)/\."
SENSITIVE_PATH = r"(?:%s|/etc/)" % HOME_PATH

# Yalnız proqramı stdin-dən oxuyan interpreter: `| sh`, `| bash -s -- -y`, `| python3 -`.
# `| python3 -m json.tool`, `| python3 -c "..."`, `| node script.js` keçir.
_END = r"(?=\s*(?:$|[;&|)]))"
DOWNLOAD_PIPE = [
    re.compile(r"\b(?:curl|wget)\b[^|;&\n]*\|\s*(?:sudo\s+(?:-\S+\s+)*)?(?:env\s+\S+=\S*\s+)*"
               r"(?:sh|bash|zsh|dash|ksh)(?:\s+-s\b|\s+-\s|%s)" % _END, re.I),
    re.compile(r"\b(?:curl|wget)\b[^|;&\n]*\|\s*(?:sudo\s+)?(?:python[0-9.]*|perl|node|ruby)(?:\s+-%s|%s)" % (_END, _END), re.I),
    re.compile(r"\b(?:sh|bash|zsh|source|\.)\s+<\(\s*(?:curl|wget)\b", re.I),
    re.compile(r"\b(?:sh|bash|zsh|python[0-9.]*|perl|node|ruby)\s+-(?:c|e)\s+[\"']?\$\(\s*(?:curl|wget)\b", re.I),
    re.compile(r"\beval\s+[\"']?\$\(\s*(?:curl|wget)\b", re.I),
]

SECRET = (r"(?:\S*\.ssh/\S*|\S*id_(?:rsa|ed25519|ecdsa|dsa)\b\S*|\S*\.aws/credentials|\S*\.netrc|\S*\.git-credentials|"
          r"\S*/root/\.ccr\S*|\S*receipt\.key|\S+\.pem\b|\S*(?<![\w])\.env(?:\.\w+)?\b|"
          r"%s\S+|/etc/(?:shadow|passwd|sudoers)\b)" % HOME_PATH)
NET = r"(?:curl|wget|nc|ncat|netcat|socat|ssh|scp|rsync|sftp|ftp|telnet)"
READER = r"(?:cat|base64|xxd|od|tar|zip|gzip|bzip2|head|tail|openssl|gpg|sed|awk|tac|strings)"

# Gizli faylın MƏZMUNU şəbəkə alətinə axırsa (yalnız istinad yox).
EXFIL = [
    re.compile(r"\b%s\b[^|;&\n]*%s[^|;&\n]*\|\s*(?:sudo\s+)?%s\b" % (READER, SECRET, NET), re.I),       # cat ~/.ssh/id_rsa | nc
    re.compile(r"\b%s\b[^;&\n]*\$\(\s*%s\b[^)]*%s" % (NET, READER, SECRET), re.I),                       # curl -d "$(cat .env)"
    re.compile(r"\b%s\b[^;&\n]*`\s*%s\b[^`]*%s" % (NET, READER, SECRET), re.I),
    re.compile(r"\b(?:nc|ncat|netcat|socat|telnet|ssh\s+\S+)\b[^|;&\n]*<\s*%s" % SECRET, re.I),            # nc host < ~/.aws/credentials
    re.compile(r"\b(?:curl|wget)\b[^|;&\n]*(?:(?:^|\s)(?:-d|--data(?:-binary|-raw|-urlencode)?|--post-file|--body-file)[\s=]+@?"
               r"|-F\s+\S*=@|--form\s+\S*=@|(?:^|\s)(?:-T|--upload-file)\s+)[\"']?%s" % SECRET, re.I),     # curl -F f=@~/.ssh/id_rsa
    re.compile(r"\b(?:scp|rsync|sftp)\b(?:\s+-\S+(?:\s+(?!-)\S+)?)*?[^;&|\n]*?\s%s\s+[\w.@-]+:" % SECRET, re.I),  # scp ~/.ssh/id_rsa host:
    re.compile(r"requests\.(?:post|put)\s*\([^)]*open\s*\(\s*[\"']%s" % SECRET, re.I),
]

ENV_PIPE = re.compile(
    r"(?:^|[;&|(]\s*|\s)(?:env|printenv|set|export\s+-p|declare\s+-x)\s*\|\s*(?:[^|;&\n]*\|\s*)*?(?:sudo\s+)?%s\b" % NET,
    re.I,
)

DENY_REASONS = {
    "download_exec": "Şəbəkədən yüklənmiş mətni birbaşa shell/interpreter-ə ötürmək qadağandır (uzaq kod icrası riski). "
                     "Lazımdırsa: əvvəl fayla yüklə (curl -o x.sh URL), məzmununa bax, sonra işlət.",
    "exfil": "Gizli faylın (~/.ssh, .env, *.pem, ~/.aws, /etc və s.) məzmununu şəbəkə alətinə göndərmək qadağandır (məlumat ixracı riski).",
    "env_pipe": "Mühit dəyişənlərini (env/printenv/set) şəbəkə alətinə ötürmək qadağandır (sirr ixracı riski).",
}

OUTPUT_JSON = {
    "hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny",
        "permissionDecisionReason": "",
    }
}


def detect(command):
    if any(p.search(command) for p in DOWNLOAD_PIPE):
        return "download_exec"
    if any(p.search(command) for p in EXFIL):
        return "exfil"
    if ENV_PIPE.search(command):
        return "env_pipe"
    return None


def main():
    if os.environ.get("VERIFIED_RESEARCH_GUARD", "").strip().lower() == "off":
        return 0
    try:
        data = json.load(sys.stdin)
    except Exception:
        return 0
    tool = data.get("tool_name")
    if tool and tool != "Bash":
        return 0
    command = (data.get("tool_input") or {}).get("command")
    if not isinstance(command, str) or not command.strip():
        return 0
    kind = detect(command)
    if not kind:
        return 0
    # Exit 0 + JSON: Claude Code-un strukturlaşdırılmış PreToolUse qərarı (exit 2 olsa stdout oxunmur).
    reason = "verified-research qoruyucusu: " + DENY_REASONS[kind] + " (Söndürmək: VERIFIED_RESEARCH_GUARD=off)"
    out = json.loads(json.dumps(OUTPUT_JSON))
    out["hookSpecificOutput"]["permissionDecisionReason"] = reason
    print(json.dumps(out, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
