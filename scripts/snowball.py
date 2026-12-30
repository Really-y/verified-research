#!/usr/bin/env python3
"""OpenAlex-də istinad zənciri (snowballing): məqalənin istinad etdikləri və onu sitat gətirənlər.

İstifadə:
  snowball.py 10.1038/s41586-020-2649-2
  snowball.py W3035965352 --mode forward --since 2021 --max 10
  snowball.py "Array programming with NumPy" --mode back --depth 1 --json
  snowball.py "cocoa farmer living income" --mode search --since 2020 --max 10   # mövzu üzrə məqalə axtarışı, açarsız

Giriş DOI, OpenAlex ID (W...) və ya başlıq axtarışı ola bilər. Nəticələr
sitat sayı, təzəlik və ümumi istinad örtüşməsi (overlap) üzrə sıralanır.
Geri çağırılmış məqalələr "GERİ ÇƏKİLİB", preprintlər "PREPRINT" kimi işarələnir.
VERIFIED_RESEARCH_OPENALEX_FIXTURES=<qovluq> olduqda şəbəkə əvəzinə
<sha256(url)[:24]>.json faylları oxunur (testlər üçün).
"""
import argparse
import hashlib
import json
import math
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

BASE_URL = "https://api.openalex.org"
SELECT = ("id,doi,display_name,publication_year,type,cited_by_count,is_retracted,"
          "referenced_works,primary_location,best_oa_location,open_access")
TIMEOUT = 25
MIN_INTERVAL = 0.11
RETRY_STATUS = {429, 500, 502, 503, 504}
RETRY_BACKOFF = (1, 2, 4)
RETRY_AFTER_CAP = 30
DOI_RE = re.compile(r"10\.\d{4,9}/[^\s\"'?#]+")   # SICI DOI-ları "<" ">" daşıyır: 10.1002/(SICI)...49:8<693::AID-ASI4>3.0.CO;2-O
ID_RE = re.compile(r"^W\d+$")
PAGE_LIMIT = 200

_last_request = 0.0


class SnowballError(Exception):
    pass


def clean_doi(doi):
    doi = (doi or "").strip()
    doi = re.sub(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)", "", doi, flags=re.IGNORECASE)
    while doi and doi[-1] in ".,;:!?":
        doi = doi[:-1]
    for op, cl in (("(", ")"), ("[", "]"), ("{", "}")):
        while doi.endswith(cl) and doi.count(cl) > doi.count(op):
            doi = doi[:-1]
            while doi and doi[-1] in ".,;:!?":
                doi = doi[:-1]
    return doi.strip()


def normalize_doi(value):
    doi = clean_doi(value)
    return doi.lower() if doi else ""


def normalize_id(value):
    if not value:
        return ""
    match = re.search(r"(W\d+)", str(value))
    return match.group(1) if match else ""


def classify_input(value):
    text = (value or "").strip()
    if not text:
        raise SnowballError("sorğu boşdur: DOI, OpenAlex ID (W...) və ya başlıq yazın")
    match = DOI_RE.search(text)
    if match:
        doi = clean_doi(match.group(0))
        if doi:
            return "doi", doi
    if ID_RE.match(text):
        return "id", text
    match = re.fullmatch(r"(?:https?://(?:api\.)?openalex\.org/(?:works/)?)?(W\d+)/?", text)
    if match:
        return "id", match.group(1)
    return "search", text


def _with_mailto(url):
    mailto = os.environ.get("VERIFIED_RESEARCH_OPENALEX_MAILTO", "").strip()
    if mailto:
        url += ("&" if "?" in url else "?") + "mailto=" + urllib.parse.quote(mailto, safe="@")
    return url


def _url(path, params):
    query = urllib.parse.urlencode(params, quote_via=urllib.parse.quote, safe=":,|")
    return _with_mailto(BASE_URL + path + ("?" + query if query else ""))


def seed_url(kind, value):
    if kind == "doi":
        return _url("/works/https://doi.org/" + urllib.parse.quote(value, safe="/:()"), {"select": SELECT})
    if kind == "id":
        return _url("/works/" + value, {"select": SELECT})
    return _url("/works", {"search": value, "per-page": 1, "select": SELECT})


def back_url(ids):
    return _url("/works", {
        "filter": "openalex_id:" + "|".join(ids),
        "per-page": min(PAGE_LIMIT, max(50, len(ids))),
        "select": SELECT,
    })


def forward_url(wid, max_results, since=None):
    filt = "cites:" + wid
    if since:
        filt += ",from_publication_date:%04d-01-01" % int(since)
    return _url("/works", {
        "filter": filt,
        "per-page": min(PAGE_LIMIT, max(1, int(max_results))),
        "sort": "cited_by_count:desc",
        "select": SELECT,
    })


