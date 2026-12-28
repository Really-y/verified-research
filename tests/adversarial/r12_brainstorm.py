"""Beyin fırtınası sidecar-ı (brainstorm.json): >=15 ideya, >=4 növ/texnika, used_in bağları, əks fikir.
t* düzgün (PASS), s* yanlış (REJECT)."""
import sys, os, json
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
sys.path.insert(0, ROOT + "/scripts")
import verify_report as V

Q1 = "Topdan satış 100 milyon manat olub."
Q2 = "Aşağıdan hesablama 102 milyon manat verir."
Q3 = "Analoq ölkədə həcm 98 milyon manatdır."
U1 = A + page("/brn1.html", html("<p>%s</p>" % Q1))
U2 = A + page("/brn2.html", html("<p>%s</p>" % Q2))
U3 = A + page("/brn3.html", html("<p>%s</p>" % Q3))
FINDINGS = [
    fact("Topdan satış", "100", U1, Q1, id="f100", unit="mln manat", period="2026", key=True),
    fact("Aşağıdan hesablama", "102", U2, Q2, id="f102", unit="mln manat", period="2026", key=False),
    fact("Analoq ölkə", "98", U3, Q3, id="f98", unit="mln manat", period="2026", key=False),
]
BODY = "Bazar həcmi {{f:f100}} mln manat olub."
_VALID = object()


def clone(d):
    return json.loads(json.dumps(d, ensure_ascii=False))


def make_src():
    return ("# Hesabat\n\nTarix: 2026-12-01\n\n## Xülasə\n%s\n\n"
            "## Əsas rəqəmlər\n{{key_table}}\n\n" % BODY) + HYP_SECTION + ANGLES_SECTION + CRITSEC


def case(name, brain=_VALID, note=""):
    src = make_src()
    hyp = minimal_hypotheses("f100")
    ang = minimal_angles(FINDINGS)
    out, errs = V.render_src(src, FINDINGS, COV, hyp, ang)
    extra = {".src.md": src, ".hypotheses.json": hyp, ".angles.json": ang,
             ".brainstorm.json": minimal_brainstorm() if brain is _VALID else brain}
    run(name, out, clone(FINDINGS), cov=COV, crit=CRIT, extra=extra, note=note)


def valid():
    return minimal_brainstorm()


# --- PASS
case("t140_valid_brainstorm", note="valid 15-idea brainstorm file")
qpath = HERE / "cases" / "t140_valid_brainstorm" / "reports" / "t140_valid_brainstorm.quality.md"
qtext = qpath.read_text(encoding="utf-8") if qpath.exists() else ""
assert "- Beyin fırtınası: 15 ideya, 6 seçildi, texnikalar:" in qtext, qtext[:800]

b = valid()
b["ideas"][1]["used_in"] = "coverage:growth"
case("t141_used_in_coverage", b, note="selected idea feeds a coverage section via coverage:<section>")

# --- REJECT
case("s140_missing_file", None, note="missing brainstorm.json in token mode")

b = valid(); b["ideas"] = b["ideas"][:10]
case("s141_ten_ideas", b, note="only 10 ideas (< 15)")

b = valid()
for n, idea in enumerate(b["ideas"]):
    idea["kind"] = "subquestion" if n % 2 == 0 else "hypothesis"
case("s142_two_kinds", b, note="only 2 distinct kinds (< 4)")

b = valid()
b["ideas"][1]["text"] = "  " + b["ideas"][0]["text"].upper() + "  "
case("s143_duplicate_texts", b, note="duplicate idea texts after normalization")

b = valid(); b["ideas"][0]["used_in"] = None
case("s144_selected_no_used_in", b, note="selected idea without used_in")

b = valid(); b["ideas"][1]["used_in"] = "H99"
case("s145_unknown_used_in", b, note="used_in points to unknown hypothesis id")

b = valid(); b["ideas"][6]["why"] = ""
case("s146_dropped_no_why", b, note="dropped idea without why")

b = valid()
for idea in b["ideas"]:
    if idea["selected"] and idea["kind"] in ("counter", "risk", "assumption"):
        idea["kind"] = "hypothesis"
case("s147_no_counter_selected", b, note="no selected counter/risk/assumption idea")

b = valid()
for n, idea in enumerate(b["ideas"]):
    idea["text"] = "İdeya %d" % (n + 1)
case("s148_junk_short_texts", b, note="junk short texts: 1 letter-word per idea (< 5)")

b = valid()
b["ideas"][1]["text"] = b["ideas"][0]["text"] + "."
b["ideas"][2]["text"] = b["ideas"][0]["text"] + ".."
case("s149_near_duplicates", b, note="near-duplicates differing only by punctuation (Jaccard 1.0 >= 0.8)")

b = valid(); b["ideas"][6]["why"] = "x"
case("s150_short_why", b, note="dropped idea why is a single word (< 4)")

b = valid()
for idea in b["ideas"]:
    idea["selected"] = True
    idea["used_in"] = "H1"
case("s151_all_selected", b, note="all 15 ideas selected (100% > 60% cap)")

b = valid()
for idea in b["ideas"]:
    idea["by"] = "asker"
case("s152_one_lens", b, note="all questions come from a single lens")

b = valid()
for idea in b["ideas"]:
    if idea["by"] == "after_findings":
        idea["by"] = "asker"
case("s153_no_after_findings", b, note="no question raised by the first findings")

json.dump(RESULTS, open(HERE / "r12brain_results.json", "w"), ensure_ascii=False, indent=1)
