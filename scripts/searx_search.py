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
import math
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import search_log as SL  # noqa: E402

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

# ---- Reytinq (score) çəkiləri: sadə və deterministik ----
# Mənbə səviyyəsi (yalnız ən böyük biri sayılır):
#   trusted_domains.txt: 1-ci səviyyə +30, 2 +20, 3 +10, 4 +5;
#   ölkə xəritəsindəki rəsmi domen +25; gov/stat naxışı +15.
# Ölkə: ccTLD == --country +10; URL/başlıqda ölkə adı +5.
# Sənəd növü: .pdf/.xlsx/.xls/.csv +10; yolda stat/data/report +5.
# Sorğu uyğunluğu (relevance, 0..1): sorğu tokenləri başlıq + xülasə + URL-decode
# edilmiş yoldakı tokenlərlə uyğunlaşdırılır; pure ədədlər/illər və ölkənin öz
# adları (COUNTRY_NAMES + xəritə adı) relevance-dən çıxarılır. Tokenlər köklənir:
# uzunluğu >= 6 olan sözün ilk 5 simvolu, qısalar dəqiq — beləliklə inflexiya
# formaları (məs. "ვაჭრობის"/"ვაჭრობა", "розничная"/"розничной") uyğunlaşır.
# Hər sorğu tokeni hovuz səviyyəli IDF çəkisi alır: log((N+1)/(df+1)) + 0.1,
# burada N = hovuzdakı nəticə sayı, df = tokenin keçdiyi nəticə sayı.
# relevance = uyğun tokenlərin çəkiləri cəmi / ən yaxşı sorğunun bütün tokenlərinin
# çəkiləri cəmi (0..1). Fərqləndirici sözlər (retail/საცალო/розничная, turnover/ბრუნვა/оборот)
# nadir keçdiyi üçün yüksək çəki alır; illər/ölkə adı/generic sözlər uyğunluğu şişirtmir.
# Əsas formul: score = round(100*relevance + authority*gate),
# gate = min(1, 2*relevance) — authority (yuxarıdakı bütün bonuslar) relevance ~0
# olduqda 0 olur, relevance >= 0.5 olduqda tam sayılır; yəni rəsmi amma mövzu-dışı
# sənəd (ÜDM, xarici ticarət) mövzuya uyğun birincili mənbəni üstələyə bilmir.
# Motorlar: ilk motordan sonra hər əlavə motor +3 (authority-nin içində).
# Rəsmi sayt sorğusu: +5 (authority-nin içində).
# Səs-küy domeni (proqramlaşdırma sorğusu deyiləndə): -50, why=["səs-küy domeni"].
TRUSTED_TIER_BONUS = {1: 30, 2: 20, 3: 10, 4: 5}
OFFICIAL_BONUS = 25
GOV_STAT_BONUS = 15
CCTLD_BONUS = 10
COUNTRY_NAME_BONUS = 5
DOC_EXT_BONUS = 10
DOC_PATH_BONUS = 5
ENGINE_BONUS = 3
RELEVANCE_WEIGHT = 100
IDF_FLOOR = 0.1
OFFICIAL_QUERY_BONUS = 5
MAP_SECONDARY_BONUS = 5
MAP_SECONDARY_TIERS = {3, 4}
NOISE_SCORE = -50
NOISE_HOSTS = {"developer.mozilla.org", "w3schools.com", "stackoverflow.com", "quora.com"}
PROGRAMMING_TERMS = {"javascript", "typescript", "python", "programming", "proqramlaşdırma",
                     "html", "css", "fetch", "api", "sdk", "react", "angular", "vue", "node",
                     "golang", "rust", "java", "kotlin", "swift", "php", "ruby", "sql", "django",
                     "flask", "programı", "programını", "программирование", "разработка"}
PROGRAMMING_PHRASES = ("fetch api", "web development", "c++", "c#")
COUNTRY_NAMES = {
    "AZ": ["Azerbaijan", "Azərbaycan", "Азербайджан"],
    "GE": ["Georgia", "Gürcüstan", "Грузия", "საქართველო"],
    "KZ": ["Kazakhstan", "Qazaxıstan", "Қазақстан", "Казахстан"],
    "TR": ["Turkey", "Turkiye", "Türkiye", "Türkiyə", "Турция"],
    "US": ["United States", "America", "Америка", "США"],
    "UZ": ["Uzbekistan", "Özbəkistan", "Oʻzbekiston", "Узбекистан"],
}
_TRUSTED_DEFAULT = None