def topic_url(text, max_results, since=None):
    params = {"search": text, "per-page": min(PAGE_LIMIT, max(1, int(max_results))), "select": SELECT + ",abstract_inverted_index"}
    if since:
        params["filter"] = "from_publication_date:%04d-01-01" % int(since)
    return _url("/works", params)


def abstract_of(work, limit=260):
    """OpenAlex annotasiyanı söz -> mövqe kimi verir."""
    pos = sorted((p, w) for w, ps in (work.get("abstract_inverted_index") or {}).items() for p in ps)
    text = re.sub(r"\s+", " ", " ".join(w for _, w in pos)).strip()
    return text[:limit] + ("…" if len(text) > limit else "")


def topic_search(text, max_results=10, since=None):
    """Mövzuya uyğun məqalələr, OpenAlex-in uyğunluq sırası ilə. Geri çağırılanlar işarələnir, atılmır."""
    works = (fetch_json(topic_url(text, max_results, since)) or {}).get("results") or []
    out = ["Mövzu: %s | %d məqalə. Bu siyahı yol göstərəndir: faktı məqalənin öz səhifəsindən götür." % (text, len(works))]
    for n, w in enumerate(works, 1):
        flag = "[GERİ ÇƏKİLİB] " if is_retracted_work(w) else "[PREPRINT] " if is_preprint_work(w) else ""
        out.append("%d. %s%s (%s; %s; sitat %s)\n   %s%s\n   %s" % (n, flag, _title(w), _year(w) or "il yoxdur", venue_of(w) or "mənbə yoxdur", _cites(w), w.get("doi") or w.get("id") or "",
                                                              " | PDF: " + pdf_url_of(w) if pdf_url_of(w) else "", abstract_of(w)))
    return "\n".join(out)


def fixture_path(url):
    directory = os.environ.get("VERIFIED_RESEARCH_OPENALEX_FIXTURES", "").strip()
    if not directory:
        return None
    return Path(directory) / (hashlib.sha256(str(url).encode("utf-8")).hexdigest()[:24] + ".json")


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
                for key, val in dict(headers).items():
                    if str(key).lower() == "retry-after":
                        value = val
                        break
            except Exception:
                pass
    if value is not None:
        try:
            seconds = float(str(value).strip())
        except (TypeError, ValueError):
            return default
        if seconds >= 0:
            seconds = min(seconds, float(RETRY_AFTER_CAP))
            return int(seconds) if float(seconds).is_integer() else seconds
    return default


def _user_agent():
    mailto = os.environ.get("VERIFIED_RESEARCH_OPENALEX_MAILTO", "").strip()
    if mailto:
        return "deepsearch-harness (snowball; mailto:%s)" % mailto
    return "deepsearch-harness (snowball)"


def fetch_json(url):
    path = fixture_path(url)
    if path is not None:
        if not path.is_file():
            raise SnowballError("fixture tapılmadı: %s (%s)" % (path, url))
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception as e:
            raise SnowballError("fixture oxunmadı: %s: %s" % (path, e))
    global _last_request
    wait = MIN_INTERVAL - (time.monotonic() - _last_request)
    if wait > 0:
        time.sleep(wait)
    raw = None
    for attempt in range(len(RETRY_BACKOFF) + 1):
        request = urllib.request.Request(url, headers={
            "User-Agent": _user_agent(),
            "Accept": "application/json",
        })
        _last_request = time.monotonic()
        try:
            with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
                raw = response.read()
            break
        except urllib.error.HTTPError as e:
            if e.code in RETRY_STATUS and attempt < len(RETRY_BACKOFF):
                time.sleep(_retry_after_delay(e, RETRY_BACKOFF[attempt]))
                continue
            raise SnowballError("HTTP %s: %s" % (e.code, url))
        except Exception as e:
            raise SnowballError("şəbəkə xətası: %s (%s)" % (e, url))
    try:
        return json.loads(raw.decode("utf-8"))
    except Exception as e:
        raise SnowballError("JSON oxunmadı: %s (%s)" % (e, url))


def resolve_seed(value):
    kind, parsed = classify_input(value)
    data = fetch_json(seed_url(kind, parsed))
    if kind == "search":
        results = data.get("results") if isinstance(data, dict) else None
        if not results:
            raise SnowballError("başlıq üzrə məqalə tapılmadı: %s" % parsed)
        work = results[0]
        if not isinstance(work, dict) or not work.get("id"):
            raise SnowballError("OpenAlex cavabı gözlənilən deyil: %s" % parsed)
        return work
    if not isinstance(data, dict) or not data.get("id"):
        raise SnowballError("OpenAlex cavabı gözlənilən deyil: %s" % parsed)
    return data


