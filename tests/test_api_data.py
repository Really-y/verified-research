"""API tapıntıları (data_query): adapterlər, CLI, verifier-in API yoxlaması. Şəbəkəsiz: cavablar tests/fixtures/api-dədir."""
import io
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = ROOT / "tests" / "fixtures" / "api"
os.environ["VERIFIED_RESEARCH_API_FIXTURES"] = str(FIXTURES)
sys.path.insert(0, str(ROOT / "scripts"))
import api_data as A
import verify_report as V

# --- kanonik URL-lər və ISO cədvəli
IMF_Q = {"provider": "imf", "dataset": "IMF.RES/WEO", "series": "AZE.NGDP_RPCH.A", "period": "2025"}
IMF_URL = "https://api.imf.org/external/sdmx/3.0/data/dataflow/IMF.RES/WEO/+/AZE.NGDP_RPCH.A?dimensionAtObservation=TIME_PERIOD&attributes=dsd&measures=all"
WB_Q = {"provider": "worldbank", "indicator": "NY.GDP.MKTP.CD", "country": "AZ", "period": "2023"}
WB_URL = "https://api.worldbank.org/v2/country/AZ/indicator/NY.GDP.MKTP.CD?format=json&date=2023"
OECD_Q = {"provider": "oecd", "dataset": "OECD.SDD.TPS,DSD_PRICES@DF_PRICES_ALL,1.0",
          "series": "DEU.M.N.CPI.PA._T.N.GY", "period": "2024-01"}
OECD_URL = ("https://sdmx.oecd.org/public/rest/data/OECD.SDD.TPS,DSD_PRICES@DF_PRICES_ALL,1.0/"
            "DEU.M.N.CPI.PA._T.N.GY?startPeriod=2024-01&endPeriod=2024-01")
ES_Q = {"provider": "eurostat", "dataset": "nama_10_gdp", "country": "DE", "period": "2023",
        "filters": {"unit": "CP_MEUR", "na_item": "B1GQ"}}
ES_URL = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/nama_10_gdp?geo=DE&na_item=B1GQ&unit=CP_MEUR&time=2023"
ECB_Q = {"provider": "ecb", "dataset": "EXR", "series": "M.USD.EUR.SP00.A", "period": "2024-01", "country": "US"}
ECB_URL = "https://data-api.ecb.europa.eu/service/data/EXR/M.USD.EUR.SP00.A?format=jsondata&startPeriod=2024-01&endPeriod=2024-01"
ECBICP_Q = {"provider": "ecb", "dataset": "ICP", "series": "M.DE.N.000000.4.ANR", "period": "2024-01"}
ECBICP_URL = "https://data-api.ecb.europa.eu/service/data/ICP/M.DE.N.000000.4.ANR?format=jsondata&startPeriod=2024-01&endPeriod=2024-01"
BIS_Q = {"provider": "bis", "dataset": "WS_CBPOL", "series": "M.US", "period": "2024-01"}
BIS_URL = "https://stats.bis.org/api/v2/data/dataflow/BIS/WS_CBPOL/1.0/M.US?format=sdmx-json&startPeriod=2024-01&endPeriod=2024-01"
BIS_QN = dict(BIS_Q, version="1.0")   # normalize_query versiyanı standartlaşdırır
assert A.canonical_url(IMF_Q) == IMF_URL
assert A.canonical_url(WB_Q) == WB_URL
assert A.canonical_url(OECD_Q) == OECD_URL
assert A.canonical_url(ES_Q) == ES_URL
assert A.canonical_url(ECB_Q) == ECB_URL
assert A.canonical_url(ECBICP_Q) == ECBICP_URL
assert A.canonical_url(BIS_Q) == BIS_URL
assert A.normalize_query(BIS_Q) == BIS_QN and A.normalize_query(ES_Q) == ES_Q
assert A.iso3_to_iso2("AZE") == "AZ" and A.iso2_to_iso3("GE") == "GEO" and A.iso3_to_iso2("KAZ") == "KZ"
assert A.iso3_to_iso2("GRC") == "GR" and A.iso2_to_iso3("GR") == "GRC"
assert A.query_country_iso2(IMF_Q) == "AZ" and A.query_country_iso2(WB_Q) == "AZ"
assert A.query_country_iso2({"provider": "worldbank", "indicator": "X", "country": "AZE", "period": "2023"}) == "AZ"
assert A.query_country_iso2(OECD_Q) == "DE" and A.query_country_iso2(ES_Q) == "DE"
assert A.query_country_iso2(ECB_Q) == "US" and A.query_country_iso2(ECBICP_Q) == "DE"
assert A.query_country_iso2(BIS_Q) == "US"
# Eurostat geo istisnaları: ISO2 sahədə qalır, URL-də EL (Yunanıstan) / UK / DE/FR kimi ISO2
assert A.eurostat_geo("GR") == "EL" and A.eurostat_geo("EL") == "EL" and A.eurostat_geo("GB") == "UK"
assert A.eurostat_geo("DEU") == "DE" and A.eurostat_geo("FR") == "FR"
_es_el = {"provider": "eurostat", "dataset": "nama_10_gdp", "country": "GR", "period": "2023", "filters": {}}
assert "geo=EL&" in A.canonical_url(_es_el) and A.query_country_iso2(_es_el) == "GR"
assert A.query_country_iso2({"provider": "eurostat", "dataset": "x", "country": "UK", "period": "2023"}) == "GB"
assert "geo=UK&" in A.canonical_url({"provider": "eurostat", "dataset": "x", "geo": "GBR", "period": "2023"})
# ölkə seriya ilə uyğun deyilsə / seriyada ölkə yoxdursa (kürrə ölçüsü ilə) xəta
for bad_q, fn in ((dict(OECD_Q, country="US"), A.normalize_query),
                  (dict(BIS_Q, country="DE"), A.normalize_query),
                  ({"provider": "ecb", "dataset": "EXR", "series": "M.USD.EUR.SP00.A", "period": "2024-01"}, A.query_country_iso2),
                  ({"provider": "oecd", "dataset": OECD_Q["dataset"], "series": "DEU.USA.X", "period": "2024-01"}, A.query_country_iso2)):
    try:
        fn(bad_q)
        raise AssertionError("uyğun olmayan ölkə rədd edilməli idi: %s" % bad_q)
    except A.ApiError:
        pass
