"""Müstəqil rəy, 3-cü dövrə (v0.10.3): ətribusiya, axtarış jurnalı, calc, illər. s* REJECT, t* PASS."""
import sys, os, json
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
sys.path.insert(0, ROOT + "/scripts")
import verify_report as V
import extract_claims as EC

OUTJ = HERE / "r21c_results.json"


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
Q2 = "Gömrük Komitəsinin məlumatına görə, ölkənin xarici ticarətində ixrac əməliyyatları 2024-cü ildə 12,1 milyard ABŞ dollarına bərabər olub və neft sektoru əsas pay sahibidir."
U2 = L + page("/rv3a2.html", html("<p>Başqa nəşr. %s Digər mətn burada yerləşir.</p>" % Q2))
GOOD = "{{y:2024}}-cü ildə ixrac {{fu:x}} olub."
FNK = [fact("İxrac", "12,1", U, Q, id="x", unit="mlrd ABŞ dolları", period="2024"),
       fact("İxrac (2)", "12,1", U2, Q2, id="y", unit="mlrd ABŞ dolları", period="2024", key=False)]
tcase("s_v3c_a6_nonkey_unsupported", GOOD + " {{y:2024}}-cü ildə idxal {{fu:y}} olub.", FNK,
      attr_over={"C2": {"verdict": "unsupported", "reason": "Sitat ixrac haqqındadır, cümlə idxal deyir."}},
      note="non-key finding: unsupported verdict only a warning")
def drop_c2(name, body, F):
    src = ("# Hesabat\n\nTarix: 2026-12-01\n\n## Xülasə\n%s\n\n## Əsas rəqəmlər\n{{key_table}}\n\n" % body) + HYP_SECTION + ANGLES_SECTION + CRITSEC
    hyp = minimal_hypotheses("x"); ang = minimal_angles(F); F = ensure_angle_findings(F)
    out, errs = V.render_src(src, F, COV, hyp, ang)
    cl = minimal_claims(src, F); at = minimal_attribution(cl); at["verdicts"] = [v for v in at["verdicts"] if v["cid"] != "C2"]
    return run(name, out, clone(F), cov=COV, crit=CRIT, extra={".src.md": src, ".hypotheses.json": hyp, ".angles.json": ang, ".claims.json": cl, ".attribution.json": at}, note="non-key claim with NO verdict at all")
drop_c2("s_v3c_a7_nonkey_no_verdict", GOOD + " {{y:2024}}-cü ildə idxal {{fu:y}} olub.", FNK)
json.dump(RESULTS, open(OUTJ, 'w'), ensure_ascii=False, indent=1)
