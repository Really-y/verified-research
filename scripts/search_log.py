#!/usr/bin/env python3
"""Axtarış jurnalı (PRISMA-S üslubunda) və doyma hesabı.

searx_search.py hər çağırışı research-data/search-log.jsonl-a yazır. Bu skript
jurnalı oxuyur, xülasə verir və doyma qərarını çap edir:

  python3 search_log.py summary [--log yol]

Jurnal yolu VERIFIED_RESEARCH_SEARCH_LOG mühit dəyişəni ilə dəyişdirilir.
"""
import argparse
import datetime
import json
import os
import re
import sys
import urllib.parse
from pathlib import Path

LOG_ENV = "VERIFIED_RESEARCH_SEARCH_LOG"
OFF_VALUES = ("off", "0", "no")
DEFAULT_REL = Path("research-data") / "search-log.jsonl"
SATURATION_LINE = "DOYMA: son 2 raundda yeni domen sayı 0–1"
NO_SATURATION_LINE = "DOYMA YOXDUR"


def env_value():
    val = os.environ.get(LOG_ENV)
    return val.strip() if isinstance(val, str) else None


def write_path():
    """Jurnalın yazılacağı yol; 'off'/'0'/'no' olanda None."""
    val = env_value()
    if val is not None:
        if val.lower() in OFF_VALUES:
            return None
        return Path(val)
    return Path.cwd() / DEFAULT_REL


def work_root_for(path):
    """reports/ qovluğunun valideyni (iş qovluğu); yoxdursa faylın qovluğu."""
    p = Path(path).resolve()
    if p.is_dir():
        p = p / "x"
    for d in [p] + list(p.parents):
        if d.name.lower() == "reports":
            return d.parent
    return p.parent


def resolve_log_path(report_path=None):
    """Oxuma yolu: mühit dəyişəni, sonra hesabatın iş qovluğu, sonra cwd."""
    val = env_value()
    if val is not None:
        if val.lower() in OFF_VALUES:
            return None
        return Path(val)
    if report_path is not None:
        root_cand = work_root_for(report_path) / DEFAULT_REL
        if root_cand.exists():
            return root_cand
        cwd_cand = Path.cwd() / DEFAULT_REL
        if cwd_cand.exists():
            return cwd_cand
        return root_cand
    return Path.cwd() / DEFAULT_REL


def read_log(path):
    """JSONL jurnalını oxuyur; pozuq sətirlər atılır."""
    entries = []
    if not path:
        return entries
    p = Path(path)
    if not p.exists():
        return entries
    try:
        lines = p.read_text(encoding="utf-8").splitlines()
    except OSError:
        return entries
    for line in lines:
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except ValueError:
            continue
        if isinstance(obj, dict):
            entries.append(obj)
    return entries


def domain_of(url):
    try:
        host = urllib.parse.urlsplit(str(url)).netloc
    except ValueError:
        return ""
    host = (host or "").strip().lower().split("@")[-1].split(":")[0].rstrip(".")
    return host[4:] if host.startswith("www.") else host


def queries_of(entry):
    out, seen = [], set()
    raw = []
    if isinstance(entry, dict):
        q = entry.get("query")
        if isinstance(q, list):
            raw.extend(q)
        elif q not in (None, ""):
            raw.append(q)
        qs = entry.get("queries")
        if isinstance(qs, list):
            raw.extend(qs)
    for q in raw:
        s = str(q).strip()
        if s and s not in seen:
            seen.add(s)
            out.append(s)
    return out


def languages_of(entry):
    out = set()
    if not isinstance(entry, dict):
        return out
    lang = entry.get("lang")
    if isinstance(lang, list):
        vals = lang
    elif lang not in (None, ""):
        vals = [lang]
    else:
        vals = []
    for x in vals:
        s = str(x).strip().lower()
        if s:
            out.add(s)
    return out


