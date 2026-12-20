"""country_sources.py: Wikidata fixture-larından AZ/DE xəritə qaralaması (şəbəkəsiz)."""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = ROOT / "tests" / "fixtures" / "wikidata"
sys.path.insert(0, str(ROOT / "scripts"))
os.environ["VERIFIED_RESEARCH_API_FIXTURES"] = str(FIXTURES)
os.environ["VERIFY_TODAY"] = "2026-11-26"
import country_sources as C  # noqa: E402


def cli(*args, fixtures=None):
    env = dict(os.environ)
    env["VERIFIED_RESEARCH_API_FIXTURES"] = str(fixtures or FIXTURES)
    env["VERIFY_TODAY"] = "2026-11-26"
    with tempfile.TemporaryDirectory() as td:
        return subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "country_sources.py"), *args],
            capture_output=True, text=True, env=env, cwd=td)


def table_rows(md):
    rows = []
    for line in md.splitlines():
        if line.startswith("|") and line.endswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            rows.append(cells)
    return rows


def body_rows(md):
    rows = table_rows(md)
    header = rows[0]
    assert header == ["Qurum", "URL", "Hansı data", "Səviyyə", "Status"], header
    out = []
    for cells in rows[2:]:
        assert len(cells) == 5, cells
        out.append({"name": cells[0], "url": cells[1], "data": cells[2],
                    "tier": cells[3], "status": cells[4]})
    return out


# --- AZ.md ilə eyni sütun sırası
az_map_header = None
for line in (ROOT / "skills/source-map/references/countries/AZ.md").read_text(encoding="utf-8").splitlines():
    if line.startswith("| Qurum |"):
        az_map_header = [c.strip() for c in line.strip().strip("|").split("|")]
        break
assert az_map_header == ["Qurum", "URL", "Hansı data", "Səviyyə", "Status"], az_map_header
generated_header = ["Qurum", "URL", "Hansı data", "Səviyyə", "Status"]
assert generated_header == az_map_header
print("country_sources sütun sırası (AZ.md ilə eyni): OK")

# --- AZ fixture-dən
r = cli("AZ")
assert r.returncode == 0, (r.returncode, r.stderr, r.stdout)
md = r.stdout
assert "Avtomatik qaralama" in md
rows = body_rows(md)
by_url = {row["url"]: row for row in rows}
stat = [row for row in rows if "stat.gov.az" in row["url"]]
cb = [row for row in rows if "cbar.az" in row["url"]]
assert stat and stat[0]["tier"] == "1", rows
assert cb and cb[0]["tier"] == "1", rows
assert "yoxlanılmayıb" in stat[0]["status"] and "Wikidata Q" in stat[0]["status"]
assert "2026-11-26" in stat[0]["status"]
assert "işləyir" not in md
assert "tapılmadı:" in md and "gömrük" in md
bse = [row for row in rows if "bse.az" in row["url"]]
assert bse and bse[0]["tier"] == "3", rows
print("country_sources AZ fixture (stat/cbar tier 1, birja tier 3, tapılmadı): OK")

# --- AZ --json
r = cli("AZ", "--json")
assert r.returncode == 0, (r.returncode, r.stderr)
res = json.loads(r.stdout)
assert res["iso2"] == "AZ" and res["country"]["qid"] == "Q227"
roles = {b["role"]: b for b in res["bodies"]}
assert roles["statistics"]["tier"] == 1 and "stat.gov.az" in roles["statistics"]["url"]
assert roles["central_bank"]["tier"] == 1 and "cbar.az" in roles["central_bank"]["url"]
assert roles["statistics"]["qid"] == "Q4146845"
assert roles["central_bank"]["qid"] == "Q190230"
assert roles["statistics"]["label_local"]  # az etiketi
assert {m["role"] for m in res["missing_roles"]} >= {"customs"}
print("country_sources AZ --json: OK")

# --- AZ --check (HTTP fixture-ları ilə): status qeyd olunur, "işləyir" yazılmır
r = cli("AZ", "--check", "--json")
assert r.returncode == 0, (r.returncode, r.stderr)
res = json.loads(r.stdout)
for b in res["bodies"]:
    assert b["check"] is not None and b["check"]["status"] is not None, b
r = cli("AZ", "--check")
assert r.returncode == 0, (r.returncode, r.stderr)
assert re.search(r"ana səhifə HTTP \d{3}", r.stdout), r.stdout
assert "işləyir" not in r.stdout
print("country_sources AZ --check (fixture HTTP statusları): OK")

# --- DE fixture-dən
r = cli("DE")
assert r.returncode == 0, (r.returncode, r.stderr, r.stdout)
rows = body_rows(r.stdout)
destatis = [row for row in rows if "destatis.de" in row["url"]]
bundesbank = [row for row in rows if "bundesbank.de" in row["url"]]
assert destatis and destatis[0]["tier"] == "1", rows
assert bundesbank and bundesbank[0]["tier"] == "1", rows
assert "işləyir" not in r.stdout
print("country_sources DE fixture (destatis/bundesbank tier 1): OK")

r = cli("DE", "--json")
assert r.returncode == 0, (r.returncode, r.stderr)
res = json.loads(r.stdout)
roles = {b["role"]: b for b in res["bodies"]}
assert "destatis.de" in roles["statistics"]["url"] and roles["statistics"]["tier"] == 1
assert "bundesbank.de" in roles["central_bank"]["url"] and roles["central_bank"]["tier"] == 1
print("country_sources DE --json: OK")

