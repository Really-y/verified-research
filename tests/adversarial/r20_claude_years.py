"""Claude yoxlaması (v0.10.2): sitatda başqa il olsa da rəqəm səhv ilə yazıla bilməz. s* REJECT, t* PASS."""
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
U = A + page("/m3a.html", html("<p>%s</p>" % Q))
F = [fact("İxrac", "12,1", U, Q, id="x", unit="mlrd ABŞ dolları", period="2024")]
tcase("t_m1_control", "{{y:2024}}-cü ildə ixrac {{f:x}} mlrd ABŞ dolları olub.", F, note="control")
tcase("s_m2_wrong_year_in_quote", "{{y:2023}}-cü ildə ixrac {{f:x}} mlrd ABŞ dolları olub.", F, note="2024 figure written as 2023 (2023 appears in quote)")
tcase("s_m3_wrong_year_en", "In {{y:2023}} exports were {{f:x}} bn USD.", F, note="same, English")
Q2 = "2024-cü ildə ixrac 2023-cü illə müqayisədə 5,2 faiz artıb."
U2 = A + page("/m3b.html", html("<p>%s</p>" % Q2))
F2 = [fact("İxrac artımı", "5,2", U2, Q2, id="g", unit="%", period="2024")]
tcase("s_m4_growth_wrong_year", "{{y:2023}}-cü ildə ixrac {{f:g}}% artıb.", F2, note="growth attributed to base year")
json.dump(RESULTS, open(HERE / "r20years_results.json", "w"), ensure_ascii=False, indent=1)
