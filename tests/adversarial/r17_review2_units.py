"""İkinci rəyin vahid/calc halları (task24): birgə vahid parseri (mn/bn/m/b, millions/thousands,
% = percent = faiz, ton = tonnes), adi hipotez formaları (x12, (a+b)/2, a/b*100-100, faiz kəsri,
CAGR) və aralıq bucaq cavabı (orta nöqtə + sərhədlər). t* düzgün (PASS), s* yanlış (REJECT)."""
import sys, os, json
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
sys.path.insert(0, ROOT + "/scripts")
import verify_report as V


def clone(d):
    return json.loads(json.dumps(d, ensure_ascii=False))


# ---------- hipotezlər ----------
def hcase(name, findings, body, h1pred, h1verdict, note=""):
    hyps = {
        "question": "Gəlir xərci üstələyirmi?",
        "hypotheses": [
            {"id": "H1", "statement": "Gəlir xərcdən çoxdur.", "kind": "main",
             "refute_if": "Gəlir-xərc fərqi müsbət olmasa.",
             "predictions": [h1pred], "verdict": h1verdict, "note": "Sınaq nəticəsi qeyd olunub."},
            {"id": "H2", "statement": "Gəlir xərcə bərabərdir.", "kind": "alternative",
             "refute_if": "Fərq sıfırdan fərqli olsa.",
             "predictions": [{"text": "Fərq yoxdur.", "evidence": [], "result": "inconclusive"}],
             "verdict": "inconclusive", "note": "Müqayisə datası çatışmır."},
            {"id": "H3", "statement": "Heç bir effekt yoxdur (status-kvo).", "kind": "null",
             "refute_if": "Müsbət fərq statistik olaraq göstərilsə.",
             "predictions": [{"text": "Fərq gözlənilmir.", "evidence": [], "result": "inconclusive"}],
             "verdict": "inconclusive", "note": "Status-kvo üçün data tapılmadı."}],
        "conclusion": "Nəticə H1 sınağından asılıdır; H2 və H3 üçün data çatışmır.",
    }
    src = ("# Hesabat\n\nTarix: 2026-12-01\n\n## Xülasə\n%s\n\n## Əsas rəqəmlər\n{{key_table}}\n\n" % body) \
        + HYP_SECTION + ANGLES_SECTION + CRITSEC
    ang = minimal_angles(findings)
    out, errs = V.render_src(src, findings, COV, hyps, ang)
    return run(name, out, clone(findings), cov=COV, crit=CRIT,
               extra={".src.md": src, ".hypotheses.json": hyps, ".angles.json": ang}, note=note)


def h1(calc, expect, result="supports"):
    ev = ["f1", "f2"]
    return {"text": "Revenue exceeds costs.", "evidence": ev, "result": result,
            "test": {"calc": calc, "expect": expect}}


Q1 = "In 2025 revenue was USD 7.4 bn."
Q2 = "In 2025 operating costs were USD 4800 mn."
P1 = A + page("/r17h1.html", html("<p>%s</p>" % Q1))
P2 = L + page("/r17h2.html", html("<p>%s</p>" % Q2))
F = [fact("Revenue", "7.4", P1, Q1, id="f1", period="2025", unit="USD bn"),
     fact("Operating costs", "4800", P2, Q2, id="f2", period="2025", unit="USD mn")]
BODY = "In {{y:2025}} revenue was {{f:f1}} bn USD and costs were {{f:f2}} mn USD."
hcase("t170_bn_mn_conversion", F, BODY, h1("7.4 * 1000 - 4800", "> 0"), "supported",
      note="USD bn vs USD mn conversion")
hcase("s170_bn_mn_unscaled", F, BODY, h1("7.4 - 4800", "> 0", "contradicts"), "refuted",
      note="WRONG: bn minus mn unscaled")

Q7 = "Revenue for 2025 was 7,400 (USD millions)."
Q8 = "Operating costs for 2025 were 4,800,000 (USD thousands)."
P7 = A + page("/r17h7.html", html("<p>%s</p>" % Q7))
P8 = L + page("/r17h8.html", html("<p>%s</p>" % Q8))
F7 = [fact("Revenue", "7,400", P7, Q7, id="f1", period="2025", unit="USD millions", value_num=7400000000),
      fact("Operating costs", "4,800,000", P8, Q8, id="f2", period="2025", unit="USD thousands", value_num=4800000000)]
