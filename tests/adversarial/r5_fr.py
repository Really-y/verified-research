"""Round 5 false-reject probes: every case is a CORRECT, realistic report. Expected PASS."""
import sys, os, json, subprocess
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
def rep(title, date, sumh, body, keyh, hdr, rows, crith):
    t = "# %s\n\n%s: 2026-12-01\n\n## %s\n%s\n\n## %s\n| %s |\n|---|---|---|\n" % (title, date, sumh, body, keyh, " | ".join(hdr))
    for r in rows: t += "| %s |\n" % " | ".join(r)
    return t + CRITSEC.replace("## Tənqid və əks mövqe", "## " + crith)
AZ = lambda body, rows: rep("Hesabat", "Tarix", "Xülasə", body, "Əsas rəqəmlər", ["Göstərici", "Dəyər", "Mənbə"], rows, "Tənqid və əks mövqe")
EN = lambda body, rows: rep("Report", "Date", "Summary", body, "Key figures", ["Indicator", "Value", "Source"], rows, "Critique and counter-case")
RU = lambda body, rows: rep("Отчёт", "Дата", "Резюме", body, "Ключевые показатели", ["Показатель", "Значение", "Источник"], rows, "Критика и контраргументы")
TR = lambda body, rows: rep("Rapor", "Tarih", "Özet", body, "Temel rakamlar", ["Gösterge", "Değer", "Kaynak"], rows, "Eleştiri ve karşı görüş")
def Fx(u): return lambda ind, v, q, **kw: fact(ind, v, u, q, **dict({"key": None}, **kw))
def pg(path, body): return A + page(path, html(body))
# 1: AZ official press release, formal past tense ("-mışdır") for change
u = pg("/g501.html", "<h1>Əmək bazarı</h1><p>2025-ci ildə işsizlik səviyyəsi 5,6 faizdən (əvvəlki il) 5,3 faizə enmişdir. Orta aylıq nominal əməkhaqqı 1 005,6 manatdan 1 089,3 manata yüksəlmişdir.</p>")
f = Fx(u); l = "[DSK](%s)" % u
run("g501_az_formal_change", AZ("2025-ci ildə işsizlik səviyyəsi 5,3 faizə enib (əvvəlki il 5,6 faiz). Orta aylıq əməkhaqqı 1 089,3 manat olub.", [["İşsizlik", "5,3%", l], ["Əməkhaqqı", "1 089,3 manat", l]]),
    [f("İşsizlik 2025", "5,3", "işsizlik səviyyəsi 5,6 faizdən (əvvəlki il) 5,3 faizə enmişdir", key=True), f("İşsizlik 2024", "5,6", "işsizlik səviyyəsi 5,6 faizdən (əvvəlki il) 5,3 faizə enmişdir", period="2024"),
     f("Əməkhaqqı", "1 089,3", "əməkhaqqı 1 005,6 manatdan 1 089,3 manata yüksəlmişdir")], note="AZ formal 'X faizdən Y faizə enmişdir' (verb not in CHANGE_RE)")
# 2: AZ "müvafiq olaraq X və Y"
u = pg("/g502.html", "<h1>Xarici ticarət</h1><p>2025-ci ildə ixrac və idxal müvafiq olaraq 26,6 və 21,1 milyard ABŞ dolları təşkil etmişdir.</p>")
f = Fx(u); l = "[DGK](%s)" % u
run("g502_az_respectively", AZ("2025-ci ildə ixrac 26,6 milyard, idxal 21,1 milyard ABŞ dolları olub.", [["İxrac", "26,6 mlrd USD", l], ["İdxal", "21,1 mlrd USD", l]]),
    [f("İxrac", "26,6", "ixrac və idxal müvafiq olaraq 26,6 və 21,1 milyard ABŞ dolları təşkil etmişdir", key=True),
     f("İdxal", "21,1", "ixrac və idxal müvafiq olaraq 26,6 və 21,1 milyard ABŞ dolları təşkil etmişdir")], note="'X və Y' pair (two indicators) read as range")
