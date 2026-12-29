#!/usr/bin/env python3
"""Statistika API-lərindən dəqiq xananı gətirir: eyni sorğunu yenidən işlədir, dəyəri qaytarır.

İstifadə:
  api_data.py imf --dataset IMF.RES/WEO --series AZE.NGDP_RPCH.A --period 2025
  api_data.py worldbank --indicator NY.GDP.MKTP.CD --country AZ --period 2023
  api_data.py oecd --dataset OECD.SDD.TPS,DSD_PRICES@DF_PRICES_ALL,1.0 --series DEU.M.N.CPI.PA._T.N.GY --period 2024-01
  api_data.py eurostat --dataset nama_10_gdp --country DE --period 2023 --filter unit=CP_MEUR --filter na_item=B1GQ
  api_data.py ecb --dataset EXR --series M.USD.EUR.SP00.A --period 2024-01 --country US
  api_data.py bis --dataset WS_CBPOL --series M.US --period 2024-01
  api_data.py sec --cik 0000320193 --taxonomy us-gaap --tag RevenueFromContractWithCustomerExcludingAssessedTax --unit USD --period 2023
  api_data.py gleif --lei HWUPKR0MPOU8FGXBT394 --field legalName

Çıxışda dəyər, kanonik URL və tapıntıya köçürüləcək hazır `data_query` JSON obyekti çap olunur.
Cavab verifier-in səhifə arxivi (research-data/pages/) vasitəsilə yüklənir, ona görə təkrar yoxlama
əlaqəsiz də işləyir; --live arxivdən oxumadan yenidən yükləyir. VERIFIED_RESEARCH_API_FIXTURES
təyin olunubsa, şəbəkə əvəzinə <qovluq>/<sha256(kanonik_url)[:24]>.json oxunur (testlər üçün).
Çıxış kodu: 0 tapıldı, 1 tapılmadı və ya şəbəkə xətası.

Provayderlər (hamısı eyni müqavilə: sorğu dict -> kanonik URL -> (url, dəyər, etiket)):
  imf       {dataset, series, period}                  SDMX 3.0
  worldbank {indicator, country, period}               API v2
  oecd      {dataset="<agency>,<dataflow>,<version>", series="<key>", period[, country]}
  eurostat  {dataset, country, period, filters={ölçü: kod}}  JSON-stat; geo ISO2-dir,
            istisna: Yunanıstan EL, Birləşmiş Krallıq UK (country sahəsi ISO2 qalır: GR/GB)
  ecb       {dataset="<flow>", series="<key>", period[, country]}
  bis       {dataset="<flow>", series="<key>", period, version="1.0"[, country]}
  sec       {cik, taxonomy="us-gaap", tag, period="2023"|"2023-Q2"[, unit][, form][, country="US"]}
            SEC EDGAR XBRL companyconcept; User-Agent: VERIFIED_RESEARCH_SEC_UA mühiti,
            standart "deepsearch-harness/1.0 (research tool; contact: admin@example.invalid)"
  gleif     CLI-YALNIZ baxış: api_data.py gleif --lei <LEI> --field <sahə>. data_query DEYİL:
            verify_report.py check_data_query yalnız ədədi dəyər + period + ölkə müqayisə edir,
            GLEIF mətn sahələri (legalName, jurisdiction, status, ...) ona görə keçə bilməz.
            Şəxsiyyət yoxlaması (hüquqi ad, yurisdiksiya, status) üçün CLI nəticəsini və URL-i işlət.
OECD/ECB/BIS-də ölkə adətən seriyanın özündədir (REF_AREA: DEU/DE/US...); seriyada
birmənalı ölkə kodu yoxdursa (məs. ECB EXR valyuta cütü), `country` sahəsini yazın.
"""
import argparse
import hashlib
import json
import os
import re
import sys
from datetime import date
from pathlib import Path
from urllib.parse import urlencode

# ISO2 <-> ISO3 (yalnız bu cədvəldəki kodlar tanınır; naməlum kod xəta ilə "əlavə et" deyir)
ISO2_TO_ISO3 = {
    "AZ": "AZE", "GE": "GEO", "KZ": "KAZ", "TR": "TUR", "US": "USA", "UZ": "UZB",
    "DE": "DEU", "RU": "RUS", "AM": "ARM", "IR": "IRN", "CN": "CHN", "GB": "GBR",
    "FR": "FRA", "AE": "ARE", "SA": "SAU", "QA": "QAT",
    "GR": "GRC", "IT": "ITA", "ES": "ESP", "PT": "PRT", "NL": "NLD", "PL": "POL",
    "SE": "SWE", "BE": "BEL", "AT": "AUT", "CH": "CHE", "NO": "NOR", "DK": "DNK",
    "FI": "FIN", "IE": "IRL", "CZ": "CZE", "HU": "HUN", "RO": "ROU", "BG": "BGR",
    "HR": "HRV", "SK": "SVK", "SI": "SVN", "LT": "LTU", "LV": "LVA", "EE": "EST",
    "CY": "CYP", "LU": "LUX", "MT": "MLT",
}
ISO3_TO_ISO2 = {v: k for k, v in ISO2_TO_ISO3.items()}

IMF_BASE = "https://api.imf.org/external/sdmx/3.0/data/dataflow"
WORLDBANK_BASE = "https://api.worldbank.org/v2/country"
OECD_BASE = "https://sdmx.oecd.org/public/rest/data"
EUROSTAT_BASE = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data"
ECB_BASE = "https://data-api.ecb.europa.eu/service/data"
BIS_BASE = "https://stats.bis.org/api/v2/data/dataflow/BIS"
SEC_BASE = "https://data.sec.gov/api/xbrl/companyconcept"
GLEIF_BASE = "https://api.gleif.org/api/v1/lei-records"
# SEC qaydası: User-Agent-də əlaqə olmalıdır; real şəxsi e-poçt koda yazılmır, mühitdən dəyişilir
SEC_DEFAULT_UA = "deepsearch-harness/1.0 (research tool; contact: admin@example.invalid)"


class ApiError(Exception):
    """Tapılmadı / şəbəkə / naməlum sahə xətası (mesajı Azərbaycan dilindədir)."""


def _s(x):
    return str(x if x is not None else "").strip()


def iso2_to_iso3(code):
    c = _s(code).upper()
    if c not in ISO2_TO_ISO3:
        raise ApiError("ölkə kodu tanınmır: %s (ISO2, məs. AZ). Cədvələ əlavə edin: scripts/api_data.py-də ISO2_TO_ISO3" % c)
    return ISO2_TO_ISO3[c]


def iso3_to_iso2(code):
    c = _s(code).upper()
    if c not in ISO3_TO_ISO2:
        raise ApiError("ölkə kodu tanınmır: %s (ISO3, məs. AZE). Cədvələ əlavə edin: scripts/api_data.py-də ISO3_TO_ISO2" % c)
    return ISO3_TO_ISO2[c]


