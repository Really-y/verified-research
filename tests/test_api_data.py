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
assert A.canonical_url(IMF_Q) == IMF_URL
assert A.canonical_url(WB_Q) == WB_URL
assert A.iso3_to_iso2("AZE") == "AZ" and A.iso2_to_iso3("GE") == "GEO" and A.iso3_to_iso2("KAZ") == "KZ"
assert A.query_country_iso2(IMF_Q) == "AZ" and A.query_country_iso2(WB_Q) == "AZ"
assert A.query_country_iso2({"provider": "worldbank", "indicator": "X", "country": "AZE", "period": "2023"}) == "AZ"
for bad_q in ({"provider": "imf", "dataset": "IMF.RES/WEO", "series": "JPN.NGDP_RPCH.A", "period": "2025"},
              {"provider": "unknown", "period": "2025"}, {"provider": "imf", "series": "AZE.X.A"}):
    try:
        A.query_country_iso2(bad_q) if bad_q.get("provider") == "imf" and bad_q.get("series") else A.canonical_url(bad_q)
        raise AssertionError("naməlum sorğu rədd edilməli idi: %s" % bad_q)
    except A.ApiError:
        pass
assert V.known_tier("api.imf.org", V.load_trusted()) == 2
assert V.known_tier("api.worldbank.org", V.load_trusted()) == 2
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

# --- fixture-lardan (real cavablar) sorğu
url, val, _ = A.run_query(IMF_Q)
assert url == IMF_URL and val == 1.4
_, val24, _ = A.run_query(dict(IMF_Q, period="2024"))
assert val24 == 4.156405
url, val, _ = A.run_query(WB_Q)
assert url == WB_URL and abs(val - 72428470588.2353) < 0.01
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
