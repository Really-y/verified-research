#!/usr/bin/env python3
"""Açarsız açıq data API-lərindən rəqəm və yoxlamadan keçən hərfi sitat (reach: veb axtarışın tapmadığı rəsmi sıralar).

Hər sətir üçün URL, dövr, dəyər və `quote` çap edir; `quote` yoxlama skriptinin həmin URL-də gördüyü mətnin
hərfi parçasıdır (eyni yükləyici və eyni research-data/pages/ arxivi), ona görə sitat yoxlamadan keçir.
Mənanı (göstərici, vahid, miqyas) sən yoxlayırsan: API sahə adlarını (unit, UNIT_MULT, decimal) oxu.

İstifadə:
  open_data.py wb-find "retail sales"                       # World Bank WDI göstərici kodu axtar
  open_data.py worldbank AZ NY.GDP.MKTP.CD --years 2019:2024
  open_data.py eurostat-find "retail trade"                 # Eurostat dataset kodu axtar
  open_data.py eurostat nama_10_gdp A.CP_MEUR.B1GQ.DE+FR --years 2022:
  open_data.py ecb EXR D.USD.EUR.SP00.A --last 5            # ECB SDMX (məzənnə, faiz)
  open_data.py comtrade --reporter AZ --hs 0802 --period 2023 [--flow M] [--partner 0]
  open_data.py sec 320193 RevenueFromContractWithCustomerExcludingAssessedTax
  open_data.py openalex "claim verification" [--n 10]       # elmi ədəbiyyat (resenziyalı nəşri yoxla)
  open_data.py crossref "claim verification" [--n 10]
  open_data.py openalex-cites <W-id və ya DOI>              # irəli zəncir: sonra kim istinad edib (təkzib, təkrar)
  open_data.py openalex-refs <W-id və ya DOI>               # geri zəncir: ilkin mənbəyə qədər
  ... --json   # tapıntı skeletləri JSON siyahı kimi (merge_findings.py --add-a ver; göstərici adını, vahidi yoxla)

Çıxış kodu: 0 uğurlu, 1 API açılmadı və ya data yoxdur, 2 istifadə xətası.
"""
import argparse
import json
import re
import sys
import urllib.parse
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_report as V  # noqa: E402

TODAY = date.today().isoformat()


def get(url):
    """Yoxlama skripti ilə eyni yükləyici; mətn arxivə yazılır."""
    status, text, note, _raw = V.fetch_snap(url)
    if status != 200 or note:
        print("AÇILMADI: %s %s %s" % (url, status, note))
        return None
    return text


def years(spec):
    """'2019:2024', '2022:', ':2020', '2023' -> (a, b) və ya (None, None)."""
    if not spec:
        return None, None
    a, _, b = spec.partition(":")
    if not _:
        b = a
    return (a or None), (b or None)


def in_years(y, spec):
    a, b = years(spec)
    y = str(y)[:4]
    return (a is None or y >= a) and (b is None or y <= b)


def emit(rows, a, meta):
    """rows: dict(period, value, quote, url, extra). Sitatın mətndə hərfi olduğunu bir də yoxlayır."""
    if not rows:
        print("Data tapılmadı (filtr: %s). Kodu/ölkəni/dövrü yoxla." % (a.years or "-"))
        return 1
    out = []
    for r in rows:
        f = {"indicator": meta.get("indicator", ""), "value": r["value"], "unit": meta.get("unit", ""),
             "period": r["period"], "source_url": r["url"], "quote": r["quote"], "accessed": TODAY,
             "type": "fact", "source_tier": meta["tier"], "tier_reason": meta["tier_reason"]}
        if meta.get("country"):
            f["country"] = meta["country"]
        if r.get("note"):
            f["note"] = r["note"]
        out.append(f)
    if a.json:
        print(json.dumps(out, ensure_ascii=False, indent=1))
        return 0
    print("Mənbə: %s (səviyyə %s)" % (meta["tier_reason"], meta["tier"]))
    if meta.get("indicator"):
        print("Göstərici: %s | vahid: %s" % (meta["indicator"], meta.get("unit") or "API-də göstərilməyib: sahələri oxu"))
    for f in out:
        print("\n%s = %s%s" % (f["period"], f["value"], ("  (" + f["note"] + ")") if f.get("note") else ""))
        print("  url:   %s" % f["source_url"])
        print("  quote: %s" % f["quote"])
    print("\nTapıntıya `quote`-u dəyişmədən köçür; `value` sitatdakı yazılışdır. Miqyas (UNIT_MULT, mln/mlrd) üçün "
          "təxmin tapıntısı yaz (calc). --json skeletləri verir.")
    return 0


