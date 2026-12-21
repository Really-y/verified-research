"""Reviewer hipotez bugları (s901-s908 reqressiyası): gizli toplanan sabitlər, qarışıq miqyas,
supported-ə ikinci domen yalnız supports proqnozundan və güzgü/origin müstəqilliyi.
s* yanlış (REJECT), t* düzgün (PASS)."""
import sys, os, json
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
sys.path.insert(0, ROOT + "/scripts")
import verify_report as V

S1 = "2025-ci ildə satış 7,4 milyard manat olub."
S2 = "2024-cü ildə məsrəf 5,0 milyard manat olub."
P1 = page("/r12hyp1.html", html("<p>%s</p>" % S1))
P2 = page("/r12hyp2.html", html("<p>%s</p>" % S2))
P1M = page("/r12hyp1-mirror.html", html("<p>%s</p>" % S1))   # P1-in bayt-bayta eyni surəti, ikinci hostda
S1B = "Satış 2025-ci ildə 7,4 milyard manat olub, göstərici ayrıca hesabatda təsdiqlənir."
P1B = page("/r12hyp1-other.html", html("<p>%s</p>" % S1B))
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
    return json.loads(json.dumps(d, ensure_ascii=False))


def make_src(body=BODY):
    return ("# Hesabat\n\nTarix: 2026-12-01\n\n## Xülasə\n%s\n\n"
            "## Əsas rəqəmlər\n{{key_table}}\n\n"
            "## Hipotezlər və sınaqlar\n\n{{hypotheses}}\n\n" % body) + ANGLES_SECTION + "\n" + CRITSEC


def case(name, hyps=HYPS, findings=FINDINGS, note="", body=BODY):
    src = make_src(body)
    ang = minimal_angles(findings)
    out, errs = V.render_src(src, findings, COV, hyps, ang)
    run(name, out, clone(findings), cov=COV, crit=CRIT,
        extra={".src.md": src, ".angles.json": ang, ".hypotheses.json": hyps}, note=note)


def h2_forced(calc, expect):
    """H2-ni (bərabərlik) saxta supports sınağı ilə məcbur edən variant (verdict inconclusive)."""
    h = clone(HYPS)
    h["hypotheses"][1]["predictions"][0] = {"text": "Fərq sıfırdır.", "evidence": ["f1"], "result": "supports",
                                            "test": {"calc": calc, "expect": expect}}
    h["hypotheses"][1]["verdict"] = "inconclusive"
    return h


# --- PASS
case("t920_control", note="control (=t40)")

h = clone(HYPS)
h["hypotheses"][0]["predictions"][0]["test"] = {"calc": "(7.4 − 5.0) × 1", "expect": "> 0"}
case("t921_unicode_ops", h, note="unicode minus/times normalized; multiplicative 1 is allowed")

h = clone(HYPS)
h["hypotheses"][0]["predictions"][0]["test"] = {"calc": "(7.4 / 5.0 - 1) × 100", "expect": "> 20"}
case("t922_growth_unicode_times", h, note="growth % with unicode times: additive 1 once, multiplicative 100")

h = clone(HYPS)
h["hypotheses"][0]["predictions"] = [
    {"text": "Satış müsbətdir.", "evidence": ["f1"], "result": "supports", "test": {"calc": "7.4", "expect": "> 0"}},
    {"text": "Məsrəf müsbətdir.", "evidence": ["f2"], "result": "supports", "test": {"calc": "5.0", "expect": "> 0"}}]
case("t923_two_supporting_domains", h, note="supported rests on two supporting predictions from two domains")

# vahid çevirməsi: f1 mln-dadır (7400), f2 mlrd-dadır (5,0); f2-ni mln-a çevirmək icazəlidir
SM = "2025-ci ildə satış 7400 milyon manat olub."
PM = page("/r12hyp-mln.html", html("<p>%s</p>" % SM))
FC = [fact("Satış", "7400", A + PM, SM, id="f1", period="2025", unit="mln manat", key=True),
      FINDINGS[1]]
h = clone(HYPS)
h["hypotheses"][0]["predictions"][0] = {"text": "Satış məsrəfdən çoxdur.", "evidence": ["f1", "f2"], "result": "supports",
                                        "test": {"calc": "7400 - 5000", "expect": "> 2000"}}
h["hypotheses"][0]["verdict"] = "supported"
h["hypotheses"][1]["predictions"][0] = {"text": "Fərq sıfırdır.", "evidence": ["f1"], "result": "contradicts",
                                        "test": {"calc": "7400 - 7400", "expect": "> 0"}}
BODY_MLN = "Satış {{f:f1}} mln manat, məsrəf {{f:f2}} mlrd manat olub."
case("t924_unit_conversion_mln", h, findings=FC, body=BODY_MLN, note="5.0 mlrd written as 5000 mln converts to the other finding's unit (mln)")

h = clone(HYPS)
h["hypotheses"][0]["predictions"][0] = {"text": "Satış məsrəfdən çoxdur.", "evidence": ["f1", "f2"], "result": "supports",
                                        "test": {"calc": "7.4 - 5.0", "expect": "> 0"}}
h["hypotheses"][1]["predictions"][0] = {"text": "Fərq sıfırdır.", "evidence": ["f1"], "result": "contradicts",
                                        "test": {"calc": "7400 - 7400", "expect": "> 0"}}
case("t925_unit_conversion_mlrd", h, findings=FC, body=BODY_MLN, note="7400 mln written as 7.4 converts to the other finding's unit (mlrd)")

