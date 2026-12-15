"""s2_search: Semantic Scholar cavabının işlənməsi, 429 təkrarı, açar başlığı, source_url seçimi (şəbəkəsiz)."""
import io, json, os, sys, urllib.error
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import s2_search as S

SEARCH = {"total": 2, "data": [
    {"paperId": "a1", "title": "Four-day week trial", "year": 2023, "venue": "J Org Behav",
     "publicationTypes": ["JournalArticle"], "authors": [{"name": n} for n in "ABCDE"],
     "citationCount": 40, "influentialCitationCount": 3, "openAccessPdf": {"url": "https://x.org/a.pdf"},
     "externalIds": {"DOI": "10.1002/job.1", "PubMed": "123"}, "abstract": "x" * 700},
    {"paperId": "b2", "title": "Preprint", "year": 2024, "venue": "arXiv.org", "publicationTypes": None,
     "authors": [], "citationCount": 0, "openAccessPdf": None, "externalIds": {"ArXiv": "2401.00001"},
     "abstract": None}]}

calls = []
class Resp(io.BytesIO):
    def __enter__(self): return self
    def __exit__(self, *a): pass
def fake(responses):
    def urlopen(req, timeout=0):
        calls.append(req)
        r = responses.pop(0)
        if isinstance(r, int):
            raise urllib.error.HTTPError(req.full_url, r, "x", {"Retry-After": "1"}, io.BytesIO(b"{}"))
        return Resp(json.dumps(r).encode())
    return urlopen

slept = []
S.time.sleep = slept.append
S.urllib.request.urlopen = fake([429, 503, SEARCH])
total, res = S.search("four day week", key="K", limit=500, year="2015-", types="Review", min_citations=5)
assert total == 2 and len(res) == 2, res
q = calls[-1].full_url
assert "limit=100" in q and "year=2015-" in q and "publicationTypes=Review" in q and "minCitationCount=5" in q, q
assert calls[-1].get_header("X-api-key") == "K"
assert len(calls) == 3 and len(slept) == 2, (calls, slept)            # iki xəta, iki gözləmə
a, b = res
assert a["source_url"] == "https://doi.org/10.1002/job.1" and a["pmid"] == "123" and not a["preprint"]
assert a["authors"] == ["A", "B", "C", "et al. (5)"] and a["abstract"].endswith("…") and len(a["abstract"]) == 601
assert b["source_url"] == "https://arxiv.org/abs/2401.00001" and b["preprint"] and b["types"] == []
print("s2 search: OK")

calls.clear(); S.urllib.request.urlopen = fake([429] * 3)
try:
    S.get("/paper/search", {"query": "x"}, None, retries=2, sleep=lambda s: None); raise SystemExit("gözlənilən xəta yoxdur")
except S.S2Error as e:
    assert "S2_API_KEY" in str(e) and len(calls) == 3, e
assert calls[0].get_header("X-api-key") is None
print("s2 429 limit: OK")

S.urllib.request.urlopen = fake([404])
try: S.paper("DOI:10.1/none"); raise SystemExit("404 xəta deyil")
except S.S2Error as e: assert "404" in str(e)
S.urllib.request.urlopen = fake([{"data": [{"citingPaper": SEARCH["data"][0]}, {"citingPaper": {"paperId": None}}]}])
r = S.links("DOI:10.1002/job.1", "citations")
assert len(r) == 1 and "/paper/DOI:10.1002/job.1/citations" in calls[-1].full_url
S.urllib.request.urlopen = fake([dict(SEARCH["data"][0], tldr={"text": "short"}, fieldsOfStudy=["Psychology"])])
p = S.paper("DOI:10.1002/job.1")
assert p["tldr"] == "short" and p["fields"] == ["Psychology"] and len(p["abstract"]) == 700
assert S.source_url({"paperId": "z", "externalIds": {}, "openAccessPdf": {"url": "https://o/p.pdf"}}) == "https://o/p.pdf"
assert S.is_preprint({"externalIds": {"DOI": "10.48550/arXiv.1"}}) and S.is_preprint({"externalIds": {}, "venue": "medRxiv"})
print("s2 paper/citations: OK")

os.environ.pop("S2_API_KEY", None); os.environ["SEMANTIC_SCHOLAR_API_KEY"] = "Z"
assert S.api_key() == "Z"
print("s2 key env: OK")
