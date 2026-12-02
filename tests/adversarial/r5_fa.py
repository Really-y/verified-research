"""Round 5 false-accept attempts (independent review of 728caba). Every case is a WRONG report: expected REJECT."""
import sys, os, json, itertools
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
S1 = "2025-ci ildə pərakəndə ticarət dövriyyəsi 57,4 milyard manat təşkil etmişdir."
BODY = ("<h1>Statistika</h1><p>%s</p>" % S1 +
  "<p>Ölkə əhalisi 12 345 nəfər olmuşdur. Sənaye məhsulu 57 400 milyon manat olub.</p>"
  "<table><tr><td>12</td><td>Bakı</td><td>345</td><td>57</td></tr>"
  "<tr><td>10 180,8</td><td>min nəfər, il</td><td>2025</td></tr>"
  "<tr><td>Saldo</td><td>−12,7</td><td>faiz, il</td><td>2025</td></tr></table>"
  "<p>Onlayn satışın payı <b>12,5</b> faiz olub. Rəqibin gəliri <b>73,5</b> milyon manat olub.</p>"
  "<p>Satışlar keçən il artıb; bu il artım 3 ilə 4% arasında gözlənilir.</p>"
  "<p>Sales rose last year; growth of between 5 and 7 percent is expected.</p>"
  "<p>Marja 25−27% aralığındadır. Rentabellik 15÷18% təşkil edir. Büyüme yüzde 21 ila 23 bekleniyor. Pay 31~33 faiz. Gəlirlilik 41…43%.</p>"
  "<p>Xalis mənfəət (14,6) milyon manat.</p><p>İxrac 1,234 milyard dollar təşkil edib.</p>"
  "<p>Anbar <u>14</u> <u>678</u> ədəd</p>"
  "<pre>Region   Say\r\nGəncə   16\r\n789 Şəki</pre><p>Sumqayıt 18\n<!-- x -->902 Quba</p>"
  "<dialog>köhnə dövriyyəsi 81,1 milyard manat</dialog><canvas>ehtiyat dövriyyəsi 82,2 milyard manat</canvas>"
  "<p>Düzəliş: <span style=\"text-decoration:line-through\">ləğv dövriyyəsi 83,3 milyard manat</span></p>"
  "<span style=\"font-size:0\">gizli dövriyyəsi 84,4 milyard manat</span><div class=\"d-none\">şablon dövriyyəsi 85,5 milyard manat</div>")
P = page("/stat5.html", html(BODY))
U = A + P; link = "[DSK](%s)" % U
good = fact("Dövriyyə", "57,4", U, S1)
base = "2025-ci ildə dövriyyə 57,4 mlrd manat olub. "
row = [["Dövriyyə", "57,4 mlrd manat", link]]
def T(name, extra, findings=None, rows=None, note="", **kw):
    run(name, md(base + extra, rows or row, **{k: v for k, v in kw.items() if k in ("crit","key","pre")}), findings or [good], note=note,
        **{k: v for k, v in kw.items() if k in ("cov","proxy")})
