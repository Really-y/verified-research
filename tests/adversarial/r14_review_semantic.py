"""Rəyçi təkrar istehsalı: ətribusiya formaları, təsdiq source_org, gələcək/cari il, valyuta miqyas nöqtəsi.
s* yanlış (REJECT), t* düzgün (PASS)."""
import sys, os, json
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
sys.path.insert(0, ROOT + "/scripts")
import verify_report as V

S1 = "2025-ci ildə pərakəndə ticarət dövriyyəsi 57,4 milyard manat təşkil etmişdir."
P_M = page("/r14_ind_main.html", html("<h1>Rəsmi statistika</h1><p>%s</p>" % S1))
U = A + P_M
base = "2025-ci ildə dövriyyə 57,4 mlrd manat olub. "
row = [["Dövriyyə", "57,4 mlrd manat", "[DSK](%s)" % U]]
SO = "Dövlət Statistika Komitəsi"


def main_f(**kw):
    return fact("Dövriyyə", "57,4", U, S1, period="2025", value_num=57.4,
                source_tier=5, tier_reason=None, **kw)


def corr(path, quote, value="57,4", value_num=57.4, body=None, **kw):
    p = page(path, html(body or ("<p>%s</p>" % quote)))
    d = {"source_url": L + p, "quote": quote, "value": value, "value_num": value_num,
         "source_tier": 3, "tier_reason": "müstəqil xəbər saytı"}
    d.update(kw)
    return d


def S(name, f, note):
    run(name, md(base, row), [f], note=note)


# --- ətribusiya formaları (s920-s923) və təsdiqin source_org-u (s924)
S("s920_attr_reqemlerine", main_f(source_org=SO, corroboration=[corr(
    "/r14_r1.html", "Dövlət Statistika Komitəsinin rəqəmlərinə görə, dövriyyə 57,4 milyard manat olub")]),
  "'rəqəmlərinə görə' attribution")
S("s921_attr_hesabatina", main_f(source_org=SO, corroboration=[corr(
    "/r14_r2.html", "Dövlət Statistika Komitəsinin hesabatına görə, dövriyyə 57,4 milyard manat olub")]),
  "'hesabatına görə' attribution")
S("s922_attr_en_reported", main_f(source_org=[SO, "State Statistics Committee"], corroboration=[corr(
    "/r14_r3.html", "The State Statistics Committee reported retail turnover of 57.4 billion manat.",
    value="57.4")]), "'X reported' attribution")
S("s923_attr_aciqlayib", main_f(source_org=SO, corroboration=[corr(
    "/r14_r4.html", "Dövlət Statistika Komitəsi açıqlayıb ki, dövriyyə 57,4 milyard manat olub")]),
  "'X açıqlayıb' attribution")
S("s924_corr_same_source_org", main_f(source_org=SO, corroboration=[corr(
    "/r14_r5.html", "Rəsmi portalda dövriyyə 57,4 milyard manat kimi göstərilib",
    source_org=SO, origin="own")]), "corroboration declares the SAME source_org as main")

S("t920_other_org_attr", main_f(source_org=SO, corroboration=[corr(
    "/r14_t1.html", "Beynəlxalq Valyuta Fondunun hesabatına görə, dövriyyə 57,4 milyard manat olub")]),
  "different organisation with same attribution form is independent")
S("t921_corr_other_source_org", main_f(source_org=SO, corroboration=[corr(
    "/r14_t2.html", "Müstəqil hesablamada dövriyyə 57,4 milyard manat olub",
    source_org="Beynəlxalq Valyuta Fondu")]), "corroboration source_org is a different organisation")

# --- il və valyuta (token rejimi)
S_REF = "2024-cü ildə məsrəf 5,0 milyard manat olub."
P_REF = page("/r14_ref.html", html("<p>%s</p>" % S_REF))


def mk(name, s1, per1, unit1, body, note):
    p = page("/%s.html" % name, html("<p>%s</p>" % s1))
    fs = [fact("Satış", "7,4", A + p, s1, id="f1", period=per1, unit=unit1, key=True),
          fact("Məsrəf", "5,0", L + P_REF, S_REF, id="f2", period="2024", unit="mlrd manat", key=True)]
    fs = ensure_angle_findings(fs)
    body = body + " Məsrəf {{f:f2}} mlrd manat olub."
    src = md(body, [["Satış", "{{f:f1}}", "[DSK](%s)" % (A + p)]]) + HYP_SECTION + ANGLES_SECTION
    hyp = minimal_hypotheses("f1")
    ang = minimal_angles(fs)
    out, _ = V.render_src(src, fs, None, hyp, ang)
    run(name, out, json.loads(json.dumps(fs)), extra={".src.md": src, ".hypotheses.json": hyp, ".angles.json": ang}, note=note)


mk("t930_control", "2025-ci ildə satış 7,4 milyard manat olub.", "2025", "mlrd manat",
   "{{y:2025}}-ci ildə satış {{f:f1}} mlrd manat olub.", "control")
mk("s931_year_control", "2025-ci ildə satış 7,4 milyard manat olub.", "2025", "mlrd manat",
   "{{y:2019}}-cu ildə satış {{f:f1}} mlrd manat olub.", "control: wrong past year is caught")
mk("s932_forecast_as_past", "2030-cu ildə satış 7,4 milyard manata çatacaq.", "2030", "mlrd manat",
   "{{y:2024}}-cü ildə satış {{f:f1}} mlrd manat olub.", "2030 forecast reported as 2024 actual")
mk("s933_current_year_as_past", "2026-cı ildə satış 7,4 milyard manat olub.", "2026", "mlrd manat",
   "{{y:2019}}-cu ildə satış {{f:f1}} mlrd manat olub.", "current-year 2026 figure reported as 2019")
mk("t931_forecast_year_ok", "2030-cu ildə satış 7,4 milyard manata çatacaq.", "2030", "mlrd manat",
   "{{y:2030}}-cu ildə satış {{f:f1}} mlrd manata çatacaq.", "matching future year is accepted")
mk("s934_cur_control", "2025-ci ildə satış 7,4 milyard dollar olub.", "2025", "mlrd dollar",
   "{{y:2025}}-ci ildə satış {{f:f1}} mlrd manat olub.", "control: dollar->manat caught")
mk("s935_cur_scale_dot", "2025-ci ildə satış 7,4 milyard dollar olub.", "2025", "mlrd dollar",
   "{{y:2025}}-ci ildə satış {{f:f1}} mlrd. manat olub.", "dollar->manat with 'mlrd.' abbreviation")
mk("s936_cur_quote_dot", "2025-ci ildə satış 7,4 mlrd. dollar olub.", "2025", "mlrd manat",
   "{{y:2025}}-ci ildə satış {{f:f1}} mlrd manat olub.", "quote 'mlrd. dollar' -> unit manat, report manat")
mk("t932_currency_scale_dot_ok", "2025-ci ildə satış 7,4 milyard dollar olub.", "2025", "mlrd dollar",
   "{{y:2025}}-ci ildə satış {{f:f1}} mlrd. dollar olub.", "dollar with 'mlrd.' in both quote and report")
mk("t933_currency_quote_dot_ok", "2025-ci ildə satış 7,4 mlrd. dollar olub.", "2025", "mlrd dollar",
   "{{y:2025}}-ci ildə satış {{f:f1}} mlrd. dollar olub.", "quote 'mlrd. dollar' matches USD unit and report")

json.dump(RESULTS, open(HERE / "r14rev_results.json", "w"), ensure_ascii=False, indent=1)
