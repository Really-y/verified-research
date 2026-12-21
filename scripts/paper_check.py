#!/usr/bin/env python3
"""Elmi məqaləni yoxlayır: Crossref (geri çağırma/düzəliş xəbərdarlıqları) və Unpaywall (açıq tam mətn).

İstifadə: paper_check.py DOI [DOI ...] [--json]
Giriş DOI və ya DOI olan URL ola bilər. Çıxış kodu: 0 təmiz və ya yalnız düzəliş,
2 geri çağırma/çıxarılma/narahatlıq bəyanatı, 1 şəbəkə və ya axtarış xətası.
Yalnız Crossref works/<DOI> sorğusu məcburidir; filter=updates: və Unpaywall
sorğuları istəklidir — onlar uğursuz olarsa nəticə xəbərdarlıqla davam edir və
bilinən geri çağırma/narahatlıq zamanı çıxış kodu 2 xəbərdarlığı üstələyir.
"""
import argparse
import hashlib
import html
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

DEFAULT_EMAIL = "research-bot@example.org"
USER_AGENT = "verified-research (paper_check)"
TIMEOUT = 25
MIN_INTERVAL = 1.0
RETRY_STATUS = {429, 502, 503, 504}
RETRY_BACKOFF = (2, 5, 10)
RETRY_AFTER_CAP = 30
TITLE_RETRACTION_PREFIXES = ("retracted article:", "retracted:", "withdrawn:")
DOI_RE = re.compile(r"10\.\d{4,9}/[^\s\"'<>?#]+")
_last_request = 0.0


class PaperLookupError(Exception):
    pass


def clean_doi(doi):
    doi = doi.strip()
    while doi and doi[-1] in ".,;:!?":
        doi = doi[:-1]
    for op, cl in (("(", ")"), ("[", "]"), ("{", "}")):
        while doi.endswith(cl) and doi.count(cl) > doi.count(op):
            doi = doi[:-1]
            while doi and doi[-1] in ".,;:!?":
                doi = doi[:-1]
    return doi


def extract_dois(values):
    out = []
    seen = set()
    for value in values:
        found = DOI_RE.findall(value)
        if not found:
            raise PaperLookupError("DOI tapılmadı: %s" % value)
        for doi in found:
            doi = clean_doi(doi)
            if doi and doi.lower() not in seen:
                seen.add(doi.lower())
                out.append(doi)
    return out


def fixtures_dir():
    value = os.environ.get("VERIFIED_RESEARCH_API_FIXTURES")
    return Path(value) if value else None


def unpaywall_email():
    if fixtures_dir():
        return DEFAULT_EMAIL
    value = os.environ.get("UNPAYWALL_EMAIL")
    if value and value.strip():
        return value.strip()
    env = Path.cwd() / ".env"
    if env.is_file():
        try:
            for line in env.read_text(encoding="utf-8", errors="ignore").splitlines():
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, val = line.split("=", 1)
                key = key.strip()
                if key.startswith("export "):
                    key = key[7:].strip()
                if key == "UNPAYWALL_EMAIL":
                    val = val.strip().strip('"').strip("'")
                    if val:
                        return val
        except OSError:
            pass
    return DEFAULT_EMAIL


def user_agent(email=None):
    email = email or unpaywall_email()
    return "verified-research (paper_check; mailto:%s)" % email


def _mailto(email=None):
    return email or unpaywall_email()


def _retry_after_delay(error, default):
    headers = getattr(error, "headers", None) or getattr(error, "hdrs", None)
    if headers is None:
        try:
            headers = error.info()
        except Exception:
            headers = None
    value = None
    if headers is not None:
        try:
            value = headers.get("Retry-After")
        except Exception:
            value = None
        if value is None:
            try:
                for k, v in dict(headers).items():
                    if str(k).lower() == "retry-after":
                        value = v
                        break
            except Exception:
                pass
    if value is not None:
        try:
            secs = float(str(value).strip())
        except (TypeError, ValueError):
            return default
        if secs >= 0:
            secs = min(secs, float(RETRY_AFTER_CAP))
            return int(secs) if float(secs).is_integer() else secs
    return default


def fetch_json(url, email=None):
    fdir = fixtures_dir()
    if fdir:
        key = hashlib.sha256(url.encode("utf-8")).hexdigest()[:24] + ".json"
        path = fdir / key
        if not path.is_file():
            raise PaperLookupError("fixture tapılmadı: %s (%s)" % (path, url))
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception as e:
            raise PaperLookupError("fixture oxunmadı: %s: %s" % (path, e))
    global _last_request
    wait = MIN_INTERVAL - (time.monotonic() - _last_request)
    if wait > 0:
        time.sleep(wait)
    raw = None
    for attempt in range(len(RETRY_BACKOFF) + 1):
        req = urllib.request.Request(url, headers={"User-Agent": user_agent(email), "Accept": "application/json"})
        _last_request = time.monotonic()
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
                raw = resp.read()
            break
        except urllib.error.HTTPError as e:
            if e.code in RETRY_STATUS and attempt < len(RETRY_BACKOFF):
                time.sleep(_retry_after_delay(e, RETRY_BACKOFF[attempt]))
                continue
            raise PaperLookupError("HTTP %s: %s" % (e.code, url))
        except Exception as e:
            raise PaperLookupError("şəbəkə xətası: %s (%s)" % (e, url))
    try:
        return json.loads(raw.decode("utf-8"))
    except Exception as e:
        raise PaperLookupError("JSON oxunmadı: %s (%s)" % (e, url))


