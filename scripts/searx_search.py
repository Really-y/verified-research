#!/usr/bin/env python3
"""Birdən çox axtarış motorunda axtarış (yerli SearXNG vasitəsilə, açarsız).

SearXNG ünvanı iş qovluğundakı .env-dən və ya mühitdən: SEARXNG_URL=http://127.0.0.1:8888
Quraşdırma: docs/searxng.md

İstifadə:
  python3 searx_search.py "sorğu 1" "sorğu 2" --country AZ --out urls.json
  python3 searx_search.py --queries plan.txt --engines yandex,bing --out urls.json
  python3 searx_search.py "coffee consumption elasticity" --science --out sci.json

Hər nəticə yalnız həqiqətən istənilən motordan gəlibsə qəbul edilir: SearXNG söndürülmüş motoru
səssizcə defolt motorlarla əvəz edir (sınaqda belə oldu), ona görə `engines` sahəsi yoxlanılır.
Bloklanan motor (CAPTCHA, 429, access denied) həmin işləmə boyunca atlanır.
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

# Hər yerdə soruşulan motorlar və region üzrə əlavələr (2026-11-29 ölçülərinə görə:
# Yandex hər üç dildə ən çox "tək" domen verdi; Naver gov.az saytlarını da tapdı).
BASE_ENGINES = ["yandex", "bing", "duckduckgo", "naver"]
REGION_ENGINES = {
    # Rus dili və MDB/Mərkəzi Asiya: Yandex onsuz da bazadadır
    "CN": ["360search", "baidu", "sogou"],
    "KR": ["naver"],
}
# Elmi mənbələr (məqalə, tədqiqat, meta-analiz). 2026-12-15 ölçüsü: bunlar açarsız nəticə verdi;
# google scholar bu mühitdə "unexpected crash", europepmc timeout verdi, ona görə daxil deyil.
SCIENCE_ENGINES = ["semantic scholar", "openalex", "crossref", "arxiv"]
BLOCK_MARKS = ("captcha", "too many requests", "access denied", "suspended", "forbidden")


def load_env(path=".env"):
    p = Path(path)
    if not p.exists():
        return
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


DEFAULT_URL = "http://127.0.0.1:8888"   # docs/searxng.md-dəki Docker əmrinin ünvanı


def resolve_base():
    """İş qovluğunun .env-i, sonra mühit dəyişəni, sonra standart yerli ünvan (cavab verirsə). Hər araşdırma qovluğuna .env yazmaq lazım olmasın."""
    load_env()
    if os.environ.get("VERIFIED_RESEARCH_SEARXNG", "").lower() in ("off", "0", "no"):
        return None   # istifadəçi imtina edib
    base = os.environ.get("SEARXNG_URL")
    if base:
        return base.rstrip("/")
    try:
        with urllib.request.urlopen(DEFAULT_URL + "/healthz", timeout=3) as r:
            return DEFAULT_URL if r.status == 200 else None
    except Exception:
        return None


RUSTXNG_URL = "http://127.0.0.1:29484"   # scripts/rustxng_setup.py ("full" profili)
RUSTXNG_NOISE = {"mdn", "mwmbl"}          # 2026-12-15 benchmarkı: bazar sorğularına veb-proqramlaşdırma sənədləri qaytarır


def resolve_rustxng():
    if os.environ.get("VERIFIED_RESEARCH_RUSTXNG", "").lower() in ("off", "0", "no"):
        return None
    base = (os.environ.get("RUSTXNG_URL") or RUSTXNG_URL).rstrip("/")
    try:
        with urllib.request.urlopen(base + "/healthz", timeout=3) as r:
            return base if r.status == 200 else None
    except Exception:
        return None


def query_engine(base, q, engine, lang=None, timeout=40):
    params = {"q": q, "format": "json", "engines": engine}
    if engine == "rustxng":   # öz "full" motor dəstini işlədir; səs-küy motorlarının tək gətirdiyi nəticələr atılır
        del params["engines"]
    if lang:
        params["language"] = lang
    req = urllib.request.Request(base.rstrip("/") + "/search?" + urllib.parse.urlencode(params),
                                 headers={"X-Forwarded-For": "127.0.0.1", "X-Real-IP": "127.0.0.1",
                                          "User-Agent": "verified-research/0.7"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        j = json.load(r)
    if engine == "rustxng":
        own = [x for x in j.get("results", []) if set(x.get("engines") or [x.get("engine")]) - RUSTXNG_NOISE]
        return own, []
    own = [x for x in j.get("results", []) if engine in (x.get("engines") or [x.get("engine")])]
    errors = [str(e[1]) for e in j.get("unresponsive_engines", []) if e and e[0] == engine]
    return own, errors


def search(queries, engines, base, delay=1.5, lang=None, log=sys.stderr, rx=None):
    blocked, seen, out, stats = set(), {}, [], {e: {"results": 0, "new_urls": 0, "status": "ok"} for e in engines}
    for q in queries:
        for e in engines:
            if e in blocked:
                continue
            try:
                own, errors = query_engine(rx if e == "rustxng" else base, q, e, lang)
            except (urllib.error.URLError, TimeoutError, ValueError) as ex:
                own, errors = [], [str(ex)]
            if errors and any(m in errors[0].lower() for m in BLOCK_MARKS):
                blocked.add(e)
                stats[e]["status"] = "bloklandı: " + errors[0][:60]
                print("  %s bloklandı (%s), bu işləmədə atlanır" % (e, errors[0][:40]), file=log)
                continue
            stats[e]["results"] += len(own)
            for x in own:
                url = x.get("url")
                if not url or not url.startswith("http"):
                    continue
                if url in seen:
                    seen[url]["engines"] = sorted(set(seen[url]["engines"]) | {e})
                    seen[url]["queries"] = sorted(set(seen[url]["queries"]) | {q})
                    continue
                stats[e]["new_urls"] += 1
                seen[url] = {"url": url, "title": x.get("title", ""), "snippet": x.get("content", ""),
                             "engines": [e], "queries": [q], "domain": urllib.parse.urlsplit(url).netloc.removeprefix("www.")}
                out.append(seen[url])
            time.sleep(delay)
    return out, stats


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("queries", nargs="*")
    ap.add_argument("--queries-file", help="hər sətirdə bir sorğu")
    ap.add_argument("--country", help="ISO2 kodu; region motorları əlavə olunur")
    ap.add_argument("--engines", help="vergüllə; verilməsə baza + region motorları")
    ap.add_argument("--science", action="store_true", help="elmi motorları da əlavə et (Semantic Scholar, OpenAlex, Crossref, arXiv)")
    ap.add_argument("--lang", help="SearXNG language parametri (məs. az, ru, en)")
    ap.add_argument("--delay", type=float, default=1.5, help="sorğular arası fasilə, san.")
    ap.add_argument("--out", help="JSON nəticə faylı (verilməsə stdout)")
    ap.add_argument("--check", action="store_true", help="yalnız SearXNG-nin işlədiyini yoxla (kod 0: işləyir, 1: yoxdur)")
    a = ap.parse_args()
    base, rx = resolve_base(), resolve_rustxng()
    if a.check:
        print("SearXNG işləyir: %s" % base if base else "SearXNG yoxdur: yalnız WebSearch işlət (quraşdırma: docs/searxng.md)")
        print("RustXNG (full) işləyir: %s" % rx if rx else "RustXNG yoxdur (məcburi deyil)")
        return 0 if base or rx else 1
    if not base and not rx:
        sys.exit("SearXNG tapılmadı (.env, SEARXNG_URL və %s yoxlandı). Quraşdırma: docs/searxng.md" % DEFAULT_URL)
    qs = list(a.queries)
    if a.queries_file:
        qs += [l.strip() for l in Path(a.queries_file).read_text(encoding="utf-8").splitlines() if l.strip()]
    if not qs:
        sys.exit("sorğu verilməyib")
    engines = a.engines.split(",") if a.engines else BASE_ENGINES + [
        e for e in REGION_ENGINES.get((a.country or "").upper(), []) if e not in BASE_ENGINES]
    if a.science:
        engines += [e for e in SCIENCE_ENGINES if e not in engines]
    if not a.engines and rx:
        engines = (engines if base else []) + ["rustxng"]   # hər zaman ikinci mənbə kimi
    results, stats = search(qs, engines, base, a.delay, a.lang, rx=rx)
    doc = {"queries": qs, "engines": engines, "engine_stats": stats,
           "unique_urls": len(results), "unique_domains": len({r["domain"] for r in results}), "results": results}
    text = json.dumps(doc, ensure_ascii=False, indent=1)
    if a.out:
        Path(a.out).write_text(text, encoding="utf-8")
        print("%d sorğu, %d motor -> %d unikal URL, %d domen. %s"
              % (len(qs), len(engines), doc["unique_urls"], doc["unique_domains"], a.out))
        for e, s in stats.items():
            print("  %-11s %3d nəticə, %3d yeni URL  %s" % (e, s["results"], s["new_urls"], s["status"]))
    else:
        print(text)


if __name__ == "__main__":
    sys.exit(main())