def _country_to_iso2(code):
    """ISO2/ISO3 kodunu ISO2-yə çevirir; Eurostat-ın EL/UK kodları da tanınır (GR/GB)."""
    c = _s(code).upper()
    if c == "EL":
        return "GR"
    if c == "UK":
        return "GB"
    if len(c) == 2:
        iso2_to_iso3(c)   # cədvəldə yoxdursa xəta
        return c
    if len(c) == 3:
        return iso3_to_iso2(c)
    raise ApiError("ölkə kodu tanınmır: %s (ISO2 və ya ISO3 olmalıdır)" % c)


def eurostat_geo(country):
    """ISO2/ISO3 ölkəni Eurostat geo koduna çevirir: ISO2, istisna EL (Yunanıstan) və UK."""
    iso2 = _country_to_iso2(country)
    return {"GR": "EL", "GB": "UK"}.get(iso2, iso2)


def fixture_path(url):
    """VERIFIED_RESEARCH_API_FIXTURES qovluğundakı fixture faylı, və ya None (rejim söndürülüb)."""
    d = os.environ.get("VERIFIED_RESEARCH_API_FIXTURES", "").strip()
    if not d:
        return None
    return Path(d) / (hashlib.sha256(str(url).encode("utf-8")).hexdigest()[:24] + ".json")


def fetch_json(url, headers=None, live=False):
    """URL-dən JSON qaytarır: fixture mühiti, yoxsa verifier arxivindən (fetch_snap) şəbəkə."""
    fp = fixture_path(url)
    if fp is not None:
        try:
            return json.loads(fp.read_text(encoding="utf-8"))
        except FileNotFoundError:
            raise ApiError("cavab tapılmadı (fixture yoxdur: %s): %s" % (fp, url))
        except (OSError, ValueError) as e:
            raise ApiError("fixture oxunmadı (%s): %s" % (e, fp))
    here = str(Path(__file__).resolve().parent)
    if here not in sys.path:
        sys.path.insert(0, here)
    import verify_report as V
    if V.SNAP_DIR is None:
        V.SNAP_DIR = V.snap_dir_for(Path.cwd())
    if live:
        V.LIVE = True
    use_headers = headers is not None and V._accepts_kwarg(V.fetch_snap, "headers")
    status, text, note, raw = V.fetch_snap(url, headers=headers) if use_headers else V.fetch_snap(url)
    if status != 200 or note:
        raise ApiError("şəbəkə xətası (%s): %s" % (note or ("HTTP %s" % status), url))
    try:
        return json.loads(raw or text)
    except ValueError as e:
        raise ApiError("cavab JSON deyil (%s): %s" % (e, url))


# ---------- ortaq SDMX-JSON parser (IMF 3.0, OECD/ECB/BIS 1.0) ----------
def _sdmx_parts(data, provider="SDMX"):
    """Cavabdakı (series xəritəsi, dimensions) cütünü qaytarır; format fərqlərini yığır:
    IMF-də structures siyahısı, OECD/ECB/BIS-də tək structure; ECB-də dataSets kökdədir."""
    if not isinstance(data, dict):
        raise ApiError("%s cavabı gözlənilməz formatdadır (obyekt deyil)" % provider)
    root = data.get("data") if isinstance(data.get("data"), dict) else data
    try:
        series_map = root["dataSets"][0]["series"]
    except (KeyError, IndexError, TypeError, AttributeError):
        raise ApiError("%s cavabı gözlənilməz formatdadır (dataSets/structures yoxdur)" % provider)
    structure = root.get("structure")
    if structure is None:
        structures = root.get("structures") or []
        structure = structures[0] if structures else None
    if not isinstance(series_map, dict) or not isinstance(structure, dict):
        raise ApiError("%s cavabı gözlənilməz formatdadır (dataSets/structures yoxdur)" % provider)
    return series_map, (structure.get("dimensions") or {})


def _dim_codes(dim):
    codes = []
    for v in (dim or {}).get("values") or []:
        if isinstance(v, dict):
            codes.append(str(v.get("id") or v.get("value") or v.get("name") or ""))
        else:
            codes.append(str(v))
    return codes


def _time_codes(obs_dims):
    chosen = None
    for d in obs_dims or []:
        if _s(d.get("role")).lower() == "time" or _s(d.get("id")).upper() in ("TIME_PERIOD", "TIME"):
            chosen = d
            break
    if chosen is None and obs_dims:
        chosen = obs_dims[0]
    return _dim_codes(chosen) if chosen else []


def parse_sdmx_json(data, series, period, provider="SDMX"):
    """SDMX-JSON -> (value_as_float, label_text). Vaxt indeksi observation ölçüsündəki
    dəyərlərə görə tapılır; seriya açarı indekslərdədir: hər ölçü üzrə istənən hissə
    (boş hissə = istənilən dəyər) ilə uyğun gələn sətir seçilir."""
    period = _s(period)
    series_map, dims = _sdmx_parts(data, provider)
    times = _time_codes(dims.get("observation") or [])
    ser_dims = dims.get("series") or []
    ser_codes = [_dim_codes(d) for d in ser_dims]
    parts = _s(series).upper().split(".") if _s(series) else []
    # Joker açar (boş hissə, "+", "*") bir neçə seriyanı qaytarır: ilk seriyanı götürmək başqa ölkənin/valyutanın
    # rəqəmini təsdiq edə bilərdi. Tapıntı tək, dəqiq seriyaya istinad etməlidir.
    if parts and any(p in ("", "*") or "+" in p for p in parts):
        raise ApiError("seriya açarı birmənalı deyil (joker hissə): %s; hər ölçü üçün dəqiq kod yazın" % series)
    entries = []
    matched_by_dims = bool(ser_dims and parts and len(ser_dims) == len(parts))
    if matched_by_dims:
        for key, val in series_map.items():
            idxs = str(key).split(":")
            if len(idxs) != len(parts):
                continue
            ok = True
            for pos, ix in enumerate(idxs):
                if parts[pos] in ("", "+", "*"):
                    continue
                try:
                    got = ser_codes[pos][int(ix)]
                except (ValueError, IndexError, TypeError):
                    ok = False
                    break
                if got.upper() != parts[pos]:
                    ok = False
                    break
            if ok and isinstance(val, dict):
                entries.append(val)
    if not entries and not matched_by_dims and len(series_map) == 1:
        key, val = next(iter(series_map.items()))
        if isinstance(val, dict):
            # Açar hissələrinin sayı ölçü sayından fərqlidir: heç olmasa hər hissə seriyanın kodları arasında olmalıdır
            # (əks halda FRA.B1GQ.X sorğusu DEU seriyasını qaytara bilərdi).
            codes = set()
            for pos, ix in enumerate(str(key).split(":")):
                try:
                    codes.add(ser_codes[pos][int(ix)].upper())
                except (ValueError, IndexError, TypeError):
                    pass
            missing = [p for p in parts if p and codes and p not in codes]
            if missing:
                raise ApiError("seriya açarı cavabdakı seriyaya uyğun deyil: %s (tapılmayan kod: %s)"
                               % (series, ", ".join(missing)))
            entries = [val]
    if len(entries) > 1:
        raise ApiError("seriya açarı %d seriyaya uyğun gəlir: %s; dəqiq açar yazın" % (len(entries), series))
    for entry in entries:
        observations = entry.get("observations") or {}
        if not isinstance(observations, dict):
            continue
        for ix, vals in observations.items():
            try:
                t = times[int(ix)]
            except (ValueError, IndexError, TypeError):
                continue
            if t.strip() != period:
                continue
            if not vals:
                continue
            raw = vals[0]
            if raw in (None, ""):
                continue
            try:
                value = float(raw)
            except (TypeError, ValueError):
                continue
            return value, "%s, %s: %s" % (series, period, raw)
    if not entries:
        raise ApiError("seriya tapılmadı: %s" % series)
    raise ApiError("dövr tapılmadı: %s (seriya %s)" % (period, series))