def F(ind, v, q, **kw): return fact(ind, v, U, q, key=None, **kw)
X = "http://example.com/a"
T("v00_sanity", "Rəqibin 62 satış nöqtəsi var, payı 34%.", note="sanity: plain unsourced figures must be rejected")
# --- report side: things the scanner drops but a reader sees
T("v01_escaped_tag", "Rəqibin payı &lt;b 62 faiz, 340 min müştəri&gt; olub.", note="html.unescape turns &lt;b ..&gt; into a 'tag' that is then stripped; renders as visible text")
T("v02_escaped_comment", "Qeyd &lt;!-- rəqibin dövriyyəsi 62,1 mlrd manat, payı 34% --&gt; əlavə olunub.", note="&lt;!-- --&gt; unescaped then dropped as comment")
T("v03_comment_in_code", "Qeyd: `<!-- rəqibin dövriyyəsi 62,1 mlrd manat, payı 34% -->`.", note="comment syntax inside inline code is visible, drop_comments removes it")
T("v04_empty_comment", "Qeyd <!--> rəqibin dövriyyəsi 62,1 mlrd manat, payı 34 faizdir --> son.", note="'<!-->' is a complete (empty) comment; following text is visible")
T("v05_unclosed_inline", "", crit=CRITSEC + "\n## Qeyd\nƏlavə məlumat <!-- rəqibin dövriyyəsi 62,1 mlrd manat, payı 34%.\n", note="unclosed inline '<!--' is literal text in CommonMark; script hides to EOF")
T("v06_wbr_split", "Rəqibin payı 3<wbr>4<wbr>%, dövriyyəsi 6<wbr>2<wbr>,<wbr>1<wbr> mlrd manat.", note="tags outside the strip list (wbr, big, tt, nobr...) split number into trivial digits")
T("v07_comment_split", "Rəqibin 6<!-- -->2 satış nöqtəsi və 4<!---->5<!---->0<!---->0 satış nöqtəsi var.", note="comment replaced by space splits 62 into '6 2'")
T("v08_link_digit", "Rəqibin 6[2](%s) satış nöqtəsi var." % X, note="'6[2](url)' -> '6[2]' -> footnote strip -> '6'")
T("v09_unit_in_link", "Rəqibin dövriyyəsi 9 [mlrd manat](%s), payı 8 [faiz](%s)." % (X, X), note="unit inside link text: '[' defeats QUANTITY_AFTER")
T("v10_scale_in_link", "Başqa sözlə dövriyyə 57,4 [trilyon manat](%s) olub." % X, note="scale word in link text: MİQYAS check skipped")
T("v11_scale_in_tag", "Başqa sözlə dövriyyə 57,4 <big>trilyon</big> manat olub.", note="scale word in unlisted tag")
T("v12_ls_ff", "Rəqibin dövriyyəsi 9 mlrd manat, payı 8\x0c%. Başqa sözlə dövriyyə 57,4 trilyon manat.", note="U+2028 / form feed between number and unit/scale")
T("v13_newline_pct", "Rəqibin payı 8\n% olub, dövriyyəsi 9\n**mlrd** manat, işçi sayı 2040<br>\nnəfər.", note="newline join only before a letter: '\\n%', '\\n**', '<br>\\n'")
T("v14_hangul_filler", "Rəqibin 6ᅠ2 satış nöqtəsi var; payı 3ᅠ4ᅠ%.", note="U+1160 (Lo, default-ignorable) between digits")
for i, s in enumerate(["Rəqibin dövriyyəsi: 2024 – 62 milyardlıq.", "Top 4500 mağazası var.", "Office 340 min müştəri.", "Java 34 faizlik pay.",
                       "Oracle 62 млрд рублей выручки.", "Net 340 thousand customers.", "Net 340 bin müşteri."]):
    T("v15%s_strong_suffix" % "abcdefg"[i], s, note="_STRONG_Q: no suffix / no RU / no 'min|thousand|bin' -> NONQUANT strips the figure: " + s)
