#!/usr/bin/env python3
"""Statistika API-lərindən dəqiq xananı gətirir: eyni sorğunu yenidən işlədir, dəyəri qaytarır.

İstifadə:
  api_data.py imf --dataset IMF.RES/WEO --series AZE.NGDP_RPCH.A --period 2025
  api_data.py worldbank --indicator NY.GDP.MKTP.CD --country AZ --period 2023

Çıxışda dəyər, kanonik URL və tapıntıya köçürüləcək hazır `data_query` JSON obyekti çap olunur.
Cavab verifier-in səhifə arxivi (research-data/pages/) vasitəsilə yüklənir, ona görə təkrar yoxlama
əlaqəsiz də işləyir; --live arxivdən oxumadan yenidən yükləyir. VERIFIED_RESEARCH_API_FIXTURES
təyin olunubsa, şəbəkə əvəzinə <qovluq>/<sha256(kanonik_url)[:24]>.json oxunur (testlər üçün).
Çıxış kodu: 0 tapıldı, 1 tapılmadı və ya şəbəkə xətası.
"""
import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

# ISO2 <-> ISO3 (yalnız bu cədvəldəki kodlar tanınır; naməlum kod xəta ilə "əlavə et" deyir)
ISO2_TO_ISO3 = {
    "AZ": "AZE", "GE": "GEO", "KZ": "KAZ", "TR": "TUR", "US": "USA", "UZ": "UZB",
    "DE": "DEU", "RU": "RUS", "AM": "ARM", "IR": "IRN", "CN": "CHN", "GB": "GBR",
    "FR": "FRA", "AE": "ARE", "SA": "SAU", "QA": "QAT",
}
ISO3_TO_ISO2 = {v: k for k, v in ISO2_TO_ISO3.items()}

IMF_BASE = "https://api.imf.org/external/sdmx/3.0/data/dataflow"
WORLDBANK_BASE = "https://api.worldbank.org/v2/country"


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


# ---------- IMF (SDMX 3.0) ----------
def imf_url(dataset, series):
    return ("%s/%s/+/%s?dimensionAtObservation=TIME_PERIOD&attributes=dsd&measures=all"
            % (IMF_BASE, _s(dataset), _s(series).upper()))


def parse_imf_response(data, series, period):
    """SDMX JSON -> (value_as_float, label_text). Vaxt indeksi structures-dəki observation dəyərlərinə görə tapılır."""
    period = _s(period)
    try:
        ds = data["data"]["dataSets"][0]
        series_map = ds["series"]
        struct = data["data"]["structures"][0]
        obs_dims = struct["dimensions"]["observation"]
        times = [str(v.get("value")) for v in obs_dims[0]["values"]]
        ser_dims = struct["dimensions"].get("series") or []
    except (KeyError, IndexError, TypeError, AttributeError):
        raise ApiError("IMF cavabı gözlənilməz formatdadır (dataSets/structures yoxdur)")
    entry = None
    parts = _s(series).upper().split(".")
    matched_by_dims = False
    # seriya açarı "0:1:0" indekslərdir: hər ölçü üzrə istənən hissə ilə uyğun gələn sətri tap
    if ser_dims and len(ser_dims) == len(parts):
        matched_by_dims = True
        for key, val in series_map.items():
            idxs = key.split(":")
            if len(idxs) != len(parts):
                continue
            ok = True
            for pos, ix in enumerate(idxs):
                try:
                    dim_values = ser_dims[pos]["values"]
                    got = str(dim_values[int(ix)].get("id") or dim_values[int(ix)].get("value") or "")
                except (ValueError, IndexError, TypeError, AttributeError):
                    ok = False
                    break
                if got.upper() != parts[pos]:
                    ok = False
                    break
            if ok:
                entry = val
                break
    if entry is None and not matched_by_dims and len(series_map) == 1:
        entry = next(iter(series_map.values()))
    if not isinstance(entry, dict):
        raise ApiError("seriya tapılmadı: %s" % series)
    observations = entry.get("observations") or {}
    for ix, vals in observations.items():
        try:
            t = times[int(ix)]
        except (ValueError, IndexError, TypeError):
            continue
        if t.strip() != period:
            continue
        if not vals:
            break
        raw = vals[0]
        if raw in (None, ""):
            break
        try:
            value = float(raw)
        except (TypeError, ValueError):
            break
        return value, "%s, %s: %s" % (series, period, raw)
    raise ApiError("dövr tapılmadı: %s (seriya %s)" % (period, series))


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


# ---------- ümumi sorğu ----------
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
    else:
        raise ApiError("provider tanınmır: %r (imf və ya worldbank olmalıdır)" % query.get("provider"))
    if missing:
        raise ApiError("data_query sahəsi çatmır: %s" % ", ".join(missing))
    return q


def canonical_url(query):
    q = normalize_query(query)
    if q["provider"] == "imf":
        return imf_url(q["dataset"], q["series"])
    return worldbank_url(q["country"], q["indicator"], q["period"])


def query_country_iso2(query):
    """Sorğunun ölkəsini ISO2-yə çevirir; cədvəldə yoxdursa ApiError (əlavə etməyi deyir)."""
    q = normalize_query(query)
    if q["provider"] == "imf":
        iso3 = q["series"][:3].upper()
        if len(iso3) != 3 or not iso3.isalpha():
            raise ApiError("seriyadan ölkə kodu oxunmadı: %s (seriya AZE.... kimi başlamalıdır)" % q["series"])
        return iso3_to_iso2(iso3)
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
    if q["provider"] == "imf":
        return fetch_imf(q["dataset"], q["series"], q["period"], live=live)
    return fetch_worldbank(q["indicator"], q["country"], q["period"], live=live)


# Daha sonra SDMX provayderləri (Eurostat, OECD) də belə adapter funksiyası kimi
# (fetch_<provider> + kanonik URL + parse) bura əlavə olunar; run_query dispatch-i genişlənər.


def _fmt_value(v):
    if float(v) == int(float(v)) and abs(float(v)) < 1e15:
        return str(int(float(v)))
    return repr(float(v))


def main(argv=None):
    ap = argparse.ArgumentParser(description="Statistika API-sindən dəqiq xananı gətirir.")
    sub = ap.add_subparsers(dest="provider", required=True)
    p_imf = sub.add_parser("imf", help="IMF SDMX 3.0")
    p_imf.add_argument("--dataset", required=True)
    p_imf.add_argument("--series", required=True)
    p_imf.add_argument("--period", required=True)
    p_imf.add_argument("--live", action="store_true", help="arxivdən oxumadan yenidən yüklə")
    p_wb = sub.add_parser("worldbank", help="Dünya Bankı API v2")
    p_wb.add_argument("--indicator", required=True)
    p_wb.add_argument("--country", required=True)
    p_wb.add_argument("--period", required=True)
    p_wb.add_argument("--live", action="store_true", help="arxivdən oxumadan yenidən yüklə")
    a = ap.parse_args(argv)
    try:
        if a.provider == "imf":
            query = {"provider": "imf", "dataset": a.dataset, "series": _s(a.series).upper(), "period": a.period}
        else:
            query = {"provider": "worldbank", "indicator": _s(a.indicator).upper(),
                     "country": _s(a.country).upper(), "period": a.period}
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