# ---------- IMF (SDMX 3.0) ----------
def imf_url(dataset, series):
    return ("%s/%s/+/%s?dimensionAtObservation=TIME_PERIOD&attributes=dsd&measures=all"
            % (IMF_BASE, _s(dataset), _s(series).upper()))


def parse_imf_response(data, series, period):
    """SDMX JSON -> (value_as_float, label_text). Vaxt indeksi structures-dəki observation dəyərlərinə görə tapılır."""
    return parse_sdmx_json(data, series, period, provider="IMF")


def fetch_imf(dataset, series, period, live=False):
    """(canonical_url, value_as_float, label_text) qaytarır."""
    url = imf_url(dataset, series)
    if not _s(dataset) or not _s(series) or not _s(period):
        raise ApiError("dataset, series və period lazımdır")
    data = fetch_json(url, headers={"Accept": "application/json"}, live=live)
    value, label = parse_imf_response(data, series, period)
    return url, value, label


# ---------- Dünya Bankı (API v2) ----------
def worldbank_url(country, indicator, period):
    return ("%s/%s/indicator/%s?format=json&date=%s"
            % (WORLDBANK_BASE, _s(country).upper(), _s(indicator).upper(), _s(period)))


def parse_worldbank_response(data, indicator, period):
    """WB JSON ([meta, [qeydlər]]) -> (value_as_float, label_text)."""
    period = _s(period)
    records = data[1] if isinstance(data, list) and len(data) > 1 else None
    if not isinstance(records, list) or not records:
        raise ApiError("dövr tapılmadı: %s (göstərici %s)" % (period, indicator))
    for rec in records:
        if not isinstance(rec, dict) or _s(rec.get("date")) != period:
            continue
        ind = rec.get("indicator") or {}
        if isinstance(ind, dict) and ind.get("id") and _s(ind.get("id")).upper() != _s(indicator).upper():
            continue
        raw = rec.get("value")
        if raw in (None, ""):
            continue
        try:
            value = float(raw)
        except (TypeError, ValueError):
            continue
        label = _s(ind.get("value")) if isinstance(ind, dict) else ""
        return value, "%s (%s), %s: %s" % (indicator, label or indicator, period, raw)
    raise ApiError("dövr tapılmadı: %s (göstərici %s)" % (period, indicator))


def fetch_worldbank(indicator, country, period, live=False):
    """(canonical_url, value_as_float, label_text) qaytarır."""
    url = worldbank_url(country, indicator, period)
    if not _s(indicator) or not _s(country) or not _s(period):
        raise ApiError("indicator, country və period lazımdır")
    data = fetch_json(url, headers={"Accept": "application/json"}, live=live)
    value, label = parse_worldbank_response(data, indicator, period)
    return url, value, label


# ---------- OECD (SDMX 2.1 REST, SDMX-JSON 1.0) ----------
def oecd_url(dataset, series, period):
    return ("%s/%s/%s?startPeriod=%s&endPeriod=%s"
            % (OECD_BASE, _s(dataset), _s(series).upper(), _s(period), _s(period)))


def parse_oecd_response(data, series, period):
    return parse_sdmx_json(data, series, period, provider="OECD")


def fetch_oecd(dataset, series, period, live=False):
    """(canonical_url, value_as_float, label_text) qaytarır."""
    if not _s(dataset) or not _s(series) or not _s(period):
        raise ApiError("dataset, series və period lazımdır")
    url = oecd_url(dataset, series, period)
    data = fetch_json(url, headers={"Accept": "application/vnd.sdmx.data+json;version=1.0"}, live=live)
    value, label = parse_oecd_response(data, series, period)
    return url, value, label


# ---------- ECB (SDMX, ?format=jsondata) ----------
def ecb_url(dataset, series, period):
    return ("%s/%s/%s?format=jsondata&startPeriod=%s&endPeriod=%s"
            % (ECB_BASE, _s(dataset), _s(series).upper(), _s(period), _s(period)))


def parse_ecb_response(data, series, period):
    return parse_sdmx_json(data, series, period, provider="ECB")


def fetch_ecb(dataset, series, period, live=False):
    """(canonical_url, value_as_float, label_text) qaytarır."""
    if not _s(dataset) or not _s(series) or not _s(period):
        raise ApiError("dataset, series və period lazımdır")
    url = ecb_url(dataset, series, period)
    # ECB version=2.0/1.0 Accept-ni 406 ilə rədd edir; versiyasız mimetype işləyir (2026-12-20)
    data = fetch_json(url, headers={"Accept": "application/vnd.sdmx.data+json"}, live=live)
    value, label = parse_ecb_response(data, series, period)
    return url, value, label


# ---------- BIS (SDMX 2.1 API v2) ----------
def _bis_flow_version(dataset, version="1.0"):
    """'WS_CBPOL' və ya 'WS_CBPOL/1.0' -> (flow, version)."""
    flow = _s(dataset)
    ver = _s(version) or "1.0"
    if "/" in flow:
        flow, _, rest = flow.partition("/")
        if rest:
            ver = rest
    return flow, ver


def bis_url(dataset, series, period, version="1.0"):
    flow, ver = _bis_flow_version(dataset, version)
    # BIS v2 ?format=jsondata interpolasiya edir (406); işləyən format sdmx-json-dır (2026-12-20)
    return ("%s/%s/%s/%s?format=sdmx-json&startPeriod=%s&endPeriod=%s"
            % (BIS_BASE, flow, ver, _s(series).upper(), _s(period), _s(period)))


def parse_bis_response(data, series, period):
    return parse_sdmx_json(data, series, period, provider="BIS")


