#!/usr/bin/env python3
"""Yoxlanılmış tapıntıların lokal bilik bazası (JSONL).

İstifadə:
  findings_kb.py index [reports_qovluğu] [--kb yol]
  findings_kb.py search "<sözlər>" [--country AZ] [--period 2025] [--max-age-days 180] [--top 10] [--json]

Bilik bazası standart olaraq ~/.claude/verified-research/kb.jsonl-də saxlanılır.
Ünvan: --kb, VERIFIED_RESEARCH_KB (off = söndürülüb).
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import sys
import unicodedata
from pathlib import Path

DEFAULT_KB = "~/.claude/verified-research/kb.jsonl"
KEEP_FIELDS = ("indicator", "value", "value_num", "unit", "country", "period", "source_url", "quote",
               "source_tier", "source_org", "context", "render", "data_query")
NOTICE = ("Diqqət: təkrar istifadə edilən tapıntı yeni findings.json-a yenə daxil edilməlidir və "
          "verify_report.py ilə yenidən yoxlanılır (yoxlamasız etibar yoxdur).")
PERIOD_OLD_YEARS = 2

TRANS = str.maketrans({
    "ə": "e", "Ə": "e", "ı": "i", "İ": "i", "I": "i", "ş": "s", "Ş": "s",
    "ç": "c", "Ç": "c", "ğ": "g", "Ğ": "g", "ö": "o", "Ö": "o", "ü": "u", "Ü": "u",
    "ё": "е", "Ё": "е",
})


def kb_path(arg=None):
    """KB faylının yolu. --kb, sonra VERIFIED_RESEARCH_KB, sonra standart yer."""
    if arg:
        return Path(arg).expanduser()
    env = os.environ.get("VERIFIED_RESEARCH_KB", "").strip()
    if env.lower() == "off":
        return None
    if env:
        return Path(env).expanduser()
    return Path(DEFAULT_KB).expanduser()


def today():
    return datetime.date.fromisoformat(os.environ.get("VERIFY_TODAY", datetime.date.today().isoformat()))


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def load_kb(path):
    if not path or not Path(path).exists():
        return []
    out = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if isinstance(d, dict):
            out.append(d)
    return out


def write_kb(path, entries):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in entries), encoding="utf-8")
    tmp.replace(path)


def _verified_sidecar(stem, findings_path):
    """Yan fayl <ad>.verified.json: yalnız yoxlama keçəndə yazılır. Hash uyğun gəlmirsə etibar etmirik."""
    sp = Path(str(stem) + ".verified.json")
    if not sp.exists():
        return None
    try:
        d = json.loads(sp.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(d, dict) or d.get("verdict") != "KEÇDİ":
        return None
    want = d.get("findings_sha256")
    if not want or want != sha256_file(findings_path):
        return None
    return d


def entries_from_report(findings_path, sidecar):
    stem = Path(str(findings_path)[:-len(".findings.json")])
    report = stem.name
    verified = str(sidecar.get("date") or "")
    try:
        data = json.loads(Path(findings_path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    if not isinstance(data, list):
        return []
    out = []
    for f in data:
        if not isinstance(f, dict) or f.get("type") != "fact":
            continue
        url, quote = f.get("source_url"), f.get("quote")
        if not isinstance(url, str) or not url.strip() or not isinstance(quote, str) or not quote.strip():
            continue
        e = {k: f[k] for k in KEEP_FIELDS if k in f}
        e["report"] = report
        e["verified_date"] = verified
        out.append(e)
    return out


def index_dir(reports_dir="reports", kb=None):
    """Qovluqdakı yoxlanmış hesabatların tapıntılarını KB-yə yazır. Yazılan tapıntı sayını qaytarır."""
    path = kb_path(kb)
    if path is None:
        return 0
    reports_dir = Path(reports_dir)
    old = load_kb(path)
    scanned = set()
    fresh = []
    if reports_dir.is_dir():
        for p in sorted(reports_dir.glob("*.findings.json")):
            name = p.name[:-len(".findings.json")]
            scanned.add(name)
            sidecar = _verified_sidecar(Path(str(p)[:-len(".findings.json")]), p)
            if sidecar is None:
                continue
            fresh.extend(entries_from_report(p, sidecar))
    kept = [e for e in old if e.get("report") not in scanned]
    write_kb(path, kept + fresh)
    return len(fresh)


# ---------- axtarış ----------

def norm_text(s):
    s = str(s or "").translate(TRANS).casefold()
    s = unicodedata.normalize("NFD", s)
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = re.sub(r"[^\w]+", " ", s)
    return s.strip()


def stem(tok):
    return tok[:5] if len(tok) >= 6 else tok


def terms(s):
    return {stem(t) for t in norm_text(s).split() if t}


def period_year(period):
    m = re.search(r"\d{4}", str(period or ""))
    return int(m.group(0)) if m else None


def search(kb_entries, query, country=None, period=None, max_age_days=180, top=10, today_date=None):
    today_date = today_date or today()
    qterms = terms(query)
    country_n = norm_text(country) if country else None
    period_n = norm_text(period) if period else None
    scored = []
    for e in kb_entries:
        if not isinstance(e, dict):
            continue
        if country_n is not None and norm_text(e.get("country")) != country_n:
            continue
        if period_n is not None and norm_text(e.get("period")) != period_n:
            continue
        score = 0
        if qterms:
            ind_hits = len(qterms & terms(e.get("indicator")))
            quote_hits = len(qterms & terms(e.get("quote")))
            score += 3 * ind_hits + quote_hits
            if score == 0:
                continue
        if country_n is not None and norm_text(e.get("country")) == country_n:
            score += 2
        if period_n is not None and norm_text(e.get("period")) == period_n:
            score += 2
        warnings = []
        age_days = None
        vd = str(e.get("verified_date") or "")
        try:
            vdate = datetime.date.fromisoformat(vd[:10])
            age_days = (today_date - vdate).days
        except ValueError:
            warnings.append("YOXLAMA TARİXİ YOXDUR və ya oxunmur")
        if age_days is not None and age_days > max_age_days:
            warnings.append("YOXLAMA KÖHNƏDİR: %d gün (> %d gün)" % (age_days, max_age_days))
        py = period_year(e.get("period"))
        if py is not None and today_date.year - py > PERIOD_OLD_YEARS:
            warnings.append("DÖVR KÖHNƏDİR: %s ili 2 ildən köhnədir" % py)
        item = dict(e)
        item["score"] = score
        item["age_days"] = age_days
        item["warnings"] = warnings
        scored.append(item)
    scored.sort(key=lambda x: (-x["score"], -(x.get("age_days") if isinstance(x.get("age_days"), int) else -10**9),
                               str(x.get("indicator") or "")))
    if top is not None and top > 0:
        scored = scored[:top]
    return scored


def print_human(results, as_json=False, query=""):
    if as_json:
        print(json.dumps({"query": query, "notice": NOTICE, "results": results}, ensure_ascii=False, indent=1))
        return
    print("XATIRLATMA: " + NOTICE)
    if not results:
        print("Uyğun yoxlanılmış tapıntı tapılmadı.")
        return
    for i, r in enumerate(results, 1):
        age = ("%d gün" % r["age_days"]) if isinstance(r.get("age_days"), int) else "?"
        print("%d. %s — %s %s (%s, %s) [bal %d, yaş %s, səviyyə %s]" % (
            i, r.get("indicator", "?"), r.get("value", "?"), r.get("unit", ""),
            r.get("country", "?"), r.get("period", "?"), r.get("score", 0), age,
            r.get("source_tier", "?")))
        if r.get("source_org"):
            org = r["source_org"]
            print("   Qurum: %s" % (", ".join(org) if isinstance(org, list) else org))
        print("   Mənbə: %s" % r.get("source_url", ""))
        print("   Sitat: %s" % r.get("quote", ""))
        print("   Hesabat: %s; yoxlanıb: %s" % (r.get("report", "?"), r.get("verified_date", "?")))
        for w in r.get("warnings", []):
            print("   XƏBƏRDARLIQ: " + w)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Yoxlanılmış tapıntıların lokal bilik bazası")
    sub = ap.add_subparsers(dest="cmd", required=True)
    ip = sub.add_parser("index", help="yoxlanmış hesabatların tapıntılarını indekslə")
    ip.add_argument("reports_dir", nargs="?", default="reports")
    ip.add_argument("--kb")
    sp = sub.add_parser("search", help="bilik bazasında axtar")
    sp.add_argument("words", nargs="+")
    sp.add_argument("--country")
    sp.add_argument("--period")
    sp.add_argument("--max-age-days", type=int, default=180)
    sp.add_argument("--top", type=int, default=10)
    sp.add_argument("--json", action="store_true")
    sp.add_argument("--kb")
    a = ap.parse_args(argv)
    if a.cmd == "index":
        path = kb_path(a.kb)
        if path is None:
            print("Bilik bazası söndürülüb (VERIFIED_RESEARCH_KB=off).")
            return 0
        n = index_dir(a.reports_dir, a.kb)
        print("%d tapıntı indeksləndi: %s" % (n, path))
        return 0
    path = kb_path(a.kb)
    if path is None:
        print_human([], a.json, " ".join(a.words).strip())
        return 0
    results = search(load_kb(path), " ".join(a.words), a.country, a.period, a.max_age_days, a.top)
    print_human(results, a.json, " ".join(a.words).strip())
    return 0


if __name__ == "__main__":
    sys.exit(main())
