"""Token rejimi (<ad>.src.md): {{f:id}} və {{n:...}}. t* düzgün (PASS), u* yanlış (REJECT)."""
import sys, os, json
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
sys.path.insert(0, ROOT + "/scripts")
import verify_report as V
S1 = "2025-ci ildə pərakəndə ticarət dövriyyəsi 57,4 milyard manat təşkil etmişdir."
S2 = "Onlayn satışın payı 12,5 faiz olub."
P = page("/tok.html", html("<p>%s</p><p>%s</p>" % (S1, S2))); U = A + P; L = "[DSK](%s)" % U
F1 = fact("Dövriyyə", "57,4", U, S1, id="d1")
F2 = fact("Onlayn pay", "12,5", U, S2, id="p1", key=None, unit="%")
E1 = {"id": "e1", "indicator": "Onlayn satış", "type": "estimate", "value": "7,18", "formula": "dövriyyə × pay", "calc": "57.4 * 0.125", "inputs": ["57,4", "12,5"]}
BASE = [F1, F2, E1]
def src_doc(body, rows=None):
    rows = rows or [["Dövriyyə", "{{f:d1}} mlrd manat", L]]
    return md(body, rows) + HYP_SECTION + ANGLES_SECTION
def TK(name, body, findings=BASE, rows=None, md_edit=None, note="", cov=COV):
    findings = ensure_angle_findings(findings)
    src = src_doc(body, rows)
    fid = next((f.get("id") for f in findings if isinstance(f, dict) and f.get("id") and f.get("type") in ("fact", "estimate")), "d1")
    hyp = minimal_hypotheses(fid)
    ang = minimal_angles(findings)
    out, errs = V.render_src(src, findings, cov, hyp, ang)
    if md_edit:
        out = md_edit(out)
    run(name, out, findings, cov=cov, extra={".src.md": src, ".hypotheses.json": hyp, ".angles.json": ang}, note=note)