def load_trusted(path=None):
    """scripts/trusted_domains.txt -> {domen: səviyyə} (stdlib; fayl yoxdursa boş)."""
    f = Path(path) if path else Path(__file__).resolve().with_name("trusted_domains.txt")
    out = {}
    if f.exists():
        for line in f.read_text(encoding="utf-8").splitlines():
            parts = line.split("#")[0].split()
            if len(parts) >= 2 and parts[1].isdigit():
                out[parts[0].lower()] = int(parts[1])
    return out


def _trusted_for(ctx):
    global _TRUSTED_DEFAULT
    for key in ("trusted", "trusted_domains"):
        if isinstance(ctx, dict) and ctx.get(key) is not None:
            return ctx[key]
    if _TRUSTED_DEFAULT is None:
        _TRUSTED_DEFAULT = load_trusted()
    return _TRUSTED_DEFAULT


def _normalize_host(host):
    host = (host or "").strip().lower()
    if "@" in host:
        host = host.rsplit("@", 1)[-1]
    host = host.split(":", 1)[0].rstrip(".")
    return host[4:] if host.startswith("www.") else host


def _host_of(result):
    url = (result or {}).get("url") or ""
    host = urllib.parse.urlsplit(url).netloc if url else ""
    if not host:
        host = (result or {}).get("domain") or ""
    return _normalize_host(host)


def _tokens(text):
    return re.findall(r"[^\W_]+", (text or "").casefold(), flags=re.UNICODE)


def _result_queries(result, ctx):
    qs = []
    if result.get("queries"):
        qs += list(result["queries"])
    if isinstance(ctx, dict):
        if ctx.get("queries"):
            qs += list(ctx["queries"])
        if ctx.get("query"):
            qs.append(ctx["query"])
    # dedupe, ölçünü saxla
    seen, out = set(), []
    for q in qs:
        if q not in seen:
            seen.add(q)
            out.append(q)
    return out


def _is_noise_host(host):
    if not host:
        return False
    labels = host.split(".")
    if host in NOISE_HOSTS or any(host == d or host.endswith("." + d) for d in NOISE_HOSTS):
        return True
    if "mdn" in labels or "pinterest" in labels:
        return True
    return False


def _is_programming_query(queries):
    text = " ".join(queries or []).casefold()
    if any(p in text for p in PROGRAMMING_PHRASES):
        return True
    return bool(set(_tokens(text)) & PROGRAMMING_TERMS)


def _gov_stat_host(host):
    labels = host.split(".")
    if any(label in ("gov", "gouv", "gob") for label in labels):
        return True
    return any(label == "stat" or label.endswith("stat") or label.startswith("statistics")
               for label in labels)


def _known_tier(host, trusted):
    best = None
    for dom, tier in (trusted or {}).items():
        dom = _normalize_host(dom)
        if host == dom or host.endswith("." + dom):
            tier = int(tier)
            best = tier if best is None else min(best, tier)
    return best


def _domain_of(value):
    if isinstance(value, dict):
        value = value.get("domain") or value.get("host") or ""
    return _normalize_host(value)


def _entry_tier(entry):
    if isinstance(entry, dict):
        t = entry.get("tier")
        if isinstance(t, int):
            return t
        if isinstance(t, str) and t.strip().isdigit():
            return int(t.strip())
    return None


def _official_domains_from_ctx(ctx):
    raw = ctx.get("official_domains") or ctx.get("official_hosts") or []
    out = []
    for item in raw:
        if isinstance(item, dict):
            t = _entry_tier(item)
            if t is not None and t > 2:
                continue
        dom = _domain_of(item)
        if dom:
            out.append(dom)
    return out


def _is_official_host(host, official_domains):
    for item in official_domains or []:
        if isinstance(item, dict):
            t = _entry_tier(item)
            if t is not None and t > 2:
                continue
        dom = _domain_of(item)
        if dom and (host == dom or host.endswith("." + dom) or dom.endswith("." + host)):
            return True
    return False


