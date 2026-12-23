"""Sualın yorumları (readings.json): imza, qərar, atılma səbəbi, ayrıca axtarış və sübut, təsir, fərziyyə, cədvəl.
t* düzgün (PASS), s* yanlış (REJECT)."""
import re, sys, os, json
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
sys.path.insert(0, ROOT + "/scripts")
import verify_report as V

G = "Muzdlu işçilərin orta aylıq nominal əməkhaqqı 1 100 manat olmuşdur."
N = "Vergi və ayırmalardan sonra orta aylıq əməkhaqqı 930 manat təşkil edir."
M = "Əməkhaqqının median səviyyəsi 700 manatdır."
T = "Tam iş günü işləyənlərin orta aylıq əməkhaqqı 1 080 manat olmuşdur."
UG, UN, UM, UT = (A + page("/rd%d.html" % i, html("<p>%s</p>" % q)) for i, q in enumerate((G, N, M, T)))
FS = [fact("Orta aylıq nominal əməkhaqqı", "1 100", UG, G, id="gross", unit="manat"),
      fact("Orta aylıq xalis əməkhaqqı", "930", UN, N, id="net", unit="manat", key=False),
      fact("Median əməkhaqqı", "700", UM, M, id="med", unit="manat", key=False),
      fact("Tam iş günü işləyənlərin əməkhaqqı", "1 080", UT, T, id="full", unit="manat", key=False)]
clone = lambda d: json.loads(json.dumps(d, ensure_ascii=False))


def q(text, lang, kind):
    return {"q": text, "lang": lang, "kind": kind}


def good():
    return {
        "author": "question-interpreter", "question": "Azərbaycanda orta əmək haqqı nə qədərdir?", "single_reason": "",
        "readings": [
            {"id": "R1", "reading": "Muzdlu işçilərin rəsmi orta aylıq nominal əməkhaqqı nə qədərdir?", "axis": "base",
             "likelihood": "likely", "changes_answer": "small", "terms": ["orta aylıq nominal əməkhaqqı"], "decision": "primary",
             "queries": [q("Azərbaycanda orta əmək haqqı", "az", "original"), q("orta aylıq nominal əməkhaqqı statistika", "az", "term")],
             "findings": ["gross"], "answer": "Ayda {{fu:gross}}.", "answer_id": "gross", "status": "answered"},
            {"id": "R2", "reading": "Vergi və ayırmalardan sonra işçinin əlinə orta hesabla nə qədər çatır?", "axis": "definition",
             "likelihood": "likely", "changes_answer": "large", "terms": ["net wage"], "decision": "also",
             "queries": [q("xalis əməkhaqqı vergidən sonra", "az", "term"), q("Azerbaijan average net wage", "en", "official")],
             "findings": ["net"], "answer": "Ələ çatan {{fu:net}}.", "answer_id": "net", "status": "answered"},
            {"id": "R3", "reading": "Tipik işçinin (median) əməkhaqqı nə qədərdir?", "axis": "definition",
             "likelihood": "possible", "changes_answer": "large", "terms": ["median wage"], "decision": "dropped",
             "reason": "low_value", "why": "Rəsmi seriya nadir dərc olunur, sual ortanı soruşur."}],
        "premises": [],
        "effect": {"answer_changes": True, "explanation": "R1 vergidən əvvəlki, R2 isə ələ çatan məbləğdir, ona görə cavab fərqlidir."}}


SRC = ("# Hesabat\n\nTarix: 2026-12-01\n\n## Xülasə\nOrta aylıq nominal əməkhaqqı {{fu:gross}} olub.\n\n"
       "## Sualın yorumları\n\n{{readings}}\n\n## Əsas rəqəmlər\n{{key_table}}\n\n" + HYP_SECTION + ANGLES_SECTION + CRITSEC)
ANG = {"question": "Orta əməkhaqqı sualına fərqli yanaşmalar.",
       "angles": [
           {"id": "A1", "approach": "top_down", "question": "Rəsmi seriya hansı səviyyəni göstərir?", "findings": ["gross"],
            "answer": "Rəsmi nominal səviyyə bəllidir.", "status": "answered"},
           {"id": "A2", "approach": "bottom_up", "question": "Ələ çatan məbləğ necə hesablanır?", "findings": ["net"],
            "answer": "Xalis məbləğ daha azdır.", "status": "answered"},
           {"id": "A3", "approach": "inverse", "question": "Orta göstərici niyə yanıltıcı ola bilər?", "findings": [],
            "answer": "", "status": "not_found", "note": "Əks sübut üçün uyğun mənbə tapılmadı."}],
       "rounds": [], "triangulation": {"converged": False, "explanation": "Rəqəmli cavab göstərilməyib, trianqulyasiya tətbiq olunmadı."}}