def fetch_bis(dataset, series, period, live=False, version="1.0"):
    """(canonical_url, value_as_float, label_text) qaytarır."""
    if not _s(dataset) or not _s(series) or not _s(period):
        raise ApiError("dataset, series və period lazımdır")
    url = bis_url(dataset, series, period, version=version)
    data = fetch_json(url, headers={"Accept": "application/vnd.sdmx.data+json"}, live=live)
    value, label = parse_bis_response(data, series, period)
    return url, value, label


# ---------- Eurostat (JSON-stat 2.0) ----------
def eurostat_url(dataset, country, period, filters=None):
    params = [("geo", eurostat_geo(country))]
    for dim in sorted(filters or {}):
        if _s(dim).lower() in ("geo", "time"):
            continue
        params.append((_s(dim).lower(), _s((filters or {})[dim])))
    params.append(("time", _s(period)))
    return "%s/%s?%s" % (EUROSTAT_BASE, _s(dataset), urlencode(params))


def _jsonstat_index(dim_obj, dim):
    cat = (dim_obj or {}).get("category") or {}
    idx = cat.get("index")
    if isinstance(idx, dict):
        return {str(k): int(v) for k, v in idx.items()}
    if isinstance(idx, list):
        return {str(code): i for i, code in enumerate(idx)}
    raise ApiError("Eurostat cavabı gözlənilməz formatdadır (ölçü %s-də category.index yoxdur)" % dim)


def parse_eurostat_response(data, dataset, country, period, filters=None):
    """JSON-stat 2.0 -> (value_as_float, label_text). Xana indeksi: son ölçü ən sürətli
    dəyişir (row-major). `value` seyrek dict {"0": ...} və ya sıx siyahı ola bilər."""
    period = _s(period)
    filters = {_s(k).lower(): _s(v) for k, v in (filters or {}).items() if _s(v)}
    if not isinstance(data, dict) or not all(k in data for k in ("id", "size", "dimension", "value")):
        raise ApiError("Eurostat cavabı gözlənilməz formatdadır (JSON-stat id/size/dimension/value yoxdur)")
    dims, sizes = data["id"], data["size"]
    if not isinstance(dims, list) or not isinstance(sizes, list) or len(dims) != len(sizes):
        raise ApiError("Eurostat cavabı gözlənilməz formatdadır (id/size uyğun deyil)")
    selection = {"geo": eurostat_geo(country), "time": period}
    known = {str(d).lower() for d in dims}
    for dim, code in filters.items():
        if dim not in ("geo", "time"):
            if dim not in known:
                raise ApiError("ölçü datasetdə yoxdur: %s (dataset %s; mövcud ölçülər: %s)"
                               % (dim, dataset, ", ".join(str(d) for d in dims)))
            selection[dim] = code
    indexes = {}
    for dim, size in zip(dims, sizes):
        idxmap = _jsonstat_index((data["dimension"] or {}).get(dim), dim)
        if dim in selection:
            code = selection[dim]
            if code not in idxmap and code.upper() in idxmap:
                code = code.upper()
            if code not in idxmap:
                if dim == "geo":
                    raise ApiError("ölkə (geo) tapılmadı: %s (dataset %s)" % (selection[dim], dataset))
                if dim == "time":
                    raise ApiError("dövr tapılmadı: %s (dataset %s)" % (period, dataset))
                raise ApiError("ölçü dəyəri tapılmadı: %s=%s (dataset %s)" % (dim, selection[dim], dataset))
            indexes[dim] = idxmap[code]
        elif int(size) != 1:
            raise ApiError("ölçü seçilməyib: %s (dataset %s; filters-ə əlavə edin)" % (dim, dataset))
        else:
            indexes[dim] = 0
    flat = 0
    for pos, dim in enumerate(dims):
        stride = 1
        for s in sizes[pos + 1:]:
            stride *= int(s)
        flat += indexes[dim] * stride
    value = data["value"]
    if isinstance(value, dict):
        raw = value.get(str(flat))
    elif isinstance(value, list):
        raw = value[flat] if flat < len(value) else None
    else:
        raw = value
    if raw in (None, ""):
        raise ApiError("dövr tapılmadı: %s (dataset %s, xana boşdur)" % (period, dataset))
    try:
        result = float(raw)
    except (TypeError, ValueError):
        raise ApiError("dövr tapılmadı: %s (dataset %s, dəyər ədəd deyil: %r)" % (period, dataset, raw))
    extra = " ".join("%s=%s" % (d, selection[d]) for d in sorted(selection) if d not in ("geo", "time"))
    label = "%s geo=%s%s, %s: %s" % (dataset, selection["geo"], (" " + extra) if extra else "", period, raw)
    return result, label


def fetch_eurostat(dataset, country, period, filters=None, live=False):
    """(canonical_url, value_as_float, label_text) qaytarır."""
    if not _s(dataset) or not _s(country) or not _s(period):
        raise ApiError("dataset, country və period lazımdır")
    url = eurostat_url(dataset, country, period, filters)
    data = fetch_json(url, headers={"Accept": "application/json"}, live=live)
    value, label = parse_eurostat_response(data, dataset, country, period, filters)
    return url, value, label


# ---------- SEC EDGAR XBRL companyconcept ----------
def sec_user_agent():
    """SEC-in tələb etdiyi əlaqəli User-Agent: VERIFIED_RESEARCH_SEC_UA, yoxsa standart."""
    return _s(os.environ.get("VERIFIED_RESEARCH_SEC_UA")) or SEC_DEFAULT_UA


def _sec_cik(value):
    """CIK-i 10 rəqəmli kanonik formaya gətirir ('CIK0000320193'/'320193' -> '0000320193')."""
    c = _s(value).upper()
    if c.startswith("CIK"):
        c = c[3:]
    c = c.replace("-", "").strip()
    if not c.isdigit() or not (1 <= len(c) <= 10):
        raise ApiError("cik rəqəmlərdən ibarət olmalıdır (məs. 0000320193): %r" % value)
    return c.zfill(10)


def _sec_name(value, what):
    v = _s(value)
    if not v or "/" in v or any(ch.isspace() for ch in v):
        raise ApiError("%s boşluqsuz, tək hissə olmalıdır: %r" % (what, value))
    return v


def _sec_period(period):
    """'2023' -> ('2023', 2023, 'FY'); '2023-Q2'/'2023Q2' -> ('2023-Q2', 2023, 'Q2')."""
    p = _s(period).upper().replace("_", "-")
    if re.fullmatch(r"(?:FY)?\d{4}", p):
        return "%04d" % int(p[-4:]), int(p[-4:]), "FY"
    m = re.fullmatch(r"(\d{4})-?Q([1-4])", p)
    if m:
        return "%s-Q%s" % (m.group(1), m.group(2)), int(m.group(1)), "Q" + m.group(2)
    raise ApiError("period belə yazılır: '2023' (maliyyə ili) və ya '2023-Q2': %r" % period)


