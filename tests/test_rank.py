"""searx_search reytinqi: score/why, --top, rəsmi sayt site: sorğuları (şəbəkəsiz)."""
import copy
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import searx_search as X

Q = "Georgia wine market exports"
CTX = {"country": "GE", "queries": [Q],
       "official_domains": [e["domain"] for e in X.load_official_domains("GE")]}


def res(url, title, snippet, engines):
    return {"url": url, "title": title, "snippet": snippet,
            "engines": engines, "queries": [Q],
            "domain": X.urllib.parse.urlsplit(url).netloc.removeprefix("www.")}


geo_pdf = res("https://www.geostat.ge/media/123/External-Merchandise-Trade-2025.pdf",
              "External merchandise trade of Georgia 2025",
              "Georgia wine market exports and imports, official statistics", ["yandex", "bing"])
blog = res("https://some-random-blog.example/georgia-trip",
           "My Georgia travel diary", "Personal notes about wine and mountains", ["bing"])
mdn = res("https://developer.mozilla.org/en-US/docs/Web/API/Fetch_API",
          "Fetch API - MDN", "The Fetch API javascript interface", ["rustxng"])

# 1) Sıralama: Geostat PDF bloqdan və MDN-dən yuxarıda
ranked = X.rank_results([copy.deepcopy(mdn), copy.deepcopy(blog), copy.deepcopy(geo_pdf)], CTX)
assert [r["url"] for r in ranked] == [geo_pdf["url"], blog["url"], mdn["url"]], [r["url"] for r in ranked]
assert ranked[0]["score"] > ranked[1]["score"] > ranked[2]["score"], [r["score"] for r in ranked]
assert ranked[0]["why"] and any("etibarlı" in w or "rəsmi" in w for w in ranked[0]["why"]), ranked[0]["why"]

# 2) MDN: proqramlaşdırma olmayan sorğuda mənfi, "javascript fetch api"-də yox
s, why = X.score(copy.deepcopy(mdn), CTX)
assert s < 0 and why == ["səs-küy domeni"], (s, why)
s2, why2 = X.score(copy.deepcopy(mdn), {"queries": ["javascript fetch api"]})
assert s2 >= 0 and "səs-küy domeni" not in why2, (s2, why2)

# --top: yalnız ən yaxşı N qalır
top1 = X.rank_results([copy.deepcopy(blog), copy.deepcopy(geo_pdf), copy.deepcopy(mdn)], CTX, top=1)
assert len(top1) == 1 and top1[0]["url"] == geo_pdf["url"], top1
print("rank: OK")

# 3) Rəsmi domen çıxarışı: kiçik cədvəl fiksturu + prioritetləşdirmə
fixture = """# Test (TS)

| Qurum | URL | Hansı data | Səviyyə | Status |
|---|---|---|---|---|
| Xəbər saytı | https://news.example.com | xəbərlər | 4 | işləyir |
| Dövlət Gömrük Komitəsi | https://customs.example.gov.az | idxal, ixrac | 1 | işləyir |
| Mərkəzi Bank | https://www.cbar.example.az | məzənnə | 1 | işləyir |
| Dövlət Statistika Komitəsi | https://www.stat.example.gov.az | əhali, ticarət | 1 | işləyir |
| Statistika bazası | https://pc.example.gov.az/db | cədvəllər | 1 | işləyir |
| Reyestr | https://registry.example.gov.az | şirkətlər | 1 | işləyir |
"""
entries = X.extract_official_entries(fixture)
assert [e["domain"] for e in entries] == ["news.example.com", "customs.example.gov.az",
                                         "cbar.example.az", "stat.example.gov.az",
                                         "pc.example.gov.az", "registry.example.gov.az"], entries
prioritized = [e["domain"] for e in X.prioritize_official_entries(entries)]
assert prioritized == ["stat.example.gov.az", "pc.example.gov.az", "cbar.example.az",
                       "customs.example.gov.az", "news.example.com"], prioritized