def case(name, doc="good", src=SRC, ang=ANG, note="", fs=None, **extra_kw):
    FS = fs or globals()["FS"]
    doc = good() if doc == "good" else doc
    hyp = minimal_hypotheses("gross")
    final = extra_kw.get("readings_after_sign", doc)
    out, _ = V.render_src(src, FS, COV, hyp, ang, readings=final)
    extra = {".src.md": src, ".hypotheses.json": hyp, ".angles.json": ang, ".readings.json": doc, ".search-log.jsonl": DEFAULT_SEARCH_LOG}
    extra.update(extra_kw)
    return run(name, out, clone(FS), cov=COV, crit=CRIT, extra=extra, note=note)


def mut(f):
    d = good(); f(d); return d


R = lambda d, i: d["readings"][i]
# --- düzgün
case("t260_two_readings", note="iki yorum araşdırılıb, üçüncüsü açıq göstərilib")
case("t261_single", minimal_readings(), SRC.replace("## Sualın yorumları\n\n{{readings}}\n\n", ""), note="birmənalı sual: bölmə lazım deyil")
def _nf(d):
    R(d, 1).update(status="not_found", findings=[], answer="", answer_id="", note="Xalis məbləğ rəsmi dərc olunmur.", searched_refs=["S1", "S2"])
case("t262_not_found_reading", mut(_nf), note="yorum üzrə cavab tapılmayıb, axtarış göstərilib")
case("t263_added_by_main", readings_after_sign=mut(lambda d: d["readings"].append(
    {"id": "R4", "added_by": "main", "reading": "Neft sektorundan kənarda orta əməkhaqqı nə qədərdir?", "axis": "population", "likelihood": "possible",
     "changes_answer": "large", "decision": "dropped", "reason": "low_value", "why": "Sualda sektor yazılmayıb, ayrıca araşdırılmadı."})),
     note="əsas agent yorum əlavə edə bilər")
case("t264_false_premise", mut(lambda d: d.update(premises=[{"id": "P1", "text": "Orta əməkhaqqı tipik işçinin gəliridir", "verdict": "false",
     "findings": ["med"], "note": "Median {{fu:med}}, ortadan xeyli azdır."}])), note="yanlış fərziyyə sübutla göstərilir")
case("t265_same_answer", mut(lambda d: R(d, 1).update(decision="dropped", reason="same_answer", why="Tam iş günü üzrə rəqəm demək olar eynidir.", findings=["full"], answer_id="full")),
     note="eyni cavab sübutla atılıb")
case("t266_en_section", src=SRC.replace("## Sualın yorumları", "## How the question was read").replace("{{readings}}", "{{readings:en}}"), note="ingiliscə bölmə")
# --- yanlış
case("s260_missing", None, SRC, note="readings.json yoxdur")
case("s261_unsigned", no_readings_receipt=True, note="yorumları əsas agent özü yazıb")
case("s262_reading_deleted", readings_after_sign=mut(lambda d: d["readings"].pop(2)), note="yorum imzadan sonra səssiz silinib")
case("s263_likelihood_lowered", readings_after_sign=mut(lambda d: R(d, 1).update(likelihood="far_fetched", decision="dropped", reason="far_fetched", why="Bunu demək olar heç kim soruşmur.")),
     note="ehtimal imzadan sonra azaldılıb")
case("s264_vital_dropped", mut(lambda d: R(d, 1).update(decision="dropped", reason="low_value", why="Vaxt azdır, araşdırmağa ehtiyac yoxdur.")), note="vacib yorum əsassız atılıb")
case("s265_no_reason", mut(lambda d: R(d, 2).pop("reason")), note="atılma səbəbi yoxdur")
case("s266_over_limit_false", mut(lambda d: R(d, 2).update(reason="over_limit")), note="limit dolmayıb")
case("s267_two_primary", mut(lambda d: R(d, 1).update(decision="primary")), note="iki əsas yorum")
def _four(d):
    for i in (4, 5):
        x = clone(R(d, 1)); x.update(id="R%d" % i, reading="Başqa mənalı yorum nömrəsiz %s nə soruşur?" % "ab"[i - 4]); d["readings"].append(x)