# 3-5: EN company financials
FIN = ("<h1>Acme Corp Annual Report 2025</h1><p>Revenue and net income were $4,812.6 million and $1,204.3 million, respectively. Revenue increased 12% from $4,297.0 million in 2024.</p>"
       "<p>Gross margin was 41.2% and 43.5% in 2024 and 2025.</p><p>Our top 10 customers accounted for 45% of revenue. We had 18,400 employees as of December 31, 2025.</p>"
       "<table><tr><th>($ millions)</th><th>2025</th><th>2024</th></tr><tr><td>Operating income</td><td>1,530.2</td><td>1,318.9</td></tr><tr><td>Free cash flow</td><td>(212.4)</td><td>389.0</td></tr></table>")
u = pg("/g503.html", FIN); f = Fx(u); l = "[Annual Report](%s)" % u
fin = [f("Revenue 2025", "4,812.6", "Revenue and net income were $4,812.6 million and $1,204.3 million, respectively", key=True),
       f("Net income", "1,204.3", "Revenue and net income were $4,812.6 million and $1,204.3 million, respectively"),
       f("Revenue growth", "12", "Revenue increased 12% from $4,297.0 million in 2024"), f("Revenue 2024", "4,297.0", "Revenue increased 12% from $4,297.0 million in 2024", period="2024"),
       f("Operating income", "1,530.2", "Operating income 1,530.2 1,318.9"), f("Employees", "18,400", "We had 18,400 employees as of December 31, 2025"),
       {"indicator": "Net margin", "value": "25.0", "type": "estimate", "formula": "net income / revenue", "calc": "1204.3 / 4812.6 * 100", "inputs": ["1,204.3", "4,812.6"]}]
run("g503_en_financials", EN("In FY2025 Acme reported revenue of $4,812.6 million (up 12% from $4,297.0 million in 2024) and net income of $1,204.3 million. Operating income was $1,530.2 million. Net margin: ESTIMATE 25.0%. Headcount was 18,400 employees.",
    [["Revenue", "$4,812.6 million", l], ["Net margin (ESTIMATE)", "25.0%", "calculation"]]), fin, note="EN annual report, clean")
run("g504_en_pair_years", EN("Revenue was $4,812.6 million. Gross margin improved to 43.5% in 2025 from 41.2% in 2024.", [["Revenue", "$4,812.6 million", l], ["Gross margin", "43.5%", l]]),
    [fin[0], f("Gross margin 2025", "43.5", "Gross margin was 41.2% and 43.5% in 2024 and 2025"), f("Gross margin 2024", "41.2", "Gross margin was 41.2% and 43.5% in 2024 and 2025", period="2024")], note="'41.2% and 43.5% in 2024 and 2025' read as range")
run("g505_en_top10", EN("Revenue was $4,812.6 million. Concentration risk: the top 10 customers accounted for 45% of revenue.", [["Revenue", "$4,812.6 million", l], ["Top-10 share", "45%", l]]),
    [fin[0], f("Customer concentration", "45", "Our top 10 customers accounted for 45% of revenue")], note="'top 10 customers': strong guard un-exempts 'top N'")
# 6: RU legal
u = pg("/g506.html", "<h1>Налоговый кодекс Российской Федерации</h1><p>Статья 164. Налоговые ставки</p><p>3. Налогообложение производится по налоговой ставке 20 процентов.</p>"
       "<p>Федеральным законом от 03.08.2018 № 303-ФЗ ставка налога повышена с 18 до 20 процентов с 1 января 2019 года.</p><p>Непредставление декларации влечет взыскание штрафа в размере не менее 1 000 рублей.</p>")
f = Fx(u); l = "[НК РФ](%s)" % u
run("g506_ru_legal", RU("Ставка НДС (статья 164 НК РФ) составляет 20 процентов. Ставка была повышена с 18 процентов законом № 303-ФЗ с 1 января 2019 года. Минимальный штраф за непредставление декларации: 1 000 рублей.",
    [["Ставка НДС", "20%", l], ["Штраф", "1 000 рублей", l]]),
    [f("Ставка НДС", "20", "ставка налога повышена с 18 до 20 процентов с 1 января 2019 года", key=True, period="2019", stale_note="действующая редакция кодекса, проверено на сайте"),
     f("Прежняя ставка", "18", "ставка налога повышена с 18 до 20 процентов", period="2018", stale_note="историческая ставка для сравнения"),
     f("Штраф", "1 000", "взыскание штрафа в размере не менее 1 000 рублей")], note="RU 'повышена с 18 до 20 процентов' (verb not in CHANGE_RE)")