def venue_of(work):
    for key in ("primary_location", "best_oa_location"):
        location = work.get(key)
        if isinstance(location, dict):
            source = location.get("source")
            if isinstance(source, dict) and source.get("display_name"):
                return str(source["display_name"])
    host = work.get("host_venue")
    if isinstance(host, dict) and host.get("display_name"):
        return str(host["display_name"])
    return ""


def pdf_url_of(work):
    for key in ("best_oa_location", "primary_location"):
        location = work.get(key)
        if isinstance(location, dict) and location.get("pdf_url"):
            return str(location["pdf_url"])
    open_access = work.get("open_access")
    if isinstance(open_access, dict):
        url = open_access.get("oa_url")
        if url and ".pdf" in str(url).lower():
            return str(url)
    return ""


def is_retracted_work(work):
    if work.get("is_retracted"):
        return True
    title = (work.get("display_name") or work.get("title") or "").strip().lower()
    return title.startswith(("retracted:", "retracted article:", "withdrawn:"))


def is_preprint_work(work):
    kind = str(work.get("type") or "").strip().lower()
    return kind in ("preprint", "posted-content")


def referenced_ids(work):
    out = []
    seen = set()
    for item in work.get("referenced_works") or []:
        wid = normalize_id(item)
        if wid and wid not in seen:
            seen.add(wid)
            out.append(wid)
    return out


def _title(work):
    return str(work.get("display_name") or work.get("title") or "").strip()


def _year(work):
    value = work.get("publication_year")
    try:
        return int(value) if value is not None else None
    except (TypeError, ValueError):
        return None


def _cites(work):
    try:
        return max(0, int(work.get("cited_by_count") or 0))
    except (TypeError, ValueError):
        return 0


def _merge_entry(store, indexes, entry_key, work, connections, direction):
    wid = normalize_id(work.get("id"))
    doi = normalize_doi(work.get("doi"))
    id_index, doi_index = indexes
    key = None
    if wid and wid in id_index:
        key = id_index[wid]
    if doi and doi in doi_index:
        other = doi_index[doi]
        if key is None:
            key = other
        elif other != key:
            kept = store[key]
            dropped = store.pop(other)
            kept["_connections"].update(dropped["_connections"])
            kept["_dirs"].update(dropped["_dirs"])
            kept["_refs"].update(dropped["_refs"])
            for old_id, mapped in list(id_index.items()):
                if mapped == other:
                    id_index[old_id] = key
            for old_doi, mapped in list(doi_index.items()):
                if mapped == other:
                    doi_index[old_doi] = key
            for field, val in dropped.items():
                if not field.startswith("_") and not kept.get(field) and val:
                    kept[field] = val
    if key is None:
        key = wid or ("doi:" + doi if doi else "title:" + _title(work).lower() + "|" + str(_year(work)))
    entry = store.get(key)
    if entry is None:
        entry = {
            "id": wid,
            "doi": doi,
            "title": _title(work),
            "year": _year(work),
            "venue": venue_of(work),
            "cited_by_count": _cites(work),
            "type": str(work.get("type") or "").strip().lower(),
            "is_retracted": is_retracted_work(work),
            "is_preprint": is_preprint_work(work),
            "oa_pdf_url": pdf_url_of(work),
            "_connections": set(),
            "_dirs": set(),
            "_refs": set(referenced_ids(work)),
        }
        store[key] = entry
    else:
        if not entry.get("id") and wid:
            entry["id"] = wid
        if not entry.get("doi") and doi:
            entry["doi"] = doi
        if not entry.get("title") and _title(work):
            entry["title"] = _title(work)
        if entry.get("year") is None and _year(work) is not None:
            entry["year"] = _year(work)
        if not entry.get("venue"):
            entry["venue"] = venue_of(work)
        if not entry.get("type"):
            entry["type"] = str(work.get("type") or "").strip().lower()
        if not entry.get("oa_pdf_url"):
            entry["oa_pdf_url"] = pdf_url_of(work)
        entry["cited_by_count"] = max(entry.get("cited_by_count") or 0, _cites(work))
        entry["is_retracted"] = bool(entry.get("is_retracted") or is_retracted_work(work))
        entry["is_preprint"] = bool(entry.get("is_preprint") or is_preprint_work(work))
        entry["_refs"].update(referenced_ids(work))
        if not wid:
            wid = entry.get("id") or ""
        if not doi:
            doi = entry.get("doi") or ""
    if wid:
        id_index[wid] = key
    if doi:
        doi_index[doi] = key
    entry["_connections"].update(connections)
    entry["_dirs"].add(direction)
    return key


