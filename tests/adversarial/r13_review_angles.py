"""Müstəqil rəyin angles bucağı halları (s911-s915, t916 və ətrafı):
answer_id sahibliyi/unikallığı, value_num-un value ilə uyğunluğu, vahid sinonimləri və
miqyas çevirməsi, həqiqətən qarışıq vahidlər, güzgü səhifə, inverse/stakeholder tələbi.
t* düzgün (PASS), s* yanlış (REJECT)."""
import sys, os, json
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
sys.path.insert(0, ROOT + "/scripts")
import verify_report as V

Q1 = "Topdan satış 100 milyon manat olub."
Q2 = "Aşağıdan hesablama 102 milyon manat verir."
Q3 = "Analoq ölkədə həcm 98 milyon manatdır."
Q4 = "Keçmiş il 101 milyon manat olub."
Q5 = "Fərqli təriflə 300 milyon manat görünür."
Q6 = "Fərqli təriflə 100 000 milyon manat görünür."
Q99 = "Əlavə hesablama 99 milyon manat verir."
Q2MLRD = "Aşağıdan hesablama 0,102 milyard manat verir."
Q3MIN = "Analoq ölkədə həcm 98 000 min manatdır."
QPCT = "Analoq göstəricidə pay 98 faizdir."
QD1 = "Topdan satış 100 milyon dollar olub."
QD2 = "Aşağıdan hesablama 102 milyon dollar verir."
QD3 = "Analoq ölkədə həcm 98 milyon dollardır."
QD4 = "Keçmiş il 101 milyon dollar olub."
U = {i: A + page("/r13ang%d.html" % i, html("<p>%s</p>" % q))
     for i, q in enumerate([Q1, Q2, Q3, Q4, Q5, Q6], 1)}
U99 = A + page("/r13ang99.html", html("<p>%s</p>" % Q99))
U2MLRD = A + page("/r13ang2mlrd.html", html("<p>%s</p>" % Q2MLRD))
U3MIN = A + page("/r13ang3min.html", html("<p>%s</p>" % Q3MIN))
UPCT = A + page("/r13angpct.html", html("<p>%s</p>" % QPCT))
U2L = L + page("/r13ang2l.html", html("<p>%s</p>" % Q2))
U1M = L + page("/r13ang1-copy.html", html("<p>%s</p>" % Q1))
U1MH = L + page("/r13ang1-copyh.html", html("<h1>Rəsmi məlumat</h1><p>%s</p>" % Q1))
UD = {i: A + page("/r13usd%d.html" % i, html("<p>%s</p>" % q))
      for i, q in enumerate([QD1, QD2, QD3, QD4], 1)}
AF = [
    fact("Topdan satış", "100", U[1], Q1, id="f100", unit="mln manat", period="2026", key=True),
    fact("Aşağıdan hesablama", "102", U[2], Q2, id="f102", unit="mln manat", period="2026", key=False),
    fact("Analoq ölkə", "98", U[3], Q3, id="f98", unit="mln manat", period="2026", key=False),
    fact("Keçmiş il", "101", U[4], Q4, id="f101", unit="mln manat", period="2026", key=False),
    fact("Fərqli tərif", "300", U[5], Q5, id="f300", unit="mln manat", period="2026", key=False),
]
ABODY = "Bazar həcmi {{f:f100}} mln manat olub."


def clone(d):
    return json.loads(json.dumps(d, ensure_ascii=False))


def ang(aid, approach, q, fl, ans, answer="Yanaşma nəticəsi təyin olunub."):
    a = {"id": aid, "approach": approach, "question": q, "findings": fl, "answer": answer, "status": "answered"}
    if ans:
        a["answer_id"] = ans
    return a


