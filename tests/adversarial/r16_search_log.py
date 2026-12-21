"""Axtarış jurnalı (PRISMA-S) və searched_refs yoxlaması. t* düzgün (PASS), s* yanlış (REJECT)."""
import sys, os, json
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
sys.path.insert(0, ROOT + "/scripts")
import verify_report as V

S1 = "2025-ci ildə pərakəndə ticarət dövriyyəsi 57,4 milyard manat təşkil etmişdir."
S2 = "Onlayn satışın payı 12,5 faiz olub."
P = page("/r16_search.html", html("<p>%s</p><p>%s</p>" % (S1, S2)))
U = A + P
L = "[DSK](%s)" % U
F1 = fact("Dövriyyə", "57,4", U, S1, id="d1")
F2 = fact("Onlayn pay", "12,5", U, S2, id="p1", key=None, unit="%")
FS = ensure_angle_findings([F1, F2])
GOOD = "{{y:2025}}-ci ildə dövriyyə {{f:d1}} mlrd manat olub; onlayn pay {{f:p1}}%."
SRC = (md(GOOD, [["Dövriyyə", "{{f:d1}} mlrd manat", L]])
       + HYP_SECTION + ANGLES_SECTION + "\n\n## Boşluqlar\n\n{{gaps}}\n")
HYP = minimal_hypotheses("d1")
ANG = minimal_angles(FS)

LOG_2LANG = [
    {"sid": "S1", "ts": "2026-12-01T00:00:00+00:00", "query": "qiymət az", "lang": "az",
     "engines": ["bing"], "n_results": 1, "top_urls": [A + "/r16_search.html"], "round": 1},
    {"sid": "S2", "ts": "2026-12-01T00:01:00+00:00", "query": "price ru", "lang": "ru",
     "engines": ["yandex"], "n_results": 1, "top_urls": [L + "/r16_search.html"], "round": 2},
]
LOG_1LANG = [
    dict(LOG_2LANG[0]),
    dict(LOG_2LANG[1], sid="S2", lang="az", query="ikinci axtarış"),
]


def cov(refs=None, status="not_found"):
    item = {"status": status, "searched": ["stat.gov.az: qiymət cədvəli yoxdur", "rəqib saytları göstərmir"],
            "languages": ["az", "ru"]}
    if refs is not None:
        item["searched_refs"] = refs
    return {"type": "other", "items": {"market_size": {"status": "found"},
                                       "growth": {"status": "found"},
                                       "pricing": item}}


def case(name, covd, log, note):
    out, errs = V.render_src(SRC, FS, covd, HYP, ANG)
    assert not errs, errs
    extra = {".src.md": SRC, ".hypotheses.json": HYP, ".angles.json": ANG, ".search-log.jsonl": log}
    run(name, out, json.loads(json.dumps(FS)), cov=covd, extra=extra, note=note)


case("t160_valid_search_log", cov(["S1", "S2"]), LOG_2LANG,
     "not_found with two log refs covering two languages")
case("t161_partial_valid_refs", cov(["S1", "S2"], status="partial"), LOG_2LANG,
     "partial with valid refs in two languages")
case("s160_missing_searched_refs", cov(None), LOG_2LANG,
     "not_found without searched_refs")
case("s161_refs_not_in_log", cov(["S1", "S99"]), LOG_2LANG,
     "searched_refs contains sid not in log")
case("s162_only_one_language", cov(["S1", "S2"]), LOG_1LANG,
     "log refs cover only one language")
case("s163_missing_log", cov(["S1", "S2"]), None,
     "searched_refs present but no search log file")
json.dump(RESULTS, open(HERE / "r16log_results.json", "w"), ensure_ascii=False, indent=1)
