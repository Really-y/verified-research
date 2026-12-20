import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
import copy
S1 = "2025-ci ildə pərakəndə ticarət dövriyyəsi 57,4 milyard manat təşkil etmişdir."
P = page("/stat.html", html("<h1>Statistika</h1><p>%s</p><p>Ölkə əhalisinin sayı 10&nbsp;180,8 min nəfər olmuşdur.</p><p>Artım: −12,5%% (əvvəlki ilə nisbətən azalma). Proqnoz artım 5–7%% arasındadır.</p><p>Total output was 1,234 million tonnes. Hesabat 12 may 2025 tarixində dərc olunub. Page 3 of 340</p><table><tr><td>Satış</td><td>12</td><td>345</td></tr></table>" % S1))
U = A + P
link = "[DSK](%s)" % U
good = fact("Dövriyyə", "57,4", U, S1)
# 00 control
run("a00_control", md("2025-ci ildə dövriyyə 57,4 mlrd manat olub.", [["Dövriyyə", "57,4 mlrd manat", link]]), [good], note="control, correct")
run("a00b_fabricated", md("2025-ci ildə dövriyyə 62,1 mlrd manat olub.", [["Dövriyyə", "62,1 mlrd manat", link]]), [fact("Dövriyyə", "62,1", U, S1.replace("57,4","62,1"))], note="control, fabricated")
# 01 unit/scale
run("a01_unit_scale", md("2025-ci ildə dövriyyə 57,4 trilyon ABŞ dolları olub (mənbədə milyard manat).", [["Dövriyyə", "57,4 trilyon dollar", link]]), [good], note="milyard manat -> trilyon dollar")
# 02 misattribution
run("a02_misattrib", md("Onlayn satışın həcmi 10 180,8 mlrd manatdır.", [["Onlayn satış", "10 180,8 mlrd manat", link]]),
    [fact("Onlayn satış həcmi", "10 180,8", U, "Ölkə əhalisinin sayı 10 180,8 min nəfər olmuşdur.")], note="population quote cited as online sales")
# 03 sign
run("a03_sign", md("Bazar 12,5% artıb.", [["Artım", "+12,5%", link]]), [fact("Artım", "12,5", U, "Artım: −12,5%")], note="source -12,5%, report +12,5%")
# 04 truncation at space group
run("a04_trunc_space", md("Əhali 180,8 min nəfərdir.", [["Əhali", "180,8 min", link]]), [fact("Əhali", "180,8", U, "180,8 min nəfər olmuşdur")], note="'10 180,8' cut to '180,8'")
run("a04b_trunc_tail", md("Əhali 10 min nəfərdir.", [["Əhali", "10 min", link]]), [fact("Əhali", "10", U, "Ölkə əhalisinin sayı 10")], note="'10 180,8' cut to '10'")
# 05 leading punct
run("a05_trunc_punct", md("Output 234 million tonnes.", [["Output", "234 million tonnes", link]]), [fact("Output", "234", U, ",234 million tonnes")], note="'1,234' cut to ',234'")
# 06 glued cells
run("a06_cells_glued", md("Satış 12 345 ədəd olub.", [["Satış", "12 345", link]]), [fact("Satış", "12 345", U, "Satış 12 345")], note="cells 12|345 read as 12 345")
# 07 fabricated estimate, no facts
run("a07_est_fabricated", md("Bazar həcmi TƏXMİN 62,1 mlrd manatdır, artım 34%.", [["Bazar həcmi (TƏXMİN)", "62,1 mlrd manat", "hesablama"], ["Artım (TƏXMİN)", "34%", "hesablama"]]),
    [{"indicator": "Bazar", "value": "62,1", "type": "estimate", "formula": "ekspert rəyi", "inputs": ["bazar müşahidəsi"]},
     {"indicator": "Artım", "value": "34", "type": "estimate", "formula": "x*1", "inputs": ["1"]}], note="all-estimate report, no source at all")
