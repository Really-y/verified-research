"""Hipotezlər sidecar-ı: rəqib hipotezlər, maşın sınaqları, hökm uyğunluğu və cədvəl tokeni.
s* yanlış (REJECT), t* düzgün (PASS)."""
import sys, os, json
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
sys.path.insert(0, ROOT + "/scripts")
import verify_report as V

S1 = "2025-ci ildə satış 7,4 milyard manat olub."
S2 = "2024-cü ildə məsrəf 5,0 milyard manat olub."
P1 = page("/hyp1.html", html("<p>%s</p>" % S1))
P2 = page("/hyp2.html", html("<p>%s</p>" % S2))
FINDINGS = [
    fact("Satış", "7,4", A + P1, S1, id="f1", period="2025", unit="mlrd manat", key=True),
    fact("Məsrəf", "5,0", L + P2, S2, id="f2", period="2024", unit="mlrd manat", key=True),
]
BODY = "Satış {{f:f1}} mlrd manat, məsrəf {{f:f2}} mlrd manat olub."
HYPS = {
    "question": "Satış məsrəfi üstələyirmi?",
    "hypotheses": [
        {"id": "H1", "statement": "Satış məsrəfdən çoxdur.", "kind": "main",
         "refute_if": "Satış-məsrəf fərqi müsbət olmasa.",
         "predictions": [
             {"text": "Satış məsrəfdən çoxdur.", "evidence": ["f1", "f2"], "result": "supports",
              "test": {"calc": "7.4 - 5.0", "expect": "> 0"}}],
         "verdict": "supported", "note": "İki müstəqil domen fərqi təsdiqləyir."},
        {"id": "H2", "statement": "Satış məsrəfə bərabərdir.", "kind": "alternative",
         "refute_if": "Fərq sıfırdan böyük olsa.",
         "predictions": [
             {"text": "Fərq sıfırdır.", "evidence": ["f1"], "result": "contradicts",
              "test": {"calc": "7.4 - 7.4", "expect": "> 0"}}],
         "verdict": "refuted", "note": "Sınaq sıfır fərqi təsdiqləmir."},
        {"id": "H3", "statement": "Heç bir effekt yoxdur (status-kvo).", "kind": "null",
         "refute_if": "Müsbət fərq statistik olaraq göstərilsə.",
         "predictions": [
             {"text": "Fərq gözlənilmir.", "evidence": [], "result": "inconclusive"}],
         "verdict": "inconclusive", "note": "Status-kvo üçün müqayisə datası tapılmadı."}],
    "conclusion": "Sübut H1-i dəstəkləyir, H2 təkzib olunur; H3 üçün data çatışmır.",
}


def clone(d):
    return json.loads(json.dumps(d))


def make_src(include_hyp=True, heading="## Hipotezlər və sınaqlar", token="{{hypotheses}}"):
    t = ("# Hesabat\n\nTarix: 2026-12-01\n\n## Xülasə\n%s\n\n"
         "## Əsas rəqəmlər\n{{key_table}}\n\n" % BODY)
    if include_hyp:
        t += heading + "\n\n" + token + "\n\n"
    return t + ANGLES_SECTION + "\n" + CRITSEC


def case(name, hyps=HYPS, heading="## Hipotezlər və sınaqlar", token="{{hypotheses}}",
         include_hyp=True, note="", check_table=False):
    src = make_src(include_hyp, heading, token)
    data = hyps if hyps is not None else None
    ang = minimal_angles(FINDINGS)
    out, errs = V.render_src(src, FINDINGS, COV, data, ang)
    if check_table:
        assert "| Hipotez | Növ |" in out and "7.4 - 5.0 = 2.4 vs > 0" in out, out
    extra = {".src.md": src, ".angles.json": ang}
    if data is not None:
        extra[".hypotheses.json"] = data
    run(name, out, clone(FINDINGS), cov=COV, crit=CRIT, extra=extra, note=note)


# --- PASS
case("t40_valid_tests", check_table=True, note="valid: one machine test holds (supports), one fails (contradicts -> refuted), null inconclusive with note")
case("t41_en_heading", heading="## Hypotheses and tests", note="English hypotheses heading")
case("t42_ru_heading", heading="## Гипотезы и проверки", note="Russian hypotheses heading")

