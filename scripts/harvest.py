#!/usr/bin/env python3
"""Mənbə toplayıcı: plan üzrə minlərlə namizəd URL tapır, paralel endirir və yerli korpusa yazır.

Model işləmir: yalnız şəbəkə və SQLite (FTS5). Sonra corpus_search.py ən uyğun keçidləri verir.

  python3 harvest.py --plan research-data/plan.json
  python3 harvest.py --query "bottled water market Georgia" --section market_size --country GE
  python3 harvest.py --urls urls.txt --section pricing         # WebSearch-dən gələn URL-lər
  python3 harvest.py --local-dir my-reports --section market_size   # öz fayllarınız (PDF, HTML, TXT)

plan.json: {"country": "GE", "sections": {"market_size": {"queries": ["...", "..."]}, ...}}

Mənbələr (--sources, defolt hamısı): searx (SEARXNG_URL varsa), openalex, pubmed, wikipedia (istinadları izlənir),
worldbank deyil (statistik API-lər birbaşa sorğulanır). Qaydalar: robots.txt-ə əməl olunur, domen başına
1 sorğu/san, bloklanan səhifə keçilmir, 24 saatlıq keş.
"""
import argparse
import concurrent.futures as cf
import html
import json
import os
import re
import sqlite3
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import verify_report as V  # noqa: E402
import searx_search as SX  # noqa: E402

import logging
logging.getLogger("pypdf").setLevel(logging.CRITICAL)

UA = "deepsearch-harness/0.7 (+research harvest; respects robots.txt)"
SCHEMA = """
create table if not exists docs(id integer primary key, url text unique, domain text, title text, kind text,
  status integer, note text, text_len integer, fetched_at real);
create table if not exists cand(url text, section text, source text, query text, round integer,
  primary key(url, section));
create table if not exists queries(section text, query text, source text, n_results integer, round integer, at real);
create virtual table if not exists passages using fts5(text, doc_id unindexed, n unindexed, tokenize='unicode61 remove_diacritics 0');
"""
USE_WAYBACK = True
SKIP_EXT = re.compile(r"(?i)\.(jpg|jpeg|png|gif|svg|webp|mp4|mp3|zip|rar|exe|css|js|ico|woff2?)(\?|$)")
SKIP_HOST = re.compile(r"(?i)(^|\.)(facebook|instagram|twitter|x|tiktok|youtube|pinterest|linkedin)\.com$")


def connect(path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path)
    db.executescript(SCHEMA)
    return db