def located(text, frag):
    """frag mətndə hərfi varsa onu qaytarır (sitatın yoxlamadan keçməsi üçün)."""
    return frag if frag and frag in text else None


# ---------- World Bank ----------
def wb_find(a):
    url = "https://api.worldbank.org/v2/source/2/indicator?format=json&per_page=2000"
    text = get(url)
    if text is None:
        return 1
    try:
        items = json.loads(text)[1]
    except (ValueError, IndexError, TypeError):
        print("World Bank cavabı oxunmadı")
        return 1
    words = [w.lower() for w in a.query.split()]
    hits = [i for i in items if all(w in (i.get("name", "") + " " + i.get("id", "")).lower() for w in words)]
    for i in hits[:a.n]:
        print("%-24s %s" % (i.get("id"), i.get("name")))
    print("%d uyğunluq (WDI). Sonra: open_data.py worldbank <ISO2> <kod>" % len(hits))
    return 0 if hits else 1


def worldbank(a):
    c, ind = a.args[0].upper(), a.args[1]
    url = ("https://api.worldbank.org/v2/country/%s/indicator/%s?format=json&per_page=100"
           % (urllib.parse.quote(c), urllib.parse.quote(ind)))
    if a.years:
        ya, yb = years(a.years)
        url += "&date=%s:%s" % (ya or "1960", yb or str(date.today().year))
    text = get(url)
    if text is None:
        return 1
    try:
        data = json.loads(text)[1] or []
    except (ValueError, IndexError, TypeError):
        print("World Bank cavabı oxunmadı (kod düzdürmü?): %s" % text[:200])
        return 1
    rows, name = [], ""
    for d in data:
        if d.get("value") is None:
            continue
        name = (d.get("indicator") or {}).get("value", "")
        v = json.dumps(d["value"])
        # sitat: göstərici adından dəyərə qədər (ölkə və il daxil), mətndə hərfi
        frag = None
        m = re.search(r'\{"indicator":\{"id":"%s"[^{}]*\},"country":\{[^{}]*\},"countryiso3code":"[A-Z]*",'
                      r'"date":"%s","value":%s' % (re.escape(ind), re.escape(str(d.get("date"))), re.escape(v)), text)
        if m:
            frag = located(text, m.group()[1:])
        if frag:
            rows.append({"period": str(d.get("date")), "value": v, "quote": frag, "url": url})
    rows = rows[:a.n]
    return emit(rows, a, {"indicator": name, "unit": "", "country": c if len(c) == 2 else "",
                          "tier": 2, "tier_reason": "World Bank WDI API (beynəlxalq təşkilat; ilkin mənbə milli statistikadır, mümkünsə onu da tap)"})


# ---------- Eurostat ----------
def eurostat_find(a):
    url = "https://ec.europa.eu/eurostat/api/dissemination/catalogue/toc/txt?lang=en"
    text = get(url)
    if text is None:
        return 1
    words = [w.lower() for w in a.query.split()]
    n = 0
    for line in text.splitlines():
        cols = [c.strip().strip('"').strip() for c in line.split("\t")]
        if len(cols) < 3 or cols[2] not in ("dataset", "table"):
            continue
        if all(w in (cols[0] + " " + cols[1]).lower() for w in words):
            print("%-22s %s  [%s–%s]" % (cols[1], cols[0], cols[5] if len(cols) > 5 else "", cols[6] if len(cols) > 6 else ""))
            n += 1
            if n >= a.n:
                break
    print("%d uyğunluq. Ölçülərin sırası: https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/datastructure/ESTAT/<kod>" % n)
    return 0 if n else 1


