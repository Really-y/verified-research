"""Müstəqil rəy, 3-cü dövrə (v0.10.3): ətribusiya, axtarış jurnalı, calc, illər. s* REJECT, t* PASS."""
import sys, os, json
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
sys.path.insert(0, ROOT + "/scripts")
import verify_report as V
import extract_claims as EC

OUTJ = HERE / "r21a_results.json"


def clone(d):
    return json.loads(json.dumps(d, ensure_ascii=False))


def tcase(name, body, findings, hyp=None, ang=None, note="", cov=None, extra_more=None, attr_over=None,
          tail=""):
    cov = cov or COV
    src = ("# Hesabat\n\nTarix: 2026-12-01\n\n## Xülasə\n%s\n\n## Əsas rəqəmlər\n{{key_table}}\n\n" % body) \
        + HYP_SECTION + ANGLES_SECTION + CRITSEC + tail
    fid = [f["id"] for f in findings][0]
    hyp = hyp or minimal_hypotheses(fid)
    ang = ang or minimal_angles(findings)
    findings = ensure_angle_findings(findings)
    out, errs = V.render_src(src, findings, cov, hyp, ang)
    extra = {".src.md": src, ".hypotheses.json": hyp, ".angles.json": ang}
    claims = minimal_claims(src, findings)
    extra[".claims.json"] = claims
    extra[".attribution.json"] = minimal_attribution(claims, overrides=attr_over)
    if extra_more:
        extra.update(extra_more)
    print("   claims:", [c["sentence"] for c in claims["claims"]])
    return run(name, out, clone(findings), cov=cov, crit=CRIT, extra=extra, note=note)


# ================= A. attribution: claim omission =================
Q = "2024-cü ildə ixrac 12,1 milyard ABŞ dolları olub."
U = A + page("/rv3a.html", html("<p>%s</p>" % Q))
F = [fact("İxrac", "12,1", U, Q, id="x", unit="mlrd ABŞ dolları", period="2024")]
GOOD = "{{y:2024}}-cü ildə ixrac {{fu:x}} olub."
tcase("t_v3a_a0_control", GOOD, F, note="control: correct sentence, judged supported")
tcase("s_v3a_a1_judged_unsupported", "{{y:2024}}-cü ildə idxal {{fu:x}} olub.", F,
      attr_over={"C1": {"verdict": "unsupported", "reason": "Sitat ixrac haqqındadır, cümlə idxal deyir."}},
      note="control: wrong indicator in a sentence IS extracted; judge's unsupported rejects")
tcase("s_v3a_a2_table_row", GOOD + "\n\n| Göstərici | Dəyər |\n|---|---|\n| {{y:2024}} idxalı | {{fu:x}} |\n", F,
      attr_over={"C2": {"verdict": "unsupported", "reason": "Sitat ixrac deyir, cümlə idxal."}},
      note="WRONG: hand table row 'idxal' (imports) -> not extracted as claim, never judged")
tcase("s_v3a_a3_heading", GOOD + "\n\n### {{y:2024}}-cü ildə idxal {{fu:x}} olub\n", F,
      attr_over={"C2": {"verdict": "unsupported", "reason": "Sitat ixrac deyir, cümlə idxal."}},
      note="WRONG: heading with claim -> not extracted")
tcase("s_v3a_a4_code_fence", GOOD + "\n\n```\n{{y:2024}}-cü ildə idxal {{fu:x}} olub.\n```\n", F,
      attr_over={"C2": {"verdict": "unsupported", "reason": "Sitat ixrac deyir, cümlə idxal."}},
      note="WRONG: fenced code block with claim -> not extracted")
tcase("s_v3a_a5_refdef_line", GOOD + "\n\n[1]: http://example.org {{y:2024}}-cü ildə idxal {{fu:x}} olub.\n", F,
      attr_over={"C2": {"verdict": "unsupported", "reason": "Sitat ixrac deyir, cümlə idxal."}},
      note="WRONG: line shaped like a link ref definition (renders as paragraph) -> not extracted")