# 4) Real GE.md-dən çıxarış və iş qovluğundakı xəritənin əlavə olunması
with tempfile.TemporaryDirectory() as td:
    td = Path(td)
    assert [e["domain"] for e in X.load_official_domains("GE", cwd=td)][:3] == \
        ["geostat.ge", "pc-axis.geostat.ge", "nbg.gov.ge"]
    top5 = [e["domain"] for e in X.prioritize_official_entries(X.load_official_domains("GE", cwd=td))]
    assert top5 == ["geostat.ge", "pc-axis.geostat.ge", "nbg.gov.ge",
                    "matsne.gov.ge", "napr.gov.ge"], top5
    p = td / "research-data" / "sources" / "GE.md"
    p.parent.mkdir(parents=True)
    p.write_text("# Gürcüstan (GE)\n\n| Qurum | URL |\n|---|---|\n| Əlavə qurum | https://extra.geostat.ge/x |\n",
                 encoding="utf-8")
    domains = [e["domain"] for e in X.load_official_domains("GE", cwd=td)]
    assert "extra.geostat.ge" in domains and domains.count("geostat.ge") == 1, domains
print("official extraction: OK")

# 5) site: sorğu generasiyası + şəbəkə mock-u ilə search()
site_qs = X.official_site_queries([Q], X.load_official_domains("GE", cwd=ROOT))
assert len(site_qs) == 4 and all(q.startswith("site:") and q.endswith(" " + Q) for q in site_qs), site_qs
assert site_qs[0] == "site:geostat.ge " + Q, site_qs
assert not any("pc-axis.geostat.ge" in q for q in site_qs), site_qs

calls = []
orig_query_engine = X.query_engine


def fake_query_engine(base, q, engine, lang=None, timeout=40):
    calls.append(q)
    if q.startswith("site:"):
        return ([{"url": "https://www.geostat.ge/media/9/Wine-Trade-2025.pdf",
                  "title": "Wine trade of Georgia 2025",
                  "content": "Georgia wine market exports", "engines": [engine]}], [])
    return ([{"url": "https://some-random-blog.example/georgia-trip",
              "title": "My Georgia travel diary", "content": "notes", "engines": [engine]}], [])


X.query_engine = fake_query_engine
try:
    found, stats = X.search([Q], ["bing"], "http://offline", delay=0,
                            official_queries=X.official_site_queries([Q], entries, limit=2))
finally:
    X.query_engine = orig_query_engine
assert calls[0] == Q and "site:stat.example.gov.az " + Q in calls and \
    "site:pc.example.gov.az " + Q in calls, calls
by_url = {r["url"]: r for r in found}
assert by_url["https://www.geostat.ge/media/9/Wine-Trade-2025.pdf"].get("official_query") is True, found
assert not by_url["https://some-random-blog.example/georgia-trip"].get("official_query"), found
print("official site: queries: OK")

# 6) Səviyyə sütunu: qeyri-rəsmi (elan/media) saytlar rəsmi deyil, site: almır
for cc, bad, tier in (("AZ", "tap.az", 6), ("KZ", "kolesa.kz", 6), ("GE", "georgiatoday.ge", 4)):
    all_entries = X.load_country_entries(cc)
    assert any(e["domain"] == bad and e.get("tier") == tier for e in all_entries), (cc, bad, all_entries)
    official = X.load_official_domains(cc)
    assert bad not in [e["domain"] for e in official], (cc, bad, official)
    assert not X._is_official_host(bad, [e["domain"] for e in official]), (cc, bad)
    cc_qs = X.official_site_queries([Q], all_entries)
    assert not any(q.startswith("site:%s " % bad) for q in cc_qs), (cc, bad, cc_qs)

# 7) Real xəritələrdə site: təkrarı/API hostları: AZ uploads.cbar.az, US api.*, GE geostat.ge
az_qs = X.official_site_queries([Q], X.load_country_entries("AZ"))
assert any(q.startswith("site:cbar.az ") for q in az_qs), az_qs
assert not any(q.startswith("site:uploads.cbar.az ") for q in az_qs), az_qs
us_qs = X.official_site_queries([Q], X.load_country_entries("US"))
assert us_qs and not any(q.startswith("site:api.") for q in us_qs), us_qs
assert not any(q.startswith("site:federalregister.gov ") for q in us_qs), us_qs
assert any(q.startswith("site:bea.gov ") for q in us_qs), us_qs
assert not any(q.startswith("site:apps.bea.gov ") for q in us_qs), us_qs
assert X.official_site_queries([Q], X.load_country_entries("GE"))[0].startswith("site:geostat.ge ")

