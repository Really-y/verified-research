#!/usr/bin/env python3
"""Ölkə üçün ilkin mənbə xəritəsinin qaralamasını Wikidata-dan qurur.

İstifadə:
  country_sources.py <ISO2> [--out research-data/sources/<ISO2>.md] [--check] [--json]

Wikidata SPARQL sorğusu (GET, format=json) ilə ölkəni ISO2 kodundan (P297) tapır və
P17 (country) və ya P1001 (applies to jurisdiction) ilə həmin ölkəyə bağlı, P576 ilə
ləğv edilməmiş, P856 (rəsmi sayt) olan qurumları 8 rol üzrə toplayır:

  statistika qurumu    Q480242 statistical service
  mərkəzi bank         Q66344  central bank
  gömrük               Q182290 customs agency
  şirkət reyestri      Q1428914 business register (+ alt sinfi Q1394657 trade register)
  rəsmi qəzet          Q2065227 government gazette
  vergi orqanı         Q573607 revenue service
  maliyyə tənzimləyicisi Q105062392 financial regulatory agency
  birja                Q11691  stock exchange

Sinif üzvlüyü P31 ilə birbaşa, ya da bir səviyyə alt sinif (P279?) ilə yoxlanılır;
etiketlər ikinci kiçik sorğuda (VALUES ilə tapılmış QID-lər üzrə) alınır. WDQS
sorğuları arası azı 65 saniyə gözlənilir, 429-da maksimum 3 cəhd edilir. Hər rol üçün ən yaxşı
namizəd seçilir: əvvəlcə jurisdiction-i ölkənin özü olan (regional/supranational
jurisdiction cəzalandırılır), sonra sinfi birbaşa kök sinif olan, https saytı olan.

--check: hər sayta bir HEAD sorğusu (405/501 və ya şəbəkə xətasında GET), 15 saniyə
timeout, redirect izlənir; HTTP statusu/yekun URL qeyd olunur. Bloklar (403/429 və s.)
yan keçilmir, olduğu kimi qeyd olunur.

VERIFIED_RESEARCH_API_FIXTURES təyin olunubsa, SPARQL və HTTP cavabları şəbəkə əvəzinə
<qovluq>/<sha256(url)[:24]>.json fayllarından oxunur (offline testlər üçün).

Çıxış kodu: 0 statistika qurumu və ya mərkəzi bank tapıldı, 1 heç biri tapılmadı
(və ya şəbəkə xətası), 2 ISO2 kodu tanınmır.
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

SPARQL_ENDPOINT = "https://query.wikidata.org/sparql"
USER_AGENT = "deepsearch-harness-country-sources/0.1 (research tool)"
HTTP_TIMEOUT = 15
SPARQL_TIMEOUT = 90
# WDQS limiti: iki sorğu arası azı 65 saniyə, 429-da 65+ saniyə gözləyib
# maksimum 3 cəhd (baş sorğu + etiket sorğusu ayrı-ayrı sayılır).
WDQS_MIN_INTERVAL = 65
WDQS_MAX_ATTEMPTS = 3
_last_wdqs_at = None

# rol -> (kök siniflər, Azərbaycan adı, "Hansı data" təsviri, səviyyə)
ROLES = [
    ("statistics", ("Q480242",), "statistika qurumu", "əhali, gəlir, ticarət, sektorlar", 1),
    ("central_bank", ("Q66344",), "mərkəzi bank", "kredit, depozit, ödəniş, məzənnə", 1),
    ("customs", ("Q182290",), "gömrük", "idxal, ixrac", 1),
    ("registry", ("Q1428914", "Q1394657"), "şirkət reyestri", "şirkət və əmlak reyestri", 1),
    ("gazette", ("Q2065227",), "rəsmi qəzet / qanunvericilik bazası", "qanunlar, qərarlar", 1),
    ("tax", ("Q573607",), "vergi orqanı", "vergi", 1),
    ("regulator", ("Q105062392",), "maliyyə tənzimləyicisi", "maliyyə bazarı tənzimləməsi, lisenziyalar", 1),
    ("stock_exchange", ("Q11691",), "birja", "birja kotirovkaları; şirkət açıqlamaları (şirkət açıqlamaları ayrıca 1-ci səviyyədir)", 3),
]
CLASS_TO_ROLE = {}
for _role, _classes, _az, _data, _tier in ROLES:
    for _c in _classes:
        CLASS_TO_ROLE[_c] = _role
ALL_CLASSES = [c for _r, classes, _az, _d, _t in ROLES for c in classes]

# Baş sorğu: optimizer "None" + siniflərdən başlamaq WDQS-də sürətli plandır
# (dərin P279* yolu və ya əvvəlcə P17 ilə başlamaq sorğunu ağırlaşdırırdı).
SPARQL_TEMPLATE = """
SELECT ?body ?class ?t ?website ?country WHERE {
  hint:Query hint:optimizer "None" .
  VALUES ?class { __CLASSES__ }
  ?t wdt:P279? ?class .
  ?body wdt:P31 ?t .
  ?country wdt:P297 "__ISO2__" .
  { ?body wdt:P17 ?country } UNION { ?body wdt:P1001 ?country }
  ?body wdt:P856 ?website .
  FILTER NOT EXISTS { ?body wdt:P576 ?gone }
} LIMIT 2000
"""

# İkinci (kiçik) sorğu: tapılmış qurumların etiketləri, jurisdiction-ləri və
# ölkənin rəsmi dil kodları — hamısı VALUES ilə məhduddur, ona görə ucuzdur.
LABELS_TEMPLATE = """
SELECT ?body ?label ?jurisdiction ?countryLabelEn ?langCode1 ?langCode3 WHERE {
  VALUES ?body { __BODIES__ }
  OPTIONAL { ?body rdfs:label ?label }
  OPTIONAL { ?body wdt:P1001 ?jurisdiction }
  OPTIONAL { __COUNTRY__ rdfs:label ?countryLabelEn . FILTER(LANG(?countryLabelEn) = "en") }
  OPTIONAL { __COUNTRY__ wdt:P37 ?officialLang }
  OPTIONAL { ?officialLang wdt:P218 ?langCode1 }
  OPTIONAL { ?officialLang wdt:P1050 ?langCode3 }
}
"""


class CountrySourcesError(Exception):
    """Şəbəkə / SPARQL xətası (mesaj Azərbaycan dilindədir)."""


class UnknownCountryError(CountrySourcesError):
    pass


def today():
    return datetime.date.fromisoformat(os.environ.get("VERIFY_TODAY", datetime.date.today().isoformat()))


def fixtures_dir():
    value = os.environ.get("VERIFIED_RESEARCH_API_FIXTURES", "").strip()
    return Path(value) if value else None


def fixture_path(url):
    d = fixtures_dir()
    if d is None:
        return None
    return d / (hashlib.sha256(str(url).encode("utf-8")).hexdigest()[:24] + ".json")


def sparql_for(iso2):
    classes = " ".join("wd:%s" % c for c in ALL_CLASSES)
    return SPARQL_TEMPLATE.replace("__ISO2__", iso2).replace("__CLASSES__", classes)


def sparql_url(iso2):
    return SPARQL_ENDPOINT + "?" + urllib.parse.urlencode({"query": sparql_for(iso2), "format": "json"})


def _qid_sort_key(qid):
    try:
        return (0, int(str(qid).lstrip("Q")))
    except ValueError:
        return (1, str(qid))


def labels_for(country_qid, body_qids):
    bodies = " ".join("wd:%s" % q for q in sorted(body_qids, key=_qid_sort_key))
    return (LABELS_TEMPLATE.replace("__BODIES__", bodies)
            .replace("__COUNTRY__", "wd:%s" % country_qid))


def labels_url(country_qid, body_qids):
    q = labels_for(country_qid, body_qids)
    return SPARQL_ENDPOINT + "?" + urllib.parse.urlencode({"query": q, "format": "json"})


def _read_fixture_json(url):
    fp = fixture_path(url)
    try:
        return json.loads(fp.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise CountrySourcesError("cavab tapılmadı (fixture yoxdur: %s): %s" % (fp, url))
    except (OSError, ValueError) as e:
        raise CountrySourcesError("fixture oxunmadı (%s): %s" % (e, fp))


def _wdqs_wait():
    """Son WDQS sorğusundan azı WDQS_MIN_INTERVAL saniyə keçməsini təmin edir."""
    global _last_wdqs_at
    if _last_wdqs_at is not None:
        wait = WDQS_MIN_INTERVAL - (time.monotonic() - _last_wdqs_at)
        if wait > 0:
            time.sleep(wait)
    _last_wdqs_at = time.monotonic()


def fetch_url_json(url):
    """URL-dən JSON qaytarır: fixture mühiti, yoxsa WDQS (65s interval, maks. 3 cəhd)."""
    if fixtures_dir() is not None:
        return _read_fixture_json(url)
    last_error = None
    for attempt in range(WDQS_MAX_ATTEMPTS):
        _wdqs_wait()
        req = urllib.request.Request(
            url, headers={"User-Agent": USER_AGENT, "Accept": "application/sparql-results+json"})
        try:
            with urllib.request.urlopen(req, timeout=SPARQL_TIMEOUT) as resp:
                raw = resp.read()
            return json.loads(raw.decode("utf-8"))
        except urllib.error.HTTPError as e:
            last_error = "HTTP %s" % e.code
            retryable = e.code in (429, 500, 502, 503, 504)
            if not retryable:
                break
        except Exception as e:  # şəbəkə / timeout
            last_error = str(e)
    hint = ""
    if last_error and "429" in str(last_error):
        hint = " (WDQS sorğu limitinə düşdü; bir neçə dəqiqə sonra yenidən cəhd edin)"
    raise CountrySourcesError(
        "Wikidata sorğusu %d cəhddən sonra uğursuz (%s)%s: %s" % (WDQS_MAX_ATTEMPTS, last_error, hint, url))


def fetch_sparql(iso2):
    """Baş SPARQL sorğusunun cavabını (bindings siyahısı ilə dict) qaytarır."""
    return fetch_url_json(sparql_url(iso2))


def fetch_labels(country_qid, body_qids):
    return fetch_url_json(labels_url(country_qid, body_qids))


def qid_of(uri):
    return str(uri or "").rstrip("/").split("/")[-1]


def _value(binding, key):
    cell = binding.get(key) or {}
    return cell.get("value", "") if isinstance(cell, dict) else ""


def _clean(text):
    return re.sub(r"\s+", " ", str(text or "")).strip()


def _bindings(data):
    if not isinstance(data, dict):
        raise CountrySourcesError("Wikidata cavabı gözlənilməz formatdadır")
    return ((data.get("results") or {}).get("bindings")) or []


def parse_bindings(data, labels_data, iso2):
    """Baş + etiket sorğularının bindings-i -> (country_məlumatı, namizədlər)."""
    country_qid = ""
    bodies = {}
    for b in _bindings(data):
        cqid = qid_of(_value(b, "country"))
        if cqid and cqid.upper().startswith("Q") and not country_qid:
            country_qid = cqid
        body_qid = qid_of(_value(b, "body"))
        cls = qid_of(_value(b, "class"))
        role = CLASS_TO_ROLE.get(cls)
        if not body_qid or not role:
            continue
        rec = bodies.setdefault(body_qid, {
            "qid": body_qid, "websites": set(), "roles": set(), "direct_types": set(),
            "jurisdictions": set(), "labels": {}, "classes": set(),
        })
        if _value(b, "website"):
            rec["websites"].add(_value(b, "website").strip())
        rec["roles"].add(role)
        rec["classes"].add(cls)
        if _value(b, "t"):
            rec["direct_types"].add(qid_of(_value(b, "t")))
    if not country_qid:
        raise UnknownCountryError("ölkə kodu tanınmır: %s (ISO2, məs. AZ)" % iso2)
    country_labels, lang1, lang3 = set(), set(), set()
    for b in _bindings(labels_data) if labels_data else []:
        if _value(b, "countryLabelEn"):
            country_labels.add(_value(b, "countryLabelEn"))
        if _value(b, "langCode1"):
            lang1.add(_value(b, "langCode1").strip().lower())
        if _value(b, "langCode3"):
            lang3.add(_value(b, "langCode3").strip().lower())
        rec = bodies.get(qid_of(_value(b, "body")))
        if rec is None:
            continue
        if _value(b, "jurisdiction"):
            rec["jurisdictions"].add(qid_of(_value(b, "jurisdiction")))
        cell = b.get("label") or {}
        lang = str(cell.get("xml:lang", "")).strip().lower() if isinstance(cell, dict) else ""
        if _value(b, "label") and lang:
            rec["labels"].setdefault(lang, set()).add(_value(b, "label"))
    country = {
        "qid": country_qid,
        "label_en": sorted(country_labels)[0] if country_labels else "",
        "lang_codes": sorted(lang1 | lang3),
        "lang_codes_1": sorted(lang1),
        "lang_codes_3": sorted(lang3),
    }
    candidates = []
    for rec in bodies.values():
        if not rec["websites"]:
            continue
        website = sorted(rec["websites"], key=lambda u: (not u.lower().startswith("https://"), len(u), u))[0]
        label_en = sorted(rec["labels"].get("en", ()))[0] if rec["labels"].get("en") else ""
        label_loc, label_loc_lang = _pick_local_label(rec["labels"], country)
        for role in sorted(rec["roles"]):
            candidates.append({
                "role": role, "qid": rec["qid"], "url": website,
                "label_en": label_en, "label_local": label_loc, "label_local_lang": label_loc_lang,
                "direct_types": sorted(rec["direct_types"]),
                "classes": sorted(rec["classes"]),
                "jurisdictions": sorted(rec["jurisdictions"]),
                "country_qid": country_qid,
            })
    return country, candidates


def _pick_local_label(labels, country):
    if not labels:
        return "", ""
    for codes in (country["lang_codes_1"], country["lang_codes_3"]):
        for code in codes:
            if code in labels:
                return sorted(labels[code])[0], code
            for lang in sorted(labels):
                if lang.startswith(code + "-") or lang.startswith(code + "_"):
                    return sorted(labels[lang])[0], lang
    return "", ""


def main_body_qids(data):
    """Baş sorğu cavabından ölkə QID-i və qurum QID-lərini (etiket sorğusu üçün)."""
    country_qid, qids = "", set()
    for b in _bindings(data):
        cqid = qid_of(_value(b, "country"))
        if cqid and cqid.upper().startswith("Q") and not country_qid:
            country_qid = cqid
        body_qid = qid_of(_value(b, "body"))
        if body_qid and CLASS_TO_ROLE.get(qid_of(_value(b, "class"))):
            qids.add(body_qid)
    return country_qid, sorted(qids, key=_qid_sort_key)


def _role_roots(role):
    for r, classes, _az, _d, _t in ROLES:
        if r == role:
            return classes
    return ()


def _candidate_score(cand):
    jurisdictions = set(cand.get("jurisdictions") or [])
    if cand.get("country_qid") in jurisdictions:
        jurisdiction_rank = 0
    elif not jurisdictions:
        jurisdiction_rank = 1
    else:
        jurisdiction_rank = 2
    direct_rank = 0 if set(cand.get("direct_types") or []) & set(_role_roots(cand["role"])) else 1
    url = cand.get("url") or ""
    https_rank = 0 if url.lower().startswith("https://") else 1
    try:
        qid_num = int(str(cand.get("qid", "")).lstrip("Q") or 0)
    except ValueError:
        qid_num = 0
    # kiçik QID adətən köhnə və tanınmış qurumdur (Frankfurt birjası Q151139, klirinq evi Q1376458 deyil);
    # URL uzunluğu yalnız bərabərlikdə həlledicidir
    return (jurisdiction_rank, direct_rank, qid_num, https_rank, len(url), url)


def ranked_by_role(candidates):
    """Rol -> skor üzrə sıralanmış namizədlər (jurisdiction məlumatı olmadan da işləyir)."""
    out = {}
    for role, _c, _az, _d, _t in ROLES:
        rc = [c for c in candidates if c["role"] == role]
        rc.sort(key=_candidate_score)
        out[role] = rc
    return out


def top_candidate_qids(candidates, per_role=5):
    """Hər rolun ilk `per_role` namizədinin QID-ləri (etiket sorğusu bunlarla məhduddur)."""
    qids = set()
    for rc in ranked_by_role(candidates).values():
        for c in rc[:per_role]:
            qids.add(c["qid"])
    return sorted(qids, key=_qid_sort_key)


def pick_bodies(country, candidates):
    """Hər rol üçün ən yaxşı namizədi seçir; (seçilmişlər, tapılmayan rollar)."""
    picked = []
    missing = []
    for role, _classes, az_name, data_desc, tier in ROLES:
        role_cands = [c for c in candidates if c["role"] == role]
        # regional qurum (jurisdiction ölkə deyil, məs. Lagos ştatının qəzeti, Gombe ştatının vergi idarəsi)
        # milli 1-ci səviyyəli mənbə kimi göstərilməməlidir: belə namizədlər atılır, rol "tapılmadı" olur
        role_cands = [c for c in role_cands
                      if not c.get("jurisdictions") or country.get("qid") in set(c.get("jurisdictions") or [])]
        # bir qurum bir neçə rol tuta bilər; rol daxilində ən yaxşısı götürülür
        role_cands.sort(key=_candidate_score)
        if not role_cands:
            missing.append({"role": role, "label_az": az_name})
            continue
        best = dict(role_cands[0])
        best.update({"data": data_desc, "tier": tier, "role_az": az_name})
        picked.append(best)
    return picked, missing


def check_website(url):
    """Ana səhifəni bir HEAD (405/501/şəbəkə xətasında GET) ilə yoxlayır.

    Qaytarır: {"status": int|None, "final_url": str, "method": "HEAD"|"GET"|None, "error": str|None}
    """
    if fixtures_dir() is not None:
        fp = fixture_path(url)
        if fp is None or not fp.is_file():
            return {"status": None, "final_url": url, "method": None,
                    "error": "fixture tapılmadı: %s" % fp}
        try:
            raw = json.loads(fp.read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            return {"status": None, "final_url": url, "method": None,
                    "error": "fixture oxunmadı: %s" % e}
        if not isinstance(raw, dict):
            return {"status": None, "final_url": url, "method": None, "error": "fixture gözlənilməz formatdadır"}
        status = raw.get("status")
        return {
            "status": int(status) if isinstance(status, (int, float)) else None,
            "final_url": _clean(raw.get("final_url") or url),
            "method": raw.get("method"),
            "error": raw.get("error"),
        }
    last_error = None
    for method in ("HEAD", "GET"):
        req = urllib.request.Request(url, method=method, headers={
            "User-Agent": USER_AGENT, "Accept": "*/*"})
        try:
            with urllib.request.urlopen(req, timeout=HTTP_TIMEOUT) as resp:
                status = resp.status
                final_url = resp.geturl() or url
                try:
                    resp.read(1024)
                except Exception:
                    pass
            return {"status": status, "final_url": final_url, "method": method, "error": None}
        except urllib.error.HTTPError as e:
            last_error = "HTTP %s" % e.code
            if method == "HEAD" and e.code in (405, 501):
                continue
            return {"status": e.code, "final_url": e.geturl() or url, "method": method, "error": None}
        except Exception as e:
            last_error = str(e)
            if method == "HEAD":
                continue
            return {"status": None, "final_url": url, "method": method, "error": _clean(last_error)[:200]}
    return {"status": None, "final_url": url, "method": None, "error": _clean(last_error or "")[:200]}


def _status_text(body, date_iso, checked):
    base = "yoxlanılmayıb (Wikidata %s, %s" % (body["qid"], date_iso)
    if not checked:
        return base + ")"
    chk = body.get("check") or {}
    if chk.get("status") is not None:
        text = "%s; ana səhifə HTTP %s" % (base, chk["status"])
        final_url = chk.get("final_url") or ""
        if final_url and final_url != body.get("url"):
            text += " → %s" % final_url
        return text + ")"
    text = "%s; ana səhifə yoxlanılmadı" % base
    if chk.get("error"):
        text += " (%s)" % chk["error"]
    return text + ")"


def _cell(text):
    return _clean(text).replace("|", "/")


def _display_name(body):
    en = _clean(body.get("label_en"))
    loc = _clean(body.get("label_local"))
    if en and loc and en != loc:
        return "%s (%s)" % (en, loc)
    return en or loc or body.get("qid", "")


def render_markdown(result):
    iso2 = result["iso2"]
    country_label = result["country"].get("label_en") or iso2
    date_iso = result["generated"]
    lines = [
        "# %s (%s)" % (_cell(country_label), iso2),
        "",
        "Avtomatik qaralama: bu fayl `country_sources.py` ilə Wikidata-dan qurulub "
        "(%s). Agent istifadə etməzdən əvvəl hər qurumu yoxlamalı, rəsmi saytında "
        "data formatını (HTML/PDF/API) təsdiqləməli və statusu yeniləməlidir; "
        "\"tapılmadı\" rollarını əl ilə axtarmalıdır." % date_iso,
        "",
        "| Qurum | URL | Hansı data | Səviyyə | Status |",
        "|---|---|---|---|---|",
    ]
    for body in result["bodies"]:
        lines.append("| %s | %s | %s | %s | %s |" % (
            _cell(_display_name(body)), _cell(body.get("url", "")),
            _cell(body.get("data", "")), body.get("tier", ""),
            _cell(_status_text(body, date_iso, result.get("checked", False)))))
    lines.append("")
    if result["missing_roles"]:
        names = ", ".join(m["label_az"] for m in result["missing_roles"])
        lines.append("tapılmadı: %s" % names)
        lines.append("")
    return "\n".join(lines)


def build_result(iso2, check=False):
    data = fetch_sparql(iso2)
    country_qid, _all_qids = main_body_qids(data)
    if not country_qid:
        raise UnknownCountryError("ölkə kodu tanınmır: %s (ISO2, məs. AZ)" % iso2)
    # Öncə jurisdiction-siz skorla hər rolun ilk 5 namizədi seçilir; etiket/
    # jurisdiction sorğusu yalnız həmin QID-lərlə gedir (DE-də namizəd sayı
    # yüzlərlə ola bilər — hamısına sorğu URL-i 414 ilə rədd olunur).
    _raw_country, raw_candidates = parse_bindings(data, None, iso2)
    top_qids = top_candidate_qids(raw_candidates, per_role=8)
    labels_data = fetch_labels(country_qid, top_qids) if top_qids else None
    country, candidates = parse_bindings(data, labels_data, iso2)
    pool = [c for c in candidates if c["qid"] in set(top_qids)]
    picked, missing = pick_bodies(country, pool)
    if check:
        for body in picked:
            body["check"] = check_website(body["url"])
    else:
        for body in picked:
            body["check"] = None
    result = {
        "iso2": iso2,
        "country": {
            "qid": country["qid"],
            "label_en": country["label_en"],
            "official_language_codes": country["lang_codes"],
        },
        "generated": today().isoformat(),
        "checked": bool(check),
        "bodies": picked,
        "missing_roles": missing,
        "candidates": candidates,
    }
    return result


def main(argv=None):
    ap = argparse.ArgumentParser(description="Ölkə mənbə xəritəsinin qaralamasını Wikidata-dan qurur.")
    ap.add_argument("iso2", help="ISO2 ölkə kodu (məs. AZ)")
    ap.add_argument("--out", help="markdown faylına yaz (məs. research-data/sources/AZ.md)")
    ap.add_argument("--check", action="store_true", help="hər saytın ana səhifəsini yoxla (HEAD, fallback GET)")
    ap.add_argument("--json", action="store_true", help="strukturlaşdırılmış nəticəni JSON çap et")
    a = ap.parse_args(argv)
    iso2 = _clean(a.iso2).upper()
    if not re.fullmatch(r"[A-Z]{2}", iso2):
        print("XƏTA: ISO2 kodu tanınmır: %s (2 hərfli ISO2 olmalıdır, məs. AZ)" % a.iso2, file=sys.stderr)
        return 2
    try:
        result = build_result(iso2, check=a.check)
    except UnknownCountryError as e:
        print("XƏTA: %s" % e, file=sys.stderr)
        return 2
    except CountrySourcesError as e:
        print("XƏTA: %s" % e, file=sys.stderr)
        return 1
    markdown = render_markdown(result)
    if a.out:
        out_path = Path(a.out)
        if out_path.parent and str(out_path.parent) not in ("", "."):
            out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(markdown, encoding="utf-8")
    if a.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    elif a.out:
        print("Yazıldı: %s (%d qurum; tapılmadı: %s)" % (
            a.out, len(result["bodies"]),
            ", ".join(m["label_az"] for m in result["missing_roles"]) or "yoxdur"))
    else:
        print(markdown, end="" if markdown.endswith("\n") else "\n")
    roles_found = {b["role"] for b in result["bodies"]}
    return 0 if roles_found & {"statistics", "central_bank"} else 1


if __name__ == "__main__":
    sys.exit(main())