case("s268_too_many", mut(_four), note="dörd yorum araşdırılıb")
case("s269_no_queries", mut(lambda d: R(d, 1).pop("queries")), note="yorum ayrıca axtarılmayıb")
case("s270_same_queries", mut(lambda d: R(d, 1).update(queries=R(d, 0)["queries"])), note="sorğular başqa yorumdan köçürülüb")
case("s271_paraphrase_only", mut(lambda d: R(d, 1).update(queries=[q("xalis əməkhaqqı", "az", "term"), q("xalis əmək haqqı nədir", "az", "term")])), note="yalnız bir növ sorğu")
case("s272_shared_evidence", mut(lambda d: R(d, 1).update(findings=["gross"], answer="Ayda {{fu:gross}}.", answer_id="gross")), note="iki yorum eyni tapıntı ilə cavablanıb")
case("s273_effect_contradiction", mut(lambda d: d["effect"].update(answer_changes=False)), note="cavablar 15% fərqlənir, amma 'dəyişmir' yazılıb")
case("s274_effect_missing", mut(lambda d: d.pop("effect")), note="təsir yazılmayıb")
case("s275_unsourced_number", mut(lambda d: R(d, 1).update(answer="Ələ təxminən 850 manat çatır.")), note="yorum cavabında mənbəsiz rəqəm")
case("s276_unsourced_effect", mut(lambda d: d["effect"].update(explanation="Fərq təxminən 250 manatdır, ona görə cavab yorumdan asılıdır.")), note="təsir izahında mənbəsiz rəqəm")
case("s277_token_missing", src=SRC.replace("{{readings}}", ""), note="cədvəl tokeni yoxdur")
case("s278_token_late", src=SRC.replace("## Sualın yorumları\n\n{{readings}}\n\n", "").replace(HYP_SECTION, "\n\n## Sualın yorumları\n\n{{readings}}\n" + HYP_SECTION), note="yorumlar rəqəmlərdən sonra")
case("s279_premise_unchecked", mut(lambda d: d.update(premises=[{"id": "P1", "text": "Orta əməkhaqqı tipik işçinin gəliridir"}])), note="fərziyyə yoxlanmayıb")
case("s280_premise_from_memory", mut(lambda d: d.update(premises=[{"id": "P1", "text": "Orta əməkhaqqı tipik işçinin gəliridir", "verdict": "holds"}])), note="fərziyyə hökmü sübutsuz")
case("s281_single_no_reason", dict(minimal_readings(), single_reason=""), SRC.replace("## Sualın yorumları\n\n{{readings}}\n\n", ""), note="tək yorum əsaslandırılmayıb")
case("s282_not_found_no_search", mut(lambda d: (_nf(d), R(d, 1).pop("searched_refs"))), note="tapılmadı, amma axtarış istinadı yoxdur")
case("s283_hidden_possible", mut(lambda d: R(d, 2).update(reason="far_fetched", why="Bunu demək olar heç kim soruşmur.")), note="mümkün yorum gizlədilir")
# köhnə boşluq (bu dövrədə tapıldı): yanaşma cədvəlinin cavab xanası mənbəsiz rəqəmi hesabata yoxlanmadan köçürürdü
bad = clone(ANG); bad["angles"][0]["answer"] = "Rəsmi səviyyə 1 450 manatdır."
case("s284_angle_answer_unsourced", ang=bad, note="yanaşma cavabında mənbəsiz rəqəm")
ok_ = clone(ANG); ok_["angles"][0]["answer"] = "Rəsmi səviyyə 1 100 manatdır (2026)."
case("t284_angle_answer_sourced", ang=ok_, note="yanaşma cavabındakı rəqəm tapıntıdandır")
yr = clone(ANG); yr["angles"][0]["answer"] = "Q3 2025 üçün 2 mənbə eyni səviyyəni göstərir (maddə 98)."
case("t285_angle_answer_codes", ang=yr, note="rüb, il, maddə və mənbə sayı kəmiyyət iddiası deyil")