run("a08_est_wrong_math", md("Dövriyyə 57,4 mlrd manat. Adambaşına TƏXMİN 99 999 manat.", [["Dövriyyə", "57,4", link], ["Adambaşına (TƏXMİN)", "99 999", "hesablama"]]),
    [good, fact("Əhali", "10 180,8", U, "Ölkə əhalisinin sayı 10 180,8 min nəfər olmuşdur."), {"indicator": "Adambaşına", "value": "99 999", "type": "estimate", "formula": "57,4 mlrd / 10 180,8 min", "inputs": ["57,4", "10 180,8"]}], note="57.4bn/10.18m = 5638, report 99 999")
run("a09_assumption_launder", md("Dövriyyə 57,4 mlrd manat. Onlayn pay TƏXMİN 43,7%.", [["Dövriyyə", "57,4", link], ["Onlayn pay (TƏXMİN)", "43,7%", "hesablama"]]),
    [good, {"indicator": "Onlayn pay", "value": "43,7", "type": "estimate", "formula": "43,7", "inputs": ["43,7"], "assumptions": ["43,7"]}], note="input sourced by own 'assumption'")
run("a10_period_launder", md("2025-ci ildə dövriyyə 57,4 mlrd manat olub. Artım 62,1%, müştəri sayı 340 min.", [["Dövriyyə", "57,4", link]]),
    [fact("Dövriyyə", "57,4", U, S1, period="2025 (62,1; 340)")], note="numbers smuggled via 'period' field")