def api_json(url, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


# ---------- namizəd mənbələri ----------
def src_searx(queries, country):
    base = os.environ.get("SEARXNG_URL")
    if not base:
        return []
    engines = list(SX.BASE_ENGINES)
    for c in str(country or "").upper().split(","):
        engines += [e for e in SX.REGION_ENGINES.get(c.strip(), []) if e not in engines]
    res, _ = SX.search(queries, engines, base, delay=1.2, log=open(os.devnull, "w"))
    return [(r["url"], r["queries"][0]) for r in res]


def official_domains(country, limit=8):
    """Ölkə mənbə xəritəsindəki (plugin və iş qovluğu) rəsmi qurumların domenləri.
    Regional araşdırmada country vergüllə siyahıdır ("SA,AE,QA"): hər ölkədən bərabər sayda domen götürülür."""
    codes = [c.strip().upper() for c in str(country or "").split(",") if c.strip()]
    if len(codes) > 1:
        out = []
        for c in codes:
            out += [d for d in official_domains(c, max(2, 12 // len(codes))) if d not in out]
        return out[:12]
    out = []
    for base in (Path(__file__).parent.parent / "skills/source-map/references/countries", Path("research-data/sources")):
        f = base / ("%s.md" % (country or "").upper())
        if f.exists():
            for u in re.findall(r"https?://[^\s)|>\]]+", f.read_text(encoding="utf-8")):
                d = urllib.parse.urlsplit(u).netloc.removeprefix("www.")
                if d and d not in out:
                    out.append(d)
    return out[:limit]


def src_official(queries, country, per_section=2):
    """Rəsmi qurum saytlarında hədəfli axtarış (site:domen sorğu): ilkin mənbələrin payını artırır."""
    doms = official_domains(country)
    if not doms or not os.environ.get("SEARXNG_URL"):
        return []
    qs = ["site:%s %s" % (d, q) for q in queries[:per_section] for d in doms]
    res, _ = SX.search(qs, ["bing", "duckduckgo", "yandex"], os.environ["SEARXNG_URL"], delay=1.0, log=open(os.devnull, "w"))
    keep = tuple(doms)
    return [(r["url"], r["queries"][0].split(" ", 1)[1]) for r in res
            if any(r["domain"] == d or r["domain"].endswith("." + d) for d in keep)]


def wayback(url):
    """Silinmiş və ya əlçatmaz səhifənin Internet Archive nüsxəsi (açıq arxiv)."""
    try:
        j = api_json("https://archive.org/wayback/available?url=" + urllib.parse.quote(url, safe=""), 15)
        snap = (j.get("archived_snapshots") or {}).get("closest") or {}
        return snap.get("url", "").replace("http://", "https://", 1) if snap.get("available") else None
    except Exception:
        return None


def src_openalex(queries, per_query=50):
    """Elmi əsərlər. Abstrakt API-dən gəlir (ayrıca sənəd kimi), nəşr səhifəsi də namizəd olur."""
    out = []
    for q in queries:
        try:
            j = api_json("https://api.openalex.org/works?per-page=%d&search=%s" % (min(per_query, 200), urllib.parse.quote(q)))
        except Exception:
            continue
        for w in j.get("results", []):
            loc = (w.get("primary_location") or {}).get("landing_page_url") or w.get("doi")
            inv = w.get("abstract_inverted_index") or {}
            words = sorted((p, t) for t, ps in inv.items() for p in ps)
            abstract = " ".join(t for _, t in words)
            meta = "%s (%s). Cited by %s. Type: %s." % (w.get("title") or "", w.get("publication_year"), w.get("cited_by_count"), w.get("type"))
            if abstract:
                out.append((w["id"].replace("openalex.org/", "api.openalex.org/works/"), q, meta + " " + abstract, w.get("title") or ""))
            if loc:
                out.append((loc, q))
    return out


def src_pubmed(queries, per_query=100):
    """PubMed: hər məqalənin abstrakt mətni ayrıca, yoxlanıla bilən URL-dir."""
    out = []
    for q in queries:
        try:
            j = api_json("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?db=pubmed&retmode=json&retmax=%d&term=%s"
                         % (per_query, urllib.parse.quote(q)))
        except Exception:
            continue
        for pmid in j.get("esearchresult", {}).get("idlist", []):
            out.append(("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pubmed&id=%s&rettype=abstract&retmode=text" % pmid, q))
        time.sleep(0.4)
    return out


def src_wikipedia(queries, langs=("en",), per_query=4, per_article=60):
    """Vikipediya yalnız istinadlarını izləmək üçündür: məqalənin xarici linkləri namizəd olur."""
    out = []
    for lang in langs:
        for q in queries:
            try:
                j = api_json("https://%s.wikipedia.org/w/api.php?action=query&list=search&format=json&srlimit=%d&srsearch=%s"
                             % (lang, per_query, urllib.parse.quote(q)))
                titles = [s["title"] for s in j["query"]["search"]]
                for t in titles:
                    k = api_json("https://%s.wikipedia.org/w/api.php?action=query&prop=extlinks&ellimit=500&format=json&titles=%s"
                                 % (lang, urllib.parse.quote(t)))
                    for page in k.get("query", {}).get("pages", {}).values():
                        for l in page.get("extlinks", [])[:per_article]:
                            u = l.get("*") or l.get("url") or ""
                            if u.startswith("//"):
                                u = "https:" + u
                            if u.startswith("http") and "archive.org" not in u:
                                out.append((u, q))
                    time.sleep(0.2)
            except Exception:
                continue
    return out


def local_docs(folder):
    out = []
    for p in sorted(Path(folder).rglob("*")):
        if p.suffix.lower() in (".pdf", ".html", ".htm", ".txt", ".md") and p.is_file():
            out.append(p.resolve().as_uri())
    return out


# ---------- endirmə ----------
class Polite:
    """Domen başına fasilə və robots.txt."""

    def __init__(self, delay=1.0):
        self.delay, self.lock, self.next_ok, self.robots, self.host_delay = delay, threading.Lock(), {}, {}, {}

    def allowed(self, url):
        parts = urllib.parse.urlsplit(url)
        if parts.scheme == "file":
            return True
        host = parts.netloc
        with self.lock:
            rp = self.robots.get(host)
        if rp is None:
            rp = urllib.robotparser.RobotFileParser()
            try:
                req = urllib.request.Request("%s://%s/robots.txt" % (parts.scheme, host), headers={"User-Agent": UA})
                with urllib.request.urlopen(req, timeout=10) as r:
                    rp.parse(r.read(500_000).decode("utf-8", "replace").splitlines())
            except urllib.error.HTTPError as e:
                # RFC 9309: 4xx (401/403 istisna) robots.txt yoxdur = icazə; 401/403 və 5xx = qadağa
                rp.parse(["User-agent: *", "Disallow: /"] if e.code in (401, 403, 429) or e.code >= 500 else [])
            except Exception:
                rp.parse(["User-agent: *", "Disallow: /"])  # sayt cavab vermir: ehtiyatla qadağa sayılır
            try:
                cd = rp.crawl_delay("deepsearch-harness")
                if cd:
                    with self.lock:
                        self.host_delay[host] = min(float(cd), 30.0)
            except Exception:
                pass
            with self.lock:
                self.robots[host] = rp
        return rp.can_fetch("deepsearch-harness", url)

    def wait(self, url):
        host = urllib.parse.urlsplit(url).netloc
        while True:
            with self.lock:
                now = time.time()
                if now >= self.next_ok.get(host, 0):
                    self.next_ok[host] = now + max(self.delay, self.host_delay.get(host, 0))
                    return
                pause = self.next_ok[host] - now
            time.sleep(min(pause, 1.0))


def fetch_one(url, polite):
    if url.startswith("file://"):
        p = Path(urllib.parse.unquote(urllib.parse.urlsplit(url).path))
        try:
            if p.suffix.lower() == ".pdf":
                import pypdf
                text = " ".join((pg.extract_text() or "") for pg in pypdf.PdfReader(str(p)).pages)
            else:
                raw = p.read_text(encoding="utf-8", errors="replace")
                text = V.html_to_text(raw) if p.suffix.lower() in (".html", ".htm") else raw
            return 200, text, "", p.name
        except Exception as e:
            return 0, "", "%s: %s" % (type(e).__name__, e), ""
    if not polite.allowed(url):
        return -1, "", "robots.txt icazə vermir", ""
    polite.wait(url)
    status, text, note, raw = V._fetch_once(url, 20)
    if status in (0, 404, 410, 500, 502, 503) and USE_WAYBACK and "archive.org" not in url:
        snap = wayback(url)
        if snap:
            polite.wait(snap)
            s2, t2, n2, r2 = V._fetch_once(snap, 25)
            if s2 == 200 and len(t2.split()) >= 30:
                m = re.search(r"(?is)<title[^>]*>(.*?)</title>", r2 or "")
                return 200, t2, "arxiv nüsxəsi: " + snap, (html.unescape(m.group(1)).strip()[:200] if m else ""), snap
    m = re.search(r"(?is)<title[^>]*>(.*?)</title>", raw or "")
    return status, text, note, html.unescape(m.group(1)).strip()[:200] if m else ""


def split_passages(text, size=220, overlap=30):
    words = text.split()
    step = size - overlap
    return [" ".join(words[i:i + size]) for i in range(0, max(len(words) - overlap, 1), step)]


GENERIC = set("""market bazar bazarı рынок size həcm volume growth artım export ixrac экспорт import idxal импорт price qiymət
цена company şirkət компания report hesabat отчет data statistics statistika статистика total cəmi annual illik year il
2019 2020 2021 2022 2023 2024 2025 2026 2027 with from that this have will were their about which also more than other""".split())


def topic_terms(queries):
    """Bölmənin sorğularından mövzu sözləri (4+ hərf, ümumi sözlər çıxmaqla)."""
    out = set()
    for q in queries:
        out |= {w for w in re.findall(r"[^\W\d_]{4,}", q.lower()) if w not in GENERIC}
    return out


def fold(t):
    """Türk dillərindəki İ hərfi: "İxrac".lower() = "i̇xrac" (nöqtəli), "ixrac" ilə uyğun gəlmirdi."""
    return str(t).replace("İ", "I").replace("\u0307", "").lower()


def _has_term(low, term):
    """Söz başlanğıcı ilə uyğunluq (şəkilçilərə icazə): "oil" "soil"-də, "su" "results"-da keçmir."""
    t = fold(term).strip()
    if not t:
        return False
    stem = t if len(t) <= 4 else t[:max(4, min(len(t), 6))]
    tail = r"\w*" if len(t) > 4 else r"(?!\w)"
    return re.search(r"(?<!\w)" + re.escape(stem) + tail, low) is not None


def on_topic(text, terms, need=2, core=None):
    """Sənəd mövzuya aiddirmi. core (planın "topic" siyahısı: məhsul/mövzu adı bir neçə dildə) verilibsə,
    onlardan ən azı biri mütləq olmalıdır; əks halda bölmə sözlərindən ən azı need-i (söz başlanğıcı ilə)."""
    low = fold(text)
    if core:
        return any(_has_term(low, c) for c in core)
    if not terms:
        return True
    hits = sum(1 for t in terms if _has_term(low, t))
    return hits >= min(need, len(terms))


def store(db, url, status, text, note, title, kind="web", terms=None, core=None):
    text = (text or "")[:400_000]
    if url.startswith("file://"):
        terms, core = None, None   # istifadəçinin öz faylları mövzu süzgəcindən keçmir
    if status == 200 and (terms is not None or core) and not on_topic(text, terms, core=core):
        prev = db.execute("select kind from docs where url = ?", (url,)).fetchone()
        if prev and prev[0] not in ("off-topic", None):
            return   # başqa bölmə üçün indeksdə olan sənəd "mövzudan kənar" ilə əvəz edilmir
        status, note, text = 200, "mövzudan kənar (bölmə sözləri yoxdur): indeksə salınmadı", text
        kind = "off-topic"
    prev = db.execute("select id, status, text_len from docs where url = ?", (url,)).fetchone()
    if prev and prev[1] == 200 and prev[2] > 200 and status != 200:
        return   # əvvəlki uğurlu nüsxə uğursuz təkrar cəhdlə əvəz edilmir
    if prev:
        db.execute("delete from passages where doc_id = ?", (prev[0],))
    cur = db.execute("insert or replace into docs(url, domain, title, kind, status, note, text_len, fetched_at) values(?,?,?,?,?,?,?,?)",
                     (url, urllib.parse.urlsplit(url).netloc.removeprefix("www."), title, kind, status, note, len(text), time.time()))
    if status == 200 and kind != "off-topic" and len(text.split()) >= 30:
        db.execute("delete from passages where doc_id = ?", (cur.lastrowid,))
        db.executemany("insert into passages(text, doc_id, n) values(?,?,?)",
                       [(p.replace("İ", "I").replace("\u0307", ""), cur.lastrowid, i) for i, p in enumerate(split_passages(text))])


def harvest(db, cands, max_docs=2000, time_limit=900, workers=16, log=sys.stderr, topics=None, core=None):
    """cands: [(url, section, source, query)]; əvvəllər endirilənlər (24 saat) atlanır.
    topics: {bölmə: mövzu sözləri}; verilibsə, heç bir bölməsinin sözlərini ehtiva etməyən sənəd indeksə düşmür."""
    url_secs = {}
    for url, section, source, query in cands:
        url_secs.setdefault(url.split("#")[0].strip(), set()).add(section)

    def terms_for(u):
        if not topics:
            return None
        ts = set()
        for sec in url_secs.get(u, ()):
            ts |= topics.get(sec, set())
        return ts or None
    rnd = (db.execute("select coalesce(max(round), 0) from cand").fetchone()[0] or 0) + 1
    todo, seen = [], set()
    # mövzudan kənar sayılan sənəd keşdən atlanmır: başqa bölmə üçün mövzuya aid ola bilər
    fresh = {u for (u,) in db.execute("select url from docs where fetched_at > ? and kind != 'off-topic'", (time.time() - 86400,))}
    for url, section, source, query in cands:
        url = url.split("#")[0].strip()
        try:
            host = urllib.parse.urlsplit(url).netloc
        except ValueError:
            continue   # pozuq URL ("http://[bad") bütün toplamanı dayandırmasın
        if not url.startswith(("http", "file://")) or SKIP_EXT.search(url) or SKIP_HOST.search(host):
            continue
        db.execute("insert or ignore into cand values(?,?,?,?,?)", (url, section, source, query, rnd))
        if url not in seen and url not in fresh:
            seen.add(url)
            todo.append(url)
    db.commit()
    # mənbələr və bölmələr növbə ilə: bir mənbə (məs. Vikipediya istinadları) büdcəni tək yeməsin
    order = {}
    for url, section, source, query in cands:
        order.setdefault((section, source), []).append(url.split("#")[0].strip())
    todo_set, mixed = set(todo), []
    queues = [iter(v) for v in order.values()]
    while queues and len(mixed) < max_docs:
        for q in list(queues):
            u = next(q, None)
            if u is None:
                queues.remove(q)
            elif u in todo_set:
                todo_set.discard(u)
                mixed.append(u)
    todo = mixed[:max_docs]
    polite, t0, done = Polite(), time.time(), 0
    ex = cf.ThreadPoolExecutor(workers)
    futs = {ex.submit(fetch_one, u, polite): u for u in todo}
    try:
        for f in cf.as_completed(futs, timeout=time_limit):
            res = f.result()
            status, text, note, title = res[:4]
            if len(res) == 5:   # canlı səhifə əlçatmazdır, arxiv nüsxəsi ayrıca (yoxlanıla bilən) URL kimi saxlanılır
                store(db, futs[f], 0, "", note, title)
                store(db, res[4], 200, text, "arxiv nüsxəsi: " + futs[f], title, kind="wayback", terms=terms_for(futs[f]), core=core)
                for sec, src, qq in db.execute("select section, source, query from cand where url = ?", (futs[f],)).fetchall():
                    db.execute("insert or ignore into cand values(?,?,?,?,?)", (res[4], sec, src, qq, rnd))
            else:
                store(db, futs[f], status, text, note, title, terms=terms_for(futs[f]), core=core)
            done += 1
            if done % 100 == 0:
                db.commit()
                print("  %d/%d endirildi (%.0f san)" % (done, len(todo), time.time() - t0), file=log)
    except cf.TimeoutError:
        print("  vaxt həddi (%d san): %d/%d endirildi" % (time_limit, done, len(todo)), file=log)
    ex.shutdown(wait=False, cancel_futures=True)
    db.commit()
    return len(todo), done


def stats(db):
    d = {"candidates": db.execute("select count(distinct url) from cand").fetchone()[0],
         "fetched": db.execute("select count(*) from docs").fetchone()[0],
         "ok": db.execute("select count(*) from docs where status = 200 and text_len > 200 and kind != 'off-topic'").fetchone()[0],
         "from_archive": db.execute("select count(*) from docs where kind = 'wayback'").fetchone()[0],
         "official_domains_ok": db.execute("select count(*) from docs d where status = 200 and exists (select 1 from cand c where c.url = d.url and c.source = 'official')").fetchone()[0],
         "off_topic": db.execute("select count(*) from docs where kind = 'off-topic'").fetchone()[0],
         "robots_blocked": db.execute("select count(*) from docs where status = -1").fetchone()[0],
         "domains": db.execute("select count(distinct domain) from docs where status = 200 and kind != 'off-topic'").fetchone()[0],
         "passages": db.execute("select count(*) from passages").fetchone()[0],
         "queries": db.execute("select count(*) from queries").fetchone()[0],
         "by_source": dict(db.execute("select source, count(distinct url) from cand group by source").fetchall()),
         "by_section": dict(db.execute("select section, count(distinct url) from cand group by section").fetchall())}
    return d


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--plan")
    ap.add_argument("--query", action="append", default=[])
    ap.add_argument("--section", default="general")
    ap.add_argument("--country")
    ap.add_argument("--urls", help="hər sətirdə bir URL")
    ap.add_argument("--local-dir", help="öz fayllarınız olan qovluq")
    ap.add_argument("--sources", default="searx,official,openalex,pubmed,wikipedia")
    ap.add_argument("--topic", help="əsas mövzu sözləri vergüllə, bir neçə dildə (plan.json-dakı \"topic\" əvəzinə)")
    ap.add_argument("--no-topic-filter", action="store_true", help="mövzudan kənar sənədləri də indeksə sal")
    ap.add_argument("--no-wayback", action="store_true", help="əlçatmaz səhifələr üçün arxiv nüsxəsini axtarma")
    ap.add_argument("--wiki-langs", default="en")
    ap.add_argument("--db", default="research-data/corpus.db")
    ap.add_argument("--max-docs", type=int, default=2000)
    ap.add_argument("--time", type=int, default=900, help="endirmə üçün vaxt həddi, san.")
    ap.add_argument("--workers", type=int, default=16)
    a = ap.parse_args()
    SX.load_env()
    global USE_WAYBACK
    USE_WAYBACK = not a.no_wayback
    db = connect(a.db)
    sections = {}
    core = [t for t in (a.topic or "").split(",") if t.strip()]
    country = a.country
    if a.plan:
        plan = json.loads(Path(a.plan).read_text(encoding="utf-8"))
        country = country or plan.get("country") or ",".join(plan.get("countries", []))
        sections = {k: list(v.get("queries", [])) for k, v in plan.get("sections", {}).items()}
        core = core or list(plan.get("topic", []))
    if a.query:
        sections.setdefault(a.section, []).extend(a.query)
    srcs = set(a.sources.split(","))
    rnd = (db.execute("select coalesce(max(round), 0) from queries").fetchone()[0] or 0) + 1
    cands = []
    for section, queries in sections.items():
        for name, fn in (("searx", lambda q: src_searx(q, country)), ("official", lambda q: src_official(q, country)),
                         ("openalex", src_openalex), ("pubmed", src_pubmed),
                         ("wikipedia", lambda q: src_wikipedia(q, tuple(a.wiki_langs.split(","))))):
            if name not in srcs or not queries:
                continue
            got = fn(queries)
            for item in got:
                if len(item) == 4:  # hazır mətnli sənəd (API abstraktı)
                    store(db, item[0], 200, item[2], "abstrakt API-dən; sitat üçün nəşr səhifəsini yoxla", item[3], kind="api-abstract")
                    db.execute("insert or ignore into cand values(?,?,?,?,?)", (item[0], section, name, item[1], rnd))
                else:
                    cands.append((item[0], section, name, item[1]))
            for q in queries:
                db.execute("insert into queries values(?,?,?,?,?,?)", (section, q, name, sum(1 for i in got if i[1] == q), rnd, time.time()))
            db.commit()
            print("%s / %s: %d namizəd" % (section, name, len(got)), file=sys.stderr)
    if a.urls:
        cands += [(u.strip(), a.section, "urls", "") for u in Path(a.urls).read_text(encoding="utf-8").splitlines() if u.strip()]
    if a.local_dir:
        cands += [(u, a.section, "local", "") for u in local_docs(a.local_dir)]
    topics = None if a.no_topic_filter else {sec: topic_terms(qs) for sec, qs in sections.items()}
    if not core:
        print("XƏBƏRDARLIQ: planda \"topic\" yoxdur; mövzu süzgəci zəifdir (yalnız bölmə sözləri). "
              "Məhsul/mövzu adını bir neçə dildə yaz: \"topic\": [\"hazelnut\", \"fındıq\", \"фундук\"]", file=sys.stderr)
    n, done = harvest(db, cands, a.max_docs, a.time, a.workers, topics=topics, core=core)
    s = stats(db)
    print(json.dumps(s, ensure_ascii=False, indent=1))
    print("Bu işləmə: %d yeni URL, %d endirildi. Korpus: %s" % (n, done, a.db), file=sys.stderr)


if __name__ == "__main__":
    main()