def rank_score(entry, current_year=None):
    if current_year is None:
        current_year = time.gmtime().tm_year
    cites = entry.get("cited_by_count") or 0
    year = entry.get("year")
    recency = 0.0
    if isinstance(year, int):
        age = max(0, current_year - year)
        recency = max(0.0, 1.0 - age / 25.0)
    overlap = len(entry.get("_connections") or [])
    return 2.0 * math.log1p(cites) + 2.0 * recency + 4.0 * overlap


def snowball(query, mode="both", depth=1, max_results=25, since=None):
    seed = resolve_seed(query)
    seed_id = normalize_id(seed.get("id"))
    seed_doi = normalize_doi(seed.get("doi"))
    store = {}
    indexes = ({}, {})
    direction_names = ("back", "forward") if mode == "both" else (mode,)
    frontier = [(seed, None)]
    expanded = set()
    layers = 0

    for level in range(max(1, int(depth))):
        next_keys = set()
        if mode in ("back", "both"):
            ref_map = {}
            for work, _ in frontier:
                fwid = normalize_id(work.get("id"))
                if not fwid:
                    continue
                for rid in referenced_ids(work):
                    ref_map.setdefault(rid, set()).add(fwid)
            ids = sorted(ref_map)
            for start in range(0, len(ids), 50):
                chunk = ids[start:start + 50]
                data = fetch_json(back_url(chunk))
                results = data.get("results") if isinstance(data, dict) else None
                if not isinstance(results, list):
                    raise SnowballError("OpenAlex cavabı gözlənilən deyil: referenced_works")
                chunk_set = set(chunk)
                for work in results:
                    if not isinstance(work, dict):
                        continue
                    wid = normalize_id(work.get("id"))
                    if wid not in chunk_set:
                        continue
                    if wid == seed_id or (seed_doi and normalize_doi(work.get("doi")) == seed_doi):
                        continue
                    year = _year(work)
                    if since is not None and (year is None or year < int(since)):
                        continue
                    key = _merge_entry(store, indexes, None, work, ref_map[wid], "back")
                    next_keys.add(key)
        if mode in ("forward", "both"):
            for work, _ in frontier:
                fwid = normalize_id(work.get("id"))
                if not fwid:
                    continue
                data = fetch_json(forward_url(fwid, max_results, since))
                results = data.get("results") if isinstance(data, dict) else None
                if not isinstance(results, list):
                    raise SnowballError("OpenAlex cavabı gözlənilən deyil: cites:%s" % fwid)
                for cited in results:
                    if not isinstance(cited, dict):
                        continue
                    wid = normalize_id(cited.get("id"))
                    if wid == seed_id or (seed_doi and normalize_doi(cited.get("doi")) == seed_doi):
                        continue
                    year = _year(cited)
                    if since is not None and (year is None or year < int(since)):
                        continue
                    key = _merge_entry(store, indexes, None, cited, {fwid}, "forward")
                    next_keys.add(key)
        layers = level + 1
        if level + 1 < int(depth):
            for _, key in frontier:
                if key is not None:
                    expanded.add(key)
            pool = [(key, entry) for key, entry in store.items() if key not in expanded]
            pool.sort(key=lambda pair: rank_score(pair[1]), reverse=True)
            chosen = pool[:max(1, int(max_results))]
            if not chosen:
                break
            frontier = []
            for key, entry in chosen:
                expanded.add(key)
                work = {
                    "id": "https://openalex.org/" + entry["id"] if entry.get("id") else "",
                    "referenced_works": sorted("https://openalex.org/" + rid for rid in (entry.get("_refs") or set())),
                }
                frontier.append((work, key))

    results = []
    for entry in store.values():
        connections = entry.get("_connections") or set()
        score = rank_score(entry)
        labels = []
        if entry.get("is_retracted"):
            labels.append("GERİ ÇƏKİLİB")
        if entry.get("is_preprint"):
            labels.append("PREPRINT")
        results.append({
            "id": entry.get("id") or "",
            "openalex_id": ("https://openalex.org/" + entry["id"]) if entry.get("id") else "",
            "doi": entry.get("doi") or "",
            "doi_url": ("https://doi.org/" + entry["doi"]) if entry.get("doi") else "",
            "title": entry.get("title") or "",
            "year": entry.get("year"),
            "venue": entry.get("venue") or "",
            "cited_by_count": entry.get("cited_by_count") or 0,
            "type": entry.get("type") or "",
            "is_retracted": bool(entry.get("is_retracted")),
            "preprint": bool(entry.get("is_preprint")),
            "oa_pdf_url": entry.get("oa_pdf_url") or "",
            "overlap": len(connections),
            "score": round(score, 6),
            "labels": labels,
            "_sort": (score, entry.get("cited_by_count") or 0, entry.get("year") or 0, entry.get("id") or ""),
        })
    results.sort(key=lambda item: item["_sort"], reverse=True)
    for item in results:
        item.pop("_sort", None)
    max_results = max(1, int(max_results))
    trimmed = results[:max_results]
    for index, item in enumerate(trimmed, 1):
        item["rank"] = index
    return {
        "query": query,
        "mode": mode,
        "depth": int(depth),
        "since": int(since) if since is not None else None,
        "max": max_results,
        "seed": {
            "id": seed_id,
            "openalex_id": ("https://openalex.org/" + seed_id) if seed_id else "",
            "doi": normalize_doi(seed.get("doi")),
            "title": _title(seed),
            "year": _year(seed),
            "is_retracted": is_retracted_work(seed),
            "type": seed.get("type") or "",
        },
        "directions": list(direction_names),
        "layers": layers,
        "total_found": len(results),
        "results": trimmed,
    }