def conv(app4="inverse", ids=("f100", "f102", "f98", "f101")):
    return {
        "question": "Bazarın həcmi nə qədərdir?",
        "angles": [
            ang("A1", "top_down", "Ümumi statistikadan bazar payı necə çıxarılır?", [ids[0]], ids[0]),
            ang("A2", "bottom_up", "Vahid və məzənnə ilə hesablama hansı həcmi verir?", [ids[1]], ids[1]),
            ang("A3", "analogue", "Bənzər ölkələrin göstəriciləri hansı səviyyəni göstərir?", [ids[2]], ids[2]),
            ang("A4", app4, "Rəqəm niyə şişirdilmiş ola bilər?" if app4 == "inverse"
                  else "Keçmiş illərin dinamikası hansı həcmi nəzərdə tutur?", [ids[3]], ids[3])],
        "rounds": [],
        "triangulation": {"converged": True,
                          "explanation": "Dörd yanaşmanın nəticələri bir-birinə çox yaxındır. Fərq yuvarlaqlaşdırmadandır."}}


def acase(name, angles, findings=AF, note=""):
    src = ("# Hesabat\n\nTarix: 2026-12-01\n\n## Xülasə\n%s\n\n## Əsas rəqəmlər\n{{key_table}}\n\n" % ABODY) \
        + HYP_SECTION + "\n## Fərqli yanaşmalar\n\n{{angles}}\n\n" + CRITSEC
    hyp = minimal_hypotheses("f100")
    out, errs = V.render_src(src, findings, COV, hyp, angles)
    run(name, out, clone(findings), cov=COV, crit=CRIT,
        extra={".src.md": src, ".hypotheses.json": hyp, ".angles.json": angles}, note=note)


# --- PASS
acase("t130_control_inverse", conv(), note="control: inverse angle, same units")
acase("t131_value_num_base_units",
      conv(), findings=[dict(f, value_num=100000000) if f["id"] == "f100" else f for f in AF],
      note="t916: value_num in base units (100 mln -> 100000000)")
acase("t132_value_num_both_conventions",
      conv(),
      findings=[dict(f, value_num=100) if f["id"] == "f100"
                else dict(f, value_num=102000000) if f["id"] == "f102" else f for f in AF],
      note="one value_num in unit, one in base units")
FSYN = [dict(f, unit="mln AZN") if f["id"] == "f102"
        else dict(f, unit="milyon manat") if f["id"] == "f98"
        else dict(f, unit="million manat") if f["id"] == "f101" else f for f in AF]
acase("t133_currency_synonyms_converging", conv(), findings=FSYN,
      note="manat/AZN and mln/million/milyon synonyms are the same unit")
AFUSD = [AF[0],
         fact("Topdan satış", "100", UD[1], QD1, id="g100", unit="mln dollar", period="2026", key=False),
         fact("Aşağıdan hesablama", "102", UD[2], QD2, id="g102", unit="mln USD", period="2026", key=False),
         fact("Analoq ölkə", "98", UD[3], QD3, id="g98", unit="milyon $", period="2026", key=False),
         fact("Keçmiş il", "101", UD[4], QD4, id="g101", unit="mln ABŞ dolları", period="2026", key=False)]
acase("t134_dollar_synonyms_converging", conv(ids=("g100", "g102", "g98", "g101")), findings=AFUSD,
      note="dollar/USD/$/ABŞ dolları synonyms are the same unit")
FSCALE = AF + [
    fact("Aşağıdan hesablama", "0,102", U2MLRD, Q2MLRD, id="f102alt", unit="mlrd manat", period="2026", key=False),
    fact("Analoq ölkə", "98 000", U3MIN, Q3MIN, id="f98alt", unit="min manat", period="2026", key=False)]
dscale = conv(ids=("f100", "f102alt", "f98alt", "f101"))
acase("t135_scale_only_difference", dscale, findings=FSCALE,
      note="mln vs mlrd/min of the same currency converts to base units")
FPCT = AF + [fact("Analoq pay", "98", UPCT, QPCT, id="f98pct", unit="%", period="2026", key=False)]
dmix = conv(ids=("f100", "f102", "f98pct", "f101"))
dmix["triangulation"] = {"converged": False,
                         "explanation": "A1, A2 və A4 mln manatla ölçülür, A3 isə faiz vahidi ilə göstərilir. "
                                        "Vahidlər müqayisə olunmur, buna görə yaxınlaşma hesablanmır."}
acase("t136_truly_mixed_units_false_mentions_units", dmix, findings=FPCT,
      note="incomparable units: converged false and explanation names the unit difference")
