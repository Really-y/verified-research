"""snowball.py: OpenAlex istinad zənciri (oflayn fixture-lərlə)."""
import json
import os
import subprocess
import sys
import tempfile
import urllib.error
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
LIVE_FIXTURES = ROOT / "tests" / "fixtures" / "openalex"
SYNTH_FIXTURES = LIVE_FIXTURES / "synthetic"
sys.path.insert(0, str(SCRIPTS))
import snowball as S


def run(args, fixtures=SYNTH_FIXTURES, extra_env=None):
    env = os.environ.copy()
    env["VERIFIED_RESEARCH_OPENALEX_FIXTURES"] = str(fixtures)
    env.pop("VERIFIED_RESEARCH_OPENALEX_MAILTO", None)
    if extra_env:
        env.update(extra_env)
    return subprocess.run([sys.executable, str(SCRIPTS / "snowball.py")] + args,
                          capture_output=True, text=True, env=env)


# URL qurma: mailto standart olaraq YOXDUR, env veriləndə əlavə olunur
_old_mailto = os.environ.pop("VERIFIED_RESEARCH_OPENALEX_MAILTO", None)
try:
    url = S.seed_url("doi", "10.5555/seed")
    assert "mailto=" not in url and "select=" in url
    os.environ["VERIFIED_RESEARCH_OPENALEX_MAILTO"] = "user@example.org"
    assert "mailto=user@example.org" in S.seed_url("doi", "10.5555/seed")
finally:
    os.environ.pop("VERIFIED_RESEARCH_OPENALEX_MAILTO", None)
    if _old_mailto is not None:
        os.environ["VERIFIED_RESEARCH_OPENALEX_MAILTO"] = _old_mailto
assert S.classify_input("https://doi.org/10.5555/seed") == ("doi", "10.5555/seed")
assert S.classify_input("W100") == ("id", "W100")
assert S.classify_input("https://openalex.org/W100") == ("id", "W100")
assert S.classify_input("Seed Review") == ("search", "Seed Review")
_w = [{"id": "https://openalex.org/W1", "display_name": "Living income", "publication_year": 2021, "cited_by_count": 5, "doi": "https://doi.org/10.1/a", "type": "article",
       "abstract_inverted_index": {"Farmers": [0], "earn": [1], "less": [2, 4], "and": [3]}}, {"id": "https://openalex.org/W2", "display_name": "Old", "is_retracted": True}]
with mock.patch.object(S, "fetch_json", return_value={"results": _w}) as _f:
    _o = S.topic_search("living income", 5, 2020)
assert "Farmers earn less and less" in _o and "[GERİ ÇƏKİLİB] Old" in _o and "2 məqalə" in _o, _o
assert "from_publication_date:2020-01-01" in _f.call_args[0][0] and "per-page=5" in _f.call_args[0][0]
print("snowball giriş/URL: OK")

# DOI girişi, hər iki istiqamət, JSON forması, dedupe, sıralama, bayraqlar
r = run(["10.5555/seed", "--mode", "both", "--max", "25", "--json"])
assert r.returncode == 0, (r.returncode, r.stderr)
data = json.loads(r.stdout)
for key in ("query", "mode", "depth", "since", "max", "seed", "directions", "layers", "total_found", "results"):
    assert key in data, key
assert data["mode"] == "both" and data["depth"] == 1 and data["max"] == 25
assert data["seed"] == {
    "id": "W100", "openalex_id": "https://openalex.org/W100",
    "doi": "10.5555/seed", "title": "Seed Review", "year": 2015, "is_retracted": False, "type": "review",
}, data["seed"]
assert len(data["results"]) == 8, [x["title"] for x in data["results"]]
for item in data["results"]:
    for key in ("rank", "id", "openalex_id", "doi", "doi_url", "title", "year", "venue",
                "cited_by_count", "type", "is_retracted", "preprint", "oa_pdf_url",
                "overlap", "score", "labels"):
        assert key in item, (key, item)
    assert item["doi_url"] == ("https://doi.org/" + item["doi"] if item["doi"] else "")
assert [x["rank"] for x in data["results"]] == list(range(1, len(data["results"]) + 1))
# DOI üzrə dublikat (W101/W201) və istiqamətlər arası təkrar bir nəticəyə birləşir
dup = [x for x in data["results"] if x["doi"] == "10.5555/dup"]
assert len(dup) == 1, dup
assert dup[0]["title"] == "Backbone Paper" and dup[0]["oa_pdf_url"] == "https://example.org/backbone.pdf"
# sıralama: ən çox sitat alan birinci; eyni sitatlılarda yeni il qabaqda
assert data["results"][0]["title"] == "Older Popular"
titles = [x["title"] for x in data["results"]]
assert titles.index("Fresh Citing Paper") < titles.index("Citing Review"), titles
# geri çağırma və preprint işarələri
retracted = [x for x in data["results"] if x["title"] == "Retracted Study"]
assert len(retracted) == 1 and retracted[0]["is_retracted"] is True
assert "GERİ ÇƏKİLİB" in retracted[0]["labels"]
preprints = {x["title"] for x in data["results"] if x["preprint"]}
assert {"Preprint Study", "Citing Preprint"} <= preprints, preprints
for item in data["results"]:
    if item["preprint"]:
        assert "PREPRINT" in item["labels"] and item["type"] == "preprint"