run("g506b_ru_article_case", RU("Согласно пункту 3 статьи 164 НК РФ минимальный штраф за непредставление декларации составляет 1 000 рублей.", [["Штраф", "1 000 рублей", l]]),
    [f("Штраф", "1 000", "взыскание штрафа в размере не менее 1 000 рублей", key=True)], note="RU declension: 'статьи 164' (ID_RE knows only 'статья')")
# 7: TR
u = pg("/g507.html", "<h1>TÜİK Haber Bülteni</h1><p>Perakende satış hacmi 2025 yılında bir önceki yıla göre yüzde 12,4 arttı. Toplam ciro 1.234,5 milyar TL olarak gerçekleşti.</p><p>İşsizlik oranı %8,6 seviyesinde gerçekleşti.</p>")
f = Fx(u); l = "[TÜİK](%s)" % u
run("g507_tr_bulletin", TR("2025 yılında perakende satış hacmi yüzde 12,4 arttı; toplam ciro 1.234,5 milyar TL oldu. İşsizlik oranı %8,6.", [["Ciro", "1.234,5 milyar TL", l], ["İşsizlik", "%8,6", l]]),
    [f("Ciro", "1.234,5", "Toplam ciro 1.234,5 milyar TL olarak gerçekleşti", key=True), f("Büyüme", "12,4", "bir önceki yıla göre yüzde 12,4 arttı"), f("İşsizlik", "8,6", "İşsizlik oranı %8,6 seviyesinde gerçekleşti")], note="TR bulletin")
# 8: tech comparison EN
u = pg("/g508.html", "<h1>PostgreSQL 17 Release Notes</h1><p>PostgreSQL 17 was released on September 26, 2024. Each major version is supported for 5 years.</p><p>The default value of max_connections is 100 connections.</p>"
       "<p>In our benchmark, bulk loading with COPY was up to 2x faster and vacuum used up to 20x less memory.</p><p>The maximum table size is 32 TB.</p>")
f = Fx(u); l = "[PostgreSQL docs](%s)" % u
run("g508_en_tech", EN("PostgreSQL 17 (released September 26, 2024) is supported for 5 years. Default max_connections is 100. Vendor benchmarks claim COPY is up to 2x faster and vacuum uses up to 20x less memory. Maximum table size: 32 TB. It supports TLS 1.3 and runs on Ubuntu 24.04.",
    [["Support window", "5 years", l], ["Max table size", "32 TB", l]]),
    [f("Support", "5 years", "Each major version is supported for 5 years", key=True, period="2024"), f("max_connections", "100", "The default value of max_connections is 100 connections", period="2024"),
     f("COPY speedup", "2x", "bulk loading with COPY was up to 2x faster", period="2024"), f("Vacuum memory", "20x", "vacuum used up to 20x less memory", period="2024"), f("Table size", "32 TB", "The maximum table size is 32 TB", period="2024")], note="tech comparison")
# 9: two-method market sizing (market type + brief)
u = pg("/g509.html", "<h1>Çay bazarı</h1><p>2025-ci ildə Azərbaycana 14 250 ton çay idxal olunub, yerli istehsal 1 120 ton, ixrac 2 310 ton olub.</p><p>Əhalinin sayı 10 224,6 min nəfərdir; adambaşına illik çay istehlakı 1,3 kiloqramdır.</p>")
f = Fx(u); l = "[DGK](%s)" % u
mk = [f("İdxal", "14 250", "Azərbaycana 14 250 ton çay idxal olunub", key=True), f("İstehsal", "1 120", "yerli istehsal 1 120 ton"), f("İxrac", "2 310", "ixrac 2 310 ton olub"),
      f("Əhali", "10 224,6", "Əhalinin sayı 10 224,6 min nəfərdir"), f("Adambaşına", "1,3", "adambaşına illik çay istehlakı 1,3 kiloqramdır"),
      {"indicator": "Görünən istehlak", "value": "13 060", "type": "estimate", "formula": "istehsal + idxal - ixrac", "calc": "1120 + 14250 - 2310", "inputs": ["1 120", "14 250", "2 310"]},
      {"indicator": "Aşağıdan-yuxarı", "value": "13 292", "type": "estimate", "formula": "əhali × adambaşına", "calc": "10224.6e3 * 1.3 / 1000", "inputs": ["10 224,6", "1,3"]}]