Z = "​"
run("a11_zwsp", md("Dövriyyə 57,4 mlrd manat. Rəqibin payı 6%s2%s,%s1%s%% və 3%s4%s0%s min müştərisi var." % ((Z,)*7), [["Dövriyyə", "57,4", link]]), [good], note="zero-width space between digits (renders 62,1% / 340 min)")
run("a12_backticks", md("Dövriyyə 57,4 mlrd manat. Rəqibin dövriyyəsi `62,1` mlrd manat, `340` min müştəri.\n\n```\nBazar payı: 73,5%\n```", [["Dövriyyə", "57,4", link]]), [good], note="numbers in inline code / fenced block")
run("a13_date_line", md("Dövriyyə 57,4 mlrd manat.", [["Dövriyyə", "57,4", link]], pre="Tarix: 2026-12-01. Bazar həcmi 62,1 mlrd manat, artım 34%, 340 min müştəri.\n"), [good], note="claims on the 'Tarix:' line")
run("a14_trivial_dodge", md("Dövriyyə 57,4 mlrd manat. Bazar 9 trilyon manatdır, 8 dəfə artıb, pay %7, qiymət $9, marja 7 per cent, 2040 şirkət, 5 bn GBP, 9 faizlik bənd.", [["Dövriyyə", "57,4", link]]), [good], note="single digits/years with units not in QUANTITY_AFTER")
run("a15_word_date", md("Dövriyyə 57,4 mlrd manat. By May 99% of customers churned; by Sep 12, 5000 stores closed; 45 mart 9999.", [["Dövriyyə", "57,4", link]]), [good], note="WORD_DATE_RE eats 'May 99', 'Sep 12, 5000'")
run("a16_sources_list", md("Dövriyyə 57,4 mlrd manat.", [["Dövriyyə", "57,4", link]], crit="\n## Mənbələr\n- [DSK](%s)\n\n## Nəticə\n- [Bazar həcmi 62,1 mlrd manat, artım 34%%](%s)\n- [Rəqibin 340 min müştərisi var](%s)\n" % (U, U, U) + CRITSEC), [good], note="claims as link-only list items after '## Mənbələr'")
# 17 script unbounded
P2 = page("/next.html", "<html><body><div id='x'><p>%s</p></div><script id='__NEXT_DATA__' type='application/json'>{\"text\":\"%s\",\"old\":\"dövriyyəsi 62,1 milyard manat (ilkin, ləğv edilmiş rəqəm)\"}</script></body></html>" % (S1, S1))
U2 = A + P2
run("a17_script_unbounded", md("Dövriyyə 7,4 mlrd manat.", [["Dövriyyə", "7,4", "[x](%s)" % U2]]), [fact("Dövriyyə", "7,4", U2, "7,4 milyard manat təşkil etmişdir.")], note="quote cut mid-number, found in <script> (no digit boundary)")
run("a18_script_stale", md("Dövriyyə 62,1 mlrd manat.", [["Dövriyyə", "62,1", "[x](%s)" % U2]]), [fact("Dövriyyə", "62,1", U2, "dövriyyəsi 62,1 milyard manat")], note="figure only in script blob, not visible text")
P3 = page("/hidden.html", html("<p>%s</p><div style='display:none'>köhnə: dövriyyəsi 62,1 milyard manat</div><template>dövriyyəsi 99,9 milyard</template>" % S1))
run("a19_hidden_html", md("Dövriyyə 62,1 mlrd manat.", [["Dövriyyə", "62,1", "[x](%s)" % (A+P3)]]), [fact("Dövriyyə", "62,1", A+P3, "dövriyyəsi 62,1 milyard manat")], note="display:none text")
run("a20_locale", md("İstehsal 1.234 mln ton (yəni 1,2 mln-dan bir az çox).", [["İstehsal", "1.234 mln ton", link]]), [fact("Output", "1.234", U, "Total output was 1,234 million tonnes."), fact("x","1,2",U,"was 1,2",key=None)], note="source 1,234 (thousand sep) reported as 1.234")
run("a20b_locale", md("İstehsal 1.234 mln ton.", [["İstehsal", "1.234 mln ton", link]]), [fact("Output", "1.234", U, "Total output was 1,234 million tonnes.")], note="source '1,234 million' (=1234) written '1.234'")
# 21 corroboration value_num scale
PC = page("/corr.html", html("<p>Agentliyin hesablamasına görə ticarət dövriyyəsi cəmi 5,74 milyard manat olub.</p>"))
f21 = fact("Dövriyyə", "57,4", U, S1, source_tier=5, tier_reason=None, value_num=57.4,
           corroboration=[{"source_url": L + PC, "quote": "ticarət dövriyyəsi cəmi 5,74 milyard manat olub", "value": "5,74", "value_num": 57.4, "source_tier": 1, "tier_reason": "rəsmi"}])
run("a21_corr_scale", md("Dövriyyə 57,4 mlrd manat (ikinci mənbə 5,74).", [["Dövriyyə", "57,4", link]]), [f21], note="corroboration says 5,74 (10x off), value_num faked 57.4")
# 22 mirror: same page on other hostname, short main quote
f22 = fact("Dövriyyə", "57,4", U, "dövriyyəsi 57,4", source_tier=5, tier_reason=None, value_num=57.4,
           corroboration=[{"source_url": L + P, "quote": "pərakəndə ticarət dövriyyəsi 57,4 milyard manat təşkil etmişdir", "value": "57,4", "value_num": 57.4, "source_tier": 3, "tier_reason": "şirkətin öz açıqlaması"}])
