#!/usr/bin/env python3
"""Semantic Scholar Graph API ilə elmi ədəbiyyat axtarışı (açarsız işləyir, açar limiti artırır).

Açar (istəyə bağlı): iş qovluğundakı .env-də və ya mühitdə S2_API_KEY=... (və ya SEMANTIC_SCHOLAR_API_KEY).
Açarsız sorğular ümumi limitə düşür və tez-tez 429 qaytarır: skript gözləyib yenidən cəhd edir.
Açar üçün müraciət: https://www.semanticscholar.org/product/api#api-key-form

İstifadə:
  python3 s2_search.py "four-day work week productivity" --year 2015- --limit 20 --out papers.json
  python3 s2_search.py "honey adulteration" --type Review,MetaAnalysis --min-citations 10
  python3 s2_search.py --paper DOI:10.1016/j.jbusres.2021.01.001
  python3 s2_search.py --citations DOI:10.1016/... --limit 50
  python3 s2_search.py --references arXiv:2106.15928
  python3 s2_search.py --check

Semantic Scholar yalnız TAPMAQ üçündür. Hər nəticədə `source_url` (DOI, PubMed, arXiv və ya açıq PDF)
var: hərfi sitatı həmin URL-dən `fetch_text.py` ilə götür, Semantic Scholar-ın abstraktından yox.
"""
import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://api.semanticscholar.org/graph/v1"
UA = "verified-research/0.7"
PAPER_FIELDS = ("paperId,title,year,publicationDate,venue,journal,publicationTypes,authors,"
                "citationCount,influentialCitationCount,isOpenAccess,openAccessPdf,externalIds,abstract,url")
DETAIL_FIELDS = PAPER_FIELDS + ",tldr,fieldsOfStudy,referenceCount"
TYPES = ("Review", "JournalArticle", "CaseReport", "ClinicalTrial", "Conference", "Dataset", "Editorial",
         "LettersAndComments", "MetaAnalysis", "News", "Study", "Book", "BookSection")


def load_env(path=".env"):
    p = Path(path)
    if not p.exists():
        return
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def api_key():
    load_env()
    return os.environ.get("S2_API_KEY") or os.environ.get("SEMANTIC_SCHOLAR_API_KEY") or None


class S2Error(Exception):
    pass


def get(path, params, key=None, retries=5, wait=3.0, timeout=40, log=sys.stderr, sleep=None):
    """GET + JSON. 429 və 5xx-də Retry-After və ya artan fasilə ilə yenidən cəhd edir."""
    sleep = sleep or time.sleep
    url = API + path + ("?" + urllib.parse.urlencode(params) if params else "")
    headers = {"User-Agent": UA}
    if key:
        headers["x-api-key"] = key
    for attempt in range(retries + 1):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=timeout) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                raise S2Error("tapılmadı (404): %s" % path)
            if e.code in (400, 403):
                body = e.read().decode("utf-8", "replace")[:200]
                raise S2Error("HTTP %d: %s" % (e.code, body))
            if e.code != 429 and e.code < 500 or attempt == retries:
                hint = "" if key or e.code != 429 else " (açarsız limit; .env-də S2_API_KEY təyin et)"
                raise S2Error("HTTP %d, %d cəhddən sonra%s" % (e.code, attempt + 1, hint))
            ra = e.headers.get("Retry-After") if e.headers else None
            pause = float(ra) if ra and ra.isdigit() else wait * (2 ** attempt)
            print("  Semantic Scholar HTTP %d, %.0f san. gözləyirəm (%d/%d)" % (e.code, pause, attempt + 1, retries),
                  file=log)
            sleep(pause)
        except (urllib.error.URLError, TimeoutError) as e:
            if attempt == retries:
                raise S2Error("şəbəkə xətası: %s" % e)
            sleep(wait * (2 ** attempt))


