#!/usr/bin/env python3
"""PostToolUse hook: reports/*.md yazılanda verify_report.py işə salır.

Uğursuzluqda nəticəni stderr-ə yazır və 2 kodu ilə çıxır: Claude Code
PostToolUse hook-unda yalnız 2 kodu stderr-i Claude-a göstərir.
"""
import io
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import verify_report  # noqa: E402
from verify_report import verify  # noqa: E402

MAX_ATTEMPTS = 3


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        return 0
    fp = (data.get("tool_input") or {}).get("file_path") or ""
    p = Path(fp)
    if data.get("tool_name") == "Bash":
        # Hesabat skriptlə (Bash) yazıla bilər: son 2 dəqiqədə dəyişmiş və keyfiyyət xülasəsindən yeni olan hesabatı tap
        import time
        cands = []
        for r in Path(data.get("cwd") or ".").glob("reports/*.md"):
            if r.name.endswith(".quality.md"):
                continue
            q = r.with_name(r.stem + ".quality.md")
            m = r.stat().st_mtime
            if time.time() - m < 120 and (not q.exists() or q.stat().st_mtime < m):
                cands.append((m, r))
        if not cands:
            return 0
        p = max(cands)[1]
    elif p.suffix != ".md" or p.parent.name != "reports" or p.name.endswith(".quality.md"):
        return 0
    buf = io.StringIO()
    try:
        rc = verify(p, delay=0.25, out=buf)   # hook-un vaxt həddinə sığmaq üçün qısa fasilə (domen başına keş var)
    except Exception as e:  # skript xətası yoxlamanı səssiz ötürməməlidir
        sys.stderr.write("verified-research yoxlaması işləmədi (%s: %s). Hesabat yoxlanılmamış sayılır; "
                         "bunu istifadəçiyə bildir.\n" % (type(e).__name__, e))
        return 2
    counter = p.with_name("." + p.stem + ".attempts")
    if rc == 0:
        counter.unlink(missing_ok=True)
        return 0
    if verify_report.stage_only(verify_report.LAST_PROBLEMS):
        # Qaralama: rəqəmlər qaydasındadır, yalnız tənqid mərhələsi qalıb. Cəhd sayılmır.
        sys.stderr.write("verified-research: qaralama yoxlandı, rəqəmlər qaydasındadır (cəhd sayılmadı). "
                         "Növbəti addım: critical-review (critic subagenti, critique.json, tənqid bölməsi).\n%s\n"
                         % buf.getvalue())
        return 2
    # Cəhd yalnız irəliləyiş olmayanda sayılır: problemlərin sayı azalırsa, agent düzəldir, dövrə düşməyib.
    # (Şirkət real sınağında hər dəfə fərqli problemləri düzəldən agent 3 cəhddən sonra tənqidə çatmadan dayanırdı.)
    nprob = len(verify_report.LAST_PROBLEMS)
    n, prev = 0, None
    if counter.exists():
        parts = counter.read_text().split()
        n = int(parts[0]) if parts and parts[0].isdigit() else 0
        prev = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else None
    progress = prev is not None and nprob < prev
    if not progress:
        n += 1
    counter.write_text("%d %d" % (n, nprob))
    sys.stderr.write("verified-research yoxlaması (cəhd %d/%d%s): %s\n%s\n"
                     % (n, MAX_ATTEMPTS, ", irəliləyiş var: %d -> %d problem, cəhd sayılmadı" % (prev, nprob) if progress else "",
                        p.name, buf.getvalue()))
    if n >= MAX_ATTEMPTS:
        sys.stderr.write("LİMİT: %d uğursuz cəhd. Hesabatı daha dəyişmə. Dayan və yuxarıdakı "
                         "uğursuz rəqəmləri istifadəçiyə göstər.\n" % n)
    else:
        sys.stderr.write("Uğursuz rəqəmləri mənbədən düzəlt və ya hesabatdan və findings.json-dan çıxar. Rəqəm uydurma.\n")
    return 2


if __name__ == "__main__":
    sys.exit(main())
