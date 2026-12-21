"""Cümlə-sübut (attribution) yoxlaması: claims.json təzəliyi, qəbz, hökm bağları.
t* düzgün (PASS), s* yanlış (REJECT)."""
import sys, os, json
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
sys.path.insert(0, ROOT + "/scripts")
import verify_report as V

S1 = "2025-ci ildə pərakəndə ticarət dövriyyəsi 57,4 milyard manat təşkil etmişdir."
S2 = "Onlayn satışın payı 12,5 faiz olub."
P = page("/attr15.html", html("<p>%s</p><p>%s</p>" % (S1, S2))); U = A + P; L = "[DSK](%s)" % U
F1 = fact("Dövriyyə", "57,4", U, S1, id="d1", period="2025", unit="mlrd manat")
F2 = fact("Onlayn pay", "12,5", U, S2, id="p1", period="2025", unit="%", key=False)
BASE = [F1, F2]
GOOD = "{{y:2025}}-ci ildə dövriyyə {{f:d1}} mlrd manat olub. Onlayn pay {{fu:p1}} təşkil edir."


def clone(d):
    return json.loads(json.dumps(d, ensure_ascii=False))


def TK(name, body=GOOD, findings=BASE, claims_body=None, overrides=None, drop=(),
       no_attribution_receipt=False, omit_claims=False, omit_attribution=False, note=""):
    findings = ensure_angle_findings(clone(findings))
    rows = [["Dövriyyə", "{{f:d1}} mlrd manat", L]]
    src = md(body, rows) + HYP_SECTION + ANGLES_SECTION
    hyp = minimal_hypotheses("d1")
    ang = minimal_angles(findings)
    out, errs = V.render_src(src, findings, COV, hyp, ang)
    assert not errs, errs
    claims_src = md(claims_body, rows) + HYP_SECTION + ANGLES_SECTION if claims_body is not None else src
    claims_doc = minimal_claims(claims_src, findings)
    extra = {".src.md": src, ".hypotheses.json": hyp, ".angles.json": ang}
    if omit_claims:
        extra[".claims.json"] = None
        extra["no_attribution"] = True
    else:
        extra[".claims.json"] = claims_doc
        if omit_attribution:
            extra[".attribution.json"] = None
        else:
            attr = minimal_attribution(claims_doc, overrides=overrides or {})
            attr["verdicts"] = [v for v in attr["verdicts"] if v["cid"] not in drop]
            extra[".attribution.json"] = attr
    if no_attribution_receipt:
        extra["no_attribution_receipt"] = True
    return run(name, out, findings, cov=COV, crit=CRIT, extra=extra, note=note)


def quality(name):
    p = HERE / "cases" / name / "reports" / (name + ".quality.md")
    return p.read_text(encoding="utf-8") if p.exists() else ""


# --- PASS
TK("t15_all_supported", note="all claims supported")
TK("t15_partial_only", overrides={"C1": {"verdict": "partial",
     "reason": "Sitat rəqəmi verir, amma cümlədəki artım sözünü dəstəkləmir."}},
   note="partial on a key claim: passes with human-review flag")
q = quality("t15_partial_only")
assert "İnsan baxmalıdır" in q and "partial" in q and "C1" in q, q[:1500]
TK("t15_nonkey_unsupported", overrides={"C2": {"verdict": "unsupported",
     "reason": "Cümlədəki pay sitatdakı faizdən fərqli göstəriciyə aid edilib."}},
   note="unsupported on a non-key claim: passes, listed as warning")
q = quality("t15_nonkey_unsupported")
assert "İnsan baxmalıdır" in q and "unsupported" in q and "C2" in q, q[:1500]
TK("t15_multi_finding",
   body="{{y:2025}}-ci ildə dövriyyə {{f:d1}} mlrd manat, onlayn pay {{fu:p1}} olub.",
   note="one sentence with key + non-key findings, supported")

# --- REJECT
TK("s15_unsupported_key", overrides={"C1": {"verdict": "unsupported",
     "reason": "Sitatdakı göstərici dövriyyədir, cümlə isə idxalı deyir."}},
   note="unsupported on a key claim")
TK("s15_missing_verdict", drop=("C1",), note="no verdict for a key claim")
TK("s15_stale_claims",
   claims_body="{{y:2025}}-ci ildə dövriyyə {{f:d1}} mlrd manat təşkil edib. Onlayn pay {{fu:p1}} təşkil edir.",
   note="claims.json generated from an older src sentence")
TK("s15_forged_no_receipt", no_attribution_receipt=True,
   note="attribution written by the main agent (no receipt)")
TK("s15_verdict_sentence_mismatch",
   overrides={"C1": {"sentence": "2025-ci ildə idxal 41,2 mlrd manat olub."}},
   note="verdict sentence does not match the claim verbatim")
TK("s15_verdict_findings_mismatch", overrides={"C1": {"findings": ["p1"]}},
   note="verdict findings do not match the claim verbatim")
TK("s15_unknown_verdict", overrides={"C1": {"verdict": "maybe"}},
   note="verdict value outside supported/partial/unsupported")
TK("s15_missing_claims", omit_claims=True, note="claims.json missing in token mode")
TK("s15_missing_attribution", omit_attribution=True, note="attribution.json missing for key claims")

json.dump(RESULTS, open(HERE / "r15attr_results.json", "w"), ensure_ascii=False, indent=1)