def work_url(doi, email=None):
    return ("https://api.crossref.org/works/" + urllib.parse.quote(doi, safe="/") +
            "?mailto=" + urllib.parse.quote(_mailto(email), safe="@"))


def notices_url(doi, email=None):
    return ("https://api.crossref.org/works?filter=updates:" +
            urllib.parse.quote(doi, safe="/") +
            "&mailto=" + urllib.parse.quote(_mailto(email), safe="@"))


def unpaywall_url(doi, email=None):
    return ("https://api.unpaywall.org/v2/" + urllib.parse.quote(doi, safe="/") +
            "?email=" + urllib.parse.quote(_mailto(email), safe="@"))


def clean_text(value):
    if isinstance(value, list):
        value = value[0] if value else ""
    if not value:
        return ""
    text = re.sub(r"<[^>]+>", "", str(value))
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def date_from_parts(value):
    if isinstance(value, dict):
        parts = value.get("date-parts")
        if parts and isinstance(parts[0], list) and parts[0]:
            p = parts[0]
            if len(p) >= 3 and p[0] is not None and p[1] is not None and p[2] is not None:
                return "%04d-%02d-%02d" % (int(p[0]), int(p[1]), int(p[2]))
            if len(p) >= 2 and p[0] is not None and p[1] is not None:
                return "%04d-%02d" % (int(p[0]), int(p[1]))
            if p[0] is not None:
                return "%04d" % int(p[0])
        if value.get("date-time"):
            return str(value["date-time"])[:10]
    if isinstance(value, str) and value:
        return value[:10]
    return None


def crossref_year(msg):
    for key in ("published-print", "published-online", "published", "issued", "created"):
        year = date_from_parts(msg.get(key))
        if year:
            return int(year[:4]) if year[:4].isdigit() else year
    return None


def norm_type(value):
    return re.sub(r"[\s_-]+", "-", (value or "").strip().lower()).strip("-")


def is_title_retraction(title):
    return clean_text(title).lower().startswith(TITLE_RETRACTION_PREFIXES)


# Alias sometimes used for the title-prefix signal.
title_is_retraction = is_title_retraction
title_retraction = is_title_retraction


def collect_notices(doi, work_msg, query_msg):
    work_msg = work_msg or {}
    notices = []
    seen = set()

    def add(ntype, date, ndoi, title="", source=None):
        ntype = norm_type(ntype) or "notice"
        key = ((ndoi or "").lower(), ntype)
        if key in seen:
            return
        seen.add(key)
        notices.append({"type": ntype, "date": date, "doi": ndoi, "title": title, "source": source})

    target = doi.lower()
    items = ((query_msg or {}).get("message") or {}).get("items") or []
    for item in items:
        if not isinstance(item, dict):
            continue
        ndoi = item.get("DOI")
        title = clean_text(item.get("title"))
        updates = [u for u in (item.get("update-to") or [])
                   if isinstance(u, dict) and (u.get("DOI") or "").lower() == target]
        if not updates:
            # bu DOI-ni hədəfləməyən qeyd başqa məqaləyə aiddir: onu götürmək təmiz məqaləni "geri çağırılıb" göstərə bilər
            continue
        for update in updates:
            ntype = update.get("type") or "notice"
            date = (date_from_parts(update.get("updated")) or
                    date_from_parts(item.get("published-online")) or
                    date_from_parts(item.get("published-print")) or
                    date_from_parts(item.get("published")) or
                    date_from_parts(item.get("issued")) or
                    date_from_parts(item.get("created")))
            add(ntype, date, ndoi, title, source=update.get("source"))

    for update in work_msg.get("updated-by") or []:
        if not isinstance(update, dict):
            continue
        add(update.get("type") or "notice", date_from_parts(update.get("updated")),
            update.get("DOI"), source=update.get("source"))
    if not notices:
        title = clean_text(work_msg.get("title"))
        if is_title_retraction(title):
            add("retraction", None, work_msg.get("DOI") or doi, title, source="title")
    return notices


def classify(notices):
    types = {norm_type(n.get("type")) for n in notices}
    if types & {"retraction", "retracted", "withdrawal", "withdrawn", "partial-retraction"}:
        return "retracted", "GERİ ÇAĞIRILIB (retracted)", 2
    if types & {"expression-of-concern", "expression-of-concerns"}:
        return "concern", "NARAHATLIQ BƏYANI (expression of concern)", 2
    if notices:
        return "correction", "DÜZƏLİŞ VAR (correction)", 0
    return "clean", "TƏMİZ", 0