def _sec_default_form(fp):
    return "10-K" if fp == "FY" else "10-Q"


def _sec_forms(form, fp):
    """Form filtrinin çoxluğu: standart 10-K/10-Q düzəlişləri (10-K/A, 10-Q/A) də daxildir."""
    f = _s(form).upper() or _sec_default_form(fp)
    if f in ("10-K", "10-Q"):
        return f, {f, f + "/A"}
    return f, {f}


def sec_url(cik, taxonomy, tag):
    return "%s/CIK%s/%s/%s.json" % (SEC_BASE, _sec_cik(cik),
                                    _sec_name(taxonomy or "us-gaap", "taxonomy"),
                                    _sec_name(tag, "tag"))


def _sec_date(value):
    try:
        y, m, d = _s(value).split("-")
        return date(int(y), int(m), int(d))
    except Exception:
        return None


def _sec_span_ok(fact, fp):
    """Faktın öz dövrü (start..end) tələb olunan dövrü əhatə edir: FY ~ 1 il, rüb ~ 3 ay.
    EDGAR 10-Q-da illikdən əvvəlki dövr (YTD) faktını da eyni fy/fp ilə verir; müddət
    onu rüblük faktdan ayırır. Instant faktlarda (start yoxdur) müddət yoxlanmır."""
    start, end = _sec_date(fact.get("start")), _sec_date(fact.get("end"))
    if start is None or end is None:
        return True
    days = (end - start).days
    if fp == "FY":
        return 300 <= days <= 440
    return 55 <= days <= 125


def parse_sec_response(data, period, unit="", form="", cik=None, taxonomy=None, tag=None):
    """EDGAR companyconcept JSON -> (value_as_float, label_text); tək fakt seçilir.

    Filtrlər: vahid -> forma (standart: FY üçün 10-K, rüb üçün 10-Q; /A düzəlişləri daxil)
    -> fy/fp -> faktın özünün end tarixi fy ilə razılaşmalı AYNI fy-nin müqayisə sütunundakı
    əvvəlki il faktları end ilinə görə rədd edilir) -> start..end müddəti (FY ~ il, rüb ~ 3 ay;
    YTD faktı rədd edilir). Qalan faktlar eyni dəyəri verərsə ən təzə `filed` seçilir;
    müxtəlif dəyərlər qalarsa birmənalıq xətası qaldırılır."""
    canon_period, fy, fp = _sec_period(period)
    resolved_form, forms = _sec_forms(form, fp)
    want_unit = _s(unit)
    if not isinstance(data, dict) or not isinstance(data.get("units"), dict) or not data["units"]:
        raise ApiError("SEC cavabı gözlənilməz formatdadır (units yoxdur)")
    if cik is not None:
        try:
            got_cik = int(data.get("cik") or 0)
        except (TypeError, ValueError):
            got_cik = None
        if got_cik != int(_sec_cik(cik)):
            raise ApiError("SEC cavabı başqa şirkətindir: cik %s, sorğu CIK%s" % (got_cik, _sec_cik(cik)))
    if taxonomy is not None and _s(data.get("taxonomy")) and _s(data.get("taxonomy")) != _s(taxonomy):
        raise ApiError("SEC cavabı başqa taksonomiyadandır: %s, sorğu %s" % (data.get("taxonomy"), taxonomy))
    if tag is not None and _s(data.get("tag")) and _s(data.get("tag")) != _s(tag):
        raise ApiError("SEC cavabı başqa teqindir: %s, sorğu %s" % (data.get("tag"), tag))
    units = data["units"]
    if want_unit:
        if want_unit not in units:
            raise ApiError("vahid tapılmadı: %s (mövcud vahidlər: %s)" % (want_unit, ", ".join(sorted(units))))
        unit_names = [want_unit]
    else:
        unit_names = sorted(units)
    pool = []
    for uname in unit_names:
        for fact in units.get(uname) or []:
            if isinstance(fact, dict):
                pool.append((uname, fact))
    def base_ok(fact):
        try:
            fact_fy = int(fact.get("fy"))
        except (TypeError, ValueError):
            return False
        return (fact_fy == fy and _s(fact.get("fp")).upper() == fp
                and _s(fact.get("form")).upper() in forms
                and _sec_span_ok(fact, fp))
    # EDGAR-ın `fy` sahəsi faktın yox, TƏQDİMATIN maliyyə ilidir: fy=2023 10-K-sı müqayisə sütununda əvvəlki
    # illərin faktlarını da daşıyır. Cari dövr hər təqdimatda (accn) ən son `end` tarixli faktdır. Yanvar–martda
    # bitən maliyyə ilində (Home Depot "fiscal 2023" = 2024-01-28) end ili fy+1 ola bilər; sərt "end ili == fy"
    # qaydası burada əvvəlki ilin müqayisə rəqəmini seçirdi (müstəqil rəy, canlı: HD NetIncomeLoss 2023).
    base = [(u, f) for u, f in pool if base_ok(f)]
    latest = {}
    for u, f in base:
        key = (_s(f.get("accn")), u)
        latest[key] = max(latest.get(key, ""), _s(f.get("end")))
    chosen = []
    for u, f in base:
        end = _s(f.get("end"))
        if end != latest[(_s(f.get("accn")), u)]:
            continue
        try:
            ey, em = int(end[:4]), int(end[5:7])
        except ValueError:
            continue
        if ey == fy or (ey == fy + 1 and em <= 3):
            chosen.append((u, f))
    if not chosen:
        raise ApiError("dövr tapılmadı: %s (fy=%d, fp=%s, form=%s, vahid=%s; faktın end tarixi və ya müddəti "
                       "dövrə uyğun deyil)" % (canon_period, fy, fp, resolved_form, want_unit or "*"))
    values = {}
    for uname, fact in chosen:
        try:
            v = float(fact.get("val"))
        except (TypeError, ValueError):
            continue
        values.setdefault(v, []).append((uname, fact))
    if not values:
        raise ApiError("dövr tapılmadı: %s (dəyər ədəd deyil)" % canon_period)
    if len(values) > 1:
        listing = ", ".join("%s (%s, %s..%s, filed %s)" % (v, u, f.get("start"), f.get("end"), f.get("filed"))
                            for v in sorted(values) for u, f in values[v][:1])
        raise ApiError("fakt birmənalı deyil: %s üçün %d müxtəlif dəyər qaldı: %s; vahidi/formu dəqiqləşdirin"
                       % (canon_period, len(values), listing))
    value = next(iter(values))
    # eyni dəyərin təkrarları: ən təzə təqdimat (filed, sonra accession)
    uname, fact = max(values[value], key=lambda uf: (_s(uf[1].get("filed")), _s(uf[1].get("accn"))))
    label = "%s (%s), CIK%s, %s, %s (form %s, fy %s fp %s, %s..%s, filed %s): %s" % (
        _s(tag) or _s(data.get("tag")), _s(taxonomy) or _s(data.get("taxonomy")) or "us-gaap",
        _sec_cik(cik) if cik is not None else str(data.get("cik") or "").zfill(10),
        uname, canon_period, _s(fact.get("form")), fy, fp,
        fact.get("start") or fact.get("end"), fact.get("end"), fact.get("filed"), fact.get("val"))
    return value, label


