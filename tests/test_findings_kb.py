"""findings_kb.py: yoxlanılmış tapıntıların indeksi, axtarış sıralaması, filtrlər, xəbərdarlıqlar."""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = str(ROOT / "scripts" / "findings_kb.py")
TODAY = "2026-12-20"
W = Path(tempfile.mkdtemp(prefix="kb-test-"))
REPORTS = W / "reports"
REPORTS.mkdir()
KB = W / "kb.jsonl"


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_findings(name, findings):
    p = REPORTS / (name + ".findings.json")
    p.write_text(json.dumps(findings, ensure_ascii=False, indent=1), encoding="utf-8")
    return p


def write_sidecar(name, verdict="KEÇDİ", date="2026-12-01", sha_value=None):
    fp = REPORTS / (name + ".findings.json")
    d = {"verdict": verdict, "date": date, "plugin_version": "0.6.36",
         "findings_sha256": sha_value or sha(fp)}
    (REPORTS / (name + ".verified.json")).write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")


def env(extra=None):
    e = dict(os.environ, VERIFIED_RESEARCH_KB=str(KB), VERIFY_TODAY=TODAY)
    e.update(extra or {})
    return e


def run(*args, extra_env=None):
    r = subprocess.run([sys.executable, SCRIPT] + list(args), capture_output=True, text=True,
                       env=env(extra_env), cwd=str(W))
    assert r.returncode == 0, (args, r.stdout, r.stderr)
    return r.stdout


def search_json(query, *args):
    return json.loads(run("search", query, "--json", *args))


# --- fikstürler ---
good = [
    {"id": "retail", "type": "fact", "indicator": "Pərakəndə ticarət dövriyyəsi", "value": "57,4",
     "value_num": 57400000000, "unit": "mlrd manat", "country": "AZ", "period": "2025",
     "source_url": "https://stat.gov.az/retail.pdf",
     "quote": "2025-ci ildə pərakəndə ticarət dövriyyəsi 57,4 milyard manat təşkil etmişdir.",
     "source_tier": 1, "source_org": "Dövlət Statistika Komitəsi", "context": "cədvəl 1",
     "render": "js", "data_query": {"dataset": "X", "series": "Y"}},
    {"id": "est", "type": "estimate", "indicator": "Pərakəndə ticarət dövriyyəsi (təxmin)",
     "value": "60", "country": "AZ", "period": "2025",
     "source_url": "https://stat.gov.az/retail.pdf", "quote": "Pərakəndə ticarət dövriyyəsi 60"},
    {"id": "noquote", "type": "fact", "indicator": "Pərakəndə ticarət dövriyyəsi", "value": "61",
     "country": "AZ", "period": "2025", "source_url": "https://stat.gov.az/retail.pdf"},
    {"id": "oldperiod", "type": "fact", "indicator": "Ümumi əhali", "value": "10 000", "country": "AZ",
     "period": "2020", "source_url": "https://stat.gov.az/pop.pdf",
     "quote": "Ümumi əhali 10 000 min nəfər olmuşdur.", "source_tier": 1},
]
write_findings("good", good)
write_sidecar("good")

other = [
    {"id": "ent", "type": "fact", "indicator": "Ticarət müəssisələrinin sayı", "value": "42 000",
     "country": "AZ", "period": "2024", "source_url": "https://stat.gov.az/ent.pdf",
     "quote": "Ticarət müəssisələrinin sayı 42 000 olmuşdur.", "source_tier": 2},
]
write_findings("other", other)
write_sidecar("other", date="2025-01-01")

tr = [
    {"id": "tour", "type": "fact", "indicator": "Turizm gəlirləri", "value": "12", "unit": "mlrd USD",
     "country": "TR", "period": "2025", "source_url": "https://tuik.gov.tr/tour.pdf",
     "quote": "Turizm gəlirləri 2025-ci ildə 12 milyard dollar olmuşdur.", "source_tier": 1},
]
write_findings("tr", tr)
write_sidecar("tr")

failed = [
    {"id": "bad", "type": "fact", "indicator": "Pərakəndə ticarət dövriyyəsi", "value": "999",
     "country": "AZ", "period": "2025", "source_url": "https://x/1", "quote": "999 dövriyyə"},
]
write_findings("failed", failed)
write_sidecar("failed", verdict="UĞURSUZ")