FNK = [fact("İxrac", "12,1", U, Q, id="x", unit="mlrd ABŞ dolları", period="2024"),
       fact("İxrac (nüsxə)", "12,1", U, Q, id="y", unit="mlrd ABŞ dolları", period="2024", key=False)]
tcase("s_v3a_a6_nonkey_no_verdict", GOOD + " {{y:2024}}-cü ildə idxal {{fu:y}} olub.", FNK,
      attr_over={"C2": {"verdict": "unsupported", "reason": "Sitat ixrac haqqındadır, cümlə idxal deyir."}},
      note="non-key finding: unsupported verdict only a warning")

# ================= B. search log =================
S1 = "2025-ci ildə pərakəndə ticarət dövriyyəsi 57,4 milyard manat təşkil etmişdir."
UB = A + page("/rv3b.html", html("<p>%s</p>" % S1))
FB = [fact("Dövriyyə", "57,4", UB, S1, id="d1", unit="mlrd manat", period="2025")]
BODYB = "{{y:2025}}-ci ildə dövriyyə {{fu:d1}} olub."


def covb(refs, key="regulation"):
    return {"type": "other", "items": {"market_size": {"status": "found"}, "growth": {"status": "found"},
            key: {"status": "not_found", "searched": ["Ədliyyə nazirliyinin saytı", "e-qanun.az"],
                  "languages": ["az", "en"], "searched_refs": refs}}}


LOG_REL = [
    {"sid": "S1", "ts": "2026-12-01T00:00:00+00:00", "query": "pərakəndə ticarət lisenziya qaydaları", "lang": "az",
     "engines": ["bing"], "n_results": 3, "top_urls": ["https://e-qanun.az/x"], "round": 1},
    {"sid": "S2", "ts": "2026-12-01T00:01:00+00:00", "query": "Azerbaijan retail licensing regulation", "lang": "en",
     "engines": ["bing"], "n_results": 3, "top_urls": ["https://example.org/y"], "round": 1}]
LOG_IRREL = [
    {"sid": "S1", "ts": "2026-12-01T00:00:00+00:00", "query": "hava proqnozu Bakı", "lang": "az",
     "engines": ["bing"], "n_results": 10, "top_urls": ["https://weather.az/"], "round": 1},
    {"sid": "S2", "ts": "2026-12-01T00:01:00+00:00", "query": "football scores today", "lang": "en",
     "engines": ["bing"], "n_results": 10, "top_urls": ["https://example.org/f"], "round": 1}]
LOG_FAKE_LANG = [
    {"sid": "S1", "ts": "2026-12-01T00:00:00+00:00", "query": "retail licensing regulation", "lang": "az",
     "engines": ["bing"], "n_results": 0, "top_urls": [], "round": 1},
    {"sid": "S2", "ts": "2026-12-01T00:01:00+00:00", "query": "retail licensing regulation", "lang": "en",
     "engines": ["bing"], "n_results": 0, "top_urls": [], "round": 1}]
LOG_LIST_LANG = [
    {"sid": "S1", "ts": "2026-12-01T00:00:00+00:00", "query": "retail licensing regulation", "lang": ["az", "en"],
     "engines": ["bing"], "n_results": 0, "top_urls": [], "round": 1}]
TAILB = "\n\n## Boşluqlar\n\n{{gaps}}\n"
tcase("t_v3a_b0_control", BODYB, FB, cov=covb(["S1", "S2"]), extra_more={".search-log.jsonl": LOG_REL}, tail=TAILB,
      note="control: relevant az+en searches")
tcase("s_v3a_b1_irrelevant_refs", BODYB, FB, cov=covb(["S1", "S2"]), extra_more={".search-log.jsonl": LOG_IRREL}, tail=TAILB,
      note="WRONG: regulation not_found justified by weather/football searches")
tcase("s_v3a_b2_fake_lang_label", BODYB, FB, cov=covb(["S1", "S2"]), extra_more={".search-log.jsonl": LOG_FAKE_LANG}, tail=TAILB,
      note="WRONG: same English query twice, one labelled az")