def source_url(p):
    """Sitat üçün URL: DOI > PubMed > arXiv > açıq PDF > Semantic Scholar səhifəsi."""
    ids = p.get("externalIds") or {}
    if ids.get("DOI"):
        return "https://doi.org/" + ids["DOI"]
    if ids.get("PubMed"):
        return "https://pubmed.ncbi.nlm.nih.gov/%s/" % ids["PubMed"]
    if ids.get("ArXiv"):
        return "https://arxiv.org/abs/" + ids["ArXiv"]
    pdf = (p.get("openAccessPdf") or {}).get("url")
    if pdf:
        return pdf
    return p.get("url") or ("https://www.semanticscholar.org/paper/" + p.get("paperId", ""))


PREPRINT_VENUES = ("arxiv", "biorxiv", "medrxiv", "ssrn", "research square", "preprints", "psyarxiv", "osf")


def is_preprint(p):
    """Resenziyasız nüsxə ehtimalı: arXiv DOI-si, ancaq arXiv id-si olub DOI-siz, və ya preprint serveri."""
    ids = p.get("externalIds") or {}
    doi = (ids.get("DOI") or "").lower()
    venue = (p.get("venue") or (p.get("journal") or {}).get("name") or "").lower()
    return (doi.startswith("10.48550/") or (bool(ids.get("ArXiv")) and not doi)
            or any(v in venue for v in PREPRINT_VENUES))


def slim(p, abstract_chars=600):
    ids = p.get("externalIds") or {}
    authors = [a.get("name", "") for a in (p.get("authors") or [])]
    abstract = p.get("abstract") or ""
    out = {
        "title": p.get("title", ""),
        "year": p.get("year"),
        "date": p.get("publicationDate"),
        "venue": p.get("venue") or (p.get("journal") or {}).get("name", ""),
        "types": p.get("publicationTypes") or [],
        "authors": authors[:3] + (["et al. (%d)" % len(authors)] if len(authors) > 3 else []),
        "citations": p.get("citationCount"),
        "influential_citations": p.get("influentialCitationCount"),
        "open_access_pdf": (p.get("openAccessPdf") or {}).get("url") or None,
        "doi": ids.get("DOI"),
        "pmid": ids.get("PubMed"),
        "arxiv": ids.get("ArXiv"),
        "preprint": is_preprint(p),
        "s2_id": p.get("paperId"),
        "source_url": source_url(p),
        "abstract": abstract[:abstract_chars] + ("…" if len(abstract) > abstract_chars else ""),
    }
    if p.get("tldr"):
        out["tldr"] = (p["tldr"] or {}).get("text")
    if "fieldsOfStudy" in p:
        out["fields"] = p.get("fieldsOfStudy")
    return out


def search(query, key=None, limit=20, year=None, types=None, min_citations=None, fields_of_study=None,
           open_access=False, **kw):
    params = {"query": query, "limit": min(limit, 100), "fields": PAPER_FIELDS}
    if year:
        params["year"] = year
    if types:
        params["publicationTypes"] = types
    if min_citations:
        params["minCitationCount"] = int(min_citations)
    if fields_of_study:
        params["fieldsOfStudy"] = fields_of_study
    if open_access:
        params["openAccessPdf"] = ""
    j = get("/paper/search", params, key, **kw)
    return j.get("total", 0), [slim(p) for p in j.get("data") or []]


def paper(pid, key=None, **kw):
    return slim(get("/paper/" + urllib.parse.quote(pid, safe=":/."), {"fields": DETAIL_FIELDS}, key, **kw),
                abstract_chars=4000)