for bad_q in ({"provider": "imf", "dataset": "IMF.RES/WEO", "series": "JPN.NGDP_RPCH.A", "period": "2025"},
              {"provider": "unknown", "period": "2025"}, {"provider": "imf", "series": "AZE.X.A"}):
    try:
        A.query_country_iso2(bad_q) if bad_q.get("provider") == "imf" and bad_q.get("series") else A.canonical_url(bad_q)
        raise AssertionError("naməlum sorğu rədd edilməli idi: %s" % bad_q)
    except A.ApiError:
        pass
assert V.known_tier("api.imf.org", V.load_trusted()) == 2
assert V.known_tier("api.worldbank.org", V.load_trusted()) == 2
assert V.known_tier("sdmx.oecd.org", V.load_trusted()) == 2
assert V.known_tier("ec.europa.eu", V.load_trusted()) == 1
assert V.known_tier("data-api.ecb.europa.eu", V.load_trusted()) == 1
assert V.known_tier("stats.bis.org", V.load_trusted()) == 2
print("api_data URL/ISO: OK")

# --- adapterlərin sintetik cavablarla sınağı (şəbəkə və fixture-siz)
imf_data = {"data": {"dataSets": [{"series": {"0:0:0": {"observations": {"0": ["9.9"], "1": ["4.156405"], "2": ["1.4"]}}}}],
                     "structures": [{"dimensions": {
                         "series": [{"values": [{"id": "AZE"}]}, {"values": [{"id": "NGDP_RPCH"}]}, {"values": [{"id": "A"}]}],
                         "observation": [{"values": [{"value": "2023"}, {"value": "2024"}, {"value": "2025"}]}]}}]}}
assert A.parse_imf_response(imf_data, "AZE.NGDP_RPCH.A", "2024")[0] == 4.156405
assert A.parse_imf_response(imf_data, "AZE.NGDP_RPCH.A", "2025")[0] == 1.4
wb_data = [{"total": 1}, [{"date": "2023", "value": 72428470588.2353,
                           "indicator": {"id": "NY.GDP.MKTP.CD", "value": "GDP (current US$)"}, "countryiso3code": "AZE"}]]
