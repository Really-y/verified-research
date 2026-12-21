"""critique.json imzası (v0.10.5, Fable rəyi #7): token rejimində imzasız tənqid rədd olunur. s* REJECT, t* PASS."""
import sys, os, json
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
sys.path.insert(0, ROOT + "/scripts")
import verify_report as V

def clone(d): return json.loads(json.dumps(d, ensure_ascii=False))

def tcase(name, body, findings, hyp=None, ang=None, brain=None, note="", more=None):
    src = ("# Hesabat\n\nTarix: 2026-12-01\n\n## Xülasə\n%s\n\n## Əsas rəqəmlər\n{{key_table}}\n\n" % body) \
        + HYP_SECTION + ANGLES_SECTION + CRITSEC
    fid = [f["id"] for f in findings][0]
    hyp = hyp or minimal_hypotheses(fid)
    ang = ang or minimal_angles(findings)
    findings = ensure_angle_findings(findings)
    out, errs = V.render_src(src, findings, COV, hyp, ang)
    extra = {".src.md": src, ".hypotheses.json": hyp, ".angles.json": ang}
    if brain is not None: extra[".brainstorm.json"] = brain
    extra.update(more or {})
    return run(name, out, clone(findings), cov=COV, crit=CRIT, extra=extra, note=note)

Q = "2024-cü ildə ixrac 12,1 milyard ABŞ dolları olub."
U = A + page("/cs1.html", html("<p>%s</p>" % Q))
F = [fact("İxrac", "12,1", U, Q, id="x", unit="mlrd ABŞ dolları", period="2024")]
tcase("t_cs1_signed", "{{y:2024}}-cü ildə ixrac {{f:x}} mlrd ABŞ dolları olub.", F, note="critic signed (hook)")
tcase("s_cs2_unsigned", "{{y:2024}}-cü ildə ixrac {{f:x}} mlrd ABŞ dolları olub.", F,
      more={"no_critique_receipt": True}, note="author wrote critique.json itself with author: critic")
json.dump(RESULTS, open(HERE / "r24crit_results.json", "w"), ensure_ascii=False, indent=1)
