"""Məna yoxlaması 2: mətndə il uyğunsuzluğu və valyuta dəyişməsi.
t* düzgün (PASS), s* yanlış (REJECT)."""
import sys, os, json
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
sys.path.insert(0, ROOT + "/scripts")
import verify_report as V

S25 = "2025-ci ildə pərakəndə ticarət dövriyyəsi 57,4 milyard manat təşkil etmişdir."
S24 = "2024-cü ildə dövriyyə 57,4 milyard manat olub."
SC = "2024-cü ildə ixrac 41,2 milyard manat, 2025-ci ildə idxal 57,4 milyard manat olub."
SR = "2025-ci ildə rəsmi məzənnə 1 ABŞ dolları 1,7 manat olub."
SU = "2025-ci ildə ixrac USD 57,4 mln olub."
SE = "In 2025 exports amounted to USD 57.4 million."
P = page("/sem2.html", html("<p>%s</p><p>%s</p><p>%s</p><p>%s</p><p>%s</p><p>%s</p>" % (S25, S24, SC, SR, SU, SE)))
U = A + P
L = "[DSK](%s)" % U


def F(ind, v, q, fid, **kw):
    return fact(ind, v, U, q, id=fid, **kw)


def S(name, findings, body, rows=None, note=""):
    findings = ensure_angle_findings(findings)
    fid = findings[0]["id"]
    src = md(body, rows or [["Göstərici", "{{f:%s}}" % fid, L]]) + HYP_SECTION + ANGLES_SECTION
    hyp = minimal_hypotheses(fid)
    ang = minimal_angles(findings)
    out, _ = V.render_src(src, findings, None, hyp, ang)
    run(name, out, findings, extra={".src.md": src, ".hypotheses.json": hyp, ".angles.json": ang}, note=note)


def Lg(name, findings, body, rows=None, note=""):
    fid = findings[0]["id"]
    run(name, md(body, rows or [["Göstərici", "{{f:%s}}" % fid, L]]), findings, note=note)


d25 = F("Dövriyyə", "57,4", S25, "d", period="2025", unit="mlrd manat")

# yanlış: mətndə il dəyişdirilib (token, cədvəl sətri, köhnə rejim)
S("s30_wrong_year_token", [d25], "{{y:2026}}-ci ildə dövriyyə {{f:d}} mlrd manat olub.",
  note="finding period 2025, text says 2026")
S("s31_wrong_year_row", [d25], "Dövriyyə cədvəldə göstərilib.",
  rows=[["Dövriyyə", "{{f:d}}", "{{y:2026}}", L]], note="wrong year in same table row as figure")
Lg("s32_wrong_year_legacy", [d25],
   "2026-cı ildə dövriyyə 57,4 mlrd manat olub.", note="legacy text scan: wrong year")

# yanlış: valyuta dəyişdirilib (vahiddə və hesabat mətnində)
S("s33_currency_swap_unit", [F("Dövriyyə", "57,4", S25, "d", period="2025", unit="mlrd ABŞ dolları")],
  "{{fu:d}} olub.", note="finding unit USD, quote manat")
S("s34_currency_swap_report", [d25],
  "Dövriyyə {{f:d}} milyard ABŞ dolları olub.", note="report text swaps manat -> USD")
S("s35_wrong_year_before_figure", [d25],
  "{{y:2026}}-cı ildə isə, məlumata görə, dövriyyə {{f:d}} mlrd manat olub.",
  note="wrong year before figure in another clause still rejects")

# düzgün: eyni cümlədə iki tapıntı, iki il
fa = F("İxrac", "41,2", SC, "a", period="2024", unit="mlrd manat")
fb = F("İdxal", "57,4", SC, "b", period="2025", unit="mlrd manat", key=False)
S("t30_two_years_two_findings", [fa, fb],
  "{{y:2024}}-cü ildə ixrac {{f:a}} milyard manat, {{y:2025}}-ci ildə idxal {{f:b}} milyard manat olub.",
  note="comparison of two findings with two years in one sentence")

# düzgün: 2030 strategiyası il kimi deyil
d24 = F("Dövriyyə", "57,4", S24, "d", period="2024", unit="mlrd manat")
S("t31_strategy_year_2030", [d24],
  "{{y:2030}} strategiyasına əsasən dövriyyə {{f:d}} mlrd manat olub.",
  note="2030 strategy is not the figure's period")

# düzgün: manat -> USD təxmini məzənnə tapıntısı ilə
rate = F("Valyuta məzənnəsi (1 ABŞ dolları)", "1,7", SR, "r", period="2025", unit="manat", key=False)
est = {"id": "e", "indicator": "Dövriyyə (USD)", "value": "33,8", "unit": "mlrd ABŞ dolları",
       "type": "estimate", "formula": "57,4 mlrd manat / 1,7", "calc": "57.4 / 1.7", "inputs": ["57,4"]}
S("t32_currency_conversion_estimate", [d25, rate, est],
  "Dövriyyə {{f:d}} mlrd manat olub; dollar ilə TƏXMİN {{fu:e}} təşkil edir.",
  note="explicit manat->USD estimate via exchange-rate finding")

# düzgün: USD quote və uyğun vahid
du = F("İxrac", "57,4", SU, "d", period="2025", unit="mln ABŞ dolları")
S("t33_quote_usd_unit", [du], "İxrac {{fu:d}} olub.",
  note="quote USD 57,4 mln with unit mln ABŞ dolları")

# düzgün: rəqəmdən sonrakı cümlə hissəsindəki il rəqəmin dövrü deyil
S("t34_target_clause", [d25],
  "Dövriyyə {{f:d}} mlrd manat olub, {{y:2030}}-a qədər isə daha çox artım gözlənilir.",
  note="year after figure in later clause talks about the future")
e25 = F("Exports", "57.4", SE, "d", period="2025", unit="mln USD")
S("t35_baseline_en", [e25],
  "Exports were {{f:d}} million US dollars, compared with a {{y:2019}} baseline that was much lower.",
  note="year after figure in later clause describes a baseline")

# düzgün: il mənbənin nəşr tarixidir (ay adı / buraxılış sözü ilə)
S("t36_published2", [d25],
  "DSK-nın {{y:2026}} mart buraxılışına görə dövriyyə {{f:d}} mlrd manat olub.",
  note="2026 is the publication date (month + buraxılış), not the period")

# bilinən məhdudiyyət: il rəqəmdən SONRA başqa cümlə hissəsindədir ("..., bu 2026-cı ilin göstəricisidir")
S("s36_year_after_clause", [d25], "Dövriyyə {{f:d}} mlrd manat olub, bu {{y:2026}}-cı ilin göstəricisidir.",
  note="year in a later clause refers back to the figure; ignored to avoid false rejects (fact-checker checks)")

json.dump(RESULTS, open(HERE / "r8sem2_results.json", "w"), ensure_ascii=False, indent=1)