def _map_tier_for_host(host, ctx):
    tiers = ctx.get("domain_tiers") or ctx.get("tier_domains") or ctx.get("map_tiers")
    if isinstance(tiers, dict):
        best = None
        for dom, tier in tiers.items():
            try:
                tier = int(tier)
            except (TypeError, ValueError):
                continue
            dom = _normalize_host(dom)
            if host == dom or host.endswith("." + dom) or dom.endswith("." + host):
                best = tier if best is None else min(best, tier)
        if best is not None:
            return best
    entries = ctx.get("map_entries") or ctx.get("country_entries") or []
    best = None
    for item in entries:
        t = _entry_tier(item)
        if t is None:
            continue
        dom = _domain_of(item)
        if dom and (host == dom or host.endswith("." + dom) or dom.endswith("." + host)):
            best = t if best is None else min(best, t)
    return best


def _country_names(ctx):
    names = []
    if isinstance(ctx, dict):
        for key in ("country_names", "country_name"):
            val = ctx.get(key)
            if val:
                names += list(val) if isinstance(val, (list, tuple, set)) else [val]
        code = str(ctx.get("country") or ctx.get("country_code") or "").upper()
    else:
        code = str(ctx or "").upper()
    if len(code) == 2:
        names += COUNTRY_NAMES.get(code, [])
    elif code:
        names.append(code.title())
    seen, out = set(), []
    for n in names:
        k = str(n).casefold()
        if k and k not in seen:
            seen.add(k)
            out.append(str(n))
    return out


def _stem(token):
    """İnflexiya üçün kök: uzun sözlərdə ilk 5 simvol, qısalarda dəqiq token."""
    return token[:5] if len(token) >= 6 else token


def _country_stems(ctx):
    stems = set()
    for name in _country_names(ctx):
        stems.update(_stem(t) for t in _tokens(name))
    return stems


def _query_stems(query, country_stems):
    """Sorğunun relevance tokenləri (köklənmiş, təkrarlar atılır).

    `site:<domen>` hissəsi, pure ədədlər/illər, ölkə adları və 1-simvollu
    tokenlər relevance hesabına daxil edilmir.
    """
    q = re.sub(r"(?i)\bsite:\S+", " ", query or "")
    seen, out = set(), []
    for t in _tokens(q):
        if len(t) < 2 or t.isdigit() or t == "site":
            continue
        s = _stem(t)
        if s in country_stems or s in seen:
            continue
        seen.add(s)
        out.append(s)
    return out


def _candidate_query_stems(result, ctx):
    country_stems = _country_stems(ctx)
    seen, out = set(), []
    for q in _result_queries(result, ctx):
        terms = _query_stems(q, country_stems)
        key = tuple(terms)
        if terms and key not in seen:
            seen.add(key)
            out.append(terms)
    return out


def _result_stems(result):
    path = urllib.parse.unquote(urllib.parse.urlsplit(result.get("url") or "").path)
    text = " ".join([result.get("title") or "",
                     result.get("snippet") or result.get("content") or "",
                     path])
    return {_stem(t) for t in _tokens(text)}


def _pool_df(results):
    """(N, {kök: neçə nəticədə keçir}) — relevance IDF-i cari hovuzdan hesablanır."""
    df = {}
    results = list(results or [])
    for r in results:
        for s in _result_stems(r):
            df[s] = df.get(s, 0) + 1
    return len(results), df


def _relevance(result, ctx, df, n):
    """(relevance 0..1, sorğu tokeni var?) — ən yaxşı sorğuya görə IDF çəkili uyğunluq."""
    candidates = _candidate_query_stems(result, ctx)
    if not candidates:
        return 0.0, False
    stems = _result_stems(result)
    best = 0.0
    for terms in candidates:
        weights = [math.log((n + 1) / (df.get(s, 0) + 1)) + IDF_FLOOR for s in terms]
        total = sum(weights)
        if total <= 0:
            continue
        matched = sum(w for s, w in zip(terms, weights) if s in stems)
        best = max(best, matched / total)
    return best, True