def sdmx_csv(a, url, meta, key_cols):
    text = get(url)
    if text is None:
        return 1
    lines = [ln.rstrip() for ln in text.splitlines() if ln.strip()]
    if not lines:
        print("Boş cavab")
        return 1
    head = [h.strip() for h in lines[0].split(",")]
    try:
        ti, vi = head.index("TIME_PERIOD"), head.index("OBS_VALUE")
    except ValueError:
        print("Gözlənilən SDMX-CSV deyil: %s" % lines[0][:200])
        return 1
    rows = []
    for ln in lines[1:]:
        cols = next(__import__("csv").reader([ln]))
        if len(cols) <= max(ti, vi) or not cols[vi]:
            continue
        if not in_years(cols[ti], a.years):
            continue
        key = " ".join("%s=%s" % (k, cols[head.index(k)]) for k in key_cols if k in head and cols[head.index(k)])
        rows.append({"period": cols[ti], "value": cols[vi], "quote": located(text, ln), "url": url, "note": key})
    rows = [r for r in rows if r["quote"]][-a.n:]
    meta["indicator"] = meta.get("indicator") or "(sütunları oxu: %s)" % ", ".join(key_cols)
    return emit(rows, a, meta)


def eurostat(a):
    ds, key = a.args[0], a.args[1]
    url = ("https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/%s/%s?format=SDMX-CSV"
           % (urllib.parse.quote(ds), urllib.parse.quote(key, safe=".+")))
    ya, _ = years(a.years)
    if ya:
        url += "&startPeriod=%s" % ya
    return sdmx_csv(a, url, {"tier": 1, "tier_reason": "Eurostat SDMX API (AB-nin rəsmi statistika qurumu)",
                             "indicator": "Eurostat %s" % ds},
                    ["geo", "unit", "na_item", "indic_bt", "nace_r2", "s_adj", "OBS_FLAG"])


def ecb(a):
    flow, key = a.args[0], a.args[1]
    url = ("https://data-api.ecb.europa.eu/service/data/%s/%s?format=csvdata&lastNObservations=%d"
           % (urllib.parse.quote(flow), urllib.parse.quote(key, safe=".+"), a.last))
    return sdmx_csv(a, url, {"tier": 1, "tier_reason": "Avropa Mərkəzi Bankı Data Portal API"},
                    ["TITLE", "CURRENCY", "CURRENCY_DENOM", "UNIT_MULT"])


# ---------- UN Comtrade (açarsız preview, 500 sətrə qədər) ----------
def m49(iso2):
    if iso2.isdigit():
        return iso2
    text = get("https://comtradeapi.un.org/files/v1/app/reference/Reporters.json")
    if text is None:
        return None
    for r in json.loads(text).get("results", []):
        if (r.get("reporterCodeIsoAlpha2") or "").upper() == iso2.upper() and not r.get("isGroup"):
            return str(r["reporterCode"])
    return None


def comtrade(a):
    rep = m49(a.reporter)
    if not rep:
        print("Ölkə kodu tapılmadı: %s (ISO2 və ya M49 rəqəmi ver)" % a.reporter)
        return 2
    q = {"reporterCode": rep, "period": a.period, "cmdCode": a.hs, "flowCode": a.flow, "partnerCode": a.partner}
    url = "https://comtradeapi.un.org/public/v1/preview/C/A/HS?" + urllib.parse.urlencode(q)
    text = get(url)
    if text is None:
        return 1
    try:
        data = json.loads(text).get("data") or []
    except ValueError:
        print("Comtrade cavabı oxunmadı: %s" % text[:200])
        return 1
    rows = []
    for d in data:
        if d.get("partner2Code") not in (0, None) or d.get("customsCode") not in ("C00", None) or str(d.get("motCode")) not in ("0", "None"):
            continue   # yalnız cəm sətri (bütün nəqliyyat/gömrük rejimləri)
        pv = d.get("primaryValue")
        if pv is None:
            continue
        # sitat: "period"-dən "primaryValue"-ya qədər (il, ölkə, axın, HS kodu, miqdar, dəyər)
        pat = (r'"period":"%s","reporterCode":%s,"reporterISO":[^,]*,"reporterDesc":[^,]*,"flowCode":"%s",'
               r'(?:(?!"typeCode").)*?"primaryValue":%s' % (re.escape(str(d.get("period"))), rep, re.escape(str(d.get("flowCode"))),
                                                           re.escape(json.dumps(pv))))
        for m in re.finditer(pat, text):
            if ('"partnerCode":%s,' % d.get("partnerCode")) in m.group() and ('"cmdCode":"%s"' % d.get("cmdCode")) in m.group():
                rows.append({"period": str(d.get("period")), "value": json.dumps(pv), "quote": m.group(), "url": url,
                             "note": "axın %s, partnyor %s, HS %s, USD, miqdar %s" % (d.get("flowCode"), d.get("partnerCode"),
                                                                                    d.get("cmdCode"), d.get("qty"))})
                break
    iso = a.reporter.upper() if not a.reporter.isdigit() else ""
    return emit(rows[:a.n], a, {"indicator": "Xarici ticarət, HS %s, axın %s (primaryValue, USD)" % (a.hs, a.flow),
                                "unit": "ABŞ dolları", "country": iso, "tier": 2,
                                "tier_reason": "UN Comtrade (BMT statistika bölməsi; data ölkənin gömrük hesabatıdır, güzgü datası ilə tutuşdur)"})