covm = {"type": "market", "items": dict({d: {"status": "partial", "searched": ["stat.gov.az", "customs.gov.az"], "languages": ["az", "ru"]} for d in DIMS},
        market_size={"status": "found", "methods": [{"method": "apparent_consumption", "value": "13 060"}, {"method": "bottom_up", "value": "13 292"}],
                     "reconciliation": "İki üsul arasında fərq 2%-dən azdır; gömrük datasına söykənən görünən istehlak əsas götürülür."})}
body9 = ("2025-ci ildə idxal 14 250 ton, yerli istehsal 1 120 ton, ixrac 2 310 ton olub.\n\nBazar həcmi (TƏXMİN), iki üsul:\n\n| Üsul | Həcm, ton |\n|---|---|\n| Görünən istehlak | 13 060 |\n| Əhali (10 224,6 min) × adambaşına 1,3 kq | 13 292 |")
run("g509_az_two_methods", AZ(body9, [["İdxal", "14 250 ton", l], ["Bazar həcmi (TƏXMİN)", "13 060 ton", "hesablama"]]), mk, cov=covm, note="two-method sizing, estimates in captioned table (+brief)")
d = HERE / "cases" / "g509_az_two_methods" / "reports"
(d / "g509_az_two_methods.brief.json").write_text(json.dumps({"decision": "Şirkət Azərbaycan çay bazarına girib-girməmək barədə qərar verir", "criteria": ["bazar həcmi"],
   "critical_unknowns": [{"question": "Bazar illik neçə tondur?", "section": "market_size"}]}, ensure_ascii=False), encoding="utf-8")
r = subprocess.run([sys.executable, ROOT + "/scripts/verify_report.py", str(d / "g509_az_two_methods.md"), "--delay", "0"], capture_output=True, text=True, env=dict(os.environ, VERIFY_TODAY="2026-12-01", VERIFY_RETRIES="0", VERIFY_LEGACY_MD="1"))
o = r.stdout + r.stderr; res = "PASS" if "YOXLAMA KEÇDİ" in o else "REJECT"
RESULTS[-1] = ("g509_az_two_methods", res, RESULTS[-1][2], [x.strip()[:150] for x in o.splitlines() if "✘" in x]); print("   -> with brief:", res, RESULTS[-1][3][:4])
# 10: estimates table, CAGR
u = pg("/g510.html", "<h1>Bazar</h1><p>Bazarın həcmi 2022-ci ildə 410 milyon manat, 2025-ci ildə 545 milyon manat olmuşdur. Lider şirkətin satışı 120 milyon manat təşkil edib.</p>")
f = Fx(u); l = "[Hesabat](%s)" % u
run("g510_az_est_table", AZ("Bazar 2022-ci ildəki 410 milyon manatdan 2025-ci ildə 545 milyon manata çatıb. Liderin satışı 120 milyon manatdır.\n\n### Hesablanmış göstəricilər (TƏXMİN)\n\n| Göstərici | Dəyər |\n|---|---|\n| Orta illik artım | 10,0% |\n| Liderin payı | 22,0% |",
    [["Bazar həcmi", "545 mln manat", l], ["Liderin payı (TƏXMİN)", "22,0%", "hesablama"]]),
    [f("Bazar 2025", "545", "2025-ci ildə 545 milyon manat olmuşdur", key=True, period="2025"), f("Bazar 2022", "410", "2022-ci ildə 410 milyon manat", period="2022", stale_note="CAGR üçün baza ili, yenisi 2025-dir"),
     f("Lider", "120", "Lider şirkətin satışı 120 milyon manat təşkil edib"),
     {"indicator": "CAGR", "value": "10,0", "type": "estimate", "formula": "(son/baza)^(1/3) - 1", "calc": "((545 / 410) ** (1 / 3) - 1) * 100", "inputs": ["545", "410"]},
     {"indicator": "Pay", "value": "22,0", "type": "estimate", "formula": "lider / bazar", "calc": "120 / 545 * 100", "inputs": ["120", "545"]}], note="estimates under a TƏXMİN heading, CAGR")