assert A.parse_worldbank_response(wb_data, "NY.GDP.MKTP.CD", "2023")[0] == 72428470588.2353
for parse, args in ((A.parse_imf_response, (imf_data, "AZE.NGDP_RPCH.A", "1999")),
                    (A.parse_imf_response, (imf_data, "AZE.OTHER.A", "2024")),
                    (A.parse_worldbank_response, (wb_data, "NY.GDP.MKTP.CD", "1999")),
                    (A.parse_worldbank_response, ([{"total": 0}, None], "NY.GDP.MKTP.CD", "2023"))):
    try:
        parse(*args)
        raise AssertionError("tapılmayan dövr rədd edilməli idi")
    except A.ApiError:
        pass
print("api_data parsing: OK")

# --- ortaq SDMX parser: ECB forması (dataSets kökdə, tək structure) + OECD/BIS forması (data.structure)
def _sdmx_fixture(wrap_data, structure_key):
    dims = {"series": [{"id": "FREQ", "values": [{"id": "M"}]},
                       {"id": "REF_AREA", "values": [{"id": "DE"}, {"id": "US"}]}],
            "observation": [{"id": "TIME_PERIOD", "role": "time",
                             "values": [{"id": "2024-01"}, {"id": "2024-02"}]}]}
    body = {"dataSets": [{"series": {"0:0": {"observations": {"0": ["3.1"], "1": [3.2]}},
                                     "0:1": {"observations": {"0": [5.375]}}}}],
            structure_key: {"dimensions": dims}}
    return {"data": body} if wrap_data else body

for parse, maker in ((A.parse_ecb_response, lambda: _sdmx_fixture(False, "structure")),
                     (A.parse_bis_response, lambda: _sdmx_fixture(True, "structure")),
                     (A.parse_oecd_response, lambda: _sdmx_fixture(True, "structure"))):
    d = maker()
    assert parse(d, "M.DE", "2024-01")[0] == 3.1
    assert parse(d, "M.DE", "2024-02")[0] == 3.2          # ədəd dəyər də qəbul olunur
    assert parse(d, "M.US", "2024-01")[0] == 5.375
    assert parse(d, "M.DE", "2024-01")[1].startswith("M.DE, 2024-01")
    for bad_series, bad_period in (("M.DE", "1999-01"), ("M.FR", "2024-01"), ("M.US", "2024-02")):
        try:
            parse(d, bad_series, bad_period)
            raise AssertionError("tapılmayan seriya/dövr rədd edilməli idi: %s %s" % (bad_series, bad_period))
        except A.ApiError:
            pass
    # joker açar (M., M.*, M.DE+US) iki seriyaya uyğun gəlir: ilk seriya götürülməməlidir
    for wild in ("M.", "M.*", "M.DE+US"):
        try:
            parse(d, wild, "2024-01")
            raise AssertionError("joker açar rədd edilməli idi: %s" % wild)
        except A.ApiError as e:
            assert "birmənalı" in str(e), e
print("api_data SDMX parser: OK")

# --- Eurostat JSON-stat parser: seyrek dict, sıx siyahı, category.index siyahı forması
def _es_fixture(value, index_form="dict", geo_codes=("DE", "FR")):
    def cat(codes):
        idx = {c: i for i, c in enumerate(codes)} if index_form == "dict" else list(codes)
        return {"index": idx, "label": {c: c for c in codes}}
    return {"version": "2.0", "class": "dataset",
            "id": ["unit", "geo", "time"], "size": [1, len(geo_codes), 2],
            "dimension": {"unit": {"category": cat(["CP_MEUR"])},
                          "geo": {"category": cat(list(geo_codes))},
                          "time": {"category": cat(["2022", "2023"])}},
            "value": value}