B7 = "In {{y:2025}} revenue was {{f:f1}} million USD and costs were {{f:f2}} thousand USD."
hcase("t171_millions_thousands_conv", F7, B7, h1("7400 * 1000 - 4800000", "> 0"), "supported",
      note="millions -> thousands conversion")
hcase("s171_millions_thousands_unscaled", F7, B7, h1("7400 - 4800000", "> 0", "contradicts"), "refuted",
      note="WRONG: unscaled millions minus thousands")

Q3 = "Average monthly subscription revenue was 484.2 mln manat in 2025."
Q4 = "Annual network costs were 5000 mln manat in 2025."
P3 = A + page("/r17h3.html", html("<p>%s</p>" % Q3))
P4 = L + page("/r17h4.html", html("<p>%s</p>" % Q4))
F3 = [fact("Monthly revenue", "484.2", P3, Q3, id="f1", period="2025", unit="mln manat"),
      fact("Annual costs", "5000", P4, Q4, id="f2", period="2025", unit="mln manat")]
hcase("t172_monthly_x12", F3, "In {{y:2025}} monthly revenue was {{f:f1}} mln manat; annual costs were {{f:f2}} mln manat.",
      h1("484.2 * 12 - 5000", "> 0"), "supported", note="monthly x12 annualisation")
hcase("s172_additive_time_const", F3, "In {{y:2025}} monthly revenue was {{f:f1}} mln manat; annual costs were {{f:f2}} mln manat.",
      h1("484.2 + 12 - 5000", "> 0", "contradicts"), "refuted", note="WRONG: 12 as additive constant")

Q5 = "In 2025 revenue was 7.4 bln manat."
Q6 = "In 2024 revenue was 5.0 bln manat."
P5 = A + page("/r17h5.html", html("<p>%s</p>" % Q5))
P6 = L + page("/r17h6.html", html("<p>%s</p>" % Q6))
F5 = [fact("Revenue 2025", "7.4", P5, Q5, id="f1", period="2025", unit="mlrd manat"),
      fact("Revenue 2024", "5.0", P6, Q6, id="f2", period="2024", unit="mlrd manat")]
B5 = "Revenue rose from {{f:f2}} bn manat in {{y:2024}} to {{f:f1}} bn manat in {{y:2025}}."
hcase("t173_growth_minus100", F5, B5, h1("7.4 / 5.0 * 100 - 100", "> 20"), "supported",
      note="growth = ratio*100 - 100")
hcase("s173_growth100_no_ratio", F5, B5, h1("7.4 - 5.0 + 100", "> 0", "contradicts"), "refuted",
      note="WRONG: additive 100 without ratio*100 form")
hcase("t174_two_year_average", F5, B5, h1("(7.4 + 5.0) / 2", "> 6"), "supported",
      note="average: divisor equals evidence terms")
hcase("s174_average_wrong_divisor", F5, B5, h1("(7.4 + 5.0) / 3", "> 0", "contradicts"), "refuted",
      note="WRONG: /3 for a two-term sum")
hcase("t175_cagr", F5, B5, h1("(7.4 / 5.0) ** (1/4) - 1", "> 0.05"), "supported",
      note="CAGR (a/b)**(1/n)-1")
hcase("s175_cagr_pow_other", F5, B5, h1("7.4 ** 2 - 5.0", "> 0", "contradicts"), "refuted",
      note="WRONG: ** only in CAGR form")
hcase("s176_cagr_n_too_big", F5, B5, h1("(7.4 / 5.0) ** (1/60) - 1", "> 0", "contradicts"), "refuted",
      note="WRONG: CAGR n must be <= 50")

QP1 = "2025-ci ildə gəlir 7,4 milyard manat olub."
QP2 = "2025-ci ildə pay 12,5 faiz olub."
PP1 = A + page("/r17hp1.html", html("<p>%s</p>" % QP1))
PP2 = L + page("/r17hp2.html", html("<p>%s</p>" % QP2))
FP = [fact("Gəlir", "7,4", PP1, QP1, id="f1", period="2025", unit="mlrd manat", key=True),
      fact("Pay", "12,5", PP2, QP2, id="f2", period="2025", unit="%", key=True)]
BP = "Gəlir {{f:f1}} mlrd manat, pay {{f:f2}} faiz olub."
hcase("t177_pct_as_fraction", FP, BP, h1("7.4 * 0.125", "< 1"), "supported",
      note="12.5% evidence used as fraction 0.125")
hcase("s177_pct_fraction_added_to_money", FP, BP, h1("7.4 + 0.125", "> 0", "contradicts"), "refuted",
      note="WRONG: percent fraction added to money unscaled")