# --- --out fayla yazır
with tempfile.TemporaryDirectory() as td:
    out = Path(td) / "sources" / "AZ.md"
    env = dict(os.environ)
    env["VERIFIED_RESEARCH_API_FIXTURES"] = str(FIXTURES)
    env["VERIFY_TODAY"] = "2026-11-26"
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "country_sources.py"),
                        "AZ", "--out", str(out)], capture_output=True, text=True, env=env, cwd=td)
    assert r.returncode == 0, (r.returncode, r.stderr)
    assert out.is_file() and "stat.gov.az" in out.read_text(encoding="utf-8")
print("country_sources --out: OK")

# --- ISO2 validasiyası: yanlış format və Wikidata-da olmayan kod -> exit 2
r = cli("X1")
assert r.returncode == 2 and "tanınmır" in r.stderr, (r.returncode, r.stderr, r.stdout)
r = cli("ZZ")
assert r.returncode == 2 and "tanınmır" in r.stderr, (r.returncode, r.stderr, r.stdout)
print("country_sources ISO2 validasiyası (exit 2): OK")

# --- statistika/mərkəzi bank yoxdursa exit 1 (synthetic fixture)
def cell(value, lang=None):
    c = {"type": "literal", "value": value}
    if lang:
        c["xml:lang"] = lang
    return c


def uri(qid):
    return {"type": "uri", "value": "http://www.wikidata.org/entity/" + qid}


qq_bindings = [{
    "country": uri("Q999999"), "body": uri("Q888888"), "website": cell("https://example.com/"),
    "class": uri("Q11691"), "t": uri("Q11691"),
}]
qq_data = {"head": {"vars": []}, "results": {"bindings": qq_bindings}}
qq_labels = {"head": {"vars": []}, "results": {"bindings": [{
    "body": uri("Q888888"), "label": cell("QQ Stock Exchange", "en"),
    "jurisdiction": uri("Q999999"), "countryLabelEn": cell("QQland", "en"),
    "langCode1": cell("en"),
}]}}
with tempfile.TemporaryDirectory() as td:
    fdir = Path(td) / "fx"
    fdir.mkdir()
    for f in FIXTURES.glob("*.json"):
        shutil.copy(f, fdir / f.name)
    name = hashlib.sha256(C.sparql_url("QQ").encode("utf-8")).hexdigest()[:24] + ".json"
    (fdir / name).write_text(json.dumps(qq_data, ensure_ascii=False), encoding="utf-8")
    lname = hashlib.sha256(C.labels_url("Q999999", ["Q888888"]).encode("utf-8")).hexdigest()[:24] + ".json"
    (fdir / lname).write_text(json.dumps(qq_labels, ensure_ascii=False), encoding="utf-8")
    r = cli("QQ", "--json", fixtures=fdir)
    assert r.returncode == 1, (r.returncode, r.stderr, r.stdout)
    res = json.loads(r.stdout)
    assert [b["role"] for b in res["bodies"]] == ["stock_exchange"]
    assert {m["role"] for m in res["missing_roles"]} >= {"statistics", "central_bank"}
print("country_sources exit 1 (statistika/MB yoxdur): OK")

# --- ZZ fixture-i yoxla (boş bindings) və birbaşa parse sınağı
zz_data = json.loads((FIXTURES / (hashlib.sha256(C.sparql_url("ZZ").encode("utf-8")).hexdigest()[:24] + ".json")).read_text(encoding="utf-8"))
assert zz_data["results"]["bindings"] == []
# --- regional qurum milli mənbə kimi seçilmir; kiçik QID üstündür
_country = {"qid": "Q1033"}
_cands = [
    {"role": "gazette", "qid": "Q18164073", "url": "https://lagosstatemoj.org/test/", "jurisdictions": ["Q8673"], "direct_types": ["Q2065227"], "country_qid": "Q1033"},
    {"role": "tax", "qid": "Q120107858", "url": "https://irs.gm.gov.ng/", "jurisdictions": ["Q1033", "Q335336"], "direct_types": ["Q573607"], "country_qid": "Q1033"},
    {"role": "tax", "qid": "Q7975555", "url": "https://firs.gov.ng/", "jurisdictions": ["Q1033"], "direct_types": ["Q573607"], "country_qid": "Q1033"},
    {"role": "stock_exchange", "qid": "Q1376458", "url": "https://www.ecc.de", "jurisdictions": [], "direct_types": ["Q11691"], "country_qid": "Q1033"},
    {"role": "stock_exchange", "qid": "Q151139", "url": "https://www.boerse-frankfurt.de/", "jurisdictions": [], "direct_types": ["Q11691"], "country_qid": "Q1033"},
]
_picked, _missing = C.pick_bodies(_country, _cands)
_by = {b["role"]: b["qid"] for b in _picked}
assert "gazette" not in _by and any(m["role"] == "gazette" for m in _missing), (_by, _missing)
assert _by["tax"] == "Q7975555", _by
assert _by["stock_exchange"] == "Q151139", _by
print("country_sources regional/QID sıralaması: OK")

print("country_sources: OK")
