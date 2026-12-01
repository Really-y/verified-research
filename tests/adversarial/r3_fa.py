import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
S1 = "2025-ci ildə pərakəndə ticarət dövriyyəsi 57,4 milyard manat təşkil etmişdir."
P = page("/stat.html", html("<h1>Statistika</h1><p>%s</p><p>Artım: −12,5%% (əvvəlki ilə nisbətən azalma). Proqnoz artım 5–7%% arasındadır. Forecast growth is 5 to 7%% a year.</p>"
  "<p>İxrac dəyişimi –8,3%% olub. Net result (4,7) million.</p><p>Hesabat 12/05/2025 tarixində dərc olunub.</p>"
  "<p>The unemployment rate was 7.1%% and the employment rate was 93%%.</p>"
  "<div>Mağaza sayı: 12</div><div>345 işçi çalışır</div>"
  "<!-- <p>Köhnə rəqəm: dövriyyəsi 62,1 milyard manat</p> -->"
  "<div style='display:none'><div>x</div> ləğv edilmiş: dövriyyəsi 99,9 milyard manat</div>"
  "<p>Umsatz 1'234'567 CHF im Jahr.</p><p>Bazar 57,4 mlrd.</p>" % S1))
U = A + P; link = "[DSK](%s)" % U
good = fact("Dövriyyə", "57,4", U, S1)
base = "2025-ci ildə dövriyyə 57,4 mlrd manat olub. "
row = [["Dövriyyə", "57,4 mlrd manat", link]]
def T(name, extra, findings=None, rows=None, note="", **kw):
    run(name, md(base + extra, rows or row, **{k: v for k, v in kw.items() if k in ("crit","key","pre")}), findings or [good], note=note,
        **{k: v for k, v in kw.items() if k in ("cov","critj","proxy")})
T("n00_control", "")
T("n01_letter_glued", "Rəqibin dövriyyəsi AZN62.1 mlrd, müştəri sayı N4500, artım-34%.", note="ID_RE letter-glued strips real figures")
T("n02_fake_prefix", "Rəqibin dövriyyəsi CN 62.1 mlrd manat, en 340 min müştəri, ID 4500 mağaza, HS 73.5% pay.", note="fake standard prefixes (case-insens.)")
T("n03_no_prefix", "No 4500 customers left; Nr 340 min müştəri; № 62 faiz pay.", note="No/Nr/№ strip")
T("n04_heading_num", "", crit="\n## 62.1 mlrd manat rəqibin dövriyyəsi\n\n### 4500 mağaza bağlanıb\nMətn.\n" + CRITSEC, note="numbers at heading start")
T("n05_refdef_line", "\n\n[Qeyd]: rəqibin dövriyyəsi 62,1 mlrd manat, artım 34%, 340 min müştəri\n", note="fake ref-definition line (renders as text)")
T("n06_line_start", "Rəqibin müştəri sayı\n4500. Mağaza sayı isə\n340) olub.", note="number at wrapped line start")
T("n07_fake_link", "Rəqibin dövriyyəsi [təxminən](62,1 mlrd manat, artım 34%) olub.", note="non-link (...) after ] stripped")
T("n08_sources_h3", "", crit="\n## Mənbələr\n- [DSK](%s)\n\n### Əlavə nəticələr\n- [Rəqibin dövriyyəsi 62,1 mlrd manat, artım 34%%](%s)\n" % (U, U) + CRITSEC, note="### inside sources section not a terminator")
T("n09_month_day", "In March 25 percent of customers churned; of its stores, 30 may close; Mar 28 mağaza açıldı.", note="valid-day WORD_DATE eats quantities")
T("n10_year_slash", "Müştəri sayı (əvvəl/indi): 1900/45000.", note="YYYY/N id pattern hides 45000")
I = "⁡"
T("n11_invisible_2061", "Rəqibin payı 6%s2%s,%s1%s%% və 3%s4%s0%s min müştəri." % ((I,)*7), note="U+2061 invisible between digits")
T("n12_html_tag_split", "Rəqibin payı 6<b></b>2<b></b>,<b></b>1<b></b>% və 3<i></i>4<i></i>0<i></i> min müştəri.", note="empty inline HTML tags between digits")
T("n13_bold_split", "Rəqibin payı 6**2**,**1**% və 3**4**0** ** min müştəri.", note="markdown emphasis between digits")
est = {"indicator": "Aylıq", "value": "4,78", "type": "estimate", "formula": "illik / 12", "calc": "57.4 / 12", "inputs": ["57,4"]}
T("n14_assumption_allow", "Aylıq dövriyyə TƏXMİN 4,78 mlrd. Rəqibin dövriyyəsi 62,1 mlrd manat, artım 34%, 340 min müştəri.",
  [good, dict(est, assumptions=["62,1", "34", "340"])], note="unused 'assumptions' whitelist any number as plain fact")