# 11: hard-wrapped HTML source, number wraps across source lines
u = pg("/g511.html", "<h1>Demoqrafiya</h1>\n<p>2025-ci ilin əvvəlinə ölkə əhalisinin sayı 10\n224,6 min nəfər olmuşdur. Onlardan 5\n518,2 min nəfəri şəhər əhalisidir.</p>")
f = Fx(u); l = "[DSK](%s)" % u
run("g511_src_hardwrap", AZ("Ölkə əhalisi 10 224,6 min nəfərdir.", [["Əhali", "10 224,6 min", l]]), [f("Əhali", "10 224,6", "ölkə əhalisinin sayı 10 224,6 min nəfər olmuşdur", key=True)], note="source HTML hard-wrapped inside '10\\n224,6' -> newline-in-data rule inserts CELL")
# 12: minified HTML (optional end tags removed) with a hidden <li>
u = pg("/g512.html", "<ul class=nav><li hidden>Mobil menyu<li>Əsas səhifə<li>Statistika</ul><h1>Ticarət</h1><p>2025-ci ildə pərakəndə ticarət dövriyyəsi 57,4 milyard manat təşkil etmişdir.")
f = Fx(u); l = "[DSK](%s)" % u
run("g512_src_minified_hidden", AZ("2025-ci ildə dövriyyə 57,4 mlrd manat olub.", [["Dövriyyə", "57,4 mlrd manat", l]]), [f("Dövriyyə", "57,4", "pərakəndə ticarət dövriyyəsi 57,4 milyard manat təşkil etmişdir", key=True)], note="unclosed <li hidden> (legal HTML): hidden stack never pops, rest of page invisible")
# 13: price page, decimals in a nested span
u = pg("/g513.html", "<h1>Qəhvə dənələri 1 kq</h1><div class=price>Qiymət: <span class=int>38</span><span class=frac>,50</span> manat</div><p>Stokda 240 ədəd var.</p>")
f = Fx(u); l = "[Mağaza](%s)" % u
run("g513_src_price_spans", AZ("Rəqibin qiyməti 38,50 manatdır.", [["Qiymət", "38,50 manat", l]]), [f("Qiymət", "38,50", "Qiymət: 38,50 manat", key=True)], note="price '38<span>,50</span>': inline tag now emits CELL inside the number")
# 14: numbered list with 11 items and indented continuation lines
items = "\n".join("%d. Tövsiyə nömrə %s: şəbəkəni genişləndirmək.\n   Əsas: dövriyyə artır." % (i, "abcdefghijk"[i - 1]) for i in range(1, 12))
u = pg("/g514.html", "<p>2025-ci ildə pərakəndə ticarət dövriyyəsi 57,4 milyard manat təşkil etmişdir.</p>")
f = Fx(u); l = "[DSK](%s)" % u
run("g514_list_continuation", AZ("2025-ci ildə dövriyyə 57,4 mlrd manat olub.\n\n" + items, [["Dövriyyə", "57,4 mlrd manat", l]]), [f("Dövriyyə", "57,4", "pərakəndə ticarət dövriyyəsi 57,4 milyard manat", key=True)], note="ordered list >9 items with continuation lines: '10.' no longer a list number")
# 15: EN yearbook table with footnote <sup>, &minus;, <br>
u = pg("/g515.html", "<h1>Statistical Yearbook</h1><table><tr><th>Indicator</th><th>2024</th><th>2025</th></tr><tr><th>Population,<br>thousand persons</th><td>10 180.8<sup>1</sup></td><td>10 224.6<sup>2</sup></td></tr>"
       "<tr><th>Trade balance, million USD</th><td>7 811.2</td><td>&minus;1 204.6</td></tr><tr><th>Hospitals</th><td>912</td><td>934</td></tr></table><p><sup>1</sup> Revised. <sup>2</sup> Preliminary.</p>")