def _fetch_json(url, email):
    # Tolerate historical one-argument fetch_json replacements.
    try:
        return fetch_json(url, email)
    except TypeError:
        return fetch_json(url)


def fetch_paper(doi, email=None):
    if email is None:
        email = unpaywall_email()
    warnings = []
    work = _fetch_json(work_url(doi, email), email)
    msg = work.get("message") if isinstance(work, dict) else None
    if not isinstance(msg, dict):
        raise PaperLookupError("Crossref cavabı gözlənilən deyil: %s" % doi)
    try:
        query = _fetch_json(notices_url(doi, email), email)
        if not isinstance(query, dict):
            raise PaperLookupError("Crossref cavabı gözlənilən deyil: %s" % doi)
    except Exception as e:
        warnings.append("Crossref updates sorğusu uğursuz: %s" % e)
        query = None
    try:
        unpaywall = _fetch_json(unpaywall_url(doi, email), email)
        if not isinstance(unpaywall, dict):
            raise PaperLookupError("Unpaywall cavabı gözlənilən deyil: %s" % doi)
    except Exception as e:
        warnings.append("Unpaywall sorğusu uğursuz: %s" % e)
        unpaywall = {}
    notices = collect_notices(doi, msg, query)
    code, label, _ = classify(notices)
    best = unpaywall.get("best_oa_location")
    if not isinstance(best, dict):
        best = None

    def bv(key):
        return best.get(key) if best else None

    oa = {
        "is_oa": bool(unpaywall.get("is_oa")),
        "url_for_pdf": bv("url_for_pdf"),
        "url": bv("url"),
        "host_type": bv("host_type"),
        "license": bv("license"),
        "version": bv("version"),
        "best_oa_location": ({
            "url_for_pdf": bv("url_for_pdf"),
            "url": bv("url"),
            "host_type": bv("host_type"),
            "license": bv("license"),
            "version": bv("version"),
        } if best else None),
    }
    return {
        "doi": msg.get("DOI") or doi,
        "input_doi": doi,
        "title": clean_text(msg.get("title")),
        "journal": clean_text(msg.get("container-title")),
        "year": crossref_year(msg),
        "type": msg.get("type"),
        "cited_by": msg.get("is-referenced-by-count"),
        "status": label,
        "status_code": code,
        "notices": notices,
        "warnings": warnings,
        "oa": oa,
    }


def print_human(result):
    print("DOI: %s" % result["doi"])
    print("Başlıq: %s" % (result["title"] or "-"))
    print("Jurnal: %s" % (result["journal"] or "-"))
    print("İl: %s" % (result["year"] if result["year"] is not None else "-"))
    print("Növ: %s" % (result["type"] or "-"))
    print("Sitat sayı: %s" % (result["cited_by"] if result["cited_by"] is not None else "-"))
    print("Status: %s" % result["status"])
    for warning in result.get("warnings") or []:
        print("XƏBƏRDARLIQ: %s" % warning)
    if result["notices"]:
        print("Xəbərdarlıqlar:")
        for notice in result["notices"]:
            line = "  - %s | %s | %s" % (notice["type"], notice["date"] or "-", notice["doi"] or "-")
            if notice.get("title"):
                line += " | " + notice["title"]
            print(line)
    oa = result["oa"]
    print("Açıq giriş (OA): %s" % ("bəli" if oa["is_oa"] else "xeyr"))
    if oa.get("url_for_pdf"):
        print("  PDF: %s" % oa["url_for_pdf"])
    if oa.get("url"):
        print("  URL: %s" % oa["url"])
    if oa.get("host_type"):
        print("  Host: %s" % oa["host_type"])
    if oa.get("license"):
        print("  Lisenziya: %s" % oa["license"])
    if oa.get("version"):
        print("  Versiya: %s" % oa["version"])
    print()


def main(argv=None):
    parser = argparse.ArgumentParser(description="Elmi məqaləni geri çağırma və açıq tam mətn üçün yoxla")
    parser.add_argument("inputs", nargs="+", help="DOI və ya DOI olan URL")
    parser.add_argument("--json", action="store_true", help="JSON siyahısı çap et")
    args = parser.parse_args(argv)
    try:
        dois = extract_dois(args.inputs)
    except PaperLookupError as e:
        print("XƏTA: %s" % e, file=sys.stderr)
        return 1
    email = unpaywall_email()
    results = []
    errors = []
    severe = False
    has_warnings = False
    for doi in dois:
        try:
            result = fetch_paper(doi, email)
        except PaperLookupError as e:
            errors.append({"input_doi": doi, "error": str(e)})
            if not args.json:
                print("DOI: %s\nXƏTA: %s\n" % (doi, e))
            continue
        results.append(result)
        if result["status_code"] in ("retracted", "concern"):
            severe = True
        if result.get("warnings"):
            has_warnings = True
        if not args.json:
            print_human(result)
    if args.json:
        print(json.dumps(results + errors, ensure_ascii=False, indent=2))
    if errors:
        return 1
    if severe:
        return 2
    return 1 if has_warnings else 0


if __name__ == "__main__":
    sys.exit(main())