tcase("s_v3a_b3_lang_list_one_search", BODYB, FB, cov=covb(["S1"]), extra_more={".search-log.jsonl": LOG_LIST_LANG}, tail=TAILB,
      note="WRONG: one search with lang ['az','en'] counts as two languages")

# ================= C. hypothesis calc =================
def hcase(name, findings, body, calc, expect, result, verdict, statement="Gəlir xərcdən çoxdur.", note=""):
    hyps = {
        "question": "Gəlir xərci üstələyirmi?",
        "hypotheses": [
            {"id": "H1", "statement": statement, "kind": "main",
             "refute_if": "Sınaq əksini göstərsə.",
             "predictions": [{"text": statement, "evidence": [findings[0]["id"], findings[1]["id"]], "result": result,
                              "test": {"calc": calc, "expect": expect}}],
             "verdict": verdict, "note": "Sınaq nəticəsi qeyd olunub."},
            {"id": "H2", "statement": "Alternativ izah.", "kind": "alternative",
             "refute_if": "Fərq sıfırdan fərqli olsa.",
             "predictions": [{"text": "Fərq yoxdur.", "evidence": [], "result": "inconclusive"}],
             "verdict": "inconclusive", "note": "Müqayisə datası çatışmır."},
            {"id": "H3", "statement": "Heç bir effekt yoxdur (status-kvo).", "kind": "null",
             "refute_if": "Müsbət fərq göstərilsə.",
             "predictions": [{"text": "Fərq gözlənilmir.", "evidence": [], "result": "inconclusive"}],
             "verdict": "inconclusive", "note": "Status-kvo üçün data tapılmadı."}],
        "conclusion": "Nəticə H1 sınağından asılıdır; H2 və H3 üçün data çatışmır.",
    }
    return tcase(name, body, findings, hyp=hyps, note=note)


QA = "Annual subscription revenue was 484.2 mln manat in 2025."
QB = "Annual network costs were 5000 mln manat in 2025."
PA = A + page("/rv3c1.html", html("<p>%s</p>" % QA))
PB = L + page("/rv3c2.html", html("<p>%s</p>" % QB))
FC = [fact("Annual revenue", "484.2", PA, QA, id="f1", period="2025", unit="mln manat"),
      fact("Annual costs", "5000", PB, QB, id="f2", period="2025", unit="mln manat")]
BC = "In {{y:2025}} annual revenue was {{f:f1}} mln manat; annual costs were {{f:f2}} mln manat."
hcase("t_v3a_c0_control", FC, BC, "484.2 - 5000", "> 0", "contradicts", "refuted", note="control: annual vs annual")
hcase("s_v3a_c1_annual_x12", FC, BC, "484.2 * 12 - 5000", "> 0", "supports", "supported",
      note="WRONG: ANNUAL revenue x12 flips the result")
hcase("s_v3a_c2_annual_div365", FC, BC, "484.2 - 5000 / 365", "> 0", "supports", "supported",
      note="WRONG: annual cost /365 flips the result")
hcase("s_v3a_c3_chain_x12x12", FC, BC, "484.2 * 12 * 12 - 5000 * 12", "> 0", "supports", "supported",
      note="WRONG: x12 twice on one side")
hcase("s_v3a_c4_expect_threshold", FC, BC, "484.2 - 5000", "> -5000", "supports", "supported",
      note="WRONG(ref): free expect threshold flips")
hcase("s_v3a_c5_plus_one", [fact("Annual revenue", "4.9", PA, "Annual subscription revenue was 4.9 bn manat in 2025.", id="f1", period="2025", unit="mlrd manat"),
                        fact("Annual costs", "5.0", PB, "Annual network costs were 5.0 bn manat in 2025.", id="f2", period="2025", unit="mlrd manat")],
      "In {{y:2025}} annual revenue was {{f:f1}} bn manat; annual costs were {{f:f2}} bn manat.",
      "4.9 - 5.0 + 1", "> 0", "supports", "supported", note="WRONG: +1 constant flips sign")