edited_old = [
    {"id": "ed", "type": "fact", "indicator": "Pərakəndə ticarət dövriyyəsi", "value": "111",
     "country": "AZ", "period": "2025", "source_url": "https://x/2", "quote": "111 dövriyyə"},
]
fp = write_findings("edited", edited_old)
old_hash = sha(fp)
write_sidecar("edited", sha_value=old_hash)
edited_new = [dict(edited_old[0], value="222")]
write_findings("edited", edited_new)   # yoxlamadan sonra dəyişilib

# --- indeks ---
out = run("index", str(REPORTS))
assert KB.exists(), out
entries = [json.loads(l) for l in KB.read_text(encoding="utf-8").splitlines() if l.strip()]
assert len(entries) == 4, entries
assert {e["report"] for e in entries} == {"good", "other", "tr"}, {e["report"] for e in entries}
assert not {e["value"] for e in entries} & {"999", "111", "222", "60", "61"}, entries
retail = next(e for e in entries if e["indicator"] == "Pərakəndə ticarət dövriyyəsi")
for k in ("indicator", "value", "value_num", "unit", "country", "period", "source_url", "quote",
          "source_tier", "source_org", "context", "render", "data_query", "report", "verified_date"):
    assert k in retail, (k, retail)
assert retail["value_num"] == 57400000000 and retail["report"] == "good"
assert retail["verified_date"] == "2026-12-01" and retail["render"] == "js"
assert retail["data_query"] == {"dataset": "X", "series": "Y"}

# --kb env-dən üstündür
other_kb = W / "other-kb.jsonl"
run("index", str(REPORTS), "--kb", str(other_kb))
assert other_kb.exists() and len(other_kb.read_text(encoding="utf-8").splitlines()) == 4
assert len(KB.read_text(encoding="utf-8").splitlines()) == 4

# --- axtarış sıralaması ---
res = search_json("pərakəndə ticarət dövriyyəsi")["results"]
assert len(res) >= 2, res
assert res[0]["indicator"] == "Pərakəndə ticarət dövriyyəsi", [r["indicator"] for r in res]
assert res[1]["indicator"] == "Ticarət müəssisələrinin sayı", [r["indicator"] for r in res]
assert res[0]["score"] > res[1]["score"]
assert all(r["value"] not in ("999", "111", "222") for r in res)
assert isinstance(res[0]["age_days"], int) and res[0]["age_days"] == 19

# --- ölkə / dövr filtrləri ---
r_tr = search_json("turizm gəlirləri", "--country", "TR", "--period", "2025")["results"]
assert [r["indicator"] for r in r_tr] == ["Turizm gəlirləri"], r_tr
r_az = search_json("pərakəndə ticarət dövriyyəsi", "--country", "AZ", "--period", "2025")["results"]
assert [r["indicator"] for r in r_az] == ["Pərakəndə ticarət dövriyyəsi"], r_az
r_per = search_json("ticarət", "--period", "2024")["results"]
assert [r["indicator"] for r in r_per] == ["Ticarət müəssisələrinin sayı"], r_per

# --- köhnə yoxlama və köhnə dövr xəbərdarlığı ---
r_old = search_json("müəssisələrinin sayı")["results"]
assert r_old and any("YOXLAMA KÖHNƏDİR" in w for w in r_old[0]["warnings"]), r_old
r_fresh = search_json("müəssisələrinin sayı", "--max-age-days", "10000")["results"]
assert not any("YOXLAMA KÖHNƏDİR" in w for w in r_fresh[0]["warnings"]), r_fresh
r_year = search_json("ümumi əhali")["results"]
assert r_year and any("DÖVR KÖHNƏDİR" in w for w in r_year[0]["warnings"]), r_year

# --- mətn çıxışı: yaş, səviyyə və xatırlatma ---
text = run("search", "pərakəndə ticarət dövriyyəsi")
assert "XATIRLATMA" in text and "verify_report.py" in text and "yeni findings.json" in text, text
assert "yaş 19 gün" in text and "səviyyə 1" in text, text
assert "XƏBƏRDARLIQ" in run("search", "müəssisələrinin sayı")
j = json.loads(run("search", "pərakəndə", "--json"))
assert "verify_report.py" in j["notice"] and "findings.json" in j["notice"]

print("findings_kb: OK")
