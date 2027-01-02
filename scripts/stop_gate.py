#!/usr/bin/env python3
"""Stop hook: hesabat yazılıb, amma məcburi yoxlama addımı atlanıbsa, işi bir dəfə davam etdirir.

Hər araşdırma qovluğu üçün ən çox bir dəfə dayandırır, xətada və şübhəli halda susur. Söndürmək: VERIFIED_RESEARCH_STOP_GATE=off.
Fon agenti gözlənilə bilər deyə yalnız hesabat (report.src.md) yazıldıqdan sonra işləyir.
"""
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True

WINDOW, WAITING = 6 * 3600, 15 * 60   # köhnə araşdırmaya qarışma; təzə wording.json: checker hələ işləyə bilər
MARK = ".stop_gate"
NO_PIPELINE = ("hesabat avtomatik yoxlamadan keçməyib: report.src.md yoxdur. `evidence.py map`-i tək əmr kimi işlət; işləyirsə, faktları ev/-ə yaz, `verify`, sintez, "
               "`gate`, `render` ilə davam et. İcazə verilmirsə, yan yol axtarma: report.md-nin ilk sətrində yaz ki, rəqəmlər avtomatik yoxlanmayıb")


def missing(folder, now):
    import evidence as E
    out = list(E.gate(folder))[:8]
    if not (folder / "report.md").exists():
        out.append("report.md yoxdur: `evidence.py render`")
    left = E.absent_open(folder)
    if left:
        out.append("yoxlanmamış \"tapılmadı\" cümləsi: %d (`evidence.py absent`)" % len(left))
    w, d = folder / "wording.json", folder / "drift.json"
    if not w.exists():
        out.append("yazı yoxlaması edilməyib: `evidence.py wording`, sonra checker agenti `wording` sözü ilə")
    elif not d.exists() and now - w.stat().st_mtime > WAITING:
        out.append("checker drift.json yazmayıb")
    return out


def no_pipeline(root, now):
    """Plan var, hesabat yazılıb, amma report.src.md yoxdur: skriptlər heç işləməyib (2026-12-30 sınağında iki sessiya belə bitdi)."""
    out = []
    for p in root.glob("*/plan.json"):
        reports = [r for r in (p.parent / "report.md", root.parent / "report.md") if r.exists()]
        if now - p.stat().st_mtime < WINDOW and not (p.parent / "report.src.md").exists() and not (p.parent / MARK).exists() \
                and any(r.stat().st_mtime >= p.stat().st_mtime for r in reports):
            out.append(p.parent)
    return sorted(out, key=lambda f: -(f / "plan.json").stat().st_mtime)


def decide(payload, now=None):
    now = now or time.time()
    if payload.get("stop_hook_active") or os.environ.get("VERIFIED_RESEARCH_STOP_GATE", "").strip().lower() in ("off", "0", "no", "false"):
        return None
    root = Path(payload.get("cwd") or os.environ.get("CLAUDE_PROJECT_DIR") or ".") / "research"
    drafts = [p for p in root.glob("*/report.src.md") if now - p.stat().st_mtime < WINDOW and (p.parent / "ev").is_dir() and not (p.parent / MARK).exists()]
    skipped = [] if drafts else no_pipeline(root, now)
    if not drafts and not skipped:
        return None
    folder = max(drafts, key=lambda p: p.stat().st_mtime).parent if drafts else skipped[0]
    try:   # başqa sessiyanın araşdırmasına qarışma
        if ("research/" + folder.name) not in Path(payload["transcript_path"]).read_text(encoding="utf-8", errors="replace"):
            return None
    except (KeyError, OSError, TypeError):
        return None
    todo = missing(folder, now) if drafts else [NO_PIPELINE]
    if not todo:
        return None
    (folder / MARK).write_text("\n".join(todo), encoding="utf-8")
    return {"decision": "block", "reason": "deepsearch-harness: research/%s hesabatında atlanmış addım var. Hər birini et və ya edilə bilmirsə, "
                                           "hesabatın \"nə tapılmadı\" hissəsində açıq yaz (sonra yenidən render). Yer doldurmaq üçün uydurma.\n- %s" % (folder.name, "\n- ".join(todo))}


if __name__ == "__main__":
    try:
        r = decide(json.loads(sys.stdin.read() or "{}"))
        if r:
            print(json.dumps(r, ensure_ascii=False))
    except Exception:   # pozuq qapı sessiyanı bağlamamalıdır
        pass