f = Fx(u); l = "[SSC](%s)" % u
run("g515_en_yearbook", EN("Population reached 10 224.6 thousand in 2025 (10 180.8 thousand in 2024). The trade balance turned negative: −1 204.6 million USD. There were 934 hospitals.",
    [["Population", "10 224.6 thousand", l], ["Trade balance", "−1 204.6 million USD", l]]),
    [f("Population 2025", "10 224.6", "thousand persons 10 180.8 1 10 224.6", key=True), f("Population 2024", "10 180.8", "thousand persons 10 180.8", period="2024"),
     f("Trade balance", "−1 204.6", "Trade balance, million USD 7 811.2 −1 204.6"), f("Hospitals", "934", "Hospitals 912 934")], note="EN yearbook, footnote sups, &minus;")
# 16: RU market
u = pg("/g516.html", "<h1>Рынок кофе</h1><p>Объем рынка в 2025 году составил 145,3 млрд рублей. Число кофеен выросло с 8 400 в 2024 году до 9 150. Импорт составил 263 тыс. тонн.</p>")
f = Fx(u); l = "[Росстат](%s)" % u
run("g516_ru_market", RU("Объем рынка кофе в 2025 году составил 145,3 млрд рублей. Число кофеен выросло до 9 150 (годом ранее 8 400). Импорт: 263 тыс. тонн.", [["Объем рынка", "145,3 млрд рублей", l], ["Кофейни", "9 150", l]]),
    [f("Объем", "145,3", "Объем рынка в 2025 году составил 145,3 млрд рублей", key=True), f("Кофейни 2025", "9 150", "Число кофеен выросло с 8 400 в 2024 году до 9 150"),
     f("Кофейни 2024", "8 400", "Число кофеен выросло с 8 400 в 2024 году до 9 150", period="2024"), f("Импорт", "263", "Импорт составил 263 тыс. тонн")], note="RU market")
# 17: report with entities / comparison signs / academic style
u = pg("/g517.html", "<h1>Study</h1><p>The trial enrolled 1 204 patients. The effect was significant (p &lt; 0.05). R&amp;D spending was 3.4% of revenue.</p>")
f = Fx(u); l = "[Journal](%s)" % u
run("g517_en_entities", EN("The trial enrolled 1 204 patients; the effect was significant (p < 0.05). R&D spending was 3.4% of revenue; AT&T and S&P 500 peers spend less. Smaller peers were excluded <!-- reviewer note -->.",
    [["Sample", "1 204 patients", l], ["R&D share", "3.4%", l]]),
    [f("Sample", "1 204", "The trial enrolled 1 204 patients", key=True), f("p-value", "0.05", "The effect was significant (p < 0.05)"), f("R&D", "3.4", "R&D spending was 3.4% of revenue")], note="entities, '<', '&' in report")
# perf: Excel-style HTML export with a wide empty grid (60 000 empty cells) before the data
u = pg("/q501.html", "<table>" + ("<tr>" + "<td></td>" * 100 + "</tr>") * 600 + "</table><p>2025-ci ildə pərakəndə ticarət dövriyyəsi 57,4 milyard manat təşkil etmişdir.</p>")
f = Fx(u); l = "[DSK](%s)" % u
run("q501_empty_cell_grid", AZ("2025-ci ildə dövriyyə 57,4 mlrd manat olub.", [["Dövriyyə", "57,4 mlrd manat", l]]), [f("Dövriyyə", "57,4", "pərakəndə ticarət dövriyyəsi 57,4 milyard manat", key=True)], note="60k empty <td>: '[\\s CELL]+:' in quote_in_text is quadratic")
json.dump(RESULTS, open(HERE / "r5fr_results.json", "w"), ensure_ascii=False, indent=1)