es_filters = {"unit": "CP_MEUR"}
# ölçülər: [unit=0][geo 0=DE,1=FR][time 0=2022,1=2023] -> DE/2023 indeksi 1, FR/2023 indeksi 3
assert A.parse_eurostat_response(_es_fixture({"1": 4254930.0, "3": 2720000.0}), "nama_10_gdp", "DE", "2023", es_filters)[0] == 4254930.0
assert A.parse_eurostat_response(_es_fixture([None, 4254930.0, 9.0, 2720000.0]), "nama_10_gdp", "FR", "2023", es_filters)[0] == 2720000.0
assert A.parse_eurostat_response(_es_fixture({"1": 5.0, "3": 6.0}, index_form="list"), "nama_10_gdp", "DE", "2023", es_filters)[0] == 5.0
_es_el_data = _es_fixture({"1": 11.0, "3": 22.0}, geo_codes=("EL", "DE"))   # EL/2023=1, DE/2023=3
assert A.parse_eurostat_response(_es_el_data, "nama_10_gdp", "GR", "2023", es_filters)[0] == 11.0
assert A.parse_eurostat_response(_es_el_data, "nama_10_gdp", "DE", "2023", es_filters)[0] == 22.0
for geo, per, flt in (("IT", "2023", es_filters), ("DE", "1999", es_filters), ("DE", "2023", {"unit": "XYZ"})):
    try:
        A.parse_eurostat_response(_es_fixture({"1": 1.0}), "nama_10_gdp", geo, per, flt)
        raise AssertionError("tapılmayan geo/dövr/filtr rədd edilməli idi: %s %s %s" % (geo, per, flt))
    except A.ApiError:
        pass
_es_amb = _es_fixture({"1": 7.0})   # unit ölçüsünə iki kod əlavə edək: filtrsiz seçmək olmaz
_es_amb["size"][0] = 2
_es_amb["dimension"]["unit"]["category"] = {"index": {"CP_MEUR": 0, "CLV15_MEUR": 1},
                                            "label": {"CP_MEUR": "a", "CLV15_MEUR": "b"}}
try:
    A.parse_eurostat_response(_es_amb, "nama_10_gdp", "DE", "2023", {})
    raise AssertionError("filtirsiz çoxkodlu ölçü rədd edilməli idi")
except A.ApiError:
    pass
try:
    A.parse_eurostat_response({"nope": 1}, "nama_10_gdp", "DE", "2023", es_filters)
    raise AssertionError("qeyri-JSON-stat cavab rədd edilməli idi")
except A.ApiError:
    pass
print("api_data Eurostat parser: OK")

# --- fixture-lardan (real cavablar) sorğu
url, val, _ = A.run_query(IMF_Q)
assert url == IMF_URL and val == 1.4
_, val24, _ = A.run_query(dict(IMF_Q, period="2024"))
assert val24 == 4.156405
url, val, _ = A.run_query(WB_Q)
assert url == WB_URL and abs(val - 72428470588.2353) < 0.01
# canlı fixture-lar (2026-12-20: hər provayderdən bir real sorğu, tək dövrə kəsilmiş cavablar)
url, val, _ = A.run_query(OECD_Q)
assert url == OECD_URL and val == 2.887139
url, val, _ = A.run_query(ES_Q)
assert url == ES_URL and val == 4254930.0
url, val, _ = A.run_query(ECB_Q)
assert url == ECB_URL and abs(val - 1.0905136363636) < 1e-12
url, val, _ = A.run_query(ECBICP_Q)
assert url == ECBICP_URL and val == 3.1
url, val, _ = A.run_query(BIS_Q)
assert url == BIS_URL and val == 5.375
for bad_q in (dict(OECD_Q, period="1999-01"), dict(ES_Q, period="1900"), dict(ECB_Q, period="1999-01"),
              dict(BIS_Q, period="1999-01")):
    try:   # fixture yoxdur -> ApiError (şəbəkəyə getmirik)
        A.run_query(bad_q)
        raise AssertionError("olmayan dövr rədd edilməli idi: %s" % bad_q)
    except A.ApiError:
        pass
print("api_data fixture sorğuları: OK")

# --- dəyər müqayisəsi: yuvarlaqlaşdırma və miqyas
assert V.api_value_matches({"value": "1,4", "value_num": 1.4, "unit": "%"}, 1.4123)
assert not V.api_value_matches({"value": "1,5", "value_num": 1.5, "unit": "%"}, 1.4123)
assert V.api_value_matches({"value": "4,2", "unit": "%"}, 4.156405)          # 4.156405 -> 4,2
assert not V.api_value_matches({"value": "4,1", "unit": "%"}, 4.156405)
assert V.api_value_matches({"value": "72,4", "unit": "mlrd ABŞ dolları"}, 72428470588.2353)
assert V.api_value_matches({"value": "72,4", "value_num": 72400000000, "unit": "mlrd ABŞ dolları"}, 72428470588.2353)
assert not V.api_value_matches({"value": "75,0", "unit": "mlrd ABŞ dolları"}, 72428470588.2353)
assert not V.api_value_matches({"value": "99,9", "value_num": 72.4e9, "unit": "mlrd ABŞ dolları"}, 72428470588.2353)
assert not V.api_value_matches({"value": "72,4", "value_num": 99.9e9, "unit": "mlrd ABŞ dolları"}, 72428470588.2353)
assert not V.api_value_matches({"value": "1,4", "value_num": 9.9, "unit": "%"}, 1.4123)
print("api dəyər müqayisəsi: OK")