good = "{{y:2025}}-ci ildə dövriyyə {{f:d1}} mlrd manat olub; onlayn pay {{f:p1}}%. Onlayn satış {{f:e1}} mlrd manat."
TK("t00_token_ok", good, note="token report: facts + estimate (TƏXMİN added by renderer)")
TK("t01_years_names", good + " {{y:2024}}-cü ildən bəri {{n:ISO 9001}} və {{n:G20}} qaydaları tətbiq olunur; {{y:15 mart 2025}} qərarı.", note="years via {{y:}}, names via {{n:}}")
TK("t02_list", good + "\n\n1. Birinci tövsiyə\n2. İkinci tövsiyə\n", note="list numbering")
TK("u01_raw_digit", good + " Rəqibin 62 mağazası var.", note="raw number in src")
TK("u02_md_edited", good, md_edit=lambda t: t.replace("57,4", "62,1"), note="md hand-edited after render")
TK("u03_unknown_id", good + " {{f:zz}}", note="unknown token id")
TK("u04_n_quantity", good + " Pay {{n:62 faiz}}.", note="quantity hidden in {{n:}}")
TK("u05_comment_split", good + " Rəqib 6<!-- -->2 mağaza.", note="digit split by comment")
TK("u06_year_quantity", good + " Rəqibin 2025 mağazası var.", note="year-shaped quantity")
TK("u07_escaped", good + " &lt;b 62 faiz&gt;", note="escaped markup")
TK("u08_scale_word", good.replace("{{f:d1}} mlrd", "{{f:d1}} trilyon"), note="token value with wrong scale word")
TK("t03_refs_units_dates", good + " Mənbə [1]. Sahə m², emissiya CO₂. Qərar {{y:15.03.2025}} tarixində; {{y:Q3 2025}} nəticələri; {{y:2024/25}} mövsümü; {{n:B2B}}, {{n:5G}}, {{n:COVID-19}}, {{n:G20}}; hesabat 2026-03-31.\n\n## 2.1 Bölmə\n\n[1]: https://example.org/a\n\n[rüb](https://geostat.ge/media/1/Tourism---%28II-Quarter%2C-2026%29.pdf)", note="citations, superscripts, dates, names")
TK("u09_n_unit_outside", good + " Pay {{n:62}} faizdir.", note="Fable: unit after {{n:}}")
TK("u10_n_currency_before", good + " Xərc ${{n:300}} mln.", note="Fable: currency before {{n:}}")
TK("u11_n_glued_token", good + " Aralıq {{f:d1}}-{{n:60}} mlrd.", note="Fable: {{n:}} glued to {{f:}}")
TK("u12_n_bare_number", good + " İldə {{n:8,3}} artır.", note="Fable: bare number in {{n:}}")
TK("u13_year_count", good + " Təxminən 1950 satış nöqtəsi var.", note="Fable: year-shaped count")
TK("u14_list_quantity", good + "\n\n62) regionlarda satış var.\n", note="Fable: list-number exemption")
TK("u15_heading_quantity", good + "\n\n## 62 mağaza\n\nmətn", note="Fable: heading exemption")
TK("t04_en_year_noun", good + " The {{y:2025}} rush ended; at the {{y:2026}} pace, this {{y:2026}} duty counts as {{y:2026}} demand.", note="real session: English year before noun")
TK("u16_total_year", good + " In total 2025 stores operate.", note="count word before year-shaped number")
TK("u17_spelled_az", good + " Rəqibin payı altmış iki faizdir; bazar on beş milyon manat.", note="Fable: spelled-out number + unit")
TK("u18_spelled_en", good + " Competitors hold sixty-two percent.", note="Fable: spelled-out number EN")
TK("u19_pct_as_count", good + " Alıcı sayı {{f:p1}} milyon.", note="Fable: percent finding rendered with scale word")
TK("t05_words_ok", good + " İki üsul və bir neçə mənbə; one source covers several million users.", note="method counts in words are fine")
TK("u20_y_count_noun", good + " Rəqibin {{y:2025}} mağazası var.", note="Fable #3: count in {{y:}} before unit noun")
TK("u21_y_count_word", good + " Təxminən {{y:1950}} satış nöqtəsi.", note="count word before {{y:}}")
TK("u22_y_not_year", good + " Rəqib {{y:62}} faiz.", note="{{y:}} body is not a year")
TK("u23_y_glued", good + " Aralıq {{f:d1}}-{{y:2030}}.", note="{{y:}} glued to quantity token")
TK("u24_bare_year", good + " 2025-ci ildə bazar böyüdü.", note="bare year now needs {{y:}}")
TK("t06_fu_token", good + " Pay {{fu:p1}} oldu.", note="{{fu:}} renders value+unit")
TK("t07_key_table", good + "\n\n{{key_table}}\n", note="generated key figures table")
TK("u25_n_count", good + " Rəqibin {{n:62 outlets}} var; {{n:NPS 62}}.", note="Fable #1: count/metric hidden in {{n:}}")
TK("u26_n_currency_code", good + " Xərc {{n:USD 300}}.", note="Fable #1: currency code in {{n:}}")
TK("t08_n_version_quoted", good + " Sistem {{n:12,5 faiz}}".replace("{{n:12,5 faiz}}", "{{n:Onlayn satışın payı}}"), note="name without digits is free")
TK("u27_y_has", good + " Competitor has {{y:2025}} outlets.", note="Fable #8: count word around {{y:}}")
TK("u28_y_price", good + " Qiymət AZN {{y:1999}}.", note="Fable #8: currency before {{y:}}")
FS = dict(F1, indicator="Dövriyyə (rəqibdə 62, 140 mağaza)", unit="mlrd manat (rəqibdə 31,9 mlrd)", period="2026 (proqnoz 2030: 99 mlrd)")
TK("u29_field_smuggle_kt", good + "\n\n{{key_table}}\n", findings=[FS, F2, E1], note="Fable #2: numbers in indicator/unit/period via key_table")
TK("u30_field_smuggle_fu", good.replace("{{f:d1}} mlrd manat", "{{fu:d1}}"), findings=[FS, F2, E1], note="Fable #2: numbers in unit via {{fu:}}")
TK("u31_kt_line_text", good + "\n\nVacib qeyd {{key_table}} və bu da.\n", note="Fable #11: key_table line with other text")
TK("t09_real_session_prose", good + " Bu ictimai iaşə dövriyyəsidir: {{y:2025}}-ci ildə artıb. Cəmi {{f:d1}} mlrd manat edir.\n- {{y:2026}}-cı ilin II rübü.\n- yerli şəbəkə ilə B2B təchizat.", note="real ge_market session: colon before year, count word in previous sentence, B2B")
TK("u32_y_score", good + " Reytinq {{y:2025}} bal.", note="Fable n23: score in {{y:}}")
TK("t12_y_month_after_price", good + " Qəhvənin pərakəndə qiyməti {{y:2025}}-in dekabrında artıb.", note="real A/B session: price word, then year + month")
TK("u36_y_price_unit", good + " Qəhvənin qiyməti {{y:2025}} manat oldu.", note="price word + year-shaped amount + currency")
def GC(**pricing):
    gap = dict({"status": "not_found", "searched": ["stat.gov.az: qiymət cədvəli yoxdur", "rəqib saytları qiymət göstərmir"],
                "languages": ["az", "ru"], "searched_refs": ["S1", "S2"]}, **pricing)
    return {"type": "other", "items": {"market_size": {"status": "found"}, "growth": {"status": "found"}, "pricing": {k: v for k, v in gap.items() if v is not None}}}
GAPS = good + "\n\n## Boşluqlar\n\n{{gaps}}\n"
TK("t10_gaps_table", GAPS, cov=GC(), note="not-found section rendered from coverage.json")
TK("t11_gaps_lang_note", GAPS, cov=GC(languages=["en"], languages_note="ABŞ: rəsmi data yalnız ingiliscədir"), note="one language with reason")
TK("u33_gaps_missing", good, cov=GC(), note="not-found section hidden: no {{gaps}}")
TK("u34_gaps_no_langs", GAPS, cov=GC(languages=None), note="gap without search languages")
TK("u35_gaps_digit", GAPS, cov=GC(searched=["stat.gov.az: yoxdur", "bazar təxminən 500 mln manat ola bilər"]), note="unsourced number smuggled into gap text")
json.dump(RESULTS, open(HERE / "r6tok_results.json", "w"), ensure_ascii=False, indent=1)
