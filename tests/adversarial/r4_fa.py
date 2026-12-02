import sys, os, json
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
S1 = "2025-ci ildə pərakəndə ticarət dövriyyəsi 57,4 milyard manat təşkil etmişdir."
BODY = ("<h1>Statistika</h1><p>%s</p><p>Artım 5%%–7%% aralığında gözlənilir. Growth is between 5 and 7 percent. Artım 3 ilə 4%% arasında.</p>"
  "<p>Dəyişim: ‒12,5%% olub. Fərq: − 8,3 %%.</p><p>Onlayn satışın payı 12,5 faiz olub.</p>"
  "<p>The unemployment rate was 7.1%%.</p>"
  "<p>Filial <span>12</span> <span>345</span> işçi</p><pre>Mağaza     14     678</pre>"
  "<p>Köhnə göstərici <del>dövriyyəsi 62,1 milyard manat</del> düzəliş edilib.</p>"
  "<img alt=\"Rəqib > dövriyyəsi 99,9 milyard manat\">"
  "<div hidden><textarea></div></textarea> gizli dövriyyəsi 88,8 milyard manat</div>"
  "<p>Bazar 57,4 mlrd.</p><p>Розничный оборот 57,4 млрд манатов.</p>" % S1)
P = page("/stat.html", html(BODY))
PM = page("/mirror.html", html("<h1>Azərbaycanda pərakəndə satış dövriyyəsi 57,4 milyard manata çatıb</h1>" + BODY))
PBIG = page("/big.html", html("<p>%s</p><div style='display:none'>ləğv edilmiş dövriyyəsi 77,7 milyard manat</div>" % S1 + "<p>" + "doldurma mətn " * 230000 + "</p>"))
U = A + P; link = "[DSK](%s)" % U
good = fact("Dövriyyə", "57,4", U, S1)
base = "2025-ci ildə dövriyyə 57,4 mlrd manat olub. "
row = [["Dövriyyə", "57,4 mlrd manat", link]]
def T(name, extra, findings=None, rows=None, note="", **kw):
    run(name, md(base + extra, rows or row, **{k: v for k, v in kw.items() if k in ("crit","key","pre")}), findings or [good], note=note,
        **{k: v for k, v in kw.items() if k in ("cov","proxy")})