def fetch_sec(cik, taxonomy, tag, unit, period, form="", live=False):
    """(canonical_url, value_as_float, label_text) qaytarır."""
    cik10 = _sec_cik(cik)
    tax = _sec_name(taxonomy or "us-gaap", "taxonomy")
    tg = _sec_name(tag, "tag")
    if not _s(period):
        raise ApiError("period lazımdır (məs. 2023 və ya 2023-Q2)")
    url = sec_url(cik10, tax, tg)
    data = fetch_json(url, headers={"User-Agent": sec_user_agent(), "Accept": "application/json"}, live=live)
    value, label = parse_sec_response(data, period, unit=unit, form=form, cik=cik10, taxonomy=tax, tag=tg)
    return url, value, label


# ---------- GLEIF (LEI reyestri) — CLI-yalnız, data_query deyil ----------
# verify_report.py-nin check_data_query-si ədədi dəyər tələb edir (api_value_matches Decimal istəyir),
# üstəlik period və ölkə müqayisəsi aparır; GLEIF sahələri mətn olduğundan bu adapter data_query
# kimi keçə bilməz və saxta vəd yaratmamaq üçün normalize_query-də qərəzsiz rədd edilir.
# Şəxsiyyət yoxlaması üçün CLI: api_data.py gleif --lei <LEI> --field <sahə>
GLEIF_FIELDS = {
    "legalName": ("entity", "legalName"),
    "jurisdiction": ("entity", "jurisdiction"),
    "status": ("entity", "status"),
    "headquartersAddress.country": ("entity", "headquartersAddress", "country"),
    "registration.initialRegistrationDate": ("registration", "initialRegistrationDate"),
    "lei": ("lei",),
    "registration.status": ("registration", "status"),
    "legalAddress.country": ("entity", "legalAddress", "country"),
}


def gleif_url(lei):
    code = _s(lei).upper()
    if not re.fullmatch(r"[A-Z0-9]{20}", code):
        raise ApiError("LEI 20 simvollu hərf-rəqəm kodu olmalıdır: %r" % lei)
    return "%s/%s" % (GLEIF_BASE, code)


def parse_gleif_response(data, field="legalName", lei=""):
    """GLEIF lei-record JSON -> (text_value, label_text)."""
    f = _s(field) or "legalName"
    if f not in GLEIF_FIELDS:
        raise ApiError("sahə tanınmır: %s (mümkün sahələr: %s)" % (field, ", ".join(sorted(GLEIF_FIELDS))))
    rec = data.get("data") if isinstance(data, dict) else None
    if isinstance(rec, list):
        rec = rec[0] if rec else None
    attrs = (rec or {}).get("attributes") if isinstance(rec, dict) else None
    if not isinstance(attrs, dict):   # cavabın özü attributes ola bilər (sınaq/sadə forma)
        attrs = data if isinstance(data, dict) and ("entity" in data or "registration" in data) else None
    if not isinstance(attrs, dict):
        raise ApiError("GLEIF cavabı gözlənilməz formatdadır (data.attributes yoxdur)")
    cur = attrs
    for part in GLEIF_FIELDS[f]:
        if not isinstance(cur, dict) or part not in cur:
            raise ApiError("sahə tapılmadı: %s (qaydada %s yoxdur)" % (f, part))
        cur = cur[part]
    if isinstance(cur, dict):   # legalName {"name": ..., "language": ...} ola bilər
        cur = cur.get("name") or cur.get("value") or ""
    text = _s(cur)
    if not text:
        raise ApiError("sahə boşdur: %s" % f)
    code = _s(lei) or _s(attrs.get("lei"))
    return text, "GLEIF %s, %s: %s" % (code, f, text)


def fetch_gleif(lei, field="legalName", live=False):
    """(canonical_url, text_value, label_text) qaytarır — dəyər MƏTNDİR, ədəd deyil (CLI-yalnız)."""
    url = gleif_url(lei)
    data = fetch_json(url, headers={"Accept": "application/json"}, live=live)
    value, label = parse_gleif_response(data, field, lei=_s(lei).upper())
    return url, value, label


# ---------- ümumi sorğu ----------
def _pick(query, *names):
    for n in names:
        v = _s(query.get(n))
        if v:
            return v
    return ""


def _infer_country_candidates(series):
    """Seriya hissələrində tanınan ölkə kodlarını (ISO3 və ya ISO2) ardıcıllıqla yığır."""
    out = []
    for token in _s(series).upper().split("."):
        t = token.strip()
        cand = None
        if t == "EL":
            cand = "GR"
        elif t == "UK":
            cand = "GB"
        elif len(t) == 3 and t in ISO3_TO_ISO2:
            cand = ISO3_TO_ISO2[t]
        elif len(t) == 2 and t in ISO2_TO_ISO3:
            cand = t
        if cand and cand not in out:
            out.append(cand)
    return out


def _check_country_matches_series(provider, series, country_iso2):
    candidates = _infer_country_candidates(series)
    if candidates and country_iso2 not in candidates:
        raise ApiError("country seriya ilə uyğun deyil: country=%s, seriyadakı ölkə %s (%s sorğusu)"
                       % (country_iso2, "/".join(candidates), provider))
    return candidates


def _normalize_filters(query):
    filters = {}
    src = query.get("filters")
    if isinstance(src, dict):
        for k, v in src.items():
            if _s(k).lower() not in ("geo", "time") and _s(v):
                filters[_s(k).lower()] = _s(v)
    known = {"provider", "dataset", "flow", "dataflow", "series", "key", "period",
             "country", "geo", "indicator", "version", "filters"}
    for k, v in query.items():   # düz (flat) ölçü sahələri də filters kimi qəbul olunur
        if k not in known and isinstance(v, (str, int, float)) and _s(v):
            filters[_s(k).lower()] = _s(v)
    return filters