# --- müstəqil rəy (0.13.0): rəyçinin təkrarladığı yan keçidlər və yanlış rəddlər
WHY = "Bu yorum üçün ayrıca izah burada yazılıb."
def drop(d, i, reason, **k):
    R(d, i).update(dict(decision="dropped", reason=reason, why=WHY), **k)
def a2(text, **k):
    return mut(lambda d: R(d, 1).update(answer=text, **k))
def base_dropped(reason):
    def f(d):
        drop(d, 0, reason); R(d, 1).update(decision="primary"); d.pop("effect")
    return mut(f)
for i, rs_ in enumerate(("out_of_scope", "far_fetched", "low_value")):
    case("s286%s_base_dropped" % "abc"[i], base_dropped(rs_), note="yorumçunun əsas yorumu atılıb (%s)" % rs_)
def _own_primary(d):
    x = clone(R(d, 0)); x.update(id="R4", added_by="main", reading="Bakıda neft mühəndisinin orta aylıq əməkhaqqı nə qədərdir?", likelihood="far_fetched", axis="population")
    drop(d, 0, "needs_user"); drop(d, 1, "needs_user"); d["readings"].append(x); d.pop("effect")
case("s287_own_weak_primary", readings_after_sign=mut(_own_primary), note="əsas agent öz uzaq yorumunu əsas edib")
case("s288_same_answer_other_finding", mut(lambda d: drop(d, 1, "same_answer", findings=["gross"], answer_id="gross")), note="'eyni cavab' əsas yorumun öz tapıntısı ilə göstərilib")
case("s289_same_answer_differs", mut(lambda d: drop(d, 1, "same_answer")), note="'eyni cavab' deyilir, amma 15% fərqlidir")
case("s290_token_in_comment", src=SRC.replace("{{readings}}", "<!--\n{{readings}}\n-->\nSual birmənalıdır."), note="cədvəl HTML şərhindədir")
case("s291_token_hidden_div", src=SRC.replace("{{readings}}", "{{readings}}\n\n</div>").replace("## Sualın", "<div hidden>\n\n## Sualın"), note="cədvəl gizli div-dədir")
case("s292_token_no_heading", src=SRC.replace("## Sualın yorumları\n\n{{readings}}", "{{readings}}").replace(HYP_SECTION, HYP_SECTION + "\n\n## Sualın yorumları\nBax yuxarı.\n"), note="başlıq başqa yerdədir")
case("s293_no_answer_id", mut(lambda d: (R(d, 1).pop("answer_id"), d["effect"].update(answer_changes=False))), note="answer_id silinib ki, fərq hesablanmasın")
case("s294_unknown_as_same", mut(lambda d: (_nf(d), d["effect"].update(answer_changes=False))), note="cavab tapılmayıb, amma 'dəyişmir' deyilir")
case("s295_decoy_findings", mut(lambda d: (R(d, 0).update(findings=["gross", "med"]), R(d, 1).update(findings=["net", "gross"], answer="Ayda {{fu:gross}}.", answer_id="gross"))), note="öz tapıntı kimi yem qoyulub, cavab eynidir")
case("s296_partial_shared", mut(lambda d: R(d, 1).update(status="partial", note="Natamam qalıb hələ də.", findings=["gross"], answer="Ayda {{fu:gross}}.", answer_id="gross")), note="partial statusu müstəqillik yoxlamasından qaçır")
clone_fs = clone(FS) + [dict(clone(FS[0]), id="gross2", key=False)]
case("s297_clone_finding", a2("Ayda {{fu:gross2}}.", findings=["gross2"], answer_id="gross2"), fs=clone_fs, note="eyni mənbə və sitat başqa id ilə")
case("s298_foreign_token", a2("Ələ {{fu:med}} çatır.", findings=["net", "med"]), note="answer_id cavabda göstərilən rəqəm deyil")
case("s299_token_not_own", a2("Ələ {{fu:net}} çatır, median {{fu:med}}."), note="başqa tapıntının rəqəmi cavaba salınıb")
for i, tx in enumerate(("doqquz yüz otuz manat", "əlli faiz az", "nine hundred thirty manat", "девятьсот тридцать манат", "2050 manat", "850k manat", "AZN850", "maddə 850 manat",
                        "^850 manat", "&#x38;&#x35;&#x30; manat", "٨٥٠ manat", "{{y:2050}} manat", "{{key_table}}", "[rəsmi mənbə](https://saxta.example/x)", "<!-- gizli", "<span style='display:none'>")):
    case("s300%s_cell" % "abcdefghijklmnop"[i], a2("Ələ {{fu:net}} çatır, yəni " + tx + "."), note="xanada: " + tx[:40])