# --- CLI
def cli(*args):
    env = dict(os.environ)
    env["VERIFIED_RESEARCH_API_FIXTURES"] = str(FIXTURES)
    with tempfile.TemporaryDirectory() as td:
        return subprocess.run([sys.executable, str(ROOT / "scripts" / "api_data.py"), *args],
                              capture_output=True, text=True, env=env, cwd=td)

r = cli("imf", "--dataset", "IMF.RES/WEO", "--series", "AZE.NGDP_RPCH.A", "--period", "2025")
assert r.returncode == 0, r.stderr
assert IMF_URL in r.stdout and "1.4" in r.stdout
dq = [ln.split(": ", 1)[1] for ln in r.stdout.splitlines() if ln.startswith("data_query: ")]
assert dq and json.loads(dq[0]) == IMF_Q
r = cli("worldbank", "--indicator", "NY.GDP.MKTP.CD", "--country", "AZ", "--period", "2023")
assert r.returncode == 0, r.stderr
assert WB_URL in r.stdout and "72428470588.2353" in r.stdout
dq = [ln.split(": ", 1)[1] for ln in r.stdout.splitlines() if ln.startswith("data_query: ")]
assert dq and json.loads(dq[0]) == WB_Q
r = cli("worldbank", "--indicator", "NY.GDP.MKTP.CD", "--country", "AZ", "--period", "1900")
assert r.returncode == 1 and "tapılmadı" in r.stderr
for args, expect_q, expect_url, expect_text in (
        (("oecd", "--dataset", OECD_Q["dataset"], "--series", OECD_Q["series"], "--period", "2024-01"),
         OECD_Q, OECD_URL, "2.887139"),
        (("eurostat", "--dataset", "nama_10_gdp", "--country", "DE", "--period", "2023",
          "--filter", "unit=CP_MEUR", "--filter", "na_item=B1GQ"), ES_Q, ES_URL, "4254930"),
        (("ecb", "--dataset", "EXR", "--series", "M.USD.EUR.SP00.A", "--period", "2024-01", "--country", "US"),
         ECB_Q, ECB_URL, "1.0905136363636"),
        (("ecb", "--flow", "ICP", "--key", "M.DE.N.000000.4.ANR", "--period", "2024-01"),
         ECBICP_Q, ECBICP_URL, "3.1"),
        (("bis", "--dataset", "WS_CBPOL", "--series", "M.US", "--period", "2024-01"),
         BIS_QN, BIS_URL, "5.375")):
    r = cli(*args)
    assert r.returncode == 0, (args, r.stderr, r.stdout)
    assert expect_url in r.stdout and expect_text in r.stdout
    dq = [ln.split(": ", 1)[1] for ln in r.stdout.splitlines() if ln.startswith("data_query: ")]
    assert dq and json.loads(dq[0]) == expect_q, (args, dq)
r = cli("eurostat", "--dataset", "nama_10_gdp", "--country", "DE", "--period", "1900",
        "--filter", "unit=CP_MEUR", "--filter", "na_item=B1GQ")
assert r.returncode == 1 and "tapılmadı" in r.stderr
r = cli("bis", "--dataset", "WS_CBPOL", "--series", "M.US", "--period", "1999-01")
assert r.returncode == 1 and "tapılmadı" in r.stderr
print("api_data CLI: OK")

# --- verifier: Run.check_data_query halları
def imf_finding(value, vn, period="2025", series="AZE.NGDP_RPCH.A", country="AZ", url=None):
    q = {"provider": "imf", "dataset": "IMF.RES/WEO", "series": series, "period": period}
    return {"indicator": "ÜDM artımı", "value": value, "value_num": vn, "unit": "%", "country": country,
            "period": period, "source_url": url if url is not None else A.canonical_url(q),
            "source_tier": 2, "type": "fact", "key": True, "data_query": q}

