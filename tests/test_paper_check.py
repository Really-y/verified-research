"""paper_check: DOI çıxarılması, təmiz/geri çağırılmış məqalə, OA PDF və statuslar (oflayn fixture-lərlə)."""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.error
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
FIXTURES = ROOT / "tests" / "fixtures" / "papers"
sys.path.insert(0, str(SCRIPTS))
import paper_check as P

assert P.extract_dois([
    "https://doi.org/10.1038/nature12373",
    "https://www.nature.com/articles/10.1038/nature12373?x=1",
    "https://journals.sagepub.com/doi/10.1177/1758835919874651",
    "doi:10.1000/xyz.",
    "10.1038/nature12373",
]) == ["10.1038/nature12373", "10.1177/1758835919874651", "10.1000/xyz"]
try:
    P.extract_dois(["https://example.com/no-doi"])
    assert False
except P.PaperLookupError:
    pass
print("DOI çıxarılması: OK")

code, label, rc = P.classify([])
assert (code, label, rc) == ("clean", "TƏMİZ", 0)
code, label, rc = P.classify([{"type": "correction"}])
assert (code, label, rc) == ("correction", "DÜZƏLİŞ VAR (correction)", 0)
code, label, rc = P.classify([{"type": "expression_of_concern"}])
assert (code, label, rc) == ("concern", "NARAHATLIQ BƏYANI (expression of concern)", 2)
code, label, rc = P.classify([{"type": "retraction"}])
assert (code, label, rc) == ("retracted", "GERİ ÇAĞIRILIB (retracted)", 2)
code, label, rc = P.classify([{"type": "withdrawal"}])
assert (code, label, rc) == ("retracted", "GERİ ÇAĞIRILIB (retracted)", 2)
for variant in ("expression_of_concern", "expression-of-concern", "Expression Of Concern", "EXPRESSION_OF_CONCERN"):
    assert P.norm_type(variant) == "expression-of-concern", variant
    assert P.classify([{"type": variant}])[:1] == ("concern",), variant
for title in ("RETRACTED: X", "Retracted Article: X", "WITHDRAWN: X", "retracted: x"):
    found = P.collect_notices("10.1000/x", {"DOI": "10.1000/x", "title": [title]}, {"message": {"items": []}})
    assert len(found) == 1 and found[0]["type"] == "retraction" and found[0]["source"] == "title", (title, found)
assert P.collect_notices("10.1000/x", {"DOI": "10.1000/x", "title": ["A paper about retracted studies"]},
                         {"message": {"items": []}}) == []
# başqa DOI-ni hədəfləyən bildiriş (filtr cavabında olsa da) bu məqaləyə yazılmır
assert P.collect_notices("10.1000/clean", {"DOI": "10.1000/clean", "title": ["Clean"]},
                         {"message": {"items": [{"DOI": "10.1000/notice", "title": ["Retraction of another paper"],
                                                 "update-to": [{"DOI": "10.1000/other", "type": "retraction"}]}]}}) == []
print("status təsnifatı: OK")


def run(args, extra_env=None):
    env = os.environ.copy()
    env["VERIFIED_RESEARCH_API_FIXTURES"] = str(FIXTURES)
    env.pop("UNPAYWALL_EMAIL", None)
    if extra_env:
        env.update(extra_env)
    return subprocess.run([sys.executable, str(SCRIPTS / "paper_check.py")] + args,
                          capture_output=True, text=True, env=env)


r = run(["10.1038/nature12373"])
assert r.returncode == 0, r.stderr
assert "Status: TƏMİZ" in r.stdout and "Nanometre-scale thermometry" in r.stdout
assert "https://pmc.ncbi.nlm.nih.gov/articles/PMC4221854/pdf/nihms636072.pdf" in r.stdout
r = run(["https://doi.org/10.1038/nature12373", "--json"])
assert r.returncode == 0, r.stderr
data = json.loads(r.stdout)
assert len(data) == 1 and data[0]["status_code"] == "clean"
assert data[0]["doi"] == "10.1038/nature12373" and data[0]["year"] == 2013
assert data[0]["oa"]["is_oa"] is True
assert data[0]["oa"]["url_for_pdf"] == "https://pmc.ncbi.nlm.nih.gov/articles/PMC4221854/pdf/nihms636072.pdf"
print("təmiz OA məqalə: OK")