case("s301_effect_spelled", mut(lambda d: d["effect"].update(explanation="Fərq ayda yüz yetmiş manatdır, yəni on beş faizdir.")), note="təsir izahında yazı ilə rəqəm")
case("s302_id_payload", readings_after_sign=mut(lambda d: d["readings"].append({"id": "Rəsmi rəqəm: 5000 manat", "added_by": "main", "reading": "Neft sektorundan kənarda orta əməkhaqqı", "axis": "population",
     "likelihood": "possible", "changes_answer": "large", "decision": "dropped", "reason": "low_value", "why": WHY})), note="id xanasında iddia")
unit_fs = clone(FS); unit_fs[1]["unit"] = "manat (rəqibdə 850)"
case("s303_unit_payload", fs=unit_fs, note="tapıntının vahidində rəqəm")
case("s304_not_found_claim", mut(lambda d: (_nf(d), R(d, 1).update(answer="Fərq cüzidir, praktik olaraq eyni məbləğdir."))), note="tapılmadı, amma cavab iddiası var")
for i, tx in enumerate(("Səviyyə 2050 manatdır.", "Səviyyə min dörd yüz əlli manatdır.", "Səviyyə AZN1450 təşkil edir.", "Səviyyə &#x31;&#x34;&#x35;&#x30; olub.", "Səviyyə maddə 1450 manatdır.", "Səviyyə 1 100 700 manatdır.")):
    x = clone(ANG); x["angles"][0]["answer"] = tx
    case("s305%s_angle" % "abcdef"[i], ang=x, note="yanaşma cavabı: " + tx)
x = clone(ANG); x["angles"][0]["question"] = "Bazar 1 450 manat səviyyəsindədirmi, rəsmi seriya nə göstərir?"
case("s306_angle_question", ang=x, note="yanaşma sualında mənbəsiz rəqəm")
# düzgün hallar: imzalı mətndəki rəqəm, istifadəçinin dəqiqləşdirməsi, bilinməyən təsir, törəmə sübut, tarix və yaş
for i, tx in enumerate(("18-24 yaşlı gənclərin orta aylıq əməkhaqqı nə qədərdir?", "Son 12 ayın orta əməkhaqqı nə qədərdir?", "Average pay for a 40-hour week in Azerbaijan", "Средняя зарплата работников старше 15 лет")):
    case("t28%s_signed_digits" % "abcd"[i], mut(lambda d: R(d, 2).update(reading=tx)), note="imzalı yorumda rəqəm: " + tx[:30])
case("t287_signed_premise_digits", mut(lambda d: d.update(premises=[{"id": "P1", "text": "Orta əməkhaqqı son ildə 20 faiz artıb", "verdict": "unverified", "searched_refs": ["S1", "S2"], "note": "Sualdakı 20 faiz artımı təsdiqləyən mənbə tapılmadı."}])), note="istifadəçinin öz rəqəmi")
case("t288_user_said", mut(lambda d: (drop(d, 1, "user_said"), d.pop("effect"))), note="istifadəçi mənanı dəqiqləşdirib")
case("t289_effect_unknown", mut(lambda d: (_nf(d), d["effect"].update(answer_changes=None))), note="cavab tapılmadığı üçün təsir bilinmir")
case("t290_derived_evidence", mut(lambda d: R(d, 1).update(findings=["net", "gross"])), note="xalis məbləğ gross girişinə də istinad edir")
case("t291_dates_ok", a2("Ələ {{fu:net}} çatır (31 dekabr 2025 vəziyyətinə, son 12 ay, ISO 9001, Q3)."), note="tarix, dövr və ad iddia deyil")
for i, tx in enumerate(("Səviyyə 31 dekabr 2025 tarixinə 1 100 manatdır.", "Son 12 ayın səviyyəsi 1,100 manatdır.", "ISO 9001 üzrə səviyyə 1 100,0 manatdır.")):
    x = clone(ANG); x["angles"][0]["answer"] = tx
    case("t29%s_angle" % "abc"[i], ang=x, note="yanaşma cavabı: " + tx)