def _detect_one(text):
    t = str(text or "")
    if re.search(r"[\u10a0-\u10ff]", t):
        return "ka"
    if re.search(r"[\u0400-\u04ff]", t):
        return "ru"
    if re.search(r"[\u0600-\u06ff]", t):
        return "ar"
    if re.search(r"[\u0590-\u05ff]", t):
        return "he"
    if re.search(r"[\uac00-\ud7af]", t):
        return "ko"
    if re.search(r"[\u4e00-\u9fff]", t):
        return "zh"
    if re.search(r"[\u0e00-\u0e7f]", t):
        return "th"
    if re.search(r"[\u0259\u0131]", t.casefold()):
        return "az"
    if re.search(r"[ğşıöüç]", t.casefold()) or re.search(r"[ĞŞİÖÜÇ]", t):
        return "tr"
    return "en"


def detect_language(queries):
    """Sadə yazı sistemi/əsas hərf əsaslı dil təyini (--lang verilməyəndə)."""
    if isinstance(queries, (list, tuple)):
        text = " ".join(str(q) for q in queries if q)
    else:
        text = str(queries or "")
    return _detect_one(text)


def _next_sid(entries):
    best = 0
    for e in entries:
        m = re.fullmatch(r"S(\d+)", str((e or {}).get("sid", "")))
        if m:
            best = max(best, int(m.group(1)))
    return "S%d" % (best + 1)


def _now_ts():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def append_search(query, lang, engines, top_urls, n_results=None, round_no=1, path=None):
    """Bir axtarış çağırışını jurnala əlavə edir və sid qaytarır ('off' olanda None).

    Sid ardıcıldır (S1, S2, ...); yazma bir sətirlikdir və fcntl kilidi ilə
    paralel əlavələrə davamlıdır.
    """
    target = Path(path) if path is not None else write_path()
    if target is None:
        return None
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        import fcntl
    except ImportError:   # pragma: no cover
        fcntl = None
    line = None
    with open(target, "a+", encoding="utf-8") as f:
        if fcntl is not None:
            fcntl.flock(f.fileno(), fcntl.LOCK_EX)
        try:
            f.seek(0)
            entries = []
            for raw in f.read().splitlines():
                raw = raw.strip()
                if not raw:
                    continue
                try:
                    obj = json.loads(raw)
                except ValueError:
                    continue
                if isinstance(obj, dict):
                    entries.append(obj)
            urls = [str(u) for u in (top_urls or []) if str(u).strip()][:10]
            q = query
            if isinstance(q, (list, tuple)):
                q = str(q[0]) if len(q) == 1 else [str(x) for x in q]
            else:
                q = str(q)
            entry = {
                "sid": _next_sid(entries),
                "ts": _now_ts(),
                "query": q,
                "lang": str(lang or ""),
                "engines": [str(e) for e in (engines or [])],
                "n_results": int(n_results if n_results is not None else len(urls)),
                "top_urls": urls,
                "round": int(round_no if round_no is not None else 1),
            }
            line = json.dumps(entry, ensure_ascii=False)
            f.seek(0, os.SEEK_END)
            f.write(line + "\n")
            f.flush()
            sid = entry["sid"]
        finally:
            if fcntl is not None:
                fcntl.flock(f.fileno(), fcntl.LOCK_UN)
    return sid


def _round_key(value):
    try:
        return (0, int(value))
    except (TypeError, ValueError):
        return (1, str(value))


def summarize(entries):
    """Raundlar üzrə yeni unikal domenlər/sorğular və doyma qərarı."""
    by_round = {}
    for e in entries or []:
        if not isinstance(e, dict):
            continue
        r = e.get("round", 1)
        if r in (None, ""):
            r = 1
        by_round.setdefault(r, []).append(e)
    seen_domains, seen_queries = set(), set()
    rounds = []
    for r in sorted(by_round, key=_round_key):
        doms, qs = set(), set()
        for e in by_round[r]:
            for d in _entry_domains(e):
                doms.add(d)
            for q in queries_of(e):
                qs.add(q)
        new_doms = doms - seen_domains
        new_qs = qs - seen_queries
        seen_domains |= doms
        seen_queries |= qs
        rounds.append({"round": r, "new_domains": len(new_doms), "new_queries": len(new_qs),
                       "domains": sorted(new_doms), "queries": sorted(new_qs)})
    saturated = len(rounds) >= 2 and all(x["new_domains"] <= 1 for x in rounds[-2:])
    return {"rounds": rounds, "saturated": saturated, "domains": len(seen_domains),
            "queries": len(seen_queries)}