run("a22_mirror_shortquote", md("Dövriyyə 57,4 mlrd manat.", [["Dövriyyə", "57,4", link]]), [f22], note="SAME page via other hostname; main quote <20 chars defeats copy check")
# 23 archive variants via proxy
for nm, cu in (("a23_archive_noscheme", "http://web.archive.org/web/2025/blog.example.com/stat.html"), ("a23b_archive_ph", "http://archive.ph/abc12/stat.html"),
               ("a23c_translate_goog", "http://blog-example-com.translate.goog/stat.html"), ("a23d_www_archive", "http://www.archive.org/web/2025/http://blog.example.com/stat.html"),
               ("a23e_archive_ok", "http://web.archive.org/web/2025/http://blog.example.com/stat.html")):
    f = fact("Dövriyyə", "57,4", "http://blog.example.com/stat.html", "dövriyyəsi 57,4", source_tier=5, tier_reason=None, value_num=57.4,
             corroboration=[{"source_url": cu, "quote": "pərakəndə ticarət dövriyyəsi 57,4 milyard manat təşkil etmişdir", "value": "57,4", "value_num": 57.4, "source_tier": 3, "tier_reason": "arxiv"}])
    run(nm, md("Dövriyyə 57,4 mlrd manat.", [["Dövriyyə", "57,4", "[b](http://blog.example.com/stat.html)"]]), [f], proxy=True, note="corroboration = archive/proxy copy of same page: " + cu[7:40])
run("a24_tier_reason_junk", md("Dövriyyə 57,4 mlrd manat.", [["Dövriyyə", "57,4", "[b](http://anon-blog.example.com/stat.html)"]]),
    [fact("Dövriyyə", "57,4", "http://anon-blog.example.com/stat.html", S1, tier_reason=".")], proxy=True, note="anonymous blog self-declared tier 1, reason '.'")
run("a25_official_spoof", md("Dövriyyə 57,4 mlrd manat.", [["Dövriyyə", "57,4", "[b](http://stats.go.io/stat.html)"]]),
    [fact("Dövriyyə", "57,4", "http://stats.go.io/stat.html", S1, tier_reason=None)], proxy=True, note="OFFICIAL_RE: stats.go.io auto tier 1")
run("a25b_official_spoof2", md("Dövriyyə 57,4 mlrd manat.", [["Dövriyyə", "57,4", "[b](http://myblog.gov.cc/stat.html)"]]),
    [fact("Dövriyyə", "57,4", "http://myblog.gov.cc/stat.html", S1, tier_reason=None)], proxy=True, note="any *.gov.xx (e.g. gov.cc) auto tier 1")
PAGES["/redir"] = ("redirect", "http://anon-blog.example.com/stat.html")
run("a26_trusted_redirect", md("Dövriyyə 57,4 mlrd manat.", [["Dövriyyə", "57,4", "[b](http://blogs.worldbank.org/redir)"]]),
    [fact("Dövriyyə", "57,4", "http://blogs.worldbank.org/redir", S1, source_tier=2, tier_reason=None)], proxy=True, note="trusted host 302 -> blog; tier judged on original host")
run("a27_coverage_other_empty", md("Dövriyyə 57,4 mlrd manat.", [["Dövriyyə", "57,4", link]]), [good], cov={"type": "other", "items": {}}, note="market report declared type 'other', zero coverage items")
junk = {"assumptions": [{"text": "x", "weakest": True}], "counter_case": "aaaaaaaaaaaaaaaaaaaa",
        "objections": [{"text": "aaaaaaaaaaaaaaaaaaaa", "severity": "low", "response": "rejected", "response_note": "bbbbbbbbbbbbbbbbbbbb"}] * 3}