def format_human(data):
    seed = data["seed"]
    lines = []
    lines.append("Seed: %s (%s)" % (seed.get("title") or "-", seed.get("year") if seed.get("year") is not None else "-"))
    lines.append("  OpenAlex: %s | DOI: %s" % (seed.get("id") or "-", seed.get("doi") or "-"))
    if seed.get("is_retracted"):
        lines.append("  XƏBƏRDARLIQ: başlanğıc məqalə GERİ ÇƏKİLİB; onun nəticələrinə sübut kimi istinad etmə "
                     "(paper_check.py ilə yoxla).")
    lines.append("Rejim: %s | Dərinlik: %s | Maksimum: %s | İldən: %s" % (
        data["mode"], data["depth"], data["max"], data["since"] if data["since"] is not None else "-"))
    lines.append("Nəticələr: %d (tapılan: %d)" % (len(data["results"]), data["total_found"]))
    lines.append("")
    lines.append("| № | Başlıq | İl | Mənbə | Sitat | Növ | Bayraq | DOI | OA PDF |")
    lines.append("|---|---|---|---|---|---|---|---|---|")
    for item in data["results"]:
        title = item.get("title") or "-"
        flags = ", ".join(item.get("labels") or [])
        if item.get("is_retracted"):
            title = "[GERİ ÇƏKİLİB] " + title
        if item.get("preprint"):
            title = "[PREPRINT] " + title
        lines.append("| %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            item["rank"],
            title.replace("|", "/"),
            item.get("year") if item.get("year") is not None else "-",
            (item.get("venue") or "-").replace("|", "/"),
            item.get("cited_by_count", 0),
            item.get("type") or "-",
            flags or "-",
            item.get("doi_url") or "-",
            item.get("oa_pdf_url") or "-",
        ))
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="OpenAlex-də istinad zənciri (snowballing): geri və irəli istinadlar")
    parser.add_argument("query", help="DOI, OpenAlex ID (W...) və ya başlıq axtarışı")
    parser.add_argument("--depth", type=int, default=1, help="Zəncir dərinliyi (default 1)")
    parser.add_argument("--max", dest="max_results", type=int, default=25, help="Maksimum nəticə (default 25)")
    parser.add_argument("--since", type=int, help="Yalnız bu ildən və sonra nəşr olunanlar")
    parser.add_argument("--mode", choices=("back", "forward", "both", "search"), default="both",
                        help="back=istinad etdikləri, forward=sitat gətirənlər, both=hər ikisi (default), search=mövzu üzrə məqalə axtarışı")
    parser.add_argument("--json", action="store_true", help="JSON nəticə çap et")
    args = parser.parse_args(argv)
    if args.depth < 1:
        print("XƏTA: --depth ən azı 1 olmalıdır", file=sys.stderr)
        return 1
    if args.max_results < 1:
        print("XƏTA: --max ən azı 1 olmalıdır", file=sys.stderr)
        return 1
    try:
        if args.mode == "search":
            print(topic_search(args.query, args.max_results, args.since))
            return 0
        data = snowball(args.query, mode=args.mode, depth=args.depth,
                        max_results=args.max_results, since=args.since)
    except SnowballError as e:
        print("XƏTA: %s" % e, file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        print(format_human(data))
    return 0


if __name__ == "__main__":
    sys.exit(main())