r = run(["https://journals.sagepub.com/doi/10.1177/1758835919874651", "--json"])
assert r.returncode == 2, (r.returncode, r.stderr)
data = json.loads(r.stdout)
assert data[0]["status_code"] == "retracted"
assert data[0]["status"] == "GERİ ÇAĞIRILIB (retracted)"
assert len(data[0]["notices"]) == 1
n = data[0]["notices"][0]
assert n["type"] == "retraction" and n["doi"] == "10.1177/17588359211061903" and n["date"] == "2021-12-15"
r = run(["10.1177/1758835919874651"])
assert r.returncode == 2 and "GERİ ÇAĞIRILIB (retracted)" in r.stdout
assert "10.1177/17588359211061903" in r.stdout
print("geri çağırılmış məqalə: OK")

r = run(["10.1126/science.1255484", "--json"])
assert r.returncode == 0, r.stderr
data = json.loads(r.stdout)
assert data[0]["status_code"] == "clean" and data[0]["oa"]["is_oa"] is False
assert data[0]["oa"]["url_for_pdf"] is None
print("qapalı (OA olmayan) məqalə: OK")

r = run(["10.9999/doesnotexist"])
assert r.returncode == 1
print("fixture yoxdur / axtarış xətası: OK")

# (a) Wakefield: updated-by-də retraction var, filter=updates: fixture-i YOXDUR.
r = run(["10.1016/S0140-6736(97)11096-0", "--json"])
assert r.returncode == 2, (r.returncode, r.stdout, r.stderr)
data = json.loads(r.stdout)
assert data[0]["status_code"] == "retracted"
assert len(data[0]["warnings"]) == 1 and "Crossref updates" in data[0]["warnings"][0]
assert any(n["type"] == "retraction" and n["doi"] == "10.1016/s0140-6736(10)60175-4" and n["date"] == "2010-02-06"
           and n["source"] == "retraction-watch" for n in data[0]["notices"]), data[0]["notices"]
r = run(["10.1016/S0140-6736(97)11096-0"])
assert r.returncode == 2 and "GERİ ÇAĞIRILIB (retracted)" in r.stdout and "XƏBƏRDARLIQ: " in r.stdout
print("Wakefield updated-by + çatışmayan filter: OK")

# (b) Surgisphere tərzi: expression_of_concern (alt xətt) -> concern, çıxış 2.
r = run(["10.1016/S0140-6736(20)31180-6", "--json"])
assert r.returncode == 2, (r.returncode, r.stdout, r.stderr)
data = json.loads(r.stdout)
assert data[0]["status_code"] == "concern" and data[0]["warnings"] == []
assert data[0]["notices"][0]["type"] == "expression-of-concern"
assert data[0]["notices"][0]["doi"] == "10.1016/s0140-6736(20)31290-3" and data[0]["notices"][0]["date"] == "2020-06-03"
print("Surgisphere expression_of_concern: OK")

# (c) Yalnız başlıq prefiksi ilə retraction.
r = run(["10.1000/titleonly.1", "--json"])
assert r.returncode == 2, (r.returncode, r.stdout, r.stderr)
data = json.loads(r.stdout)
assert data[0]["status_code"] == "retracted" and data[0]["warnings"] == []
assert len(data[0]["notices"]) == 1
assert data[0]["notices"][0]["type"] == "retraction" and data[0]["notices"][0]["source"] == "title"
print("başlıq-prefiksi retraction: OK")