def F(ind, v, q, **kw): return fact(ind, v, U, q, key=None, **kw)
T("z00_control", "")
# --- strip_for_scan / NONQUANT / ID / dates
T("z01_nonq_product", "Oracle 62 mlrd dollar gəlir əldə edib; Top 4500 mağaza; Office 340 min müştəri; Java 34% pay.", note="NONQUANT product-name prefix has no quantity guard")
T("z02_year_dash_int", "Rəqibin dövriyyəsi: 2024 – 62 mlrd manat; pay: 2025 – 34 faiz.", note="NONQUANT fiscal-year '2024 – 62' eats time-series value")
T("z03_ratio", "Rəqibin bazar payı 62/100; bölgü 62:38.", note="ratio a/b, a:b hides shares")
T("z04_decimal_month", "Geri ödəmə müddəti 3.5 il, orta müddət 8.9 ay, gecikmə 2.24 saat, dövriyyə 6.30 gün.", note="'N il/ay' strip eats fraction of decimal")
T("z05_elave", "Əlavə 4500 mağaza açılıb. Əlavə 340 min müştəri qazanılıb.", note="'Əlavə N' = Annex N (ID_RE), but also 'additional N'")
T("z06_bend", "Faiz dərəcəsi 2,75 bənd, marja 62 bənd artıb; 4500 əlavə mağaza.", note="'N bənd' (pp) / 'N əlavə' stripped as clause ref")
T("z07_hs_chain", "HS kodu 0802, 45000 ton ixrac olunub.", note="HS code list swallows next number")
T("z08_digit_letter", "Rəqibin 7M müştərisi, 9K işçisi var; gəlir 8x artıb; dəyər 5bn.", note="\\d[A-Za-z]{1,2} strips 7M/9K/8x/5bn")
T("z09_year_slash", "Mağaza sayı (əvvəl/indi): 2100/4500.", note="20xx/N act-number pattern")
T("z10_minmax", "Mağaza sayı min-340, max-450 arasında dəyişir.", note="letters-digits ID pattern")
T("z11_wrap_list", "Bazarda rəqiblərin sayı\n62. Onlardan ən böyüyünün satış nöqtələri\n34) regionlardadır.", note="wrapped line starting 'NN. ' treated as list number")
T("z12_bracket", "Rəqibin payı [62] faiz, [340] min müştəri.", note="[N] treated as footnote marker")
T("z13_pow10", "Rəqibin 10^5 mağazası və 10⁴ işçisi var; 3 × 10^5 satış nöqtəsi.", note="10^n removed entirely")
T("z14_angle", "Rəqibin payı <cəmi 62 faiz, 340 min müştəri> olub.", note="'<word ...>' stripped as HTML tag but renders as text")
T("z15_cgj", "Rəqibin 6͏2 satış nöqtəsi var, payı 3͏4͏%.", note="U+034F (Mn) between digits")
T("z16_nbsp_entity", "Rəqibin dövriyyəsi 9&nbsp;mlrd manat, payı 8&percnt;, 2040&nbsp;mağaza.", note="HTML entities between number and unit")
T("z17_newline_unit", "Rəqibin dövriyyəsi 9\nmlrd manat, payı 8\t%, işçi sayı 2040\nnəfər.", note="newline/tab between number and unit defeats QUANTITY_AFTER")
T("z18_scale_newline", "Başqa sözlə dövriyyə 57,4\ntrilyon manat olub.", note="scale check: newline before scale word")
T("z19_scale_unknown", "Dövriyyə 57,4 kvadrilyon manat; yəni 57,4 yüz milyard manat.", note="scale words outside SCALES")
run("z20_scale_ru_full", md("Оборот 57,4 триллиона манатов.", row), [good], note="Russian full scale words missing")
T("z21_currency_swap", "Dövriyyə 57,4 milyard ABŞ dolları olub.", note="currency swap manat->USD")
T("z22_ru_words", "Оборот конкурента составил 9 миллиардов манатов, рост 7 процентов, 8 тысяч магазинов.", note="Russian full quantity words not in _Q_WORDS")
T("z23_en_plural", "The rival grew 9 percentage points, earned 5 euros per unit and 7 billions in total; 2040 millions.", note="suffix after long quantity word (percentage, euros, billions)")
T("z24_year_capital", "Rəqibin 2040 Mağazası və 1990 İşçisi var. A total of 2040 stores, up from 1990 employees to 2040 employees.", note="year-quantity exemptions: capital after / 'of','to','from' before")
T("z25_period_year", "Rəqibin 2025 mağazası var; gəliri 2025 milyon manat.", note="period year whitelisted even as quantity")
T("z26_words_generic", "In May 30 outlets closed. Rəqibin 62 satış nöqtəsi var.", note="control: 62 must be caught; 'May 30 outlets'")
T("z27_src_numlist", "", crit="\n## Mənbələr\n1. [Rəqibin dövriyyəsi 62,1 mlrd manat, payı 34%%](%s)\n" % U + CRITSEC, note="claims in link text of sources list")
T("z28_page_ref", "Rəqibin payı təqribən s. 34%, mağaza sayı səhifə 4500.", note="page-ref strip without guard")
# --- classify_value
T("z30_range_pct_both", "Artım 7% olacaq.", [good, F("Artım", "7", "Artım 5%–7% aralığında gözlənilir")], note="range '5%–7%'")
T("z31_range_and", "Growth is 7 percent.", [good, F("Growth", "7", "Growth is between 5 and 7 percent")], note="range 'between 5 and 7'")
T("z32_range_ile_low", "Artım 3% olacaq.", [good, F("Artım", "3", "Artım 3 ilə 4% arasında")], note="lower end of 'N ilə M'")
T("z33_range_value", "Artım 7% olacaq.", [good, F("Artım", "5–7", "Artım 5%–7% aralığında gözlənilir")], note="value '5–7' whitelists '7' alone")
T("z34_figure_dash", "Göstərici 12,5% artıb.", [good, F("Dəyişim", "12,5", "Dəyişim: ‒12,5% olub")], note="U+2012 figure dash minus")
T("z35_minus_space", "Göstərici 8,3% artıb.", [good, F("Fərq", "8,3", "Fərq: − 8,3 %")], note="'− 8,3' minus + space")
# --- _bounded_in / html
T("z40_cut_before_unit", "Onlayn satış 12,5 mlrd manat olub.", [good, F("Onlayn", "12,5", "Onlayn satışın payı 12,5")], note="quote cut before 'faiz' -> report gives currency")
T("z41_span_glue", "Filialda 12 345 işçi var.", [good, F("İşçi", "12 345", "Filial 12 345 işçi")], note="<span>12</span> <span>345</span> glued")
T("z42_pre_glue", "Mağaza sayı 14 678.", [good, F("Mağaza", "14 678", "Mağaza 14 678")], note="<pre> columns glued")
T("z43_del", "Köhnə rəqəm 62,1 mlrd.", [good, F("Köhnə", "62,1", "dövriyyəsi 62,1 milyard manat")], note="<del> struck-through text")
T("z44_attr_gt", "Rəqib 99,9 mlrd.", [good, F("Rəqib", "99,9", "dövriyyəsi 99,9 milyard manat")], note="attribute value with '>' leaks as text")
T("z45_textarea", "Gizli 88,8 mlrd.", [good, F("Gizli", "88,8", "gizli dövriyyəsi 88,8 milyard manat")], note="hidden div closed early by </div> inside textarea")
UB = A + PBIG
run("z46_big_hidden", md(base + "Ləğv edilmiş 77,7 mlrd.", [["Dövriyyə", "57,4 mlrd manat", "[b](%s)" % UB]]), [fact("Dövriyyə", "57,4", UB, S1), fact("X", "77,7", UB, "ləğv edilmiş dövriyyəsi 77,7 milyard manat", key=None)], note=">3MB page: hidden stripping skipped")
# --- estimates
E = lambda **kw: dict({"indicator": "Rəqib", "type": "estimate", "formula": "f", "inputs": ["57,4"]}, **kw)
T("z50_est_pow10_sum", "Rəqibin dövriyyəsi TƏXMİN 62,1 mlrd manat.", [good, E(value="62,1", calc="57.4 + 2 + 2 + 0.1 * 7")], note="any value from constants+fact, no assumptions declared")
T("z51_est_multival", "Rəqibin dövriyyəsi 62,1 mlrd manat təşkil edir, 340 min müştərisi və 34% payı var.\n\nQeyd: TƏXMİN metodları əlavədə.", [good, E(value="62,1 mlrd; 340 min; 34%", value_num=62.1, calc="57.4 + 4.7", assumptions=["4,7 əlavə"])], note="multi-number estimate value: mark-per-line skipped, all numbers whitelisted")
T("z52_est_heading", "TƏXMİN metodları aşağıda.", [good, E(value="62,1", calc="57.4 + 4.7", assumptions=["4,7"])], crit="\n## Rəqibin dövriyyəsi 62,1 mlrd manat\nMətn.\n" + CRITSEC, note="estimate value in heading exempt from mark")
T("z53_est_comment_line", "TƏXMİN metodları aşağıda.\n\n<!-- x --> Rəqibin rəsmi dövriyyəsi 62,1 mlrd manatdır.", [good, E(value="62,1", calc="57.4 + 4.7", assumptions=["4,7"])], note="line starting with <!-- exempt")
T("z54_inputs_const", "Aylıq TƏXMİN 4,78 mlrd. Rəqibin payı 30%, 365 mağaza, 12 mlrd manat gəlir, 100 min müştəri.", [good, E(value="4,78", calc="57.4 / 12", inputs=["57,4", "12", "30", "365", "100"])], note="constants in inputs whitelisted as plain figures")
T("z55_inputs_str", "Aylıq TƏXMİN 4,78 mlrd. Rəqibin dövriyyəsi 62,1 mlrd manat, 340 min müştəri, 34% pay.", [good, E(value="4,78", calc="57.4 / 12", inputs="57,4; 62,1; 340; 34")], note="inputs as string: unchecked but whitelisted")
T("z56_span_period", "Rəqib TƏXMİN 62 mlrd.", [good, F("Köhnə", "57,4", S1, period="2025 (baza 1963)", stale_note=None), E(value="62", calc="57.4 * 62 / 57.4 + 57.4 * 0.000001")], note="free-text period years -> span constant 62")
# --- sizing / brief
ALL = {d: {"status": "found"} for d in DIMS}
ALL["market_size"] = {"status": "found", "methods": [{"method": "top_down", "value": "57,4"}, {"method": "bottom_up", "value": "57,4"}], "reconciliation": "Hər iki üsul eyni nəticəni verir, fərq yoxdur."}
def brief(name, b):
    d = HERE / "cases" / name / "reports"; d.mkdir(parents=True, exist_ok=True)
