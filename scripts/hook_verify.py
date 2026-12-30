#!/usr/bin/env python3
"""PostToolUse hook: reports/*.md yazılanda verify_report.py işə salır.

Uğursuzluqda nəticəni stderr-ə yazır və 2 kodu ilə çıxır: Claude Code
PostToolUse hook-unda yalnız 2 kodu stderr-i Claude-a göstərir.
"""
import hashlib
import io
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import verdicts  # noqa: E402
import verify_report  # noqa: E402
from verify_report import verify  # noqa: E402

MAX_ATTEMPTS = 3


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        return 0
    if data.get("tool_name") == "WebSearch":
        return log_websearch(data)
    rc = guard_factcheck(data)
    if rc:
        return rc
    targets = find_targets(data)
    if not targets:
        return 0
    verify_report.LIVE = True   # hook arxivə güvənmir: saxta arxiv faylı (agent yaza bilir) canlı yoxlamada üzə çıxır
    worst, skips = 0, []
    for p in targets[:10]:
        worst = max(worst, check_one(p, skips))
    if skips and worst == 0:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse",
                                                  "additionalContext": "\n\n".join(skips)}}, ensure_ascii=False))
    return worst


def research_workspace(cwd):
    """Yalnız deepsearch-harness iş qovluğunda (research-data/ və ya sidecar-lı reports/) jurnal yazılır:
    hook istifadəçinin bütün sessiyalarında işləyir, başqa layihələrə fayl qoymamalıdır."""
    root = Path(cwd)
    if (root / "research-data").is_dir():
        return True
    rep = root / "reports"
    if rep.is_dir():
        for sc in (".brief.json", ".coverage.json", ".findings.json", ".brainstorm.json", ".hypotheses.json"):
            if any(rep.glob("*" + sc)):
                return True
    return False


def log_websearch(data):
    """Daxili WebSearch alətinin hər çağırışını axtarış jurnalına yazır (SearXNG olmasa da not_found/partial
    bəndləri searched_refs ilə əsaslandırıla bilsin). Sid-i additionalContext ilə modelə qaytarır."""
    try:
        import search_log as SL
        cwd = data.get("cwd") or str(Path.cwd())
        if (Path(cwd) / "research").is_dir():   # sürətli yol: tapılan bütün ünvanlar süpürmə üçün yadda qalır
            import sweep
            sweep.remember(cwd, str((data.get("tool_input") or {}).get("query") or ""), data.get("tool_response") or "")
        if SL.env_value() is not None and SL.env_value().lower() in SL.OFF_VALUES:
            return 0
        if not research_workspace(cwd):
            return 0
        query = str((data.get("tool_input") or {}).get("query") or "").strip()
        if not query:
            return 0
        resp = json.dumps(data.get("tool_response") or "", ensure_ascii=False)
        urls = list(dict.fromkeys(re.findall(r"https?://[^\s\"'\\<>)\]]+", resp)))[:10]
        target = Path(SL.env_value()) if SL.env_value() else Path(cwd) / SL.DEFAULT_REL
        sid = SL.append_search(query, SL.detect_language([query]), ["websearch"], urls,
                               n_results=len(urls), path=target)
    except Exception:
        return 0   # jurnal köməkçidir; xətası heç vaxt axtarışı pozmamalıdır
    if sid:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext":
              "deepsearch-harness axtarış jurnalı: bu axtarış %s kimi yazıldı (tapılmayan/qismən bəndlərdə "
              "coverage.json searched_refs-ə yaz)." % sid}}, ensure_ascii=False))
    return 0


REPORT_EXT = (".md", ".markdown")


def in_reports(p):
    return any(part.lower() == "reports" for part in p.parts[:-1])


def is_workspace(report):
    """Hesabat deepsearch-harness iş qovluğundadırmı. Başqa layihələrin reports/ qovluğuna toxunulmur
    (müstəqil Opus tənqidi: hook əlaqəsiz layihədə Bash-dan sonra işə düşüb .attempts faylı yazırdı və "dayan" deyirdi)."""
    r = Path(report)
    stem = r.name[:-len(r.suffix)] if r.suffix else r.name
    if any(r.with_name(stem + sc).exists() for sc in verify_report.SIDECARS):
        return True
    for d in [r.parent] + list(r.parents)[:4]:
        if d.name.lower() == "reports":
            if any(d.glob("*.findings.json")) or any(d.glob("*.coverage.json")):
                return True
            if (d.parent / "research-data").is_dir():
                return True
    # başlıq əsasında tanımaq əlaqəsiz layihələrdə hook-u işə salırdı (müstəqil tənqid, 5-ci dövrə); ilk hesabat sidecar yazılanda yoxlanır
    return False


