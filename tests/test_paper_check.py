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

# arXiv: link, versiya, köhnə ID və alt bölmə eyni DOI-yə gəlir (DataCite DOI-si versiyasızdır).
assert P.extract_dois([
    "https://arxiv.org/abs/2601.13217v2", "https://arxiv.org/pdf/2601.13217.pdf", "https://www.arxiv.org/html/2601.13217v1",
    "https://doi.org/10.48550/arXiv.2601.13217", "10.48550/arxiv.2601.13217v2",
    "http://arxiv.org/abs/hep-th/9901001v3", "10.48550/arXiv.hep-th/9901001", "https://arxiv.org/abs/math.GT/0309136",
    "https://arxiv.org/abs/cond-mat.mes-hall/0102536",
]) == ["10.48550/arXiv.2601.13217", "10.48550/arXiv.hep-th/9901001", "10.48550/arXiv.math/0309136",
       "10.48550/arXiv.cond-mat/0102536"]

r = run(["https://arxiv.org/abs/2601.13217v2", "--json"])
assert r.returncode == 0, (r.returncode, r.stdout, r.stderr)
p = json.loads(r.stdout)[0]
assert (p["registry"], p["type"], p["year"], p["status_code"]) == ("DataCite", "preprint", 2026, "clean")
assert p["title"].startswith("Beyond Single-shot Writing") and p["warnings"] == []
assert [(j["doi"], j["registry"], j["status_code"]) for j in p["published"]] == \
    [("10.18653/v1/2026.acl-long.609", "Crossref", "clean")]
r = run(["10.48550/arXiv.2601.13217"])
assert r.returncode == 0 and "PREPRINT: " in r.stdout and "Reyestr: DataCite (arXiv)" in r.stdout
assert "Jurnal versiyası: 10.18653/v1/2026.acl-long.609" in r.stdout
print("arXiv preprinti + jurnal versiyası: OK")

# DataCite Zenodo nüsxəsini də IsVersionOf kimi verir: o, jurnal versiyası deyil və rəqəm üçün tövsiyə olunmur.
r = run(["https://arxiv.org/abs/2612.40526"])
assert r.returncode == 0 and "Başqa nüsxə" in r.stdout and "10.5281/zenodo.25580230" in r.stdout, r.stdout
assert "Jurnal versiyası" not in r.stdout and "jurnal versiyasından götür" not in r.stdout
for doi, kind, journal, expected in (
        ("10.1/x", "journal-article", "Nature", True), ("10.4230/lipics.itcs.2023.1", "ConferencePaper", "LIPIcs, Volume 251", True),
        ("10.5281/zenodo.1", "JournalArticle", "", False), ("10.1101/2025.08.06.668889", "posted-content", "", False),
        ("10.2139/ssrn.1", "journal-article", "SSRN Electronic Journal", False), ("10.13140/rg.2.2.1", "Text", "", False),
        ("10.12688/f1000research.176328.1", "journal-article", "F1000Research", False)):
    assert P.is_publication({"doi": doi, "type": kind, "journal": journal}) is expected, doi

# Jurnal DOI-si bütöv götürülür ("<" və ">" DOI-nin hissəsidir), yoxsa Crossref yoxlaması 404 ilə buraxılır.
r = run(["https://arxiv.org/abs/quant-ph/9605034", "--json"])
assert r.returncode == 0, (r.returncode, r.stdout, r.stderr)
p = json.loads(r.stdout)[0]["published"]
assert [(j["doi"], j["status_code"], j["journal_version"]) for j in p] == \
    [("10.1002/(sici)1521-3978(199806)46:4/5<493::aid-prop493>3.0.co;2-p", "clean", True)]
seen = []
with mock.patch.object(P, "fetch_json", return_value={"data": {"attributes": {"relatedIdentifiers": [
        {"relationType": "IsVersionOf", "relatedIdentifier": i} for i in ("10.1140/epjh/e2013-40037-6.", "https://doi.org/10.1/y")]}}}), \
     mock.patch.object(P, "fetch_paper", side_effect=lambda d, e: seen.append(d) or {
         "doi": d, "type": "journal-article", "journal": "J", "notices": [], "warnings": []}):
    P.fetch_datacite("10.48550/arXiv.1311.2763", "test@example.org")
assert seen == ["10.1140/epjh/e2013-40037-6", "10.1/y"], seen
print("nəşr və başqa nüsxə ayrılır, DOI bütövdür: OK")

# Çıxarılmış preprint: şərhdə "withdrawn" sözü yoxdur, yalnız DataCite tarixinin növü bunu deyir.
r = run(["https://arxiv.org/abs/nlin/0505007", "--json"])
assert r.returncode == 2, (r.returncode, r.stdout, r.stderr)
p = json.loads(r.stdout)[0]
assert p["status_code"] == "retracted" and p["notices"][0]["type"] == "withdrawal", p
assert "withdrawn" not in p["comment"].lower() and p["oa"]["url_for_pdf"] is None