QT1 = "2025-ci ildə 7,4 ton yük daşınıb."
QT2 = "2025-ci ildə yük tutumu 5000 kq olub."
PT1 = A + page("/r17ht1.html", html("<p>%s</p>" % QT1))
PT2 = L + page("/r17ht2.html", html("<p>%s</p>" % QT2))
FT = [fact("Yük tonla", "7,4", PT1, QT1, id="f1", period="2025", unit="ton", key=True),
      fact("Yük kq ilə", "5000", PT2, QT2, id="f2", period="2025", unit="kq", key=True)]
BT = "Yük {{f:f1}} ton, tutum {{f:f2}} kq olub."
hcase("t178_ton_kg_conversion", FT, BT, h1("7.4 * 1000 / 5000", "> 1"), "supported",
      note="ton -> kg conversion (x1000)")

json.dump(RESULTS, open(HERE / "r17rev2_results.json", "w"), ensure_ascii=False, indent=1)

# ---------- bucaqlar ----------
def ang(aid, approach, q, fl, ans, answer="Yanaşma nəticəsi təyin olunub."):
    return {"id": aid, "approach": approach, "question": q, "findings": fl, "answer": answer, "status": "answered", "answer_id": ans}


def conv(ids, converged=True, explanation=None, rounds=None):
    return {"question": "Bazarın həcmi nə qədərdir?",
            "angles": [
                ang("A1", "top_down", "Ümumi statistikadan bazar payı necə çıxarılır?", [ids[0]], ids[0]),
                ang("A2", "bottom_up", "Vahid və məzənnə ilə hesablama hansı həcmi verir?", [ids[1]], ids[1]),
                ang("A3", "analogue", "Bənzər ölkələrin göstəriciləri hansı səviyyəni göstərir?", [ids[2]], ids[2]),
                ang("A4", "inverse", "Rəqəm niyə şişirdilmiş ola bilər?", [ids[3]], ids[3])],
            "rounds": rounds or [],
            "triangulation": {"converged": converged,
                              "explanation": explanation or "Dörd yanaşmanın nəticələri bir-birinə çox yaxındır. Fərq yuvarlaqlaşdırmadandır."}}


def acase(name, findings, angles, note=""):
    body = "Bazar həcmi {{f:%s}} olub." % findings[0]["id"]
    src = ("# Hesabat\n\nTarix: 2026-12-01\n\n## Xülasə\n%s\n\n## Əsas rəqəmlər\n{{key_table}}\n\n" % body) \
        + HYP_SECTION + ANGLES_SECTION + CRITSEC
    hyp = minimal_hypotheses(findings[0]["id"])
    out, errs = V.render_src(src, findings, COV, hyp, angles)
    return run(name, out, clone(findings), cov=COV, crit=CRIT,
               extra={".src.md": src, ".hypotheses.json": hyp, ".angles.json": angles}, note=note)


Q = ["The market was worth USD 1200 mn in 2026.",
     "Bottom-up estimate gives USD 1.25 bn for 2026.",
     "Analogue country implies 1180 million US dollars in 2026.",
     "Inverse check: 1.22 billion US dollars in 2026."]
U = [A + page("/r17a%d.html" % i, html("<p>%s</p>" % q)) for i, q in enumerate(Q)]
F = [fact("Market", "1200", U[0], Q[0], id="m1", unit="USD mn", period="2026", value_num=1.2e9, key=True),
     fact("Bottom-up", "1.25", U[1], Q[1], id="m2", unit="USD bn", period="2026", value_num=1.25e9, key=False),
     fact("Analogue", "1180", U[2], Q[2], id="m3", unit="million USD", period="2026", value_num=1.18e9, key=False),
     fact("Inverse", "1.22", U[3], Q[3], id="m4", unit="billion USD", period="2026", value_num=1.22e9, key=False)]
acase("t180_usd_mn_value_num", F, conv(["m1", "m2", "m3", "m4"]), note="'USD mn' with value_num in base units")
F2 = [dict(f) for f in F]; F2[0].pop("value_num")
acase("t181_usd_mn_no_value_num", F2, conv(["m1", "m2", "m3", "m4"]), note="'USD mn' without value_num, converging")
FBAD = [dict(f) for f in F]; FBAD[0] = dict(FBAD[0], value_num=1200000)
acase("s180_usd_mn_fake_value_num", FBAD, conv(["m1", "m2", "m3", "m4"]),
      note="WRONG: value_num 1200000 is neither value nor value x scale")