def report_for(p):
    """Yazılan fayl hesabatdırsa və ya onun yanındakı JSON-dursa, hesabatın yolunu qaytarır."""
    name = p.name
    low = name.lower()
    if not in_reports(p) or low.endswith(".quality.md"):
        return None
    for sc in verify_report.SIDECARS:
        if low.endswith(sc):
            # Xərc (Fable xərc təhlili): src.md/findings.json-un hər Edit-i tam şəbəkə yoxlaması işə salırdı (ge_market-də 26 dəfə).
            # Yan fayllar hesabatın hash-ına daxildir: növbəti render_report/verify (Bash) hesabatı köhnə görüb yoxlayır.
            return None
    if p.suffix.lower() in REPORT_EXT:
        return p
    return None


def is_stale(r):
    """Hesabatın keyfiyyət xülasəsi yoxdur və ya hash-ı uyğun gəlmir: yoxlanmalıdır."""
    q = r.with_name(r.name[:-len(r.suffix)] + ".quality.md")
    try:
        first = q.read_text(encoding="utf-8").split("\n", 1)[0]
    except OSError:
        return True
    # sınaq rejimi və arxivdən keçmə etibarlı keçid deyil: hook canlı yoxlayır (arxiv agentin yaza bildiyi fayldır)
    return verify_report.report_hash(r) not in first or any(m in first for m in ("verified-research: test ", "verified-research: ok-archive "))


# Hesabat yaza bilməyən əmrlər: plugin-in bütün skriptləri (scripts/ qovluğundan oxunur) və sadə oxuma əmrləri.
# Yalnız hesabatı render edən və yoxlayan skriptlər istisnadır.
DENY_SCRIPTS = {"render_report", "verify_report"}
SCRIPTS_DIR = Path(__file__).resolve().parent
_READ_ONLY_SCRIPTS = sorted({p.stem for p in SCRIPTS_DIR.glob("*.py") if p.stem not in DENY_SCRIPTS},
                            key=len, reverse=True)
_READ_ONLY_ALT = "|".join(re.escape(n) for n in _READ_ONLY_SCRIPTS)
READ_ONLY_BASH = re.compile(r"^\s*(?:(?:python3?\s+\S*(?:%s)\.py)|"
                            r"(?:ls|cat|grep|head|tail|wc|find|echo|pwd|mkdir|cd)\b)(?!.*(?:>|render_report|verify_report|\btee\b))"
                            % _READ_ONLY_ALT)


SIGNED_FILES = ((".factcheck.json", "fact-checker", "factcheck_receipt"),
                (".attribution.json", "attribution-judge", "attribution_receipt"))


def guard_factcheck(data):
    """factcheck.json-u yalnız fact-checker, attribution.json-u yalnız attribution-judge yazır:
    onların Write/Edit-inə qəbz verilir, başqasınınkı qəbzi silir."""
    if data.get("tool_name") not in ("Write", "Edit", "MultiEdit"):
        return 0
    fp = str((data.get("tool_input") or {}).get("file_path") or "")
    low = fp.lower()
    if low.endswith((".factcheck.json.receipt", ".attribution.json.receipt", ".critique.json.receipt")):
        Path(fp).unlink(missing_ok=True)
        sys.stderr.write("deepsearch-harness: qəbz faylını yalnız hook yazır; silindi.\n")
        return 2
    if low.endswith(".critique.json") and Path(fp).exists():
        # critic yazanda imzalanır; müəllif yalnız response sahələrini doldurur (imza onları əhatə etmir),
        # etirazı dəyişsə və ya silsə verify_report imzanın uyğunsuzluğunu görür. Qəbz burada silinmir.
        if str(data.get("agent_type") or "").split(":")[-1] == "critic":
            verify_report.critique_receipt(Path(fp))
        return 0
    for suffix, agent in verdicts.PARTS.items():
        if low.endswith(suffix) and Path(fp).exists():
            return merge_verdicts(Path(fp), agent, str(data.get("agent_type") or "").split(":")[-1])
    for suffix, agent, receipt_fn in SIGNED_FILES:
        if not low.endswith(suffix) or not Path(fp).exists():
            continue
        if str(data.get("agent_type") or "").split(":")[-1] == agent:
            getattr(verify_report, receipt_fn)(Path(fp))
            return 0
        verify_report.receipt_path(fp).unlink(missing_ok=True)
        sys.stderr.write("deepsearch-harness: %s %s subagenti tərəfindən yazılmayıb, hökmlər etibarsız sayıldı. "
                         "Faylı özün yazma; deepsearch-harness:%s-i çağır.\n" % (Path(fp).name, agent, agent))
        return 2
    return 0