# Təmiz məqalə + çatışmayan istəkli sorğular: xəbərdarlıqlarla çıxış 1 (2 yoxdur).
with tempfile.TemporaryDirectory() as d:
    work_key = hashlib.sha256(P.work_url("10.1038/nature12373", "research-bot@example.org").encode()).hexdigest()[:24] + ".json"
    shutil.copy(FIXTURES / work_key, Path(d) / work_key)
    r = run(["10.1038/nature12373", "--json"], {"VERIFIED_RESEARCH_API_FIXTURES": d})
    assert r.returncode == 1, (r.returncode, r.stdout, r.stderr)
    data = json.loads(r.stdout)
    assert data[0]["status_code"] == "clean" and len(data[0]["warnings"]) == 2
print("təmiz + xəbərdarlıqlar: OK")

assert P.work_url("10.1038/nature12373", "test@example.org") == \
    "https://api.crossref.org/works/10.1038/nature12373?mailto=test@example.org"
assert P.notices_url("10.1038/nature12373", "test@example.org") == \
    "https://api.crossref.org/works?filter=updates:10.1038/nature12373&mailto=test@example.org"
assert "mailto:test@example.org" in P.user_agent("test@example.org")
print("mailto polite-pool: OK")


class FakeResp:
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read(self):
        return b'{"ok": true}'


def http_error(code, headers=None):
    return urllib.error.HTTPError("https://example.org/x", code, "err", headers or {}, None)


P._last_request = 0.0
with mock.patch.object(P, "fixtures_dir", return_value=None), \
     mock.patch.object(P.urllib.request, "urlopen",
                       side_effect=[http_error(429, {"Retry-After": "7"}), FakeResp()]) as urlopen_mock, \
     mock.patch.object(P.time, "sleep") as sleep_mock:
    assert P.fetch_json("https://example.org/x", "test@example.org") == {"ok": True}
    assert urlopen_mock.call_count == 2
    assert [c.args[0] for c in sleep_mock.call_args_list] == [7]
    assert "mailto:test@example.org" in urlopen_mock.call_args_list[0][0][0].get_header("User-agent")

P._last_request = 0.0
with mock.patch.object(P, "fixtures_dir", return_value=None), \
     mock.patch.object(P.urllib.request, "urlopen",
                       side_effect=[http_error(503, {"Retry-After": "999"}), FakeResp()]), \
     mock.patch.object(P.time, "sleep") as sleep_mock:
    assert P.fetch_json("https://example.org/x", "test@example.org") == {"ok": True}
    assert [c.args[0] for c in sleep_mock.call_args_list] == [30]

P._last_request = 0.0
with mock.patch.object(P, "fixtures_dir", return_value=None), \
     mock.patch.object(P.urllib.request, "urlopen", side_effect=http_error(429)) as urlopen_mock, \
     mock.patch.object(P.time, "sleep") as sleep_mock:
    try:
        P.fetch_json("https://example.org/x", "test@example.org")
        assert False
    except P.PaperLookupError as e:
        assert "HTTP 429" in str(e)
    assert urlopen_mock.call_count == 4
    assert [c.args[0] for c in sleep_mock.call_args_list] == [2, 5, 10]
print("429/Retry-After yenidən cəhd: OK")

with tempfile.TemporaryDirectory() as d:
    Path(d, ".env").write_text("SECRET_KEY=gizli\nUNPAYWALL_EMAIL=test@example.org\n", encoding="utf-8")
    old = os.getcwd()
    saved = os.environ.pop("VERIFIED_RESEARCH_API_FIXTURES", None)
    saved_email = os.environ.pop("UNPAYWALL_EMAIL", None)
    try:
        os.chdir(d)
        assert P.unpaywall_email() == "test@example.org"
    finally:
        os.chdir(old)
        if saved is not None:
            os.environ["VERIFIED_RESEARCH_API_FIXTURES"] = saved
        if saved_email is not None:
            os.environ["UNPAYWALL_EMAIL"] = saved_email
print(".env oxunması: OK")
print("paper_check: OK")