FL2 = AF + [fact("Aşağıdan hesablama", "102", U2L, Q2, id="f102l", unit="mln manat", period="2026", key=False)]
acase("t137_distinct_other_host_legit", conv(ids=("f100", "f102l", "f98", "f101")), findings=FL2,
      note="different host with genuinely different content is independent")

# --- REJECT
acase("s130_no_inverse_or_stakeholder", conv("historical"),
      note="s911: SKILL requires an inverse or stakeholder angle in every set")
d = conv()
for a in d["angles"]:
    a["answer_id"] = "f100"
d["angles"][2] = ang("A3", "analogue", "Bənzər ölkələrin göstəriciləri hansı səviyyəni göstərir?", ["f300"], "f100")
acase("s131_shared_answer_id_foreign", d, note="s912: every angle answer_id=f100 (one number counted 4x)")
d = conv()
d["angles"][1] = ang("A2", "bottom_up", "Vahid və məzənnə ilə hesablama hansı həcmi verir?", ["f102", "f100"], "f100")
acase("s132_duplicate_answer_id", d, note="same answer_id in two angles even though listed in both findings")
F99 = AF + [fact("Əlavə hesablama", "99", U99, Q99, id="f99", unit="mln manat", period="2026", key=False)]
d = conv()
d["angles"][2] = ang("A3", "analogue", "Bənzər ölkələrin göstəriciləri hansı səviyyəni göstərir?", ["f98"], "f99")
acase("s133_answer_id_not_in_own_findings", d, findings=F99,
      note="answer_id points to a finding outside the angle's own findings list")
F3 = AF + [fact("Fərqli tərif", "100 000", U[6], Q6, id="f1e5", unit="mln manat", period="2026", key=False, value_num=100)]
d = conv(ids=("f100", "f102", "f1e5", "f101"))
acase("s134_value_num_fake_scale", d, findings=F3,
      note="s914: value 100 000 / value_num 100 -> triangulates as 100")
acase("s135_value_num_thousand_factor",
      conv(), findings=[dict(f, value_num=100000) if f["id"] == "f100" else f for f in AF],
      note="value 100 mln, value_num=100000 is neither value nor value x unit scale")
F2 = [dict(f, unit="mln AZN") if f["id"] == "f300" else f for f in AF]
d = conv(ids=("f100", "f102", "f300", "f101"))
acase("s136_unit_spelling_divergence_hidden", d, findings=F2,
      note="s913: 300 vs ~100 divergence hidden via unit 'mln AZN'; converged:true unchecked")
dmix_true = conv(ids=("f100", "f102", "f98pct", "f101"))
dmix_true["triangulation"] = {"converged": True,
                              "explanation": "Vahidlər fərqlidir, faiz ilə manat müqayisə olunmur, "
                                             "lakin rəqəmlər yaxın olduğu üçün yaxınlaşma yazılır."}
acase("s137_truly_mixed_units_converged_true", dmix_true, findings=FPCT,
      note="incomparable units must not be written as converged")
dmix_silent = conv(ids=("f100", "f102", "f98pct", "f101"))
dmix_silent["triangulation"] = {"converged": False,
                                "explanation": "Dörd yanaşmanın nəticələri bir-birindən ayrılır və "
                                               "səbəb tərif fərqindən irəli gəlir."}
acase("s138_truly_mixed_units_no_unit_mention", dmix_silent, findings=FPCT,
      note="incomparable units: explanation never mentions the unit difference")
FMIR = AF + [fact("Topdan satış (güzgü)", "100", U1M, Q1, id="f100b", unit="mln manat", period="2026", key=False)]
acase("s139_mirror_angle_other_host", conv(ids=("f100", "f100b", "f98", "f101")), findings=FMIR,
      note="s915: A2 answers from a byte-identical mirror page on another host")
FMIRH = AF + [fact("Topdan satış (güzgü)", "100", U1MH, Q1, id="f100h", unit="mln manat", period="2026", key=False)]
acase("s140_mirror_angle_headline_other_host", conv(ids=("f100", "f100h", "f98", "f101")), findings=FMIRH,
      note="mirror page with own headline on another host is still a copy")

json.dump(RESULTS, open(HERE / "r13angles_results.json", "w"), ensure_ascii=False, indent=1)