def merge_verdicts(part, agent, writer):
    """Agentin qısa hökm faylını tam fayla birləşdirib imzalayır; başqasının yazdığı hissə silinir, əvvəlki imzalı fayl qalır."""
    if writer != agent:
        part.unlink(missing_ok=True)
        sys.stderr.write("deepsearch-harness: %s yalnız %s subagenti yaza bilər; silindi. deepsearch-harness:%s-i çağır.\n"
                         % (part.name, agent, agent))
        return 2
    try:
        full, missing = verdicts.merge_part(part)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
        sys.stderr.write("deepsearch-harness: %s qəbul edilmədi: %s. Düzəldib yenidən yaz.\n" % (part.name, e))
        return 2
    (verify_report.factcheck_receipt if agent == "fact-checker" else verify_report.attribution_receipt)(full)
    if missing:
        sys.stderr.write("deepsearch-harness: hökmlər %s faylına yazıldı, amma bunların hökmü yoxdur: %s. Faylı onlarla birlikdə "
                         "yenidən yaz.\n" % (full.name, ", ".join(missing)))
        return 2
    part.unlink(missing_ok=True)
    return 0


def find_targets(data):
    if data.get("tool_name") == "Bash":
        if READ_ONLY_BASH.match(str((data.get("tool_input") or {}).get("command") or "")):
            return []
        # Hesabat skriptlə yazıla bilər: iş qovluğunda (və yuxarıdakı 3 qovluqda) bütün reports/ altında yoxlanmamışları tap
        roots, base = [], Path(data.get("cwd") or ".").resolve()
        for d in [base] + list(base.parents)[:3]:
            roots += [x for x in d.iterdir() if x.is_dir() and x.name.lower() == "reports"] if d.exists() else []
        out = []
        for root in roots:
            for r in root.rglob("*"):
                if r.is_file() and r.suffix.lower() in REPORT_EXT and not r.name.lower().endswith((".quality.md", ".src.md")) \
                        and is_workspace(r) and is_stale(r):
                    out.append((r.stat().st_mtime, r))
        return [r for _, r in sorted(out, reverse=True)]
    ti = data.get("tool_input") or {}
    paths = [ti.get("file_path") or ti.get("notebook_path") or ""] + [e.get("file_path", "") for e in ti.get("edits", []) if isinstance(e, dict)]
    out = []
    for fp in paths:
        if fp:
            r = report_for(Path(fp))
            if r and r not in out and is_workspace(r):
                out.append(r)
    return out


def failures_only(out):
    """Xərc: təsdiqlənən sətirlər hər dəfə kontekstə yenidən yazılırdı (6–13 KB/cəhd). Yalnız problemləri, xəbərdarlıqları və nəticəni saxla."""
    keep = [l for l in out.splitlines() if "✘" in l or "⚠" in l or l.startswith(("Nəticə:", "YOXLAMA", "NƏ YOXLANIB"))]
    return "\n".join(keep) if keep else out


def state_path(p):
    return p.with_name("." + p.stem + ".last.json")


def report_state_hash(p):
    """Hesabatın .md/.src.md faylı və eyni gövdəli bütün .json yan fayllarının məzmun hash-ı."""
    rp = Path(p)
    stem = rp.name[:-len(rp.suffix)] if rp.suffix else rp.name
    files = [rp, rp.with_name(stem + ".src.md")]
    prefix = stem + "."
    sidecars = [f for f in rp.parent.iterdir() if f.is_file() and f.name.startswith(prefix) and f.name.endswith(".json")]
    # imza qəbzləri (.<stem>.*.json.receipt) və axtarış jurnalı da nəticəyə təsir edir: dəyişsələr yenidən yoxla
    sidecars += [f for f in rp.parent.iterdir() if f.is_file() and f.name.startswith("." + prefix) and f.name.endswith(".receipt")]
    try:
        import search_log as _SL
        lp = _SL.resolve_log_path(str(rp))
        if lp:
            files.append(Path(lp))
    except Exception:
        pass
    h = hashlib.sha256()
    for f in files + sorted(sidecars):
        try:
            b = f.read_bytes()
            h.update(b"%s:%d:" % (f.name.encode(), len(b)) + b)
        except OSError:
            h.update(b"%s:-:" % f.name.encode())
    return h.hexdigest()[:16]


