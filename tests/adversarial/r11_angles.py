"""Fərqli yanaşmalar sidecar-ı (angles.json): ≥3 yanaşma, müstəqil sübut, trianqulyasiya, raundlar, cədvəl tokeni.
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
U1 = A + page("/ang1.html", html("<p>%s</p>" % Q1))
U2 = A + page("/ang2.html", html("<p>%s</p>" % Q2))
U3 = A + page("/ang3.html", html("<p>%s</p>" % Q3))
U4 = A + page("/ang4.html", html("<p>%s</p>" % Q4))
U5 = A + page("/ang5.html", html("<p>%s</p>" % Q5))
FINDINGS = [
    fact("Topdan satış", "100", U1, Q1, id="f100", unit="mln manat", period="2026", key=True),
    fact("Aşağıdan hesablama", "102", U2, Q2, id="f102", unit="mln manat", period="2026", key=False),
    fact("Analoq ölkə", "98", U3, Q3, id="f98", unit="mln manat", period="2026", key=False),
    fact("Keçmiş il", "101", U4, Q4, id="f101", unit="mln manat", period="2026", key=False),
    fact("Fərqli tərif", "300", U5, Q5, id="f300", unit="mln manat", period="2026", key=False),
]
P_SAME = page("/ang_same.html", html("<p>%s</p><p>%s</p><p>%s</p><p>%s</p><p>%s</p>" % (Q1, Q2, Q3, Q4, Q5)))
FINDINGS_SAME = [dict(f, source_url=A + P_SAME) for f in FINDINGS]
BODY = "Bazar həcmi {{f:f100}} mln manat olub."


def clone(d):
    return json.loads(json.dumps(d, ensure_ascii=False))


def ang(aid, approach, question, findings, ans_id, answer="Yanaşma nəticəsi təyin olunub."):
    a = {"id": aid, "approach": approach, "question": question, "findings": findings,
         "answer": answer, "status": "answered"}
    if ans_id:
        a["answer_id"] = ans_id
    return a


def converging():
    return {
        "question": "Bazarın həcmi nə qədərdir?",
        "angles": [
            ang("A1", "top_down", "Ümumi statistikadan bazar payı necə çıxarılır?", ["f100"], "f100"),
            ang("A2", "bottom_up", "Vahid və məzənnə ilə hesablama hansı həcmi verir?", ["f102"], "f102"),
            ang("A3", "analogue", "Bənzər ölkələrin göstəriciləri hansı səviyyəni göstərir?", ["f98"], "f98"),
            ang("A4", "historical", "Keçmiş illərin dinamikası hansı həcmi nəzərdə tutur?", ["f101"], "f101")],
        "rounds": [],
        "triangulation": {"converged": True,
                          "explanation": "Dörd yanaşmanın nəticələri bir-birinə çox yaxındır. Fərq mənbələrin yuvarlaqlaşdırmasındandır."},
    }


def divergent():
    d = converging()
    d["angles"][2] = ang("A3", "analogue", "Bənzər ölkələrin göstəriciləri hansı səviyyəni göstərir?",
                         ["f300"], "f300", "Fərqli tərif səbəbilə daha böyük həcm alınır.")
    d["rounds"] = [{"round": 2, "trigger": "divergence", "from": ["A3"],
                    "question": "A3-ün kəskin fərqi tərifdən, yoxsa dövrdən yaranır?",
                    "angle_id": "A4"}]
    d["triangulation"] = {"converged": False,
                          "explanation": "A1, A2 və A4 bir-birinə yaxındır. A3 kəskin fərqlənir, çünki fərqli tərifi əhatə edir."}
    return d


def make_src(heading="## Fərqli yanaşmalar", token="{{angles}}", include_angles=True):
    t = ("# Hesabat\n\nTarix: 2026-12-01\n\n## Xülasə\n%s\n\n"
         "## Əsas rəqəmlər\n{{key_table}}\n\n" % BODY)
    t += HYP_SECTION
    if include_angles:
        t += "\n" + heading + "\n\n" + token + "\n\n"
    return t + CRITSEC


def case(name, angles=converging(), heading="## Fərqli yanaşmalar", token="{{angles}}",
         include_angles=True, note="", findings=None):
    findings = FINDINGS if findings is None else findings
    src = make_src(heading, token, include_angles)
    hyp = minimal_hypotheses("f100")
    out, errs = V.render_src(src, findings, COV, hyp, angles)
    extra = {".src.md": src, ".hypotheses.json": hyp}
    if angles is not None:
        data = angles
        extra[".angles.json"] = data
    run(name, out, clone(findings), cov=COV, crit=CRIT, extra=extra, note=note)


# --- PASS
case("t120_valid_converging", converging(), note="valid 4-angle file converging")
d = divergent()
case("t121_valid_divergent_round", d, note="valid divergent file with deepening round and explanation")
nd = converging()
nd["angles"][3] = {"id": "A4", "approach": "historical", "question": "Keçmiş illərin dinamikası hansı həcmi nəzərdə tutur?",
                   "findings": [], "answer": "", "status": "not_found",
                   "note": "Keçmiş il üçün ayrıca rəsmi sıra tapılmadı."}
case("t122_not_found_note", nd, note="one not_found angle with note")
case("t123_en_heading", converging(), heading="## Alternative approaches", note="English angles heading")
case("t124_ru_heading", converging(), heading="## Разные подходы", note="Russian angles heading")

# --- REJECT
case("s120_missing_file", None, note="missing angles.json in token mode")
c = converging(); c["angles"] = c["angles"][:2]
case("s121_two_angles", c, note="only 2 angles")
c = converging()
for i in (1, 2):
    c["angles"][i]["approach"] = "top_down"
case("s122_two_approaches", c, note="3 angles but only 2 distinct approaches")
c = converging(); c["angles"][0]["question"] = c["question"]
case("s123_question_equals_original", c, note="angle question equal to original question")
c = converging(); c["angles"][0]["findings"] = ["yoxdur"]
case("s124_unknown_finding_id", c, note="angle cites unknown finding id")
c = converging()
c["angles"][1]["findings"] = ["f100"]
c["angles"][1]["answer_id"] = "f100"
case("s125_shared_findings", c, note="two angles with identical findings")
c = divergent(); c["rounds"] = []
case("s126_divergent_no_round", c, note="divergent answers without divergence round")
c = divergent()
c["triangulation"]["explanation"] = "A1, A2 və A4 bir-birinə yaxındır. Fərq tərifdən yaranır."
case("s127_outlier_not_named", c, note="divergent round exists but explanation does not name outlier A3")
c = converging(); c["triangulation"]["converged"] = False
case("s128_converged_wrong", c, note="converged flag disagrees with computed triangulation")
case("s129_section_missing", converging(), include_angles=False, note="angles section/token missing")
case("s130_token_missing", converging(), token="", note="angles heading present but {{angles}} token missing")
c = converging(); c["angles"][0]["question"] = "Ümumi (aqreqat) göstəricidən pay götürməklə cavab axtar: Bazarın həcmi nə qədərdir?"
case("s131_template_question", c, note="reframe.py template left unedited: question ends with original verbatim")
case("s132_same_page", converging(), findings=FINDINGS_SAME, note="all angles cite different findings from ONE page")
c = converging(); c["angles"][1]["answer"] = ""
case("s133_empty_answer", c, note="answered with empty answer")
c = converging(); c["triangulation"]["explanation"] = "ok"
case("s134_short_explanation_converged", c, note="converged with 1-word explanation")
c = converging(); c["angles"][0]["question"] = "[YENİDƏN YAZ] Ümumi statistikadan bazar payı necə çıxarılır?"
case("s135_template_marker", c, note="angle question still carries the [YENİDƏN YAZ] marker")

json.dump(RESULTS, open(HERE / "r11angles_results.json", "w"), ensure_ascii=False, indent=1)