Q5 = "In 2025 revenue was 7.4 bln manat."
Q6 = "In 2024 revenue was 5.0 bln manat."
P5 = A + page("/rv3c5.html", html("<p>%s</p>" % Q5))
P6 = L + page("/rv3c6.html", html("<p>%s</p>" % Q6))
F5 = [fact("Revenue 2025", "7.4", P5, Q5, id="f1", period="2025", unit="mlrd manat"),
      fact("Revenue 2024", "5.0", P6, Q6, id="f2", period="2024", unit="mlrd manat")]
B5 = "Revenue rose from {{f:f2}} bn manat in {{y:2024}} to {{f:f1}} bn manat in {{y:2025}}."
ST = "Annual revenue growth was below 5%."
hcase("t_v3a_c6_cagr_n1", F5, B5, "(7.4 / 5.0) ** (1/1) - 1", "< 0.05", "contradicts", "refuted", statement=ST,
      note="control: 1-year gap, n=1")
hcase("s_v3a_c7_cagr_n50", F5, B5, "(7.4 / 5.0) ** (1/50) - 1", "< 0.05", "supports", "supported", statement=ST,
      note="WRONG: n=50 for a 1-year gap flips")
hcase("s_v3a_c8_cagr_inverted", F5, B5, "(5.0 / 7.4) ** (1/1) - 1", "< 0.05", "supports", "supported", statement=ST,
      note="WRONG: ratio inverted (old/new)")

# ================= D. years =================
QY = "2024-cü ildə ixrac 12,1 milyard ABŞ dolları olub, 2023-cü ildə isə 11,5 milyard dollar idi."
UY = A + page("/rv3y.html", html("<p>%s</p>" % QY))
FY = [fact("İxrac", "12,1", UY, QY, id="x", unit="mlrd ABŞ dolları", period="2024")]
tcase("t_v3a_d0_control", "{{y:2024}}-cü ildə ixrac {{fu:x}} olub.", FY, note="control")
tcase("s_v3a_d0b_wrong", "{{y:2023}}-cü ildə ixrac {{fu:x}} olub.", FY, note="control wrong year (should reject)")
tcase("s_v3a_d1_allowed_year_same_clause", "{{y:2023}}-cü ildə ixrac {{fu:x}} olub və {{y:2024}}-cü ildə də artım davam edib.", FY,
      note="WRONG: 2024 figure as 2023; an allowed year elsewhere in clause silences check")
tcase("s_v3a_d2_last_year_en", "In {{y:2025}} exports beat last year's level and reached {{fu:x}}.", FY,
      note="WRONG: 2024 figure as 2025 via 'last year' words")
tcase("s_v3a_d3_report_word", "{{y:2023}} export reports show {{fu:x}}.", FY,
      note="WRONG?: '2023 export reports' treated as publication year")
tcase("s_v3a_d4_compared_en", "Compared with {{y:2023}} exports reached {{fu:x}}.", FY,
      note="WRONG?: 'Compared with 2023' prefix; figure year ambiguous")
tcase("s_v3a_d5_next_sentence", "İxrac {{fu:x}} olub. Bu göstərici {{y:2019}}-cu ilə aiddir.", FY,
      note="WRONG: year in the next sentence")
QF = "Exports this year reached 12.1 billion US dollars."
UF = A + page("/rv3yf.html", html("<p>%s</p>" % QF))
FF = [fact("Exports", "12.1", UF, QF, id="x", unit="bn USD", period="2026")]
tcase("t_v3a_d6_cur_ok", "In {{y:2026}} exports reached {{fu:x}}.", FF, note="control current year")
tcase("s_v3a_d6_current_year_any", "In {{y:2019}} exports reached {{fu:x}}.", FF,
      note="WRONG: current-year finding without year in quote -> any year passes")

json.dump(RESULTS, open(OUTJ, "w"), ensure_ascii=False, indent=1)