def links(pid, kind, key=None, limit=50, **kw):
    """kind: citations (bu məqaləyə istinad edənlər) və ya references (bu məqalənin istinadları)."""
    inner = "citingPaper" if kind == "citations" else "citedPaper"
    j = get("/paper/%s/%s" % (urllib.parse.quote(pid, safe=":/."), kind),
            {"fields": PAPER_FIELDS, "limit": min(limit, 1000)}, key, **kw)
    return [slim(x[inner]) for x in j.get("data") or [] if x.get(inner) and x[inner].get("paperId")]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("queries", nargs="*", help="axtarış ifadələri (hər biri ayrıca sorğu)")
    ap.add_argument("--paper", help="tək məqalə: DOI:..., PMID:..., arXiv:..., CorpusId:... və ya S2 id")
    ap.add_argument("--citations", metavar="ID", help="bu məqaləyə istinad edən məqalələr (sonrakı sübut, təkzib)")
    ap.add_argument("--references", metavar="ID", help="bu məqalənin istinad etdiyi məqalələr")
    ap.add_argument("--limit", type=int, default=20)
    ap.add_argument("--year", help="məs. 2019, 2015-, 2015-2024")
    ap.add_argument("--type", help="vergüllə: " + ",".join(TYPES))
    ap.add_argument("--min-citations", type=int)
    ap.add_argument("--fields-of-study", help="məs. Medicine,Economics")
    ap.add_argument("--open-access", action="store_true", help="yalnız açıq PDF-i olanlar")
    ap.add_argument("--out", help="JSON nəticə faylı (verilməsə stdout)")
    ap.add_argument("--check", action="store_true", help="API əlçatandırmı (kod 0: bəli, 1: yox)")
    a = ap.parse_args()
    key = api_key()

    try:
        if a.check:
            get("/paper/search", {"query": "test", "limit": 1, "fields": "title"}, key, retries=2)
            print("Semantic Scholar işləyir (%s)" % ("API açarı ilə" if key else "açarsız, ümumi limit"))
            return 0
        if a.paper:
            doc = {"paper": paper(a.paper, key)}
        elif a.citations or a.references:
            pid, kind = (a.citations, "citations") if a.citations else (a.references, "references")
            res = links(pid, kind, key, a.limit)
            doc = {kind + "_of": pid, "count": len(res), "results": res}
        else:
            if not a.queries:
                ap.error("sorğu, --paper, --citations və ya --references verilməyib")
            if a.type:
                bad = [t for t in a.type.split(",") if t not in TYPES]
                if bad:
                    ap.error("naməlum növ: %s (mümkün: %s)" % (",".join(bad), ",".join(TYPES)))
            seen, results, totals = set(), [], {}
            for i, q in enumerate(a.queries):
                if i:
                    time.sleep(1.1 if key else 3)   # açarla 1 sorğu/san.
                total, res = search(q, key, a.limit, a.year, a.type, a.min_citations, a.fields_of_study, a.open_access)
                totals[q] = total
                for r in res:
                    if r["s2_id"] not in seen:
                        seen.add(r["s2_id"])
                        r["query"] = q
                        results.append(r)
            doc = {"queries": a.queries, "filters": {k: v for k, v in (("year", a.year), ("type", a.type),
                   ("min_citations", a.min_citations), ("fields_of_study", a.fields_of_study),
                   ("open_access", a.open_access or None)) if v}, "total_matches": totals,
                   "unique_papers": len(results), "results": results}
    except S2Error as e:
        print("Semantic Scholar: %s. OpenAlex/Crossref/PubMed ilə davam et." % e, file=sys.stderr)
        return 1

    doc["note"] = "Semantic Scholar tapmaq üçündür: sitatı source_url-dən fetch_text.py ilə götür."
    text = json.dumps(doc, ensure_ascii=False, indent=1)
    if a.out:
        Path(a.out).write_text(text, encoding="utf-8")
        res = doc.get("results") or ([doc["paper"]] if "paper" in doc else [])
        print("%d məqalə -> %s" % (len(res), a.out))
        for r in res[:15]:
            print("  %s  %-14s  cit %-5s  %s" % (r["year"] or "????", ",".join(r["types"])[:14] or "-",
                                                 r["citations"], r["title"][:90]))
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