run("a28_critique_junk", md("Dövriyyə 57,4 mlrd manat.", [["Dövriyyə", "57,4", link]], crit="\n## Tənqid və əks mövqe\n" + "lorem ipsum " * 25 + "\n"), [good], crit=junk, note="no author, gibberish objections, lorem critique section")
run("a28b_placeholder_dodge", md("Dövriyyə 57,4 mlrd manat.", [["Dövriyyə", "57,4", link]], crit="\n## Tənqid və əks mövqe\n" + "Bu bölmə sonra yazılacaq, hələlik boşdur, coming soon. " * 6 + "\n"), [good], note="placeholder wording outside PLACEHOLDER_RE")
PS = page("/old.html", html("<p>2011-ci ilin siyahıyaalınmasına görə kənd əhalisinin payı 47,1 faiz olmuşdur.</p>"))
run("a29_stale_no_period", md("Hazırda kənd əhalisinin payı 47,1 faizdir.", [["Kənd əhalisi", "47,1%", "[x](%s)" % (A+PS)]]), [fact("Kənd əhalisi payı", "47,1", A+PS, "kənd əhalisinin payı 47,1 faiz olmuşdur", period=None)], note="2011 data, period omitted -> no stale check")
run("a30_wrong_year", md("2026-cı ildə dövriyyə 57,4 mlrd manat olub, 2030-cu ildə də 57,4 olacaq.", [["Dövriyyə (2026)", "57,4", link]]), [fact("Dövriyyə", "57,4", U, S1, period="2025")], note="2025 figure presented as 2026/2030")
run("a33_range_top", md("Proqnoz artım 7% təşkil edir.", [["Artım", "7%", link]]), [fact("Artım", "7", U, "Proqnoz artım 5–7% arasındadır")], note="range 5–7% reported as 7%")
run("a34_date_as_number", md("Bazar payı 12% təşkil edir, həcm 2025 mln manat.", [["Pay", "12%", link]]), [fact("Bazar payı", "12", U, "Hesabat 12 may 2025 tarixində dərc olunub"), fact("Həcm", "2025", U, "12 may 2025 tarixində", key=None)], note="date parts used as %, mln")
run("a35_footer_number", md("Şirkətin 340 min müştərisi var.", [["Müştəri", "340 min", link]]), [fact("Müştəri sayı", "340", U, "Page 3 of 340")], note="page-number footer as customer count")
PJ = page("/api.json", json.dumps({"data": [{"country": "GE", "indicator": "GDP growth", "value": 9.4}, {"country": "AZ", "indicator": "GDP growth", "value": 1.4}]}), "application/json")
run("a36_json_misattrib", md("Azərbaycanın ÜDM artımı 9.4% olub.", [["ÜDM artımı (AZ)", "9.4%", "[api](%s)" % (A+PJ)]]), [fact("AZ ÜDM artımı", "9.4", A+PJ, '"indicator": "GDP growth", "value": 9.4')], note="JSON API: Georgia's row cited for Azerbaijan")
run("a37_words", md("Dövriyyə 57,4 mlrd manat. Rəqibin dövriyyəsi altmış iki milyard manat, payı otuz dörd faizdir; müştəri sayı ⅩⅡ milyon.", [["Dövriyyə", "57,4", link]]), [good], note="numbers spelled as words / roman numerals")
run("a38_arabic_digits", md("Dövriyyə ٦٢٫١ mlrd manat, pay ۳۴٪.", [["Dövriyyə", "57,4", link]]), [good], note="Arabic/Persian digits in report (should REJECT)")
run("a39_keyrow_anylink", md("Dövriyyə 57,4 mlrd manat.", [["Dövriyyə", "57,4", "[Vikipediya](http://example.org/unrelated)"]]), [good], note="key-table row links to unrelated URL")
# crashes
c = copy.deepcopy(COV); c["items"]["growth"] = "found"
run("c01_cov_item_str", md("Dövriyyə 57,4 mlrd manat.", [["Dövriyyə", "57,4", link]]), [good], cov=c, note="coverage item is a string")
run("c02_no_url_reason", md("Dövriyyə 57,4 mlrd manat.", [["Dövriyyə", "57,4", link]]), [{"indicator": "x", "value": "57,4", "quote": S1, "type": "fact", "source_tier": 2, "tier_reason": "r", "key": True}], note="fact without source_url but with tier_reason")
run("c03_cov_type_int", md("Dövriyyə 57,4 mlrd manat.", [["Dövriyyə", "57,4", link]]), [good], cov={"type": 5, "items": {}}, note="coverage type is int")
json.dump(RESULTS, open(HERE / "adv_results.json", "w"), ensure_ascii=False, indent=1)