def _entry_domains(entry):
    out = set()
    urls = entry.get("top_urls")
    if isinstance(urls, list):
        for u in urls:
            d = domain_of(u)
            if d:
                out.add(d)
    doms = entry.get("domains")
    if isinstance(doms, list):
        for d in doms:
            s = str(d).strip().lower()
            if s:
                out.add(s[4:] if s.startswith("www.") else s)
    return out


def _all_entry_domains(entry):
    return _entry_domains(entry)


def search_appendix(entries, title="Axtarış əlavəsi (PRISMA-S)"):
    """PRISMA-S üslubunda axtarış əlavəsi (Azərbaycan dilində)."""
    entries = [e for e in (entries or []) if isinstance(e, dict)]
    languages, engines = set(), []
    urls, seen_urls = [], set()
    queries, seen_queries = [], set()
    for e in entries:
        languages |= languages_of(e)
        for eng in e.get("engines") or []:
            s = str(eng).strip()
            if s and s not in engines:
                engines.append(s)
        for u in e.get("top_urls") or []:
            s = str(u).strip()
            if s and s not in seen_urls:
                seen_urls.add(s)
                urls.append(s)
        for q in queries_of(e):
            if q not in seen_queries:
                seen_queries.add(q)
                queries.append(q)
    info = summarize(entries)
    lines = ["### %s" % title, ""]
    lines.append("- Axtarış sayı: %d" % len(entries))
    lines.append("- Dillər: %s" % (", ".join(sorted(languages)) or "—"))
    lines.append("- Motorlar: %s" % (", ".join(engines) or "—"))
    lines.append("- Unikal URL-lər: %d" % len(urls))
    lines.append("")
    if info["rounds"]:
        lines.append("| Raund | Yeni domen | Yeni sorğu |")
        lines.append("|---|---|---|")
        for r in info["rounds"]:
            lines.append("| %s | %d | %d |" % (r["round"], r["new_domains"], r["new_queries"]))
        lines.append("")
    lines.append("**Sorğular:**")
    if queries:
        for q in queries:
            clean = re.sub(r"\s+", " ", q.replace("|", "/")).strip()
            lines.append("- %s" % clean)
    else:
        lines.append("- —")
    return "\n".join(lines)


def _summary_text(entries):
    info = summarize(entries)
    lines = []
    for r in info["rounds"]:
        lines.append("Raund %s: %d yeni domen, %d yeni sorğu"
                     % (r["round"], r["new_domains"], r["new_queries"]))
    lines.append(SATURATION_LINE if info["saturated"] else NO_SATURATION_LINE)
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Axtarış jurnalı xülasəsi və doyma yoxlaması")
    sub = ap.add_subparsers(dest="cmd")
    sp = sub.add_parser("summary", help="raundlar üzrə yeni domen/sorğu və doyma qərarı")
    sp.add_argument("--log", help="jurnal faylı (defolt: research-data/search-log.jsonl)")
    args = ap.parse_args(argv)
    if args.cmd != "summary":
        ap.print_help()
        return 2
    path = Path(args.log) if args.log else resolve_log_path()
    if path is None or not path.exists():
        print("Axtarış jurnalı tapılmadı: %s. searx_search.py ilə axtarış et — hər çağırış "
              "research-data/search-log.jsonl-a avtomatik yazılır" % (path or "research-data/search-log.jsonl"),
              file=sys.stderr)
        return 1
    entries = read_log(path)
    print(_summary_text(entries))
    return 0


if __name__ == "__main__":
    sys.exit(main())