# 8) Səviyyə 4 media nəticəsi eyni sorğuda səviyyə 1 statistika PDF-indən aşağıda.
# Düzəliş: relevance indi əsasdır (IDF + gate), ona görə səviyyə müqayisəsi bərabər
# uyğunluqlu nəticələrdə aparılır — stat_pdf xülasəsinə sorğu sözləri əlavə edildi.
# Əvvəlki formada (uyğunluq 0) rəsmi PDF-in media-nı üstələməsi məhz düzəldilən
# regressiya idi: authority mövzu uyğunluğunu üstələyə bilməz.
media = res("https://georgiatoday.ge/georgia-wine-market-exports",
            "Georgia wine market exports review", "Georgia wine market exports news", ["bing"])
stat_pdf = res("https://www.geostat.ge/media/456/External-Merchandise-Trade-2025.pdf",
               "External merchandise trade of Georgia 2025",
               "Georgia wine market exports, official statistics", ["bing"])
geo_ctx = {"country": "GE", "queries": [Q],
           "official_domains": [e["domain"] for e in X.load_official_domains("GE", cwd=ROOT)],
           "domain_tiers": {e["domain"]: e["tier"] for e in X.load_country_entries("GE", cwd=ROOT)}}
geo_ranked = X.rank_results([copy.deepcopy(media), copy.deepcopy(stat_pdf)], geo_ctx)
assert geo_ranked[0]["url"] == stat_pdf["url"], geo_ranked
assert geo_ranked[0]["score"] > geo_ranked[1]["score"], geo_ranked
s_media, why_media = X.score(copy.deepcopy(media), geo_ctx)
assert any("səviyyə 4" in w for w in why_media) and not any("rəsmi" in w for w in why_media), (s_media, why_media)
print("tier / official-only sites: OK")

# 9) Qəbul testi (task3-fix2): real GE retail hovuzu — IDF relevance + gate ilə
# "Activities of Enterprises" (retail trade turnover-u əhatə edən birincili mənbə)
# top-5-də olmalıdır; ÜDM və xarici-ticarət PDF-ləri ondan yuxarı qalxmamalıdır.
import json as _json
_pool = _json.loads((ROOT / "tests" / "fixtures" / "search" / "ge_retail_pool.json")
                    .read_text(encoding="utf-8"))
_pool_ctx = {"country": "GE", "queries": _pool["queries"],
             "official_domains": [e["domain"] for e in X.load_official_domains("GE")],
             "domain_tiers": {e["domain"]: e["tier"] for e in X.load_country_entries("GE")},
             "country_names": X.country_map_names("GE")}
_pool_ranked = X.rank_results(copy.deepcopy(_pool["results"]), _pool_ctx)
for _i, _r in enumerate(_pool_ranked[:15], 1):
    print("  top%d score=%s %s" % (_i, _r["score"], _r["url"]))
_TARGETS = ("/media/73600/", "/media/67219/", "/media/73594/", "/media/62890/")
_target_pos = [i for i, r in enumerate(_pool_ranked, 1)
               if any(t in r["url"] for t in _TARGETS)]
assert len(_target_pos) == 4 and sum(1 for p in _target_pos if p <= 5) >= 3, _target_pos
_best_target = min(_target_pos)
_gdp_pos = [i for i, r in enumerate(_pool_ranked, 1) if "/media/74981/" in r["url"]]
assert _gdp_pos and all(p > _best_target for p in _gdp_pos), _gdp_pos
_ext_pos = [i for i, r in enumerate(_pool_ranked, 1)
            if "საგარეო-ვაჭრობა" in X.urllib.parse.unquote(r["url"])
            or "საგარეო_ვაჭრობა" in X.urllib.parse.unquote(r["url"])]
assert _ext_pos and all(p > _best_target for p in _ext_pos), _ext_pos
_official_top10 = sum(1 for r in _pool_ranked[:10]
                      if X._host_of(r) == "geostat.ge" or X._host_of(r).endswith(".gov.ge"))
assert _official_top10 >= 5, _official_top10
assert not any(X._host_of(r) in ("bls.gov", "fred.stlouisfed.org")
               for r in _pool_ranked[:10]), _pool_ranked[:10]
print("ge retail pool acceptance: OK")
print("rank tests: OK")