def load_state(p):
    try:
        d = json.loads(state_path(p).read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else None
    except (OSError, ValueError):
        return None


def save_state(p, ok, summary):
    try:
        state_path(p).write_text(json.dumps({"hash": report_state_hash(p), "ok": bool(ok), "summary": summary},
                                            ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass


def pass_context(text, skips):
    """Keçən hesabatın mətnini agentə çatdırır; bir neçə hesabat olanda main() hamısını bir çıxışda verir."""
    if skips is not None:
        skips.append(text)
    else:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": text}}, ensure_ascii=False))


def check_one(p, skips=None):
    cached = load_state(p)
    if cached and cached.get("hash") == report_state_hash(p):
        summary = cached.get("summary") or ("YOXLAMA KEÇDİ" if cached.get("ok") else "YOXLAMA UĞURSUZ")
        if not cached.get("ok"):
            # Uğursuz nəticə dəyişməyib: yenidən yükləmədən eyni bloklayıcı siqnalı ver (cəhd sayılmır)
            sys.stderr.write("deepsearch-harness: %s dəyişməyib, əvvəlki yoxlamanın nəticəsi qüvvədədir "
                             "(cəhd sayılmadı):\n%s\n" % (p.name, summary))
            return 2
        pass_context(summary, skips)
        return 0
    buf = io.StringIO()
    try:
        rc = verify(p, delay=0.25, out=buf)   # hook-un vaxt həddinə sığmaq üçün qısa fasilə (domen başına keş var)
    except Exception as e:  # skript xətası yoxlamanı səssiz ötürməməlidir
        sys.stderr.write("deepsearch-harness yoxlaması işləmədi (%s: %s). Hesabat yoxlanılmamış sayılır; "
                         "bunu istifadəçiyə bildir.\n" % (type(e).__name__, e))
        return 2
    counter = p.with_name("." + p.stem + ".attempts")
    if rc == 0:
        counter.unlink(missing_ok=True)
        msg = failures_only(buf.getvalue())
        save_state(p, True, msg)
        if "⚠" in msg:   # keçən hesabatın bloklamayan siqnallarını agent başqa yerdə görmür
            pass_context(msg, skips)
        return 0
    if verify_report.stage_only(verify_report.LAST_PROBLEMS):
        # Qaralama: rəqəmlər qaydasındadır, yalnız tənqid mərhələsi qalıb. Cəhd sayılmır.
        msg = failures_only(buf.getvalue())
        save_state(p, False, msg)
        sys.stderr.write("deepsearch-harness: qaralama yoxlandı, rəqəmlər qaydasındadır (cəhd sayılmadı). "
                         "Növbəti addım: critical-review (critic subagenti, critique.json, tənqid bölməsi).\n%s\n"
                         % msg)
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
    msg = failures_only(buf.getvalue())
    save_state(p, False, msg)
    sys.stderr.write("deepsearch-harness yoxlaması (cəhd %d/%d%s): %s\n%s\n"
                     % (n, MAX_ATTEMPTS, ", irəliləyiş var: %d -> %d problem, cəhd sayılmadı" % (prev, nprob) if progress else "",
                        p.name, msg))
    if n >= MAX_ATTEMPTS:
        sys.stderr.write("LİMİT: %d uğursuz cəhd. Uğursuz RƏQƏMLƏRİ daha düzəltməyə çalışma (onları hesabatdan çıxar və ya "
                         "\"yoxlanmayıb\" kimi işarələ). Amma qalan mərhələləri BİTİR: tənqid (critic), critique.json, "
                         "tənqid bölməsi. Sonda uğursuz rəqəmləri istifadəçiyə göstər.\n" % n)
    else:
        sys.stderr.write("Uğursuz rəqəmləri mənbədən düzəlt və ya hesabatdan və findings.json-dan çıxar. Rəqəm uydurma.\n")
    return 2


if __name__ == "__main__":
    sys.exit(main())