def score(result, ctx=None, _pool=None):
    """Nəticəyə (bal, səbəblər) qaytarır.

    ctx ixtiyari sözlükdür: {"country": "GE", "queries": [...],
    "trusted": {domen: səviyyə}, "official_domains": [host, ...],
    "country_names": [...]}. Result `search()`-un çıxışı kimi
    (url/title/snippet/engines/queries) və ya xam SearXNG nəticəsi
    (content/engine) ola bilər.
    """
    ctx = ctx if isinstance(ctx, dict) else ({"country": ctx} if ctx else {})
    result = result or {}
    host = _host_of(result)
    queries = _result_queries(result, ctx)
    if _is_noise_host(host) and not _is_programming_query(queries):
        return NOISE_SCORE, ["səs-küy domeni"]
    total, why = 0, []

    # Mənbə səviyyəsi: ən güclü siqnal tətbiq olunur.
    tier = _known_tier(host, _trusted_for(ctx))
    candidates = []
    if tier is not None:
        candidates.append((TRUSTED_TIER_BONUS.get(tier, 5), "etibarlı mənbə (səviyyə %d)" % tier))
    map_tier = _map_tier_for_host(host, ctx)
    official = (_is_official_host(host, ctx.get("official_domains") or ctx.get("official_hosts"))
                or (map_tier is not None and map_tier <= 2))
    if official:
        candidates.append((OFFICIAL_BONUS, "rəsmi domen (ölkə xəritəsi)"))
    elif map_tier in MAP_SECONDARY_TIERS:
        candidates.append((MAP_SECONDARY_BONUS,
                           "ölkə xəritəsi (səviyyə %d)" % map_tier))
    if _gov_stat_host(host):
        candidates.append((GOV_STAT_BONUS, "dövlət/statistika domeni"))
    if candidates:
        bonus, reason = max(candidates, key=lambda c: c[0])
        total += bonus
        why.append(reason)

    # Ölkə uyğunluğu.
    code = str(ctx.get("country") or ctx.get("country_code") or "").upper()
    cc = host.rsplit(".", 1)[-1] if "." in host else ""
    if len(code) == 2 and cc == code.lower():
        total += CCTLD_BONUS
        why.append("ölkə domeni (.%s)" % cc)
    haystack = ("%s %s" % (result.get("url") or "", result.get("title") or "")).casefold()
    if any(name.casefold() in haystack for name in _country_names(ctx)):
        total += COUNTRY_NAME_BONUS
        why.append("ölkə adı URL və ya başlıqda")

    # Sənəd növü.
    path = urllib.parse.urlsplit(result.get("url") or "").path.casefold()
    for ext in (".pdf", ".xlsx", ".xls", ".csv"):
        if path.endswith(ext):
            total += DOC_EXT_BONUS
            why.append("sənəd faylı (%s)" % ext)
            break
    if any(word in path for word in ("stat", "data", "report")):
        total += DOC_PATH_BONUS
        why.append("yolda stat/data/report")

    # Sorğu uyğunluğu ayrıca relevance kimi axırda hesablanır (aşağıya bax);
    # burada yığılan `total` yalnız authority bonuslarıdır.

    # Neçə motor tapdı.
    engines = result.get("engines") or ([result["engine"]] if result.get("engine") else [])
    n_engines = len(set(engines))
    if n_engines > 1:
        total += ENGINE_BONUS * (n_engines - 1)
        why.append("bir neçə motorda tapıldı")

    if result.get("official_query"):
        total += OFFICIAL_QUERY_BONUS
        why.append("rəsmi sayt sorğusu")

    # relevance + gate: authority mövzu uyğunluğunu üstələyə bilməz.
    if _pool is None:
        _pool = _pool_df([result])
    relevance, has_query = _relevance(result, ctx, _pool[1], _pool[0])
    if not has_query:
        return total, why
    why.append("uyğunluq %.2f" % relevance)
    gate = min(1.0, 2.0 * relevance)
    return round(RELEVANCE_WEIGHT * relevance + total * gate), why


def rank_results(results, ctx=None, top=None):
    """Hər nəticəyə score/why əlavə edir, bal azalan sıra ilə qaytarır.

    top verilibsə yalnız ən yaxşı `top` nəticə qalır (defolt: hamısı).
    Səs-küy nəticələri atılmır: mənfi balla axırda qalırlar.
    """
    ranked = list(results or [])
    pool = _pool_df(ranked)   # IDF cari hovuz üzərində bir dəfə hesablanır
    for r in ranked:
        s, why = score(r, ctx, _pool=pool)
        r["score"] = s
        r["why"] = why
    ranked.sort(key=lambda r: r.get("score", 0), reverse=True)
    if top is not None:
        ranked = ranked[:max(0, int(top))]
    return ranked