def check(f):
    R = V.Run(0)
    return R.check_data_query("sınaq", f), R.problems

ok, probs = check(imf_finding("1,4", 1.4))
assert ok and not probs, probs
ok, probs = check(imf_finding("4,2", 4.2, period="2024"))            # yuvarlaqlaşdırma keçir
assert ok and not probs, probs
ok, probs = check(imf_finding("1,5", 1.5))                              # yanlış dəyər
assert not ok and any("API DƏYƏRİ UYĞUN DEYİL" in p for p in probs), probs
ok, probs = check(imf_finding("7,5", 7.5, series="GEO.NGDP_RPCH.A"))    # başqa ölkənin sorğusu, tapıntı AZ
assert not ok and any("API SORĞUSU ÖLKƏYƏ UYĞUN DEYİL" in p for p in probs), probs
f = imf_finding("1,4", 1.4)
f["data_query"] = dict(f["data_query"], period="2024")                  # dövr uyğunsuzluğu (URL IMF-də dövrü daşımır)
ok, probs = check(f)
assert not ok and any("API SORĞUSU DÖVRƏ UYĞUN DEYİL" in p for p in probs), probs
ok, probs = check(imf_finding("1,4", 1.4, url="https://www.imf.org/external/datamapper/api/v1/NGDP_RPCH/AZE"))
assert not ok and any("API SORĞUSU URL-Ə UYĞUN DEYİL" in p for p in probs), probs
ok, probs = check(imf_finding("1,4", 1.4, series="JPN.NGDP_RPCH.A", country="JP"))
assert not ok and any("TANINMIR" in p and "əlavə" in p for p in probs), probs
wb_f = {"indicator": "ÜDM", "value": "72,4", "value_num": 72400000000, "unit": "mlrd ABŞ dolları", "country": "AZ",
        "period": "2023", "source_url": WB_URL, "source_tier": 2, "type": "fact", "key": True, "data_query": dict(WB_Q)}
ok, probs = check(wb_f)
assert ok and not probs, probs
bad_display = {"indicator": "x", "value": "99,9", "value_num": 72.4e9, "unit": "mlrd ABŞ dolları", "country": "AZ",
               "period": "2023", "source_tier": 2, "type": "fact", "key": True,
               "data_query": {"provider": "worldbank", "indicator": "NY.GDP.MKTP.CD", "country": "AZ", "period": "2023"},
               "source_url": WB_URL}
ok, probs = check(bad_display)
assert not ok and any("API DƏYƏRİ UYĞUN DEYİL" in p for p in probs), probs
wb_bad_period = dict(wb_f, period="1900", value="1,0", value_num=1.0,
                     source_url=A.canonical_url(dict(WB_Q, period="1900")),
                     data_query=dict(WB_Q, period="1900"))
ok, probs = check(wb_bad_period)                                        # cavab yoxdur (fixture/şəbəkə)
assert not ok and any("API SORĞUSU İŞLƏMƏDİ" in p for p in probs), probs

# --- yeni provayderlər: OECD / Eurostat / ECB / BIS
def prov_finding(indicator, value, vn, unit, country, period, q):
    return {"indicator": indicator, "value": value, "value_num": vn, "unit": unit, "country": country,
            "period": period, "source_url": A.canonical_url(q), "source_tier": 2,
            "type": "fact", "key": True, "data_query": q}

oecd_f = prov_finding("İstehlak qiymətləri, illik artım", "2,9", 2.9, "%", "DE", "2024-01", dict(OECD_Q))
ok, probs = check(oecd_f)
assert ok and not probs, probs
ok, probs = check(dict(oecd_f, value="3,5", value_num=3.5))             # yanlış dəyər
assert not ok and any("API DƏYƏRİ UYĞUN DEYİL" in p for p in probs), probs
ok, probs = check(dict(oecd_f, country="US"))                           # ölkə uyğunsuzluğu
assert not ok and any("API SORĞUSU ÖLKƏYƏ UYĞUN DEYİL" in p for p in probs), probs
ok, probs = check(dict(oecd_f, period="2024-02"))                       # dövr uyğunsuzluğu
assert not ok and any("API SORĞUSU DÖVRƏ UYĞUN DEYİL" in p for p in probs), probs
ok, probs = check(dict(oecd_f, source_url="https://sdmx.oecd.org/public/rest/data/X"))   # URL uyğunsuzluğu
assert not ok and any("API SORĞUSU URL-Ə UYĞUN DEYİL" in p for p in probs), probs

