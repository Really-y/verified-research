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
def S(name, findings, body, fc="auto", note="", receipt=True):
    findings = ensure_angle_findings(findings)
    src = md(body, [["Göstərici", "{{f:%s}}" % findings[0]["id"], "[DSK](%s)" % findings[0]["source_url"]]]) + HYP_SECTION + ANGLES_SECTION
    fid = next((f.get("id") for f in findings if isinstance(f, dict) and f.get("id") and f.get("type") in ("fact", "estimate")), findings[0].get("id", "d1"))
    hyp = minimal_hypotheses(fid)
    ang = minimal_angles(findings)
    out, _ = V.render_src(src, findings, None, hyp, ang)
    extra = {".src.md": src, ".hypotheses.json": hyp, ".angles.json": ang}
    if fc != "auto":
        extra[".factcheck.json"] = fc
    if not receipt:
        extra["no_receipt"] = True
    run(name, out, findings, extra=extra, note=note)
def FC(findings, **over):
    base = lambda f: dict({k: f.get(k) for k in V.FC_BIND}, id=f["id"], verdict="confirmed",
                          checks={"indicator": True, "period": True, "unit": True, "country": True})
    return {"author": "fact-checker", "checked": [dict(base(f), **over) for f in findings]}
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
S3 = "2025-ci ildə dövriyyə 57,4 milyard manat, idxal 3,1 milyard manat olub."
P3 = page("/sem3.html", html("<p>%s</p>" % S3)); U3 = A + P3
fa = fact("Dövriyyə", "57,4", U3, S3, id="d", period="2025", stale_note="sınaq")
fb = fact("Rəqibin ixracı", "3,1", U3, S3, id="d", unit="mlrd ABŞ dolları", period="2025", stale_note="sınaq")
S("s17_factcheck_value_swapped", [fb], "{{f:d}} mlrd.", fc=FC([fa]), note="Fable #3: verdict for another value with the same quote")
S("s18_factcheck_all_na", [fa], "{{f:d}} mlrd manat.", fc=FC([fa], checks={k: "n/a" for k in ("indicator", "period", "unit", "country")}), note="Fable #3: all checks n/a")
S("s19_cari_keyword", [F("Dövriyyə", "57,4", "Dövriyyə, mlrd manat 57,4", "d", period="2022, cari qiymətlərlə", stale_note="sınaq")], "{{f:d}} mlrd manat.", note="Fable #6: 'cari' no longer disables the period check")
S("s20_future_year_in_period", [F("Dövriyyə", "57,4", "Dövriyyə, mlrd manat 57,4", "d", period="2022 (2026 baxış)", stale_note="sınaq")], "{{f:d}} mlrd manat.", note="Fable #6: current year in period no longer disables the check")
P4 = page("/sem4.html", html("<p>Group revenue for FY22 was 57,4 bn.</p>"))
S("t13_fy_short_year", [fact("Revenue", "57,4", A + P4, "Group revenue for FY22 was 57,4 bn", id="d", period="FY2022", stale_note="sınaq")], "{{f:d}} bn.", note="Fable #7: FY22 accepted for FY2022")
P5 = page("/sem5.html", html("<p>Dövriyyə 57,4 milyard manat.</p><footer>© 2024 DSK</footer>"))
S("s21_footer_year", [fact("Dövriyyə", "57,4", A + P5, "Dövriyyə 57,4 milyard manat", id="d", period="2024", stale_note="sınaq")], "{{f:d}} mlrd manat.", note="Fable #6: © year is not a period")
P6 = page("/sem6.html", html("<h2>Menyu 2026</h2><table><tr><td>კაპუჩინო</td><td>10,00 ₾</td></tr><tr><td>რისტრეტო</td><td>9,00 ₾</td></tr></table>"))
S("t14_quote_with_cell_marks", [fact("Kapuçino qiyməti", "10,00", A + P6, "კაპუჩინო \u2063  \u2063  \u2063 10,00\u00a0₾", id="c", period="2026")], "{{f:c}} lari.", note="real session: quote copied from fetch_text output with cell separators")
S("s22_factcheck_no_receipt", [d23], "{{f:d}} mlrd manat.", fc=FC([d23]), receipt=False, note="real session: main agent copied verdicts itself (no fact-checker receipt)")
json.dump(RESULTS, open(HERE / "r7sem_results.json", "w"), ensure_ascii=False, indent=1)