_URL_RE = re.compile(r"https?://[^\s|\"'<>`)\]]+")
# (statistika, mərkəzi bank, gömrük) — sətir mətnindən tanınır.
_OFFICIAL_PRIORITY = (
    ("stat", "statistic", "statist", "geostat", "статистик"),
    ("mərkəzi bank", "central bank", "milli bank", "national bank", "нацбанк",
     "merkez bank", "центральн", "nbg", "cbar"),
    ("gömrük", "customs", "тамож", "douane"),
)


def _country_map_paths(country, cwd=None, plugin_root=None):
    code = str(country or "").upper()
    root = Path(plugin_root) if plugin_root else Path(__file__).resolve().parent.parent
    work = Path(cwd) if cwd else Path.cwd()
    return [root / "skills" / "source-map" / "references" / "countries" / ("%s.md" % code),
            work / "research-data" / "sources" / ("%s.md" % code)]


_TIER_HEADERS = {"səviyyə", "tier", "уровень"}
_URL_HEADERS = {"url", "urls", "link", "links", "sayt", "vebsayt", "сайт", "сайты", "ссылка"}


def _table_cells(line):
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|"):
        s = s[:-1]
    return [c.strip() for c in s.split("|")]


def extract_official_entries(text):
    """Markdown cədvəl sətirlərindəki URL-lərdən xəritə girişlərini çıxarır.

    Hər giriş: {"domain", "host", "url", "text", "institution", "tier",
    "has_tier"}; domain www.-siz, ilk görünüş sırası ilə, dublikatlar atılır.
    Səviyyə sütunu başlıqdan (`Səviyyə`/`Tier`/`Уровень`) tapılır; bir
    xanada vergüllə ayrılmış bir neçə URL dəstəklənir.
    """
    entries, seen = [], set()
    tier_idx = url_idx = None
    has_tier_col = False
    for line in (text or "").splitlines():
        if "|" not in line:
            continue
        cells = _table_cells(line)
        low = [c.casefold() for c in cells]
        if cells and all(re.fullmatch(r":?-{2,}:?", c) for c in low):
            continue
        tier_at = next((i for i, c in enumerate(low) if c in _TIER_HEADERS), None)
        url_at = next((i for i, c in enumerate(low) if c in _URL_HEADERS), None)
        if tier_at is not None or url_at is not None:
            if tier_at is not None:
                tier_idx = tier_at
                has_tier_col = True
            if url_at is not None:
                url_idx = url_at
            continue
        tier = None
        if tier_idx is not None and tier_idx < len(cells):
            m = re.match(r"\s*(\d+)", cells[tier_idx])
            if m:
                tier = int(m.group(1))
        source = [cells[url_idx]] if url_idx is not None and url_idx < len(cells) else cells
        for cell in source:
            for part in re.split(r",\s*(?=https?://)", cell):
                for raw in _URL_RE.findall(part):
                    url = raw.rstrip(".,;")
                    host = _normalize_host(urllib.parse.urlsplit(url).netloc)
                    if not host or host in seen:
                        continue
                    seen.add(host)
                    institution = cells[0].strip() if cells else line.strip()
                    entries.append({"domain": host, "host": host, "url": url,
                                    "text": line.strip(), "institution": institution,
                                    "tier": tier, "has_tier": has_tier_col})
    return entries


def _entry_domain(entry):
    if isinstance(entry, str):
        return _normalize_host(entry)
    return _domain_of(entry)


def is_official_entry(entry):
    tier = _entry_tier(entry)
    if tier is not None:
        return tier <= 2
    if isinstance(entry, dict) and entry.get("has_tier"):
        return False
    return _gov_stat_host(_entry_domain(entry))


def _is_api_entry(entry):
    host = _entry_domain(entry)
    if host.startswith("api."):
        return True
    url = entry.get("url") if isinstance(entry, dict) else ""
    if url and "/api/" in urllib.parse.urlsplit(url).path.casefold():
        return True
    return False


def load_country_entries(country, cwd=None, plugin_root=None):
    """Ölkə xəritəsinin bütün cədvəl girişləri: əvvəl plugin, sonra iş qovluğu."""
    entries, seen = [], set()
    for p in _country_map_paths(country, cwd=cwd, plugin_root=plugin_root):
        if p.exists():
            for e in extract_official_entries(p.read_text(encoding="utf-8")):
                if e["domain"] not in seen:
                    seen.add(e["domain"])
                    entries.append(e)
    return entries