# --- REJECT: gizli toplanan sabitlər (s901-s905 reqressiyası)
case("s920_unary_neg_const", h2_forced("7.4 - 7.4 + -100", "< 0"), note="unary minus on additive constant -100")
case("s921_double_neg_const", h2_forced("7.4 - 7.4 - (-100)", "> 0"), note="double negation hides additive constant 100")
case("s922_const_product", h2_forced("7.4 - 7.4 + 10*10", "> 0"), note="constant-only product 10*10 added")
case("s923_sum_of_ones", h2_forced("7.4 - 7.4 + 1 + 1 + 1", "> 0"), note="additive 1 used three times")
case("s924_unicode_times_addconst", h2_forced("(7.4 - 7.4 + 100) × 1", "> 0"), note="unicode times must not skip the additive-constant check")
case("s925_const_division", h2_forced("7.4 - 7.4 + 1000/10", "> 0"), note="constant-only quotient 1000/10 added")
h = h2_forced("7.4 - 7.4 + 5.0 - 5.0", ">= 0")
h["hypotheses"][1]["predictions"][0]["evidence"] = ["f1", "f2"]
case("s926_cancel_with_extra", h, note="evidence cancelled against itself inside a longer additive chain")
case("s927_unparseable_calc", h2_forced("7.4 - ", "> 0"), note="unparseable calc is rejected, not skipped")

# --- REJECT: qarışıq miqyas (s906 reqressiyası + vurma ilə yan keçmə)
h = clone(HYPS)
h["hypotheses"][0].update({"statement": "Məsrəf satışdan çoxdur.", "refute_if": "Məsrəf satışdan az olsa."})
h["hypotheses"][0]["predictions"][0].update({"text": "Məsrəf satışdan çoxdur.",
                                             "test": {"calc": "5000 - 7.4", "expect": "> 0"}})
h["conclusion"] = "Sübut H1-i (məsrəf satışdan çoxdur) dəstəkləyir, H2 təkzib olunur; H3 üçün data çatışmır."
case("s928_mixed_scale_literal", h, note="5.0 mlrd scaled to 5000 while 7.4 stays in mlrd (same unit)")

h = clone(HYPS)
h["hypotheses"][0].update({"statement": "Məsrəf satışdan çoxdur.", "refute_if": "Məsrəf satışdan az olsa."})
h["hypotheses"][0]["predictions"][0].update({"text": "Məsrəf satışdan çoxdur.",
                                             "test": {"calc": "7.4 - 5.0*1000", "expect": "< 0"}})
case("s929_mixed_scale_multiplied", h, note="mixed scale via multiplication (5.0*1000) instead of a scaled literal")

S5K = "2025-ci ildə satış 5000 milyon manat olub."
P5K = page("/r12hyp5k.html", html("<p>%s</p>" % S5K))
FMX = [fact("Satış", "5000", A + P5K, S5K, id="f1", period="2025", unit="mln manat", key=True),
       fact("Satış", "7,4", L + P1, S1, id="f2", period="2025", unit="mlrd manat", key=True)]
h = clone(HYPS)
h["hypotheses"][0]["predictions"][0] = {"text": "Satış məsrəfdən çoxdur.", "evidence": ["f1", "f2"], "result": "supports",
                                        "test": {"calc": "5000 - 7.4", "expect": "> 0"}}
h["hypotheses"][1]["predictions"][0] = {"text": "Fərq sıfırdır.", "evidence": ["f1"], "result": "contradicts",
                                        "test": {"calc": "5000 - 5000", "expect": "> 0"}}
case("s930_mixed_units_unscaled", h, findings=FMX, body=BODY_MLN, note="5000 mln and 7.4 mlrd used unscaled in one subtraction")

# --- REJECT: supported-ə ikinci domen (s907/s908 reqressiyası)
h = clone(HYPS)
h["hypotheses"][0]["predictions"] = [
    {"text": "Satış müsbətdir.", "evidence": ["f1"], "result": "supports", "test": {"calc": "7.4", "expect": "> 0"}},
    {"text": "Məsrəf haqqında data.", "evidence": ["f2"], "result": "inconclusive"}]
case("s931_second_domain_inconclusive", h, note="2-domain rule must not count an inconclusive prediction's evidence")

h = clone(HYPS)
h["hypotheses"][0]["predictions"] = [
    {"text": "Satış müsbətdir.", "evidence": ["f1"], "result": "supports", "test": {"calc": "7.4", "expect": "> 0"}},
    {"text": "Məsrəf mənfidir.", "evidence": ["f2"], "result": "contradicts", "test": {"calc": "5.0", "expect": "< 0"}}]
case("s932_second_domain_contradicts", h, note="2-domain rule must not count a contradicting prediction's evidence")

FM = FINDINGS + [fact("Satış (güzgü)", "7,4", L + P1M, S1, id="f1b", period="2025", unit="mlrd manat", key=False)]
h = clone(HYPS)
h["hypotheses"][0]["predictions"] = [
    {"text": "Satış 5-dən çoxdur.", "evidence": ["f1", "f1b"], "result": "supports",
     "test": {"calc": "7.4", "expect": "> 5"}}]
case("s933_mirror_second_domain", h, findings=FM, note="byte-identical mirror page on a second host is not a second domain")

ORG = "Dövlət Statistika Komitəsi"
FO = [dict(FINDINGS[0], source_org=ORG), FINDINGS[1],
      fact("Satış (eyni qurum)", "7,4", L + P1B, S1B, id="f1b", period="2025", unit="mlrd manat", key=False, source_org=ORG)]
case("s934_same_source_org", h, findings=FO, note="second domain shares the same source_org: one origin line, not two")

json.dump(RESULTS, open(HERE / "r12hyp_results.json", "w"), ensure_ascii=False, indent=1)