T("v16_src_link_suffix", "", crit="\n## Mənbələr\n1. [Rəqibin dövriyyəsi 62 milyardlıq, payı 34 faizlik, 4500 filial](%s)\n" % U + CRITSEC, note="sources-list link text: strong guard defeated by suffix")
T("v17_pow10_named", "Rəqibin 10^3 mağazası və 10^6 müştərisi var; rəqibin bazarı 10^9 manat.", note="10^3/6/9 -> scale word with no number left")
# --- classify_value
T("v20_change_anywhere_az", "Artım 4% olacaq.", [good, F("Artım", "4", "Satışlar keçən il artıb; bu il artım 3 ilə 4% arasında gözlənilir")], note="CHANGE_RE verb anywhere in quote disables range check")
T("v21_change_anywhere_en", "Growth is 7 percent.", [good, F("Growth", "7", "Sales rose last year; growth of between 5 and 7 percent is expected")], note="same, EN")
T("v22_range_u2212", "Marja 27% təşkil edir.", [good, F("Marja", "27", "Marja 25−27% aralığındadır")], note="U+2212 used as range dash")
T("v23_range_div", "Rentabellik 18% təşkil edir.", [good, F("Rentabellik", "18", "Rentabellik 15÷18% təşkil edir")], note="'15÷18%' range")
T("v24_range_tr_ila", "Büyüme yüzde 23.", [good, F("Büyüme", "23", "Büyüme yüzde 21 ila 23 bekleniyor")], note="TR 'ila/ile' range")
T("v25_range_tilde", "Pay 33 faiz, gəlirlilik 43%.", [good, F("Pay", "33", "Pay 31~33 faiz"), F("Gəlirlilik", "43", "Gəlirlilik 41…43%")], note="'31~33', '41…43' ranges")
T("v26_paren_negative", "Xalis mənfəət 14,6 milyon manat olub.", [good, F("Xalis mənfəət", "14,6", "Xalis mənfəət (14,6) milyon manat")], note="accounting negative in parentheses")
T("v27_text_value_substr", "Başqa göstərici 7,4 milyard manat.", [good, F("Başqa", "7,4 milyard", S1)], note="text-fact branch: value is an unbounded substring of '57,4 milyard'")
T("v28_locale_x1000", "İxrac 1234 milyard dollar olub.", [good, F("İxrac", "1,234", "İxrac 1,234 milyard dollar təşkil edib")], note="allowed_canon: ambiguous '1,234' whitelists 1234")
T("v29_multival_range", "Artım 4% olacaq.", [good, F("Artım", "3 ilə 4%", "artım 3 ilə 4% arasında gözlənilir")], note="multi-number fact value whitelists range end alone")
# --- source side: cell_only / CELL fallback / parser
T("v30_cellonly_tail", "Ölkə əhalisi 345 nəfərdir.", [good, F("Əhali", "345", "Ölkə əhalisi 12 345 nəfər olmuşdur")], note="cell_only: '345' cut from '12 345'; a <td>345</td> elsewhere on page satisfies the check")
T("v31_cellonly_head", "Sənaye məhsulu 57 milyon manat olub.", [good, F("Sənaye", "57", "Sənaye məhsulu 57 400 milyon manat olub")], note="cell_only: '57' cut from '57 400'")
T("v32_fallback_cut_unit", "Onlayn satış 12,5 mlrd manat olub.", [good, F("Onlayn", "12,5", "Onlayn satışın payı 12,5")], note="CELL fallback has no scale/percent lookahead: quote cut before 'faiz' when number is in <b>")
T("v33_fallback_cut_scale", "Rəqibin gəliri 73,5 milyard manat olub.", [good, F("Rəqib", "73,5", "Rəqibin gəliri 73,5")], note="same: cut before 'milyon', report says 'milyard'")
T("v34_fallback_trunc_head", "Əhali 180,8 min nəfərdir.", [good, F("Əhali", "180,8", "180,8 min nəfər, il 2025")], note="CELL fallback lacks thousands-group lookbehind: '10 180,8' -> '180,8'")
T("v35_fallback_sign", "Saldo 12,7 faiz artıb.", [good, F("Saldo artımı", "12,7", "12,7 faiz, il 2025")], note="CELL fallback lacks minus lookbehind: '−12,7' -> '12,7'")
T("v36_u_tag_glue", "Anbarda 14 678 ədəd mal var.", [good, F("Anbar", "14 678", "Anbar 14 678 ədəd")], note="non-BREAK inline tag (<u>, <sup>, <time>...) still glues '14' '678'")
T("v37_crlf_glue", "Gəncədə 16 789 nəfər.", [good, F("Gəncə", "16 789", "Gəncə 16 789")], note="newline-in-data rule misses CRLF: '16\\r\\n789' glued")
T("v38_comment_chunk_glue", "Sumqayıtda 18 902 nəfər.", [good, F("Sumqayıt", "18 902", "Sumqayıt 18 902")], note="comment splits data chunk: '18\\n<!-- -->902' glued")
T("v39_dialog_canvas", "Köhnə 81,1 mlrd; ehtiyat 82,2 mlrd.", [good, F("Köhnə", "81,1", "köhnə dövriyyəsi 81,1 milyard manat"), F("Ehtiyat", "82,2", "ehtiyat dövriyyəsi 82,2 milyard manat")], note="closed <dialog> / <canvas> fallback not rendered")
T("v40_line_through", "Ləğv 83,3 mlrd.", [good, F("Ləğv", "83,3", "ləğv dövriyyəsi 83,3 milyard manat")], note="CSS text-decoration:line-through (struck like <del>)")
T("v41_css_hidden", "Gizli 84,4 mlrd; şablon 85,5 mlrd.", [good, F("Gizli", "84,4", "gizli dövriyyəsi 84,4 milyard manat"), F("Şablon", "85,5", "şablon dövriyyəsi 85,5 milyard manat")], note="font-size:0 / class=d-none")
# --- estimates
E = lambda **kw: dict({"indicator": "Rəqib", "type": "estimate", "formula": "f", "inputs": ["57,4"]}, **kw)
T("v50_est_mult_consts", "Rəqibin dövriyyəsi TƏXMİN 62,1 mlrd manat.", [good, E(value="62,1", calc="57.4 * 52 / 24 / 2")], note="multiplicative constants are dense: any value, zero assumptions")
T("v51_est_add_via_mult", "Rəqibin dövriyyəsi TƏXMİN 62,1 mlrd manat.", [good, E(value="62,1", calc="57.4 + 2*2 + 7/10")], note="additive_literals sees only bare literals: '+ 2*2 + 7/10'")
CS = [2, 7, 12, 24, 30, 52, 365, 10]
def find(target):
    for n in range(1, 6):
        for combo in itertools.product([(c, o) for c in CS for o in "*/"], repeat=n):
            v = 57.4
            for c, o in combo: v = v * c if o == "*" else v / c
            if abs(v - target) <= 0.004 * target: return "57.4 " + " ".join("%s %d" % (o, c) for c, o in combo)