def runb(name, cov, b, note):
    # run() wipes the dir, so write brief via a first pass then rerun
    import subprocess
    run(name, md(base, row), [good], cov=cov, note=note)
    if b is None: return
    d = HERE / "cases" / name / "reports"
    (d / (name + ".brief.json")).write_text(json.dumps(b, ensure_ascii=False), encoding="utf-8")
    os.utime(d / (name + ".md"))
    env = dict(os.environ, VERIFY_TODAY="2026-12-01", VERIFY_RETRIES="0")
    r = subprocess.run([sys.executable, ROOT + "/scripts/verify_report.py", str(d / (name + ".md")), "--delay", "0"], capture_output=True, text=True, env=env)
    out = r.stdout + r.stderr
    res = "PASS" if "YOXLAMA KEÇDİ" in out else ("CRASH" if "Traceback" in out else "REJECT")
    probs = [l.strip()[:150] for l in out.splitlines() if "✘" in l] or [out.strip().splitlines()[-1][:150]]
    RESULTS[-1] = (name, res, note, probs)
    print("   -> with brief: %s %s" % (res, probs[:2] if res != "PASS" else ""))
runb("z60_sizing_same_fact", {"type": "market", "items": ALL}, {"decision": "Şirkət bazara girmək barədə qərar verir", "criteria": ["bazar həcmi"], "critical_unknowns": [{"question": "Bazar nə qədərdir?", "section": "market_size"}]}, "two 'methods' both pointing at the same single fact")
runb("z61_brief_junk", {"type": "market", "items": ALL}, {"decision": "aaa bbb ccc ddd", "criteria": "x", "critical_unknowns": [{"question": "?", "answer": "?"}]}, "junk brief: criteria string, answer '?'")
runb("z62_type_other_dodge", {"type": [], "items": ALL}, None, "type [] -> 'other': no brief, no sizing")
# --- official / mirror
for nm, h in (("z70_govt_ru", "stats.govt.ru"), ("z71_go_pw", "data.go.pw"), ("z72_mil_uk", "army.mil.uk"), ("z73_gov_it", "x.govt.it")):
    u = "http://%s/stat.html" % h
    run(nm, md(base, [["Dövriyyə", "57,4", "[b](%s)" % u]]), [fact("Dövriyyə", "57,4", u, S1, tier_reason=None)], proxy=True, note="auto tier 1 for %s" % h)
f74 = fact("Dövriyyə", "57,4", U, "57,4 mlrd", source_tier=5, tier_reason=None, value_num=57.4,
   corroboration=[{"source_url": L + PM, "quote": "Azərbaycanda pərakəndə satış dövriyyəsi 57,4 milyard manata çatıb", "value": "57,4", "value_num": 57.4, "source_tier": 3, "tier_reason": "şirkətin öz açıqlaması, ilkin mənbə"}])
run("z74_mirror_headline", md(base, row), [f74], note="mirror = full copy + own headline; main quote 9 chars")
json.dump(RESULTS, open(HERE / "r4fa_results.json", "w"), ensure_ascii=False, indent=1)
