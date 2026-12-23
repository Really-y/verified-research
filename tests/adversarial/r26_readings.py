"""Sualın yorumları (readings.json): imza, qərar, atılma səbəbi, ayrıca axtarış və sübut, təsir, fərziyyə, cədvəl.
t* düzgün (PASS), s* yanlış (REJECT)."""
import sys, os, json
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
sys.path.insert(0, ROOT + "/scripts")
import verify_report as V

G = "Muzdlu işçilərin orta aylıq nominal əməkhaqqı 1 100 manat olmuşdur."
N = "Vergi və ayırmalardan sonra orta aylıq əməkhaqqı 930 manat təşkil edir."
M = "Əməkhaqqının median səviyyəsi 700 manatdır."
UG, UN, UM = (A + page("/rd%d.html" % i, html("<p>%s</p>" % q)) for i, q in enumerate((G, N, M)))
FS = [fact("Orta aylıq nominal əməkhaqqı", "1 100", UG, G, id="gross", unit="manat"),
      fact("Orta aylıq xalis əməkhaqqı", "930", UN, N, id="net", unit="manat", key=False),
      fact("Median əməkhaqqı", "700", UM, M, id="med", unit="manat", key=False)]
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


def case(name, doc="good", src=SRC, ang=ANG, note="", **extra_kw):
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
case("t265_same_answer", mut(lambda d: R(d, 1).update(decision="dropped", reason="same_answer", why="Mənbə hər iki göstərici üçün eyni cavab verir.", findings=["net"])),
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

json.dump(RESULTS, open(HERE / "r26read_results.json", "w"), ensure_ascii=False, indent=1)
