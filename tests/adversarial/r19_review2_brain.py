"""Müstəqil rəy 2: beyin fırtınasında yanlış rədd halları (idxal/ixrac kimi bir mənalı söz fərqi, used_in siyahısı). t* PASS."""
import sys, os, json
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
sys.path.insert(0, ROOT + "/scripts")
import verify_report as V
def clone(d): return json.loads(json.dumps(d, ensure_ascii=False))
Q1 = "Topdan satış 100 milyon manat olub."
Q2 = "Aşağıdan hesablama 102 milyon manat verir."
U1 = A + page("/rvb1.html", html("<p>%s</p>" % Q1)); U2 = A + page("/rvb2.html", html("<p>%s</p>" % Q2))
F = [fact("Topdan satış", "100", U1, Q1, id="f100", unit="mln manat", period="2026", key=True),
     fact("Aşağıdan", "102", U2, Q2, id="f102", unit="mln manat", period="2026", key=False)]
def bcase(name, brain, note=""):
    src = ("# Hesabat\n\nTarix: 2026-12-01\n\n## Xülasə\nBazar həcmi {{f:f100}} mln manat olub.\n\n## Əsas rəqəmlər\n{{key_table}}\n\n") + HYP_SECTION + ANGLES_SECTION + CRITSEC
    hyp = minimal_hypotheses("f100"); ang = minimal_angles(F)
    out, errs = V.render_src(src, F, COV, hyp, ang)
    return run(name, out, clone(F), cov=COV, crit=CRIT, extra={".src.md": src, ".hypotheses.json": hyp, ".angles.json": ang, ".brainstorm.json": brain}, note=note)
b = minimal_brainstorm()
b["ideas"][0]["text"] = "İdxal həcmi son beş ildə hansı əsas tərəfdaş ölkələr hesabına dəyişib?"
b["ideas"][8]["text"] = "İxrac həcmi son beş ildə hansı əsas tərəfdaş ölkələr hesabına dəyişib?"
b["ideas"][8]["why"] = "Bazar daxili istehlaka yönəlib, ixrac bu sual üçün əhəmiyyətsizdir."
bcase("t_b01_import_vs_export", b, note="two distinct ideas differing only by import/export")
b = minimal_brainstorm()
b["ideas"][3]["text"] = "Qiymətlər 10% artsa, tələb nə qədər azalar və gəlir necə dəyişər?"
b["ideas"][9]["text"] = "Qiymətlər 10% azalsa, tələb nə qədər artar və gəlir necə dəyişər?"
bcase("t_b02_up_vs_down", b, note="price up vs price down scenarios (opposite directions)")
b = minimal_brainstorm(); b["ideas"][1]["used_in"] = "H1, A1"
bcase("t_b03_used_in_two_targets", b, note="selected idea feeds both H1 and A1")
json.dump(RESULTS, open(HERE / "r19brain_results.json", "w"), ensure_ascii=False, indent=1)