QM = "The market was worth $1200m in 2026."
UM = A + page("/r17a_m.html", html("<p>%s</p>" % QM))
FM = [dict(F[0], unit="$m", source_url=UM, quote=QM)] + [dict(f) for f in F[1:]]
acase("t182_dollar_m_unit", FM, conv(["m1", "m2", "m3", "m4"]), note="'$m' unit = million USD")

QR = "A different definition gives USD 3–4 bn for 2026."
UR = A + page("/r17a_range.html", html("<p>%s</p>" % QR))
FR = [dict(f) for f in F] + [fact("Wide definition", "3–4", UR, QR, id="m5", unit="USD bn", period="2026", key=False)]
acase("s181_range_answer_hidden", FR, conv(["m1", "m2", "m5", "m4"]),
      note="WRONG: range 3-4 bn vs ~1.2 bn hidden behind converged:true")
honest = conv(["m1", "m2", "m5", "m4"], converged=False,
              explanation="A1, A2 və A4 bir-birinə yaxındır. A3 aralıq cavabı (3–4 milyard) kəskin fərqlənir, çünki fərqli tərifi əhatə edir.",
              rounds=[{"round": 2, "trigger": "divergence", "from": ["A3"],
                       "question": "A3-ün aralıq cavabı tərifdən, yoxsa dövrdən yaranır?", "angle_id": "A4"}])
acase("t183_range_divergent_honest", FR, honest,
      note="range answer honestly reported divergent with round")

QC = "Analogue range gives USD 1.15–1.25 bn for 2026."
UC = A + page("/r17a_close.html", html("<p>%s</p>" % QC))
FC = [dict(f) for f in F] + [fact("Close range", "1.15–1.25", UC, QC, id="m5", unit="USD bn", period="2026", key=False)]
acase("t184_range_converging", FC, conv(["m1", "m2", "m5", "m4"]),
      note="range midpoint and bounds inside the cluster")

QW = "A wide definition gives USD 0.8–1.6 bn for 2026."
UW = A + page("/r17a_wide.html", html("<p>%s</p>" % QW))
FW = [dict(f) for f in F] + [fact("Wide range", "0.8–1.6", UW, QW, id="m5", unit="USD bn", period="2026", key=False)]
acase("s182_range_bounds_wide_hidden", FW, conv(["m1", "m2", "m5", "m4"]),
      note="WRONG: midpoint matches but bounds spread > 30% hidden behind converged:true")

QP = ["Market share was 100 percent in 2026.",
      "Bottom-up share is 102% in 2026.",
      "Analogue share is 98 faiz in 2026.",
      "Inverse check: 101 pct in 2026."]
UP = [A + page("/r17p%d.html" % i, html("<p>%s</p>" % q)) for i, q in enumerate(QP)]
FP = [fact("Share", "100", UP[0], QP[0], id="p1", unit="percent", period="2026", key=True),
      fact("Bottom-up share", "102", UP[1], QP[1], id="p2", unit="%", period="2026", key=False),
      fact("Analogue share", "98", UP[2], QP[2], id="p3", unit="faiz", period="2026", key=False),
      fact("Inverse share", "101", UP[3], QP[3], id="p4", unit="pct", period="2026", key=False)]
acase("t185_percent_synonyms", FP, conv(["p1", "p2", "p3", "p4"]),
      note="'%', percent, faiz, pct are the same unit")

QT = ["Harvest was 100 tonnes in 2026.",
      "Bottom-up gives 102 tons in 2026.",
      "Analogue country harvested 98 t in 2026.",
      "Inverse check: 101 ton in 2026."]
UT = [A + page("/r17t%d.html" % i, html("<p>%s</p>" % q)) for i, q in enumerate(QT)]
FTON = [fact("Harvest", "100", UT[0], QT[0], id="t1", unit="tonnes", period="2026", key=True),
        fact("Bottom-up harvest", "102", UT[1], QT[1], id="t2", unit="tons", period="2026", key=False),
        fact("Analogue harvest", "98", UT[2], QT[2], id="t3", unit="t", period="2026", key=False),
        fact("Inverse harvest", "101", UT[3], QT[3], id="t4", unit="ton", period="2026", key=False)]
acase("t186_ton_synonyms", FTON, conv(["t1", "t2", "t3", "t4"]),
      note="ton = tonnes = tons = t are the same unit")

json.dump(RESULTS, open(HERE / "r17rev2_results.json", "w"), ensure_ascii=False, indent=1)