es_f = prov_finding("ÜDM (mln avro)", "4 254 930", 4254930, "avro", "DE", "2023", dict(ES_Q))
ok, probs = check(es_f)
assert ok and not probs, probs
ok, probs = check(dict(es_f, value="4 300 000", value_num=4300000))      # yanlış dəyər
assert not ok and any("API DƏYƏRİ UYĞUN DEYİL" in p for p in probs), probs
ok, probs = check(dict(es_f, country="FR"))                             # ölkə uyğunsuzluğu
assert not ok and any("API SORĞUSU ÖLKƏYƏ UYĞUN DEYİL" in p for p in probs), probs
ok, probs = check(dict(es_f, period="2022"))                            # dövr uyğunsuzluğu
assert not ok and any("API SORĞUSU DÖVRƏ UYĞUN DEYİL" in p for p in probs), probs

ecb_f = prov_finding("USD/avro məzənnəsi", "1,09", 1.09, "USD/avro", "US", "2024-01", dict(ECB_Q))
ok, probs = check(ecb_f)
assert ok and not probs, probs
ok, probs = check(dict(ecb_f, value="1,20", value_num=1.20))            # yanlış dəyər
assert not ok and any("API DƏYƏRİ UYĞUN DEYİL" in p for p in probs), probs
ok, probs = check(dict(ecb_f, country="DE"))                            # ölkə uyğunsuzluğu (seriya USD-dir)
assert not ok and any("API SORĞUSU ÖLKƏYƏ UYĞUN DEYİL" in p for p in probs), probs
ecb_icp_f = prov_finding("HICP, illik artım", "3,1", 3.1, "%", "DE", "2024-01", dict(ECBICP_Q))
ok, probs = check(ecb_icp_f)                                            # seriyanın özündəki REF_AREA=self
assert ok and not probs, probs
ok, probs = check(dict(ecb_icp_f, country="FR"))
assert not ok and any("API SORĞUSU ÖLKƏYƏ UYĞUN DEYİL" in p for p in probs), probs

bis_f = prov_finding("Mərkəzi bank siyasət faizi", "5,375", 5.375, "%", "US", "2024-01", dict(BIS_Q))
ok, probs = check(bis_f)
assert ok and not probs, probs
ok, probs = check(dict(bis_f, value="4,5", value_num=4.5))              # yanlış dəyər
assert not ok and any("API DƏYƏRİ UYĞUN DEYİL" in p for p in probs), probs
ok, probs = check(dict(bis_f, country="DE"))                            # ölkə uyğunsuzluğu
assert not ok and any("API SORĞUSU ÖLKƏYƏ UYĞUN DEYİL" in p for p in probs), probs
ok, probs = check(dict(bis_f, period="2024-02"))                        # dövr uyğunsuzluğu
assert not ok and any("API SORĞUSU DÖVRƏ UYĞUN DEYİL" in p for p in probs), probs
print("verifier data_query: OK")