# Preprint yerindədir, jurnal versiyası geri çağırılıb.
r = run(["10.48550/arXiv.1901.99999"])
assert r.returncode == 2 and "GERİ ÇAĞIRILIB" in r.stdout and "10.1177/17588359211061903" in r.stdout, r.stdout
assert "jurnal versiyasından götür" not in r.stdout


def dates(*types):
    return {"dates": [{"date": "2008-0%d-01" % (i + 1), "dateType": t} for i, t in enumerate(types)]}


assert P.datacite_notices("10.1/x", dates("Submitted", "Withdrawn"), [])
assert P.datacite_notices("10.1/x", dates("Submitted", "Withdrawn", "Submitted"), []) == []   # sonradan bərpa olunub
# arXiv-dəki real şərhlər
for text in ("This paper has been withdrawn by the author due to an error in Theorem 1", "Withdrawn", "4 pages,paper withdrawn",
             "arXiv admin note: This submission has been withdrawn by arXiv administrators due to incorrect authorship"):
    assert P.datacite_notices("10.1/x", dates("Submitted"), [text]), text
for text in ("This manuscript supersedes arXiv:2510.26642, which has been withdrawn with the agreement of all its authors",
             "Accepted for publication in ApJ. Some authors have withdrawn from the author list",
             "The first version of the paper was withdrawn due to a problem with a scaling argument",
             "9 pages. This paper was withdrawn from the IJCAI 2025 proceedings", "Withdrawn from peer review due to lack of time",
             "Revised and corrected version of the paper withdrawn in June 2011", "The main claim of v1-v3 is withdrawn"):
    assert P.datacite_notices("10.1/x", dates("Submitted"), [text]) == [], text
# arXiv çıxarılmanı özü qeyd etməyə başlayandan sonra mətn həlledici deyil: şərh köhnə qala bilər, məqalə bərpa olunub.
recent = {"dates": [{"date": "2010-03-01T00:00:00Z", "dateType": "Submitted"}]}
assert P.datacite_notices("10.1/x", recent, ["This paper has been withdrawn by the authors"]) == []
r = run(["https://arxiv.org/abs/1105.2328"])   # "Withdrawn by author ...; Repairs made and Revision posted"
assert r.returncode == 0 and "Status: TƏMİZ" in r.stdout and "QEYD: müəllifin mətnində" in r.stdout, r.stdout
assert "arxiv.org/pdf/1105.2328" in r.stdout
# Müəllif yalnız şərhdə yazıb, arXiv-də çıxarılmış versiya yoxdur: məqalə bərpa olunmayıb, istifadə etmək olmaz.
r = run(["https://arxiv.org/abs/1805.07837"])
assert r.returncode == 2 and "GERİ ÇAĞIRILIB" in r.stdout and "arxiv.org/pdf" not in r.stdout, r.stdout
version = lambda *kinds: "".join("<version version=\"v1\"><source_type>%s</source_type></version>" % k for k in kinds).encode()
for xml, expected in ((version("D", "I", "D"), True), (version("D", "D"), False), (version("D", "I"), False)):
    with mock.patch.object(P, "fetch_raw", return_value=xml):
        assert P.arxiv_restored("10.48550/arXiv.1", None) is expected, xml
# Tarixçə oxunmursa, "TƏMİZ" səssiz verilmir: xəbərdarlıq və çıxış kodu 1.
with mock.patch.object(P, "arxiv_restored", side_effect=P.PaperLookupError("HTTP 503", 503)):
    p = P.fetch_datacite("10.48550/arXiv.1805.07837", None)
assert p["warnings"] and p["withdrawn_text"] and not p["notices"], p
print("çıxarılmış preprint: OK")

# Crossref 404 verəndə DataCite cavab verir (Zenodo); başqa xətada (məs. 500) DataCite-ə keçilmir.
r = run(["10.5281/zenodo.3233118"])
assert r.returncode == 0 and "Reyestr: DataCite (Zenodo)" in r.stdout and "PREPRINT" not in r.stdout, r.stdout
assert "Açıq giriş (OA): bilinmir" in r.stdout and "Jurnal versiyası" not in r.stdout
with mock.patch.object(P, "fetch_json", side_effect=P.PaperLookupError("HTTP 500", 500)) as fetch_mock:
    try:
        P.fetch_paper("10.5281/zenodo.3233118", "test@example.org")
        assert False
    except P.PaperLookupError:
        assert fetch_mock.call_count == 1
print("DataCite ehtiyat reyestri: OK")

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