# ---------- SEC EDGAR XBRL ----------
def sec(a):
    cik, tag = a.args[0].lstrip("0") or "0", a.args[1]
    url = "https://data.sec.gov/api/xbrl/companyconcept/CIK%010d/us-gaap/%s.json" % (int(cik), urllib.parse.quote(tag))
    text = get(url)
    if text is None:
        return 1
    try:
        d = json.loads(text)
    except ValueError:
        print("SEC cavabı oxunmadı")
        return 1
    rows = []
    for unit, obs in (d.get("units") or {}).items():
        for o in obs:
            if o.get("fp") != "FY" or not str(o.get("form", "")).startswith("10-K") \
                    or not re.fullmatch(r"CY\d{4}I?", str(o.get("frame") or "")):
                continue   # yalnız illik (CY2024; rüblük CY2024Q3 deyil), 10-K, təkrarsız (frame) müşahidə
            if not in_years(str(o.get("end", ""))[:4], a.years):
                continue   # "fy" hesabatın (sonrakı ilin) maliyyə ilidir, dövr deyil; dövrü "end" verir
            frag = json.dumps(o, separators=(",", ":"), ensure_ascii=False)[1:-1]
            frag = frag[:frag.find('"accn"')].rstrip(",") if '"accn"' in frag else frag
            per = ("%s/%s" % (o["start"], o["end"])) if o.get("start") else str(o.get("end", ""))[:10]   # illik axın: start–end
            rows.append({"period": per, "value": json.dumps(o["val"]), "quote": located(text, frag),
                         "url": url, "note": "%s, fy %s, %s, frame %s" % (unit, o.get("fy"), o.get("form"), o.get("frame"))})
    rows = sorted([r for r in rows if r["quote"]], key=lambda r: r["period"])[-a.n:]
    return emit(rows, a, {"indicator": d.get("label", tag), "unit": ",".join((d.get("units") or {}).keys()),
                          "tier": 1, "tier_reason": "SEC EDGAR XBRL (şirkətin auditdən keçmiş 10-K hesabatı)"})


# ---------- Ədəbiyyat ----------
OA_SEL = "select=id,doi,display_name,publication_year,cited_by_count,type,is_retracted,primary_location"


def openalex(a, url=None):
    url = url or ("https://api.openalex.org/works?search=%s&per-page=%d&%s" % (urllib.parse.quote(a.query), a.n, OA_SEL))
    text = get(url)
    if text is None:
        return 1
    for w in json.loads(text).get("results", []):
        src = ((w.get("primary_location") or {}).get("source") or {}).get("display_name") or "-"
        print("%s | %s | %s | sitat: %s | %s%s\n  %s" % (w.get("publication_year"), w.get("type"), src, w.get("cited_by_count"),
                                                    w.get("doi") or w.get("id"), "  GERİ ÇAĞIRILIB" if w.get("is_retracted") else "",
                                                    w.get("display_name")))
    print("\nRəqəmi məqalənin özündən (DOI səhifəsi, PDF) götür; OpenAlex yalnız tapmaq üçündür.")
    return 0


def oa_id(x):
    m = re.search(r"W\d+", x)
    if m:
        return m.group()
    doi = re.sub(r"^(?:https?://(?:dx\.)?doi\.org/|doi:)", "", x.strip())
    text = get("https://api.openalex.org/works/doi:%s?select=id" % urllib.parse.quote(doi, safe="/"))
    m = re.search(r"W\d+", text or "")
    return m.group() if m else None