def normalize_query(query):
    """data_query obyektini kanonik sahələrlə qaytarır; sahə çatmırsa ApiError."""
    if not isinstance(query, dict):
        raise ApiError("data_query obyekt olmalıdır ({\"provider\": ...})")
    provider = _s(query.get("provider")).lower()
    if provider == "imf":
        q = {"provider": "imf", "dataset": _s(query.get("dataset")),
             "series": _s(query.get("series")).upper(), "period": _s(query.get("period"))}
        missing = [k for k in ("dataset", "series", "period") if not q[k]]
    elif provider == "worldbank":
        q = {"provider": "worldbank", "indicator": _s(query.get("indicator")).upper(),
             "country": _s(query.get("country")).upper(), "period": _s(query.get("period"))}
        missing = [k for k in ("indicator", "country", "period") if not q[k]]
    elif provider in ("oecd", "ecb", "bis"):
        dataset = _pick(query, "dataset", "flow", "dataflow")
        series = _pick(query, "series", "key").upper()
        q = {"provider": provider, "dataset": dataset, "series": series,
             "period": _s(query.get("period"))}
        if provider == "bis":
            flow, ver = _bis_flow_version(dataset, _pick(query, "version") or "1.0")
            q["dataset"], q["version"] = flow, ver
        missing = [k for k in ("dataset", "series", "period") if not q[k]]
        if not missing:
            country_raw = _pick(query, "country", "geo")
            if country_raw:
                iso2 = _country_to_iso2(country_raw)   # naməlum kod = ApiError ("əlavə edin" cədvəl xətası ilə)
                _check_country_matches_series(provider, series, iso2)
                q["country"] = iso2
    elif provider == "eurostat":
        src = query.get("filters") if isinstance(query.get("filters"), dict) else {}
        country_raw = _pick(query, "country", "geo") or _s(src.get("geo"))
        q = {"provider": "eurostat", "dataset": _s(query.get("dataset")),
             "country": _country_to_iso2(country_raw) if country_raw else "",
             "period": _s(query.get("period")), "filters": _normalize_filters(query)}
        missing = [k for k in ("dataset", "country", "period") if not q[k]]
    elif provider == "sec":
        canon_period, fy, fp = _sec_period(query.get("period"))
        resolved_form, _forms = _sec_forms(query.get("form"), fp)
        q = {"provider": "sec", "cik": _sec_cik(query.get("cik")),
             "taxonomy": _sec_name(query.get("taxonomy") or "us-gaap", "taxonomy"),
             "tag": _sec_name(query.get("tag"), "tag"),
             "period": canon_period, "form": resolved_form}
        unit = _s(query.get("unit"))
        if unit:
            q["unit"] = unit
        country_raw = _pick(query, "country", "geo")
        if country_raw:
            iso2 = _country_to_iso2(country_raw)
            if iso2 != "US":
                raise ApiError("SEC EDGAR yalnız ABŞ şirkətlərindir: country=%s yazıla bilməz (US olmalıdır)" % iso2)
            q["country"] = "US"
        missing = [k for k in ("cik", "tag") if not q[k]]   # period xətası _sec_period-da qalxır
    elif provider == "gleif":
        raise ApiError("gleif provayderi data_query kimi dəstəklənmir: verify_report yalnız ədədi dəyər, "
                       "period və ölkə müqayisə edir, GLEIF sahələri isə mətnədirdir (legalName, jurisdiction, status). "
                       "GLEIF yalnız CLI baxışıdır: api_data.py gleif --lei <LEI> --field legalName")
    else:
        raise ApiError("provider tanınmır: %r (imf, worldbank, oecd, eurostat, ecb, bis və ya sec olmalıdır)" % query.get("provider"))
    if missing:
        raise ApiError("data_query sahəsi çatmır: %s" % ", ".join(missing))
    return q


def canonical_url(query):
    q = normalize_query(query)
    p = q["provider"]
    if p == "imf":
        return imf_url(q["dataset"], q["series"])
    if p == "worldbank":
        return worldbank_url(q["country"], q["indicator"], q["period"])
    if p == "oecd":
        return oecd_url(q["dataset"], q["series"], q["period"])
    if p == "ecb":
        return ecb_url(q["dataset"], q["series"], q["period"])
    if p == "bis":
        return bis_url(q["dataset"], q["series"], q["period"], version=q.get("version", "1.0"))
    if p == "sec":
        return sec_url(q["cik"], q["taxonomy"], q["tag"])
    return eurostat_url(q["dataset"], q["country"], q["period"], q.get("filters"))


def query_country_iso2(query):
    """Sorğunun ölkəsini ISO2-yə çevirir; cədvəldə yoxdursa ApiError (əlavə etməyi deyir)."""
    q = normalize_query(query)
    if q["provider"] == "imf":
        iso3 = q["series"][:3].upper()
        if len(iso3) != 3 or not iso3.isalpha():
            raise ApiError("seriyadan ölkə kodu oxunmadı: %s (seriya AZE.... kimi başlamalıdır)" % q["series"])
        return iso3_to_iso2(iso3)
    if q["provider"] == "sec":
        return "US"   # EDGAR yalnız ABŞ-dır; normalize_query ABŞ-dan başqa country-ni rədd edir
    if q["provider"] == "eurostat":
        return q["country"]   # normalize_query EL/UK/ISO3-ü ISO2-yə çevirib
    if q["provider"] in ("oecd", "ecb", "bis"):
        if q.get("country"):
            return q["country"]
        candidates = _infer_country_candidates(q["series"])
        if len(candidates) == 1:
            return candidates[0]
        if len(candidates) > 1:
            raise ApiError("seriyadan ölkə birmənalı oxunmadı: %s (tapılanlar %s; data_query-yə \"country\" yazın)"
                           % (q["series"], "/".join(candidates)))
        raise ApiError("seriyadan ölkə kodu oxunmadı: %s (ölkə seriyada yoxdur; data_query-yə \"country\": \"DE\" əlavə edin)"
                       % q["series"])
    code = q["country"].upper()
    if len(code) == 2:
        iso2_to_iso3(code)   # cədvəldə yoxdursa xəta
        return code
    if len(code) == 3:
        return iso3_to_iso2(code)
    raise ApiError("ölkə kodu tanınmır: %s (ISO2 və ya ISO3 olmalıdır)" % code)


def run_query(query, live=False):
    """(canonical_url, value_as_float, label_text): provider-a görə adapteri çağırır."""
    q = normalize_query(query)
    p = q["provider"]
    if p == "imf":
        return fetch_imf(q["dataset"], q["series"], q["period"], live=live)
    if p == "worldbank":
        return fetch_worldbank(q["indicator"], q["country"], q["period"], live=live)
    if p == "oecd":
        return fetch_oecd(q["dataset"], q["series"], q["period"], live=live)
    if p == "ecb":
        return fetch_ecb(q["dataset"], q["series"], q["period"], live=live)
    if p == "bis":
        return fetch_bis(q["dataset"], q["series"], q["period"], live=live, version=q.get("version", "1.0"))
    if p == "sec":
        return fetch_sec(q["cik"], q["taxonomy"], q["tag"], q.get("unit", ""), q["period"],
                         form=q.get("form", ""), live=live)
    return fetch_eurostat(q["dataset"], q["country"], q["period"], q.get("filters"), live=live)