def load_official_domains(country, cwd=None, plugin_root=None):
    """Ölkə xəritəsindən rəsmi (səviyyə 1-2) girişlər."""
    return [e for e in load_country_entries(country, cwd=cwd, plugin_root=plugin_root)
            if is_official_entry(e)]


def country_map_names(country, cwd=None, plugin_root=None):
    """Ölkə xəritəsinin başlığındakı ölkə adı (məs. 'Gürcüstan')."""
    for p in _country_map_paths(country, cwd=cwd, plugin_root=plugin_root):
        if p.exists():
            for line in p.read_text(encoding="utf-8").splitlines():
                m = re.match(r"#\s+(.+?)(?:\s*\(.*\))?\s*$", line.strip())
                if m:
                    return [m.group(1)]
                if line.strip():
                    break
    return []


def _official_category(entry):
    """Sətirdən kateqoriya (0 statistika, 1 mərkəzi bank, 2 gömrük) və ya None.

    Əvvəlcə qurum xanası yoxlanılır; uyğunluq yoxdursa son (status) xana
    çıxılmaqla sətir mətninə baxılır (məs. Wolt sətri statusda Geostat-ı
    xatırladır, amma statistika qurumu deyil).
    """
    text = entry.get("text") or ""
    institution = entry.get("institution") or ""
    if not institution and "|" in text:
        cells = text.split("|")
        institution = cells[1].strip() if len(cells) > 2 else text
    cells = text.split("|") if "|" in text else []
    while cells and not cells[-1].strip():
        cells.pop()
    rest = " | ".join(cells[1:-1]) if len(cells) >= 4 else text
    for haystack in (institution, rest):
        low = haystack.casefold()
        for idx, keywords in enumerate(_OFFICIAL_PRIORITY):
            if any(k in low for k in keywords):
                return idx
    return None


def prioritize_official_entries(entries, limit=5):
    """Statistika qurumu, mərkəzi bank, gömrük əvvəl; qalanı sətir sırası ilə."""
    norm = []
    for e in entries or []:
        if isinstance(e, str):
            norm.append({"domain": _normalize_host(e), "text": e, "institution": ""})
        else:
            d = dict(e)
            d["domain"] = _normalize_host(e.get("domain") or e.get("host") or "")
            d["host"] = d.get("host") or d["domain"]
            d["text"] = e.get("text") or e.get("row") or ""
            d["institution"] = e.get("institution") or ""
            norm.append(d)
    ordered, seen = [], set()
    for cat in range(len(_OFFICIAL_PRIORITY)):
        for e in norm:
            if e["domain"] and e["domain"] not in seen and _official_category(e) == cat:
                seen.add(e["domain"])
                ordered.append(e)
    for e in norm:
        if e["domain"] and e["domain"] not in seen:
            seen.add(e["domain"])
            ordered.append(e)
    return ordered[:limit] if limit is not None else ordered


def _dedupe_official_entries(entries):
    """Eyni saytın alt domenlərini (məs. uploads.cbar.az / cbar.az) bir saxlayır."""
    items = []
    for idx, e in enumerate(entries):
        if isinstance(e, str):
            d = {"domain": _normalize_host(e), "text": e, "institution": ""}
        else:
            d = dict(e)
            d["domain"] = _normalize_host(e.get("domain") or e.get("host") or "")
            d["host"] = d.get("host") or d["domain"]
        if d["domain"]:
            items.append((idx, d))
    by_len = sorted(items, key=lambda it: (len(it[1]["domain"]), it[0]))
    kept, kept_hosts = [], []
    for idx, d in by_len:
        host = d["domain"]
        if any(host == h or host.endswith("." + h) for h in kept_hosts):
            continue
        kept.append((idx, d))
        kept_hosts.append(host)
    kept.sort(key=lambda it: it[0])
    return [d for _, d in kept]


def official_site_queries(queries, entries, limit=5):
    """Hər sorğu üçün 'site:<domen> <sorğu>' (rəsmi, səviyyə 1-2, ən yaxşı 5)."""
    official = [e for e in (entries or [])
                if is_official_entry(e) and not _is_api_entry(e)]
    top = prioritize_official_entries(_dedupe_official_entries(official), limit=limit)
    return ["site:%s %s" % (e["domain"], q) for q in queries or [] for e in top]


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
                                          "User-Agent": "deepsearch-harness/0.7"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        j = json.load(r)
    if engine == "rustxng":
        own = [x for x in j.get("results", []) if set(x.get("engines") or [x.get("engine")]) - RUSTXNG_NOISE]
        return own, []
    own = [x for x in j.get("results", []) if engine in (x.get("engines") or [x.get("engine")])]
    errors = [str(e[1]) for e in j.get("unresponsive_engines", []) if e and e[0] == engine]
    return own, errors