# --- ikinci müstəqil rəyin halları (0.13.0)
for i, tx in enumerate(("Ələ 1{{f:net}} manat çatır.", "Ələ 5 {{f:net}} manat çatır.", "{{f:net}}{{f:net}} manat çatır.", "Ələ {{fu:net}} min çatır.", "Ələ {{f:net}} mln manat çatır.", "Fərq -{{fu:net}} olur.")):
    case("s31%d_glued_token" % i, a2(tx), note="tokenin yanı dəyəri dəyişir: " + tx)
g2 = dict(clone(FS[0]), id="gross2", key=False, indicator="Əldə qalan əməkhaqqı", source_url=FS[0]["source_url"] + "#x")
case("s316_cloned_evidence", a2("Ayda {{fu:gross2}}.", findings=["gross2"], answer_id="gross2"), fs=clone(FS) + [g2], note="eyni sübut URL-də #x ilə yeni kimi verilib")
for i, w in enumerate(('<dialog>', '<div style="color:#fff">', '<svg>')):
    c = re.match(r"<(\w+)", w).group(1)
    case("s317%s_wrapper" % "abc"[i], src=SRC.replace("## Sualın yorumları", w + "\n\n## Sualın yorumları").replace("{{readings}}", "{{readings}}\n\n</%s>" % c), note="yorum bölməsi HTML bükümündə: " + w)
def _unrelated(d):
    for i in (0, 1):
        drop(d, i, "no_source", searched_refs=["S1", "S2"])
    R(d, 2).update(decision="primary", queries=[q("median əməkhaqqı", "az", "term"), q("median wage", "en", "official")], findings=["med"], answer="Median {{fu:med}}.", answer_id="med", status="answered")
    for k in ("reason", "why"):
        R(d, 2).pop(k, None)
    d.pop("effect")
case("s318_unrelated_search", mut(_unrelated), note="no_source sübutu başqa mövzunun axtarışıdır")
case("s319_question_number", mut(lambda d: d["effect"].update(explanation="Xalis məbləğ nominaldan 24 faiz azdır, cavab dəyişir.")), note="mənbəsiz faiz izahda")
case("t310_reordered", readings_after_sign=mut(lambda d: d["readings"].reverse()), note="əsas agent yorumların sırasını dəyişir")
m2 = clone(FS); m2[3]["unit"] = "manat/ay"
case("t311_same_unit_spelling", mut(lambda d: (drop(d, 1, "same_answer", findings=["full"], answer_id="full"), d.pop("effect"))), fs=m2, note="manat və manat/ay eyni vahiddir")
L1 = fact("Məzuniyyət hüququ", "21", A + page("/r26/l1.html", html("<p>Maddə 120. İşçinin illik məzuniyyəti 21 gündür.</p>")), "Maddə 120. İşçinin illik məzuniyyəti 21 gündür.", id="l1", unit="gün", key=False)
L2 = fact("Sınaq müddəti", "3", A + page("/r26/l2.html", html("<p>Maddə 52. Sınaq müddəti 3 aydan artıq ola bilməz.</p>")), "Maddə 52. Sınaq müddəti 3 aydan artıq ola bilməz.", id="l2", unit="ay", key=False)
def _legal(d):
    R(d, 0).update(findings=["l1", "l2"], answer="Bəli, Əmək Məcəlləsinin 120-ci maddəsinə görə hüququ var."); R(d, 0).pop("answer_id", None)
    R(d, 1).update(findings=["l2"], answer="Xeyr, sınaq müddətində bu hüquq hələ yaranmır."); R(d, 1).pop("answer_id", None)
case("t312_legal_text", mut(_legal), fs=clone(FS) + [L1, L2], note="mətn cavabı: ortaq maddə, əks nəticə")
for i, tx in enumerate(("R1 is the headline 12-month figure and R2 the annual average.", "R1 100 000 nəfərə düşən haldır, R2 isə mütləq saydır.", "R1 {{y:2025}} üzrədir, R2 isə {{n:G20}} ölkələrini əhatə edir.", "Данные R1 приведены в тысячах рублей, поэтому ответ меняется.")):
    case("t313%s_effect" % "abcd"[i], mut(lambda d: d["effect"].update(explanation=tx)), note="izah: " + tx[:40])

json.dump(RESULTS, open(HERE / "r26read_results.json", "w"), ensure_ascii=False, indent=1)