def _fmt_value(v):
    if float(v) == int(float(v)) and abs(float(v)) < 1e15:
        return str(int(float(v)))
    return repr(float(v))


def main(argv=None):
    ap = argparse.ArgumentParser(description="Statistika API-sindən dəqiq xananı gətirir.")
    sub = ap.add_subparsers(dest="provider", required=True)

    def add_live(p):
        p.add_argument("--live", action="store_true", help="arxivdən oxumadan yenidən yüklə")

    def add_sdmx(p, flow_alias=False):
        if flow_alias:
            p.add_argument("--dataset", "--flow", dest="dataset", required=True)
        else:
            p.add_argument("--dataset", required=True)
        p.add_argument("--series", "--key", dest="series", required=True)
        p.add_argument("--period", required=True)
        p.add_argument("--country", help="tapıntının ölkəsi (ISO2/ISO3); seriyadan oxuna bilməsə mütləqdir")
        add_live(p)

    p_imf = sub.add_parser("imf", help="IMF SDMX 3.0")
    p_imf.add_argument("--dataset", required=True)
    p_imf.add_argument("--series", required=True)
    p_imf.add_argument("--period", required=True)
    add_live(p_imf)
    p_wb = sub.add_parser("worldbank", help="Dünya Bankı API v2")
    p_wb.add_argument("--indicator", required=True)
    p_wb.add_argument("--country", required=True)
    p_wb.add_argument("--period", required=True)
    add_live(p_wb)
    p_oecd = sub.add_parser("oecd", help="OECD SDMX 2.1 (SDMX-JSON)")
    add_sdmx(p_oecd)
    p_es = sub.add_parser("eurostat", help="Eurostat JSON-stat 2.0")
    p_es.add_argument("--dataset", required=True)
    p_es.add_argument("--country", "--geo", dest="country", required=True,
                      help="ISO2 ölkə (və ya Eurostat geo kodu, məs. EL/UK)")
    p_es.add_argument("--period", required=True)
    p_es.add_argument("--filter", dest="filters", action="append", metavar="ÖLÇÜ=KOD",
                      help="əlavə ölçü filtri, təkrarlana bilər (məs. unit=CP_MEUR)")
    add_live(p_es)
    p_ecb = sub.add_parser("ecb", help="ECB SDMX (?format=jsondata)")
    add_sdmx(p_ecb, flow_alias=True)
    p_bis = sub.add_parser("bis", help="BIS SDMX API v2 (?format=sdmx-json)")
    add_sdmx(p_bis, flow_alias=True)
    p_bis.add_argument("--version", default=None, help="dataflow versiyası (standart 1.0)")
    p_sec = sub.add_parser("sec", help="SEC EDGAR XBRL companyconcept (ABŞ şirkəti, ölkə US)")
    p_sec.add_argument("--cik", required=True, help="CIK nömrəsi (məs. 0000320193)")
    p_sec.add_argument("--taxonomy", default="us-gaap", help="XBRL taksonomiyası (standart us-gaap)")
    p_sec.add_argument("--tag", required=True, help="XBRL teqi (məs. RevenueFromContractWithCustomerExcludingAssessedTax)")
    p_sec.add_argument("--unit", default="", help="vahid (məs. USD, shares); verilməsə tək vahid qalmalıdır, yoxsa birmənalıq xətası")
    p_sec.add_argument("--period", required=True, help="maliyyə ili (2023) və ya rüb (2023-Q2)")
    p_sec.add_argument("--form", default="", help="forma (standart: FY üçün 10-K, rüb üçün 10-Q; /A düzəlişi daxil)")
    p_sec.add_argument("--country", default=None, help="yalnız US ola bilər (EDGAR ABŞ-dır)")
    add_live(p_sec)
    p_gleif = sub.add_parser("gleif", help="GLEIF LEI reyestri (CLI-yalnız şəxsiyyət yoxlaması, data_query deyil)")
    p_gleif.add_argument("--lei", required=True, help="20 simvollu LEI kodu")
    p_gleif.add_argument("--field", default="legalName", choices=sorted(GLEIF_FIELDS),
                         help="mətn sahəsi (standart legalName)")
    add_live(p_gleif)
    a = ap.parse_args(argv)
    try:
        if a.provider == "imf":
            raw = {"provider": "imf", "dataset": a.dataset, "series": _s(a.series).upper(), "period": a.period}
        elif a.provider == "worldbank":
            raw = {"provider": "worldbank", "indicator": _s(a.indicator).upper(),
                   "country": _s(a.country).upper(), "period": a.period}
        elif a.provider == "eurostat":
            filters = {}
            for item in a.filters or []:
                dim, sep, code = str(item).partition("=")
                if not sep or not _s(dim) or not _s(code):
                    raise ApiError("--filter ölçüsü belə yazılır: unit=CP_MEUR (alınan: %r)" % item)
                filters[_s(dim).lower()] = _s(code)
            raw = {"provider": "eurostat", "dataset": a.dataset, "country": a.country,
                   "period": a.period, "filters": filters}
        elif a.provider == "sec":
            raw = {"provider": "sec", "cik": a.cik, "taxonomy": a.taxonomy, "tag": a.tag,
                   "period": a.period}
            if _s(getattr(a, "unit", "")):
                raw["unit"] = a.unit
            if _s(getattr(a, "form", "")):
                raw["form"] = a.form
            if _s(getattr(a, "country", "")):
                raw["country"] = a.country
        elif a.provider == "gleif":
            url, value, label = fetch_gleif(a.lei, a.field, live=a.live)
            query = {"provider": "gleif", "lei": _s(a.lei).upper(), "field": a.field}
            print("Dəyər: %s" % value)
            print("Göstərici: %s" % label)
            print("URL: %s" % url)
            print("gleif sorğusu: %s (data_query DEYİL: verify_report yalnız ədədi müqayisə edir; "
                  "şəxsiyyəti bu URL və sahə ilə yoxlayın)" % json.dumps(query, ensure_ascii=False))
            return 0
        else:
            raw = {"provider": a.provider, "dataset": a.dataset, "series": a.series, "period": a.period}
            if _s(getattr(a, "country", "")):
                raw["country"] = a.country
            if a.provider == "bis" and getattr(a, "version", None):
                raw["version"] = a.version
        query = normalize_query(raw)
        url, value, label = run_query(query, live=a.live)
    except ApiError as e:
        print("XƏTA: %s. Tapılmadı və ya şəbəkə işləmədi; sorğunu və sahələri yoxlayın." % e, file=sys.stderr)
        return 1
    print("Dəyər: %s" % _fmt_value(value))
    print("Göstərici: %s" % label)
    print("URL: %s" % url)
    print("data_query: %s" % json.dumps(query, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