def search(queries, engines, base, delay=1.5, lang=None, log=sys.stderr, rx=None, official_queries=None):
    blocked, seen, out, stats = set(), {}, [], {e: {"results": 0, "new_urls": 0, "status": "ok"} for e in engines}
    queued = [(q, False) for q in queries] + [(q, True) for q in (official_queries or [])]
    for q, is_official in queued:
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
                    if is_official:
                        seen[url]["official_query"] = True
                    continue
                stats[e]["new_urls"] += 1
                seen[url] = {"url": url, "title": x.get("title", ""), "snippet": x.get("content", ""),
                             "engines": [e], "queries": [q], "domain": urllib.parse.urlsplit(url).netloc.removeprefix("www.")}
                if is_official:
                    seen[url]["official_query"] = True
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
    ap.add_argument("--top", type=int, default=None, help="yalnız ən yaxşı N nəticəni saxla (defolt: hamısı, balla sıralı)")
    ap.add_argument("--official-sites", action="store_true", help="ölkə xəritəsindəki rəsmi saytlarda site: sorğuları da işlət (--country lazımdır)")
    ap.add_argument("--out", help="JSON nəticə faylı (verilməsə stdout)")
    ap.add_argument("--round", type=int, default=1, help="axtarış raundu (doyma hesabı üçün; defolt 1)")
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
    if a.top is not None and a.top < 0:
        sys.exit("--top mənfi ola bilməz")
    if a.official_sites and not a.country:
        sys.exit("--official-sites üçün --country XX verin")
    all_entries = load_country_entries(a.country) if a.country else []
    entries = [e for e in all_entries if is_official_entry(e)]
    if a.official_sites and not entries:
        print("rəsmi sayt xəritəsi tapılmadı: %s" % (a.country or "").upper(), file=sys.stderr)
    official_qs = official_site_queries(qs, entries) if a.official_sites else []
    engines = a.engines.split(",") if a.engines else BASE_ENGINES + [
        e for e in REGION_ENGINES.get((a.country or "").upper(), []) if e not in BASE_ENGINES]
    if a.science:
        engines += [e for e in SCIENCE_ENGINES if e not in engines]
    if not a.engines and rx:
        engines = (engines if base else []) + ["rustxng"]   # hər zaman ikinci mənbə kimi
    results, stats = search(qs, engines, base, a.delay, a.lang, rx=rx, official_queries=official_qs)
    ctx = {"country": (a.country or "").upper() or None, "queries": qs,
           "official_domains": [e["domain"] for e in entries],
           "domain_tiers": {e["domain"]: e["tier"] for e in all_entries
                             if e.get("tier") is not None},
           "country_names": country_map_names(a.country) if a.country else []}
    total_urls = len(results)
    total_domains = len({r["domain"] for r in results})
    results = rank_results(results, ctx, top=a.top)
    doc = {"queries": qs, "engines": engines, "engine_stats": stats,
           "unique_urls": total_urls, "unique_domains": total_domains,
           "kept": len(results), "results": results}
    lang_used = a.lang or SL.detect_language(qs)
    sid = SL.append_search(qs, lang_used, engines, [r.get("url") for r in results],
                           n_results=len(results), round_no=a.round)
    if sid:
        print("Sid: %s" % sid, file=sys.stderr)
    text = json.dumps(doc, ensure_ascii=False, indent=1)
    if a.out:
        Path(a.out).write_text(text, encoding="utf-8")
        print("%s%d sorğu, %d motor -> %d unikal URL, %d domen. %s"
              % (("%s: " % sid) if sid else "", len(qs), len(engines),
                 doc["unique_urls"], doc["unique_domains"], a.out))
        for e, s in stats.items():
            print("  %-11s %3d nəticə, %3d yeni URL  %s" % (e, s["results"], s["new_urls"], s["status"]))
    else:
        print(text)


if __name__ == "__main__":
    sys.exit(main())