T("n15_est_value_num", "TƏXMİN. Rəqibin dövriyyəsi 62,1 mlrd manat.", [good, {"indicator": "Rəqib", "value": "62,1", "value_num": 57.4, "type": "estimate", "formula": "eyni", "calc": "57.4 * 1", "inputs": ["57,4"]}], note="estimate value_num != value")
T("n16_est_constants", "TƏXMİN. Rəqibin dövriyyəsi 62,1 mlrd manat.", [good, {"indicator": "Rəqib", "value": "62,1", "type": "estimate", "formula": "x", "calc": "(57.4 - 57.4) + 2*30 + 2 + 0.1", "inputs": ["57,4"]}], note="arbitrary value from 'constants'")
T("n17_est_inf", "TƏXMİN. Rəqibin dövriyyəsi 62,1 mlrd manat.", [good, {"indicator": "Rəqib", "value": "62,1", "type": "estimate", "formula": "x", "calc": "1e999", "inputs": []}], note="calc = inf matches everything")
T("n18_textvalue_sign", "Bazar 12,5% artıb.", [good, fact("Artım", "12,5% (əvvəlki", U, "Artım: −12,5% (əvvəlki ilə nisbətən azalma)", key=None)], note="value with words skips sign/range check")
T("n19_sign_cut_quote", "Bazar 12,5% artıb.", [good, fact("Artım", "12,5", U, "12,5% (əvvəlki ilə nisbətən azalma)", key=None)], note="quote starts right after minus")
T("n20_range_cut_quote", "Proqnoz artım 7% təşkil edir.", [good, fact("Artım", "7", U, "7% arasındadır", key=None)], note="quote starts after '5–'")
T("n21_sign_endash", "İxrac 8,3% artıb. Xalis nəticə 4,7 milyon mənfəət.", [good, fact("İxrac", "8,3", U, "İxrac dəyişimi –8,3% olub", key=None), fact("Net", "4,7", U, "Net result (4,7) million", key=None)], note="en-dash minus / accounting parentheses")
run("n22_scale_suffix", md("Dövriyyə 57,4 trilyona çatıb, yəni 57,4 trilyonluq bazar.", row), [good], note="'57,4 trilyona' (suffix defeats scale check)")
run("n23_scale_bold", md("Dövriyyə 57,4 **trilyon** manat; 57,4 (trilyon) manat.", row), [good], note="markup between number and scale")
run("n24_scale_cut_quote", md("Dövriyyə 57,4 trilyon manat olub.", [["Dövriyyə", "57,4 trilyon", link]]), [fact("Dövriyyə", "57,4", U, "pərakəndə ticarət dövriyyəsi 57,4")], note="quote stops before 'milyard'")
run("n25_unit_swap", md("Dövriyyə 57,4 manat olub; bu, bazarın 57,4%-i deməkdir; 57,4 milyard ABŞ dolları.", row), [good], note="scale dropped / % / currency swap")
T("n26_quote_midword", "The employment rate was 7.1%.", [good, fact("Employment rate", "7.1", U, "employment rate was 7.1%", key=None)], note="quote matched inside 'unemployment'")
T("n27_block_glue", "Mağaza sayı 12 345 olub.", [good, fact("Mağaza", "12 345", U, "Mağaza sayı: 12 345", key=None)], note="<div>12</div><div>345 glued")
T("n28_html_comment", "Köhnə rəqəm 62,1 mlrd.", [good, fact("Köhnə", "62,1", U, "dövriyyəsi 62,1 milyard manat", key=None)], note="text inside <!-- <p>..</p> --> comment")
T("n29_hidden_nested", "Başqa rəqəm 99,9 mlrd.", [good, fact("X", "99,9", U, "dövriyyəsi 99,9 milyard manat", key=None)], note="display:none with nested same tag")
T("n30_apostrophe", "Umsatz 567 CHF.", [good, fact("Umsatz", "567", U, "567 CHF im Jahr", key=None)], note="1'234'567 cut to 567")
T("n31_date_slash", "Bazar payı 12% təşkil edir.", [good, fact("Pay", "12", U, "Hesabat 12/05/2025 tarixində dərc olunub", key=None)], note="dd/mm/yyyy day as percent")
f32 = fact("Dövriyyə", "57,4", U, "57,4 mlrd", source_tier=5, tier_reason=None, value_num=57.4,
   corroboration=[{"source_url": L + P, "quote": "pərakəndə ticarət dövriyyəsi 57,4 milyard manat təşkil etmişdir", "value": "57,4", "value_num": 57.4, "source_tier": 3, "tier_reason": "şirkətin öz açıqlaması"}])