# --- verifier tam dövrdə (verify()): düzgün yuvarlaqlaşdırılmış API tapıntısı keçir, yanlış dəyər düşür
def integrated(finding):
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        reports = base / "reports"
        reports.mkdir(parents=True)
        dims = ["market_size", "growth", "segments", "customers", "competitors", "pricing",
                "channels", "regulation", "trade", "entry_barriers", "trends", "risks"]
        items = {d: {"status": "found"} for d in dims}
        items["market_size"] = {"status": "partial", "searched": ["sınaq: rəsmi statistika", "sınaq: sahə assosiasiyası"],
                                "languages": ["az", "en"]}
        (reports / "api.coverage.json").write_text(json.dumps({"type": "market", "items": items}, ensure_ascii=False), encoding="utf-8")
        (reports / "api.brief.json").write_text(json.dumps(
            {"decision": "Sınaq şirkəti bu bazara girib-girməyəcəyinə qərar verir", "criteria": ["bazar həcmi", "artım"],
             "critical_unknowns": [{"question": "Bazar nə qədərdir?", "section": "market_size", "answer": "sınaq: rəsmi dövriyyə"}]},
            ensure_ascii=False), encoding="utf-8")
        (reports / "api.critique.json").write_text(json.dumps(
            {"author": "critic",
             "assumptions": [{"text": "Tələb növbəti üç ildə indiki tempdə artacaq", "weakest": True},
                             {"text": "Tənzimləmə dəyişməyəcək"}],
             "counter_case": "Bazar artıq doymuş ola bilər: artım yalnız qiymət artımından gəlir, həcm isə sabitdir.",
             "objections": [
                 {"text": "Güclü rəqib artıq bazardadır və qiyməti aşağı sala bilər", "severity": "high",
                  "response": "rejected", "response_note": "Rəqibin payı kiçikdir və başqa seqmentdə işləyir"},
                 {"text": "Bazar həcmi tək media mənbəyinə söykənir", "severity": "medium",
                  "response": "accepted", "response_note": "Rəsmi mənbə ilə təsdiq əlavə olundu, hər iki rəqəm göstərilir"},
                 {"text": "Mövsümilik nəzərə alınmayıb", "severity": "low",
                  "response": "partially", "response_note": "Boşluqlar bölməsinə qeyd əlavə olundu, data tapılmadı"}]},
            ensure_ascii=False), encoding="utf-8")
        (reports / "api.findings.json").write_text(json.dumps([finding], ensure_ascii=False), encoding="utf-8")
        fc = {"author": "fact-checker", "checked": [
            {k: finding.get(k, "") for k in ("quote", "value", "unit", "period", "indicator", "country", "source_url")} |
            {"id": finding["id"], "verdict": "confirmed",
             "checks": {"indicator": True, "period": True, "unit": True, "country": True}}]}
        fcp = reports / "api.factcheck.json"
        fcp.write_text(json.dumps(fc, ensure_ascii=False), encoding="utf-8")
        V.factcheck_receipt(fcp)
        md = ("# ÜDM artımı\n\nTarix: 2026-11-26\n\n## Xülasə\n%s-ci ildə ÜDM artımı %s%% olub.\n\n"
              "## Əsas rəqəmlər\n| Göstərici | Dəyər | Dövr | Mənbə |\n|---|---|---|---|\n"
              "| ÜDM artımı | %s%% | %s | [IMF](%s) |\n\n"
              "## Tənqid və əks mövqe\n"
              "Ən zəif fərziyyə tələbin növbəti üç ildə indiki tempdə artacağıdır. Əks mövqe: bazar artıq doymuş ola bilər, "
              "artım yalnız qiymət artımından gəlir, həcm isə sabitdir. Əsas etirazlar: güclü rəqib qiyməti aşağı sala bilər "
              "(rədd edildi, rəqibin payı kiçikdir), bazar həcmi tək media mənbəyinə söykənir (qəbul edildi, rəsmi mənbə əlavə "
              "olundu), mövsümilik nəzərə alınmayıb (qismən).\n"
              % (finding["period"], finding["value"], finding["value"], finding["period"], finding["source_url"]))
        (reports / "api.md").write_text(md, encoding="utf-8")
        out = io.StringIO()
        old = {k: os.environ.get(k) for k in ("VERIFY_LEGACY_MD", "VERIFY_TODAY")}
        os.environ["VERIFY_LEGACY_MD"] = "1"
        os.environ["VERIFY_TODAY"] = "2026-11-26"
        V.LIVE = False
        try:
            rc = V.verify(reports / "api.md", delay=0, out=out)
        finally:
            for k, v in old.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v
        return rc, out.getvalue()

good = dict(imf_finding("4,2", 4.2, period="2024"), id="udm_artimi")
rc, out = integrated(good)
assert rc == 0 and "YOXLAMA KEÇDİ" in out and "1/1 fakt təsdiqləndi" in out, out
bad = dict(imf_finding("1,5", 1.5, period="2025"), id="udm_artimi")
rc, out = integrated(bad)
assert rc == 1 and "API DƏYƏRİ UYĞUN DEYİL" in out, out
print("verifier tam dövr (verify): OK")
print("api_data: OK")
