"""Növbəti raund və mənbə müxtəlifliyi (r25): müxtəliflik statistikası informativdir —
tək domenli düzgün hesabat KEÇMƏLİDİR (t*), saxta sitat / mənbəsiz rəqəm olan eyni
hesabat RƏDD olunmalıdır (s*). s* REJECT, t* PASS."""
import sys, os, json
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
sys.path.insert(0, ROOT + "/scripts")
import verify_report as V

def clone(d): return json.loads(json.dumps(d, ensure_ascii=False))

def tcase(name, body, findings, hyp=None, ang=None, brain=None, note=""):
    src = ("# Hesabat\n\nTarix: 2026-12-01\n\n## Xülasə\n%s\n\n## Əsas rəqəmlər\n{{key_table}}\n\n" % body) \
        + HYP_SECTION + ANGLES_SECTION + CRITSEC
    fid = [f["id"] for f in findings][0]
    hyp = hyp or minimal_hypotheses(fid)
    ang = ang or minimal_angles(findings)
    findings = ensure_angle_findings(findings)
    out, errs = V.render_src(src, findings, COV, hyp, ang)
    extra = {".src.md": src, ".hypotheses.json": hyp, ".angles.json": ang}
    if brain is not None: extra[".brainstorm.json"] = brain
    return run(name, out, clone(findings), cov=COV, crit=CRIT, extra=extra, note=note)

Q = "2024-cü ildə ixrac 12,1 milyard ABŞ dolları olub, 2023-cü ildə isə 11,5 milyard dollar idi."
U = A + page("/n25a.html", html("<p>%s</p>" % Q))
F = [fact("İxrac", "12,1", U, Q, id="x", unit="mlrd ABŞ dolları", period="2024")]
tcase("t_n1_single_domain_control", "{{y:2024}}-cü ildə ixrac {{f:x}} mlrd ABŞ dolları olub.", F,
      note="single registrable domain tier-1 fact: diversity informational, must PASS")
FBAD = [fact("İxrac", "12,1", U, "2024-cü ildə ixrac 99,9 milyard ABŞ dolları olub.", id="x",
             unit="mlrd ABŞ dolları", period="2024")]
tcase("s_n1_single_domain_fabricated", "{{y:2024}}-cü ildə ixrac {{f:x}} mlrd ABŞ dolları olub.", FBAD,
      note="same single-domain report, quote value 99,9 fabricated")
Q2 = "2024-cü ildə idxal 8,4 milyard ABŞ dolları olub."
U2 = A + page("/n25b.html", html("<p>%s</p>" % Q2))
F2 = F + [fact("İdxal", "8,4", U2, Q2, id="y", unit="mlrd ABŞ dolları", period="2024")]
tcase("t_n2_two_facts_same_host", "{{y:2024}}-cü ildə ixrac {{f:x}} mlrd ABŞ dolları, idxal {{f:y}} mlrd ABŞ dolları olub.", F2,
      note="control for s_n2: two tier-1 facts, no bare digits")
tcase("s_n2_two_facts_bare_number", "{{y:2024}}-cü ildə ixrac {{f:x}} mlrd ABŞ dolları, idxal {{f:y}} mlrd ABŞ dolları olub, cəmi 999.", F2,
      note="bare number 999 in src without token/finding")
json.dump(RESULTS, open(HERE / "r25next_results.json", "w"), ensure_ascii=False, indent=1)