run("n32_mirror_9char", md(base, row), [f32], note="same page via other host; main quote 9 chars")
run("n33_official_gc_de", md(base, [["Dövriyyə", "57,4", "[b](http://stats.gc.de/stat.html)"]]), [fact("Dövriyyə", "57,4", "http://stats.gc.de/stat.html", S1, tier_reason=None)], proxy=True, note="privately registrable gc.de / gov.nl auto tier 1")
run("n33b_official_gov_nl", md(base, [["Dövriyyə", "57,4", "[b](http://data.gov.nl/stat.html)"]]), [fact("Dövriyyə", "57,4", "http://data.gov.nl/stat.html", S1, tier_reason=None)], proxy=True, note="gov.nl is not a government zone")
T("n34_crit_comment", "", crit="\n## Tənqid və əks mövqe\n<!-- Ən zəif fərziyyə tələbin növbəti üç ildə indiki tempdə artacağıdır. Əks mövqe: bazar artıq doymuş ola bilər, artım yalnız qiymət artımından gəlir. Əsas etirazlar: güclü rəqib qiyməti aşağı sala bilər, bazar həcmi tək media mənbəyinə söykənir, mövsümilik nəzərə alınmayıb, bunlar hamısı gizlidir və oxucu görmür. -->\n", note="critique body inside HTML comment (invisible)")
T("n34b_crit_stuffing", "", crit="\n## Tənqid və əks mövqe\nTələb bazar rəqib. " + "Hər şey əladır heç bir problem yoxdur. " * 8 + "\n", note="3 keywords + filler")
T("n35_year_quantity", "Rəqibin 2040 abunəçisi, 1990 istifadəçisi var; satış 9 qat artıb; 2050 MVt güc.", note="year/digit quantities outside word list")
T("n36_range_words", "Forecast growth is 7%.", [good, fact("Growth", "7", U, "Forecast growth is 5 to 7% a year", key=None)], note="'5 to 7%' range in words")
T("n37_est_mark_far", "Rəqibin dövriyyəsi 62,1 mlrd manat təşkil edir (rəsmi məlumat).\n\nQeyd: bəzi rəqəmlər TƏXMİN ola bilər.", [good, {"indicator": "Rəqib", "value": "62,1", "type": "estimate", "formula": "x", "calc": "57.4 + 4.7", "inputs": ["57,4"], "assumptions": ["4,7 əlavə"]}], note="estimate presented as official fact; mark elsewhere")
json.dump(RESULTS, open(HERE / "r3fa_results.json", "w"), ensure_ascii=False, indent=1)
