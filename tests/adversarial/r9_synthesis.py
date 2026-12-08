"""Sintez qaydaları: təkrar id, discrepancy_type, critic-in rəqabətli izahları. t5* PASS, x5* REJECT."""
import sys, os, json, copy
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
sys.path.insert(0, ROOT + "/scripts")
import verify_report as V
S1 = "2025-ci ildə pərakəndə ticarət dövriyyəsi 57,4 milyard manat təşkil etmişdir."
S2 = "Onlayn satışın payı 12,5 faiz olub."
P = page("/syn.html", html("<p>%s</p><p>%s</p>" % (S1, S2))); U = A + P; L = "[DSK](%s)" % U
F1 = fact("Dövriyyə", "57,4", U, S1, id="d1")
F2 = fact("Onlayn pay", "12,5", U, S2, id="p1", key=None, unit="%")
BODY = "{{y:2025}}-ci ildə dövriyyə {{f:d1}} mlrd manat olub; onlayn pay {{f:p1}}%."
def TK(name, findings, crit=CRIT, note=""):
    src = md(BODY, [["Dövriyyə", "{{f:d1}} mlrd manat", L]])
    out, errs = V.render_src(src, findings)
    run(name, out, copy.deepcopy(findings), crit=crit, extra={".src.md": src}, note=note)
H = [{"text": "Artım qiymətdəndir", "probability": 50}, {"text": "Real tələb artır", "probability": 30}, {"text": "Statistika dəyişib", "probability": 20}]
TK("t50_hypotheses_ok", [F1, F2], crit=dict(CRIT, hypotheses=H), note="3 izah, cəm 100")
TK("t51_disc_type_ok", [dict(F1, discrepancy_type="definition"), F2], note="tanınmış discrepancy_type")
TK("x50_hypotheses_sum", [F1, F2], crit=dict(CRIT, hypotheses=[dict(H[0], probability=40)] + H[1:]), note="ehtimallar cəmi 90")
TK("x51_hypotheses_two", [F1, F2], crit=dict(CRIT, hypotheses=[dict(H[0], probability=70), H[1]]), note="2 izah")
TK("x52_disc_type_bad", [dict(F1, discrepancy_type="random"), F2], note="tanınmayan discrepancy_type")
TK("x53_dup_id", [F1, dict(F2, id="d1")], note="iki tapıntı eyni id: token birmənalı deyil")
def TB(name, body, note):
    src = md(BODY + " " + body, [["Dövriyyə", "{{f:d1}} mlrd manat", L]])
    run(name, V.render_src(src, [F1, F2])[0], copy.deepcopy([F1, F2]), extra={".src.md": src}, note=note)
TB("t52_colon_period", "Dövr: {{y:2025}}. Data as of: {{y:2025}}. Dövr (illər): {{y:2023}}–{{y:2025}}.", "iki nöqtədən sonra il (etiket)")
TB("x54_colon_count", "Mağazalar: {{y:2030}}.", "iki nöqtədən sonra say (il kimi gizlədilmiş)")
TB("x55_on_million", "The firm spent on million manat on ads.", "'on million manat' ingilis istisnasından keçməməlidir")
H2 = [{"text": "a", "probability": "nan"}, {"text": "b", "probability": 50}, {"text": "c", "probability": 50}]
TK("x56_hypotheses_nan", [F1, F2], crit=dict(CRIT, hypotheses=H2), note="ehtimal nan")
json.dump(RESULTS, open(HERE / "r9syn_results.json", "w"), ensure_ascii=False, indent=1)