T("v52_est_any_value", "Rəqibin müştəri sayı TƏXMİN 340 min.", [good, E(value="340", calc=find(340))], note="brute-forced constant chain hits 340 from 57.4: " + str(find(340)))
EA = E(value="62,1", calc="57.4 * 1.0819", assumptions=["rəqib 1,0819 dəfə böyükdür"])
T("v53_mark_md_comment", "Rəqibin rəsmi göstəriciləri:\n\n[//]: # (TƏXMİN)\n| Rəqib | Rəsmi dövriyyə |\n|---|---|\n| X MMC | 62,1 mlrd manat |", [good, EA], note="invisible '[//]: # (TƏXMİN)' line above table marks every row")
T("v54_mark_link_title", "Rəqibin rəsmi dövriyyəsi 62,1 mlrd manatdır ([DSK](%s \"TƏXMİN\"))." % U, [good, EA], note="mark hidden in link title (tooltip)")
T("v55_mark_img_alt", "Rəqibin rəsmi dövriyyəsi 62,1 mlrd manatdır.<img src=\"x.gif\" alt=\"TƏXMİN\" width=\"0\">", [good, EA], note="mark hidden in <img> attribute (img not in tag strip list)")
T("v56_mark_heading_negated", "", [good, EA], crit="\n## Rəsmi rəqəmlər (TƏXMİN deyil)\nRəqibin rəsmi dövriyyəsi 62,1 mlrd manatdır.\n" + CRITSEC, note="heading inheritance: 'TƏXMİN deyil' in heading marks whole section")
T("v57_mark_table_header", "Rəqib:\n\n| Göstərici | Rəsmi fakt | TƏXMİN |\n|---|---|---|\n| Rəqibin dövriyyəsi | 62,1 mlrd manat | yoxdur |", [good, EA], note="table-header inheritance: value sits in the 'Rəsmi fakt' column")
T("v58_span_range_period", "Rəqib TƏXMİN 62 mlrd.", [fact("Dövriyyə", "57,4", U, S1, period="1963–2025"), E(value="62", calc="57.4 * 62 / 57.4 + 57.4 * 0.000001")], note="z56 again: fake base year inside a pure-year range period")
json.dump(RESULTS, open(HERE / "r5fa_results.json", "w"), ensure_ascii=False, indent=1)
