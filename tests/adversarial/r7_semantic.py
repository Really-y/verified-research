"""Məna yoxlaması: dövr mənbədə görünməlidir; əsas faktlar üçün fact-checker hökmü (factcheck.json).
t1* düzgün (PASS), s* yanlış (REJECT)."""
import sys, os, json
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
sys.path.insert(0, ROOT + "/scripts")
import verify_report as V
P = page("/sem.html", html("<h2>Pərakəndə ticarət, 2023</h2><table><tr><td>Dövriyyə, mlrd manat</td><td>57,4</td></tr></table>"
                            "<p>2025-ci ildə onlayn satışın payı 12,5 faiz olub (əvvəlki il 9,8 faiz).</p>"))
U = A + P; L = "[DSK](%s)" % U
def F(ind, v, q, fid, **kw):
    return fact(ind, v, U, q, id=fid, **kw)
def S(name, findings, body, fc="auto", note=""):
    src = md(body, [["Göstərici", "{{f:%s}}" % findings[0]["id"], "[DSK](%s)" % findings[0]["source_url"]]])
    out, _ = V.render_src(src, findings)
    extra = {".src.md": src}
    if fc != "auto":
        extra[".factcheck.json"] = fc
    run(name, out, findings, extra=extra, note=note)
def FC(findings, **over):
    return {"author": "fact-checker", "checked": [dict({"id": f["id"], "quote": f["quote"], "verdict": "confirmed",
            "checks": {"indicator": True, "period": True, "unit": True, "country": True}}, **over) for f in findings]}
d23 = F("Dövriyyə", "57,4", "Dövriyyə, mlrd manat 57,4", "d", period="2023", stale_note="sınaq")
S("t10_period_in_heading", [d23], "{{f:d}} mlrd manat.", note="year in table heading near the quote")
S("s10_wrong_year", [F("Dövriyyə", "57,4", "Dövriyyə, mlrd manat 57,4", "d", period="2024", stale_note="sınaq")], "{{f:d}} mlrd manat.", note="Fable: finding says 2024, page shows only 2023")
p24 = F("Onlayn pay", "9,8", "onlayn satışın payı 12,5 faiz olub (əvvəlki il 9,8 faiz)", "p", period="2024", unit="%", stale_note="sınaq")
S("t11_relative_year", [p24], "Pay {{f:p}}%.", note="'əvvəlki il' with 2025 on the page")
S("s11_context_not_on_page", [F("Dövriyyə", "57,4", "Dövriyyə, mlrd manat 57,4", "d", period="2022", stale_note="sınaq", context="Pərakəndə ticarət, 2022")], "{{f:d}} mlrd manat.", note="context must be verbatim from the page")
S("s12_factcheck_missing", [d23], "{{f:d}} mlrd manat.", fc=None, note="Fable: fact-checker left no trace")
S("s13_factcheck_rejected", [d23], "{{f:d}} mlrd manat.", fc=FC([d23], verdict="needs_fix", note="göstərici topdan satışdır"), note="fact-checker verdict not confirmed")
S("s14_factcheck_stale", [d23], "{{f:d}} mlrd manat.", fc=FC([dict(d23, quote="Dövriyyə 57,4")]), note="quote changed after fact-check")
S("s15_factcheck_incomplete", [d23], "{{f:d}} mlrd manat.", fc=FC([d23], checks={"indicator": True, "period": False, "unit": True, "country": True}), note="period not confirmed")
P2 = page("/sem2.html", html("<h2>İllik göstəricilər, 2023</h2>" + "<p>" + "Metodoloji izah mətni. " * 250 + "</p><table><tr><td>Əhali, min nəfər</td><td>10 180,8</td></tr></table>"))
U2 = A + P2
e23 = fact("Əhali", "10 180,8", U2, "Əhali, min nəfər 10 180,8", id="e", period="2023", stale_note="sınaq", context="İllik göstəricilər, 2023")
S("t12_context_far_heading", [e23], "{{f:e}} min nəfər.", note="year far from quote, given verbatim in context")
S("s16_far_heading_no_context", [dict(e23, context=None)], "{{f:e}} min nəfər.", note="year far from quote and no context")
json.dump(RESULTS, open(HERE / "r7sem_results.json", "w"), ensure_ascii=False, indent=1)