print("DOI/JSON/dedupe/sıralama/bayraq: OK")

# overlap: eyni sitat/il olduqda bir neçə seed ilə əlaqəli iş daha yüksək bal alır
base = {"cited_by_count": 10, "year": 2020, "_connections": {"W1"}}
more = {"cited_by_count": 10, "year": 2020, "_connections": {"W1", "W2"}}
assert S.rank_score(more, current_year=2026) > S.rank_score(base, current_year=2026)
assert S.rank_score({"cited_by_count": 100, "year": 2024, "_connections": {"W1"}}, 2026) > \
    S.rank_score({"cited_by_count": 100, "year": 2000, "_connections": {"W1"}}, 2026)
print("overlap/təzəlik balı: OK")

# OpenAlex ID girişi
r = run(["W100", "--mode", "both", "--json"])
assert r.returncode == 0, r.stderr
data_id = json.loads(r.stdout)
assert data_id["seed"]["id"] == "W100" and len(data_id["results"]) == 8
# başlıq axtarışı girişi (yalnız geri)
r = run(["Seed Review", "--mode", "back", "--json"])
assert r.returncode == 0, r.stderr
data_title = json.loads(r.stdout)
assert data_title["seed"]["id"] == "W100" and len(data_title["results"]) == 5
assert all(x["id"] != "W106" for x in data_title["results"])
# DOI URL girişi
r = run(["https://doi.org/10.5555/seed", "--mode", "back", "--json"])
assert r.returncode == 0 and json.loads(r.stdout)["seed"]["id"] == "W100"
print("W-id/başlıq/DOI URL girişləri: OK")

# --since və --max
r = run(["10.5555/seed", "--mode", "forward", "--since", "2022", "--max", "25", "--json"])
assert r.returncode == 0, r.stderr
since_data = json.loads(r.stdout)
assert since_data["since"] == 2022 and len(since_data["results"]) == 3, since_data["results"]
assert all(x["year"] >= 2022 for x in since_data["results"])
r = run(["10.5555/seed", "--mode", "back", "--max", "2", "--json"])
assert r.returncode == 0
assert len(json.loads(r.stdout)["results"]) == 2
print("--since/--max: OK")

# insan oxunaqlı cədvəl
r = run(["10.5555/seed", "--mode", "both", "--max", "25"])
assert r.returncode == 0, r.stderr
out = r.stdout
for needle in ("Başlıq", "Sitat", "DOI", "OA PDF", "Növ", "GERİ ÇƏKİLİB", "PREPRINT",
               "[GERİ ÇƏKİLİB] Retracted Study", "https://doi.org/10.5555/dup"):
    assert needle in out, (needle, out)
print("cədvəl çıxışı: OK")

# real NumPy fixture-i (qeydə alınmış, kəsilmiş) oflayn işləyir
r = run(["10.1038/s41586-020-2649-2", "--mode", "both", "--max", "10", "--json"], fixtures=LIVE_FIXTURES)
assert r.returncode == 0, (r.returncode, r.stderr)
live = json.loads(r.stdout)
assert live["seed"]["title"] == "Array programming with NumPy" and live["seed"]["id"] == "W3035965352"
assert len(live["results"]) == 10
assert any(x["preprint"] for x in live["results"])
print("NumPy canlı fixture: OK")

# şəbəkə xətası mesajı
env_backup = os.environ.pop("VERIFIED_RESEARCH_OPENALEX_FIXTURES", None)
try:
    with mock.patch.object(S.urllib.request, "urlopen", side_effect=urllib.error.URLError("offline")):
        try:
            S.fetch_json("https://api.openalex.org/works?x=1")
            raise AssertionError("şəbəkə xətası gözlənilirdi")
        except S.SnowballError as e:
            assert "şəbəkə xətası" in str(e), e
    # 429/5xx yenidən cəhd və sonra HTTP xətası
    err = urllib.error.HTTPError("https://api.openalex.org/works?x=1", 503, "x", {}, None)
    with mock.patch.object(S.urllib.request, "urlopen", side_effect=err), mock.patch.object(S.time, "sleep"):
        try:
            S.fetch_json("https://api.openalex.org/works?x=1")
            raise AssertionError("HTTP 503 gözlənilirdi")
        except S.SnowballError as e:
            assert "HTTP 503" in str(e), e
finally:
    if env_backup is not None:
        os.environ["VERIFIED_RESEARCH_OPENALEX_FIXTURES"] = env_backup

# fixture yoxdursa aydın mesaj
with tempfile.TemporaryDirectory() as tmp:
    r = run(["10.5555/seed"], fixtures=Path(tmp))
    assert r.returncode == 1 and "fixture tapılmadı" in r.stderr, (r.returncode, r.stderr)
print("xəta mesajları: OK")
print("snowball: BÜTÜN SINAQLAR KEÇDİ")
assert S.classify_input("10.1002/(SICI)1097-4571(199806)49:8<693::AID-ASI4>3.0.CO;2-O") == \
    ("doi", "10.1002/(SICI)1097-4571(199806)49:8<693::AID-ASI4>3.0.CO;2-O")   # SICI DOI "<" ilə kəsilməməlidir
print("snowball SICI: OK")