# --- REJECT
case("s40_missing_file", hyps=None, note="missing hypotheses.json in token mode")

h = clone(HYPS); h["hypotheses"] = h["hypotheses"][:2]
case("s41_only_two", h, note="only 2 hypotheses")

h = clone(HYPS); h["hypotheses"][2]["kind"] = "alternative"
case("s42_no_null", h, note="no null hypothesis")

h = clone(HYPS); h["hypotheses"][0]["predictions"][0]["evidence"].append("yoxdur")
case("s43_unknown_evidence", h, note="prediction cites unknown finding id")

h = clone(HYPS)
p0 = h["hypotheses"][0]["predictions"][0]
p0["result"] = "contradicts"; h["hypotheses"][0]["verdict"] = "refuted"
case("s44_test_mismatch", h, note="calc 7.4-5.0 > 0 holds but result says contradicts")

h = clone(HYPS); h["hypotheses"][0]["predictions"][0]["test"]["calc"] = "7.4 - 5.0 + 3"
case("s45_unsourced_calc", h, note="test calc uses an unsourced number")

h = clone(HYPS); h0 = h["hypotheses"][0]; h0["note"] = ""
h0["predictions"].append({"text": "Satış azdır.", "evidence": ["f1"], "result": "contradicts"})
case("s46_supported_contradiction_no_note", h, note="supported with contradicting prediction and no note")

h = clone(HYPS)
h2 = h["hypotheses"][1]; h2["predictions"][0].update({"evidence": ["f1", "f2"], "result": "supports",
                                                     "test": {"calc": "7.4 - 7.4", "expect": ">= 0"}})
h2["verdict"] = "supported"; h2["note"] = ""
h3 = h["hypotheses"][2]; h3["predictions"][0].update({"evidence": ["f1", "f2"], "result": "supports",
                                                     "test": {"calc": "7.4 - 5.0", "expect": "> 0"}})
h3["verdict"] = "supported"; h3["note"] = ""
h["conclusion"] = "H1, H2 və H3 sübutlarla təsdiqləndi."
case("s47_all_supported_no_explanation", h, note="all supported with no compatibility explanation")

h = clone(HYPS); h["hypotheses"][0]["predictions"][0]["evidence"] = ["f1"]
case("s48_supported_one_domain", h, note="supported hypothesis cites only one registrable domain")

case("s49_section_missing", include_hyp=False, note="hypotheses heading/token missing")

case("s50_token_missing", token="", note="heading present but {{hypotheses}} token missing")


# yoxlayıcının əlavə halları: sabitlər, sübutdan kənar ədəd, unicode şərt, toplanan sabitlə manipulyasiya
h = clone(HYPS); h["hypotheses"][0]["predictions"][0]["test"] = {"calc": "(7.4 / 5.0 - 1) * 100", "expect": "> 20"}
case("t60_growth_constants", h, note="growth % uses constants 1 and 100")
h = clone(HYPS); h["hypotheses"][0]["predictions"][0]["test"] = {"calc": "7.4 - 5.0", "expect": "≥ 1"}
case("t61_unicode_ge", h, note="unicode >= in expect")
h = clone(HYPS); h["hypotheses"][0]["predictions"][0]["evidence"] = ["f1"]
h["hypotheses"][0]["predictions"].append({"text": "Məsrəf mənbəsi", "evidence": ["f2"], "result": "supports"})
case("s60_calc_outside_evidence", h, note="calc uses a value not in the prediction's own evidence")
h = clone(HYPS); h["hypotheses"][1]["predictions"][0] = {"text": "x", "evidence": ["f1"], "result": "supports", "test": {"calc": "7.4 - 7.4 + 100", "expect": "> 0"}}
h["hypotheses"][1]["verdict"] = "inconclusive"
case("s61_additive_constant", h, note="added constant 100 forces the test result")

json.dump(RESULTS, open(HERE / "r10hyp_results.json", "w"), ensure_ascii=False, indent=1)
