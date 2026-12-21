"""Müstəqil rəy, 3-cü dövrə (v0.10.3): ətribusiya, axtarış jurnalı, calc, illər. s* REJECT, t* PASS."""
import sys, os, json
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
sys.path.insert(0, ROOT + "/scripts")
import verify_report as V
import extract_claims as EC

OUTJ = HERE / "r21b_results.json"


def clone(d):
    return json.loads(json.dumps(d, ensure_ascii=False))


def tcase(name, body, findings, hyp=None, ang=None, note="", cov=None, extra_more=None, attr_over=None,
          tail=""):
    cov = cov or COV
    src = ("# Hesabat\n\nTarix: 2026-12-01\n\n## Xülasə\n%s\n\n## Əsas rəqəmlər\n{{key_table}}\n\n" % body) \
        + HYP_SECTION + ANGLES_SECTION + CRITSEC + tail
    fid = [f["id"] for f in findings][0]
    hyp = hyp or minimal_hypotheses(fid)
    ang = ang or minimal_angles(findings)
    findings = ensure_angle_findings(findings)
    out, errs = V.render_src(src, findings, cov, hyp, ang)
    extra = {".src.md": src, ".hypotheses.json": hyp, ".angles.json": ang}
    claims = minimal_claims(src, findings)
    extra[".claims.json"] = claims
    extra[".attribution.json"] = minimal_attribution(claims, overrides=attr_over)
    if extra_more:
        extra.update(extra_more)
    print("   claims:", [c["sentence"] for c in claims["claims"]])
    return run(name, out, clone(findings), cov=cov, crit=CRIT, extra=extra, note=note)



Q = "2024-cü ildə ixrac 12,1 milyard ABŞ dolları olub."
U = A + page("/rv3a.html", html("<p>%s</p>" % Q))
U2 = L + page("/rv3a2.html", html("<p>%s</p>" % Q))
GOOD = "{{y:2024}}-cü ildə ixrac {{fu:x}} olub."
FNK = [fact("İxrac", "12,1", U, Q, id="x", unit="mlrd ABŞ dolları", period="2024"),
       fact("İxrac (2)", "12,1", U2, Q, id="y", unit="mlrd ABŞ dolları", period="2024", key=False)]
tcase("s_v3b_a6_nonkey_unsupported", GOOD + " {{y:2024}}-cü ildə idxal {{fu:y}} olub.", FNK,
      attr_over={"C2": {"verdict": "unsupported", "reason": "Sitat ixrac haqqındadır, cümlə idxal deyir."}},
      note="non-key finding: unsupported verdict only a warning")
def drop_c2(name, body, F):
    src = ("# Hesabat\n\nTarix: 2026-12-01\n\n## Xülasə\n%s\n\n## Əsas rəqəmlər\n{{key_table}}\n\n" % body) + HYP_SECTION + ANGLES_SECTION + CRITSEC
    hyp = minimal_hypotheses("x"); ang = minimal_angles(F); F = ensure_angle_findings(F)
    out, errs = V.render_src(src, F, COV, hyp, ang)
    cl = minimal_claims(src, F); at = minimal_attribution(cl); at["verdicts"] = [v for v in at["verdicts"] if v["cid"] != "C2"]
    return run(name, out, clone(F), cov=COV, crit=CRIT, extra={".src.md": src, ".hypotheses.json": hyp, ".angles.json": ang, ".claims.json": cl, ".attribution.json": at}, note="non-key claim with NO verdict at all")
drop_c2("s_v3b_a7_nonkey_no_verdict", GOOD + " {{y:2024}}-cü ildə idxal {{fu:y}} olub.", FNK)
def hcase(name, findings, body, calc, expect, result, verdict, statement="Gəlir xərcdən çoxdur.", note=""):
    hyps = {
        "question": "Gəlir xərci üstələyirmi?",
        "hypotheses": [
            {"id": "H1", "statement": statement, "kind": "main",
             "refute_if": "Sınaq əksini göstərsə.",
             "predictions": [{"text": statement, "evidence": [findings[0]["id"], findings[1]["id"]], "result": result,
                              "test": {"calc": calc, "expect": expect}}],
             "verdict": verdict, "note": "Sınaq nəticəsi qeyd olunub."},
            {"id": "H2", "statement": "Alternativ izah.", "kind": "alternative",
             "refute_if": "Fərq sıfırdan fərqli olsa.",
             "predictions": [{"text": "Fərq yoxdur.", "evidence": [], "result": "inconclusive"}],
             "verdict": "inconclusive", "note": "Müqayisə datası çatışmır."},
            {"id": "H3", "statement": "Heç bir effekt yoxdur (status-kvo).", "kind": "null",
             "refute_if": "Müsbət fərq göstərilsə.",
             "predictions": [{"text": "Fərq gözlənilmir.", "evidence": [], "result": "inconclusive"}],
             "verdict": "inconclusive", "note": "Status-kvo üçün data tapılmadı."}],
        "conclusion": "Nəticə H1 sınağından asılıdır; H2 və H3 üçün data çatışmır.",
    }
    return tcase(name, body, findings, hyp=hyps, note=note)



QA = "Annual subscription revenue was 4.9 bn manat in 2025."
QB = "Annual network costs were 5.0 bn manat in 2025."
PA = A + page("/rv3p1.html", html("<p>%s</p>" % QA))
PB = L + page("/rv3p2.html", html("<p>%s</p>" % QB))
FP = [fact("Annual revenue", "4.9", PA, QA, id="f1", period="2025", unit="mlrd manat"),
      fact("Annual costs", "5.0", PB, QB, id="f2", period="2025", unit="mlrd manat")]
BP = "In {{y:2025}} annual revenue was {{f:f1}} bn manat; annual costs were {{f:f2}} bn manat."
hcase("t_v3b_c5_control", FP, BP, "4.9 - 5.0", "> 0", "contradicts", "refuted", note="control")
hcase("s_v3b_c5_plus_one", FP, BP, "4.9 - 5.0 + 1", "> 0", "supports", "supported", note="WRONG: +1 constant flips sign")
json.dump(RESULTS, open(OUTJ, "w"), ensure_ascii=False, indent=1)