def openalex_cites(a):
    """İrəli zəncir: bu işə istinad edən sonrakı işlər (təkzib, təkrar, yeni data), ən çox istinad ediləndən."""
    w = oa_id(a.args[0])
    if not w:
        print("OpenAlex işi tapılmadı: %s" % a.args[0])
        return 1
    return openalex(a, "https://api.openalex.org/works?filter=cites:%s&sort=cited_by_count:desc&per-page=%d&%s" % (w, a.n, OA_SEL))


def openalex_refs(a):
    """Geri zəncir: bu işin istinad etdiyi işlər (ilkin mənbəni tapmaq üçün)."""
    w = oa_id(a.args[0])
    if not w:
        print("OpenAlex işi tapılmadı: %s" % a.args[0])
        return 1
    return openalex(a, "https://api.openalex.org/works?filter=cited_by:%s&sort=cited_by_count:desc&per-page=%d&%s" % (w, a.n, OA_SEL))


def crossref(a):
    url = ("https://api.crossref.org/works?query=%s&rows=%d&select=DOI,title,issued,type,container-title,is-referenced-by-count"
           % (urllib.parse.quote(a.query), a.n))
    text = get(url)
    if text is None:
        return 1
    for w in json.loads(text).get("message", {}).get("items", []):
        y = ((w.get("issued") or {}).get("date-parts") or [[None]])[0][0]
        print("%s | %s | %s | istinad: %s | https://doi.org/%s\n  %s" % (y, w.get("type"), (w.get("container-title") or ["-"])[0],
                                                                    w.get("is-referenced-by-count"), w.get("DOI"),
                                                                    (w.get("title") or ["-"])[0]))
    print("\nRəqəmi məqalənin özündən götür; Crossref yalnız tapmaq üçündür.")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("source", choices=["wb-find", "worldbank", "eurostat-find", "eurostat", "ecb", "comtrade", "sec",
                                       "openalex", "openalex-cites", "openalex-refs", "crossref"])
    ap.add_argument("args", nargs="*")
    ap.add_argument("--years", help="2019:2024, 2022:, 2023")
    ap.add_argument("--n", type=int, default=20, help="maksimum sətir")
    ap.add_argument("--last", type=int, default=5, help="ecb: son N müşahidə")
    ap.add_argument("--reporter"), ap.add_argument("--hs"), ap.add_argument("--period")
    ap.add_argument("--flow", default="M", help="comtrade: M idxal, X ixrac")
    ap.add_argument("--partner", default="0", help="comtrade: 0 = dünya")
    ap.add_argument("--json", action="store_true", help="tapıntı skeletlərini JSON kimi çap et")
    ap.add_argument("--live", action="store_true", help="arxivə baxmadan yenidən yüklə")
    a = ap.parse_args()
    V.SNAP_DIR, V.LIVE = V.snap_dir_for(Path.cwd()), a.live
    need = {"worldbank": 2, "eurostat": 2, "ecb": 2, "sec": 2, "wb-find": 1, "eurostat-find": 1, "openalex": 1, "crossref": 1,
            "openalex-cites": 1, "openalex-refs": 1}
    if a.source in need and len(a.args) < need[a.source]:
        ap.error("%s üçün %d arqument lazımdır" % (a.source, need[a.source]))
    if a.source in ("wb-find", "eurostat-find", "openalex", "crossref"):
        a.query = " ".join(a.args)
    if a.source == "comtrade" and not (a.reporter and a.hs and a.period):
        ap.error("comtrade: --reporter, --hs, --period lazımdır")
    fn = {"wb-find": wb_find, "worldbank": worldbank, "eurostat-find": eurostat_find, "eurostat": eurostat, "ecb": ecb,
          "comtrade": comtrade, "sec": sec, "openalex": openalex, "crossref": crossref,
          "openalex-cites": openalex_cites, "openalex-refs": openalex_refs}[a.source]
    try:
        return fn(a)
    except (KeyError, ValueError, TypeError) as e:
        print("API cavabı gözlənilən formatda deyil: %s" % e)
        return 1


if __name__ == "__main__":
    sys.exit(main())
