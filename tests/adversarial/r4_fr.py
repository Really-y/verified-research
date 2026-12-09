import sys, os, json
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
def Fx(u):
    return lambda ind, v, q, **kw: fact(ind, v, u, q, **dict({"key": None}, **kw))
# ---------- 1-4: AZ yearbook
Y = page("/yearbook.html", html("<h1>Azərbaycanın statistik göstəriciləri</h1><table><tr><th>Göstərici</th><th>2023</th><th>2024</th><th>2025</th></tr>"
 "<tr><td>Əhalinin sayı, min nəfər</td><td>10 127,1</td><td>10 180,8</td><td>10 224,6</td></tr>"
 "<tr><td>Pərakəndə ticarət dövriyyəsi, milyon manat</td><td>51 906,3</td><td>54 201,7</td><td>57 412,5</td></tr>"
 "<tr><td>Əvvəlki ilə nisbətən, faizlə</td><td>103,1</td><td>103,7</td><td>104,2</td></tr>"
 "<tr><td>Orta aylıq nominal əməkhaqqı, manat</td><td>933,4</td><td>1 005,6</td><td>1 089,3</td></tr>"
 "<tr><td>Xəstəxanaların sayı</td><td>850</td><td>912</td><td>934</td></tr>"
 "<tr><td>Ticarət müəssisələrinin sayı</td><td>41 205</td><td>42 118</td><td>43 560</td></tr>"
 "<tr><td>İstehlak qiymətləri indeksi, əvvəlki ilə nisbətən faizlə</td><td>108,8</td><td>102,2</td><td>105,4</td></tr>"
 "<tr><td>Xarici ticarət saldosu, milyon ABŞ dolları</td><td>16 600,4</td><td>7 811,2</td><td>-1 204,6</td></tr></table>"
 "<p>Qeyd: 2025-ci il üzrə məlumatlar ilkindir. İşsizlik səviyyəsi 5,3 faiz təşkil etmişdir. 15 yaş və yuxarı əhalinin 68,2 faizi iqtisadi fəaldır.</p>"))
UY = A + Y; LY = "[DSK](%s)" % UY; f = Fx(UY)
run("g01_yearbook_basic", AZ("2025-ci ildə pərakəndə ticarət dövriyyəsi 57 412,5 milyon manat olub (2024-cü ildə 54 201,7 milyon manat). Orta aylıq əməkhaqqı 1 089,3 manata çatıb. Məlumatlar ilkindir.",
   [["Dövriyyə, 2025", "57 412,5 mln manat", LY], ["Əməkhaqqı", "1 089,3 manat", LY]]),
   [f("Dövriyyə 2025", "57 412,5", "Pərakəndə ticarət dövriyyəsi, milyon manat 51 906,3 54 201,7 57 412,5", key=True),
    f("Dövriyyə 2024", "54 201,7", "Pərakəndə ticarət dövriyyəsi, milyon manat 51 906,3 54 201,7", period="2024"),
    f("Əməkhaqqı", "1 089,3", "Orta aylıq nominal əməkhaqqı, manat 933,4 1 005,6 1 089,3")], note="AZ yearbook rows, decimals")
run("g02_yearbook_int_cells", AZ("2025-ci ildə ölkədə 934 xəstəxana fəaliyyət göstərib; bir il əvvəl 912 idi. Ticarət müəssisələrinin sayı 43 560-a çatıb.",
   [["Xəstəxanalar", "934", LY], ["Ticarət müəssisələri", "43 560", LY]]),
   [f("Xəstəxana 2025", "934", "Xəstəxanaların sayı 850 912 934", key=True), f("Xəstəxana 2024", "912", "Xəstəxanaların sayı 850 912", period="2024"),
    f("Müəssisə", "43 560", "Ticarət müəssisələrinin sayı 41 205 42 118 43 560")], note="table row with adjacent 3-digit integer cells")
run("g03_yearbook_est", AZ("2025-ci ildə dövriyyə 57 412,5 milyon manat, əhali 10 224,6 min nəfər olub. Adambaşına dövriyyə TƏXMİN 5 615 manat. Real artım TƏXMİN 4,2% (indeks 104,2).",
   [["Dövriyyə", "57 412,5 mln manat", LY], ["Adambaşına dövriyyə (TƏXMİN)", "5 615 manat", "hesablama"]]),
   [f("Dövriyyə", "57 412,5", "Pərakəndə ticarət dövriyyəsi, milyon manat 51 906,3 54 201,7 57 412,5", key=True),
    f("Əhali", "10 224,6", "Əhalinin sayı, min nəfər 10 127,1 10 180,8 10 224,6"), f("İndeks", "104,2", "Əvvəlki ilə nisbətən, faizlə 103,1 103,7 104,2"),
    {"indicator": "Adambaşına", "value": "5 615", "type": "estimate", "formula": "dövriyyə / əhali", "calc": "57412.5e6 / 10224.6e3", "inputs": ["57 412,5", "10 224,6"]},
    {"indicator": "Real artım", "value": "4,2", "type": "estimate", "formula": "indeks - 100", "calc": "104.2 - 100", "inputs": ["104,2"]}], note="per-capita + index-100 estimates")
run("g04_yearbook_neg", AZ("Xarici ticarət saldosu 2025-ci ildə mənfi olub: -1 204,6 milyon ABŞ dolları (2024-cü ildə 7 811,2 milyon). İşsizlik səviyyəsi 5,3 faizdir; 15 yaş və yuxarı əhalinin 68,2 faizi iqtisadi fəaldır. İnflyasiya TƏXMİN 5,4% (indeks 105,4).",
   [["Saldo", "-1 204,6 mln USD", LY], ["İşsizlik", "5,3%", LY]]),
   [f("Saldo 2025", "-1 204,6", "Xarici ticarət saldosu, milyon ABŞ dolları 16 600,4 7 811,2 -1 204,6", key=True),
    f("Saldo 2024", "7 811,2", "Xarici ticarət saldosu, milyon ABŞ dolları 16 600,4 7 811,2", period="2024"),
    f("İşsizlik", "5,3", "İşsizlik səviyyəsi 5,3 faiz təşkil etmişdir"), f("Fəallıq", "68,2", "15 yaş və yuxarı əhalinin 68,2 faizi iqtisadi fəaldır"),
    f("İQİ", "105,4", "İstehlak qiymətləri indeksi, əvvəlki ilə nisbətən faizlə 108,8 102,2 105,4"),
    {"indicator": "İnflyasiya", "value": "5,4", "type": "estimate", "formula": "İQİ - 100", "calc": "105.4 - 100", "inputs": ["105,4"]}], note="negative value, age threshold '15 yaş'")
# ---------- 5-6: legal AZ
LG = page("/law.html", html("<h1>Azərbaycan Respublikasının Vergi Məcəlləsi</h1><p>Maddə 159. ƏDV-nin dərəcəsi</p><p>159.1. ƏDV-nin dərəcəsi hər vergi tutulan əməliyyatın dəyərinin 18 faizidir.</p>"
 "<p>Maddə 155. Qeydiyyat haqqında ərizənin verilməsinə dair tələb</p><p>155.1. Ardıcıl 12 aylıq dövrün istənilən ayında vergi tutulan əməliyyatlarının həcmi 200.000 manatdan artıq olan şəxs 10 gün ərzində ƏDV-nin məqsədləri üçün qeydiyyata dair ərizə verməyə borcludur.</p>"
 "<p>Maddə 58.1. Vergi bəyannaməsini müəyyən edilən müddətdə təqdim etməməyə görə vergi ödəyicisinə 40 manat məbləğində maliyyə sanksiyası tətbiq edilir.</p>"
 "<p>Bu Qanun 2026-cı il yanvarın 1-dən qüvvəyə minir. Sonuncu dəyişiklik: 5 dekabr 2025-ci il tarixli 1234-VIIQD nömrəli Qanun.</p>"))
UL = A + LG; LL = "[Vergi Məcəlləsi](%s)" % UL; f = Fx(UL)
legal = [f("ƏDV dərəcəsi", "18", "ƏDV-nin dərəcəsi hər vergi tutulan əməliyyatın dəyərinin 18 faizidir", key=True),
    f("Qeydiyyat həddi", "200.000", "həcmi 200.000 manatdan artıq olan şəxs 10 gün ərzində", key=True),
    f("Müddət", "10 gün", "200.000 manatdan artıq olan şəxs 10 gün ərzində ƏDV-nin məqsədləri üçün qeydiyyata dair ərizə verməyə borcludur"),
    f("Sanksiya", "40", "vergi ödəyicisinə 40 manat məbləğində maliyyə sanksiyası tətbiq edilir")]
run("g05_legal", AZ("Vergi Məcəlləsinin 159.1-ci maddəsinə görə ƏDV dərəcəsi 18 faizdir. 155.1-ci maddəyə əsasən ardıcıl 12 aylıq dövrdə dövriyyəsi 200.000 manatı keçən şəxs 10 gün ərzində qeydiyyat üçün ərizə verməlidir. Bəyannaməni gecikdirməyə görə sanksiya 40 manatdır (maddə 58.1).",
   [["ƏDV dərəcəsi", "18%", LL], ["Qeydiyyat həddi", "200.000 manat", LL]]), legal, note="legal: articles, threshold, deadline")
run("g06_legal_locale", AZ("ƏDV dərəcəsi 18 faizdir (Maddə 159.1). Qeydiyyat həddi 200 000 manatdır; ərizə 10 gün ərzində verilir. Qanun 2026-cı il yanvarın 1-dən qüvvədədir; sonuncu dəyişiklik 5 dekabr 2025-ci il tarixli 1234-VIIQD nömrəli Qanunla edilib.",
   [["ƏDV dərəcəsi", "18%", LL], ["Qeydiyyat həddi", "200 000 manat", LL]]), legal + [f("Dəyişiklik", "1234-VIIQD", "5 dekabr 2025-ci il tarixli 1234-VIIQD nömrəli Qanun")], note="source '200.000' written '200 000'; law number")
# ---------- 7-9: EN company financials
FN = page("/annual.html", html("<h1>Acme Corp Annual Report FY2025</h1><p>Revenue for fiscal 2025 was $4,812.6 million, an increase of 8.4% from $4,439.7 million in fiscal 2024.</p>"
 "<p>Operating income was $612.3 million. Net loss attributable to shareholders was $(48.2) million, compared with net income of $131.5 million in the prior year.</p>"
 "<p>Diluted loss per share was $(0.37). The company had 12,480 employees as of December 31, 2025 and operated 318 stores in 14 countries.</p>"
 "<p>Gross margin was 41.2%, up 120 basis points. Capital expenditures totaled $205 million. The Board declared a quarterly dividend of $0.25 per share.</p>"))
UF = A + FN; LF = "[Acme AR](%s)" % UF; f = Fx(UF); t3 = dict(source_tier=3, tier_reason="şirkətin öz illik hesabatı, ilkin mənbə")
fin = [f("Revenue FY2025", "4,812.6", "Revenue for fiscal 2025 was $4,812.6 million, an increase of 8.4% from $4,439.7 million in fiscal 2024", key=True, source_tier=1, tier_reason="audited annual report of the issuer"),
    f("Revenue growth", "8.4", "an increase of 8.4% from $4,439.7 million", **t3), f("Revenue FY2024", "4,439.7", "from $4,439.7 million in fiscal 2024", period="2024", **t3),
    f("Operating income", "612.3", "Operating income was $612.3 million", **t3), f("Net loss", "-48.2", "Net loss attributable to shareholders was $(48.2) million", **t3),
    f("Employees", "12,480", "The company had 12,480 employees as of December 31, 2025", **t3), f("Stores", "318", "operated 318 stores in 14 countries", **t3),
    f("Countries", "14", "operated 318 stores in 14 countries", **t3), f("Gross margin", "41.2", "Gross margin was 41.2%, up 120 basis points", **t3),
    f("EPS", "-0.37", "Diluted loss per share was $(0.37)", **t3), f("Dividend", "0.25", "quarterly dividend of $0.25 per share", **t3)]
run("g07_fin_en", EN("Acme's FY2025 revenue was $4,812.6 million, up 8.4% from $4,439.7 million in FY2024. Operating income was $612.3 million, but the company posted a net loss of $48.2 million (diluted loss per share $0.37). It had 12,480 employees and 318 stores in 14 countries as of December 31, 2025. Gross margin was 41.2%.",
   [["Revenue FY2025", "$4,812.6 million", LF], ["Net loss", "$(48.2) million", LF]]), fin, note="EN financials, accounting negatives")
run("g08_fin_en_derived", EN("Acme's revenue reached $4.81 billion in FY2025 (ESTIMATE, rounded from $4,812.6 million). Operating margin was 12.7% (ESTIMATE). Revenue per employee was about $385,600 (ESTIMATE); the company had 12,480 employees. Operating income was $612.3 million.",
   [["Revenue FY2025", "$4,812.6 million", LF], ["Operating margin (ESTIMATE)", "12.7%", "calc"]]),
   fin + [{"indicator": "Rev bn", "value": "4.81", "type": "estimate", "formula": "million to billion", "calc": "4812.6 / 1000", "inputs": ["4,812.6"]},
          {"indicator": "Op margin", "value": "12.7", "type": "estimate", "formula": "operating income / revenue", "calc": "612.3 / 4812.6 * 100", "inputs": ["612.3", "4,812.6"]},
          {"indicator": "Rev/employee", "value": "385,600", "type": "estimate", "formula": "revenue / employees", "calc": "4812.6e6 / 12480", "inputs": ["4,812.6", "12,480"]}], note="EN derived ratios, rounding to billion")
run("g09_fin_az_from_en", AZ("Acme şirkətinin 2025 maliyyə ilində gəliri 4 812,6 milyon dollar olub, bu, əvvəlki ildən 8,4% çoxdur. Şirkətin 12 480 işçisi və 14 ölkədə 318 mağazası var. Rüblük dividend səhm başına 0,25 dollardır; kapital xərcləri 205 milyon dollar təşkil edib.",
   [["Gəlir", "4 812,6 mln dollar", LF], ["İşçi sayı", "12 480", LF]]), fin + [f("Capex", "205", "Capital expenditures totaled $205 million", **t3)], note="AZ report from EN source: locale conversion 4,812.6 -> 4 812,6")
# ---------- 10-11: tech comparison
TC = page("/tech.html", html("<h1>Database comparison</h1><p>PostgreSQL 17 was released on September 26, 2024. PostgreSQL 17.2 is the current minor release. Each major version is supported for 5 years.</p>"
 "<p>MySQL 8.4 LTS was released in April 2024 and receives premier support until April 2029. MySQL uses the GPLv2 license.</p>"
 "<p>In the TPC-C benchmark on a 16 vCPU, 64 GB RAM instance, PostgreSQL 17 reached 12,450 tpmC and MySQL 8.4 reached 10,980 tpmC. The p95 latency was 14.2 ms and 18.7 ms respectively.</p>"
 "<p>Default port is 5432 for PostgreSQL and 3306 for MySQL. Maximum table size in PostgreSQL is 32 TB.</p>"))
UT = A + TC; LT = "[Benchmark](%s)" % UT; f = Fx(UT); t4 = dict(source_tier=4, tier_reason=None)
tech = [f("PostgreSQL versiya", "PostgreSQL 17.2", "PostgreSQL 17.2 is the current minor release", key=True, source_tier=1, tier_reason="layihənin rəsmi buraxılış səhifəsi, ilkin mənbə"),
    f("PG release", "September 26, 2024", "PostgreSQL 17 was released on September 26, 2024", period="2024", **t4), f("Support", "5 years", "Each major version is supported for 5 years", **t4),
    f("MySQL versiya", "MySQL 8.4 LTS", "MySQL 8.4 LTS was released in April 2024", period="2024", **t4), f("MySQL support", "April 2029", "premier support until April 2029", **t4),
    f("PG tpmC", "12,450", "PostgreSQL 17 reached 12,450 tpmC", **t4), f("MySQL tpmC", "10,980", "MySQL 8.4 reached 10,980 tpmC", **t4),
    f("vCPU", "16", "on a 16 vCPU, 64 GB RAM instance", **t4), f("RAM", "64", "on a 16 vCPU, 64 GB RAM instance", **t4),
    f("p95 PG", "14.2", "The p95 latency was 14.2 ms and 18.7 ms respectively", **t4), f("p95 MySQL", "18.7", "The p95 latency was 14.2 ms and 18.7 ms respectively", **t4),
    f("PG port", "5432", "Default port is 5432 for PostgreSQL and 3306 for MySQL", **t4), f("MySQL port", "3306", "Default port is 5432 for PostgreSQL and 3306 for MySQL", **t4),
    f("Max table", "32 TB", "Maximum table size in PostgreSQL is 32 TB", **t4)]
run("g10_tech_en", EN("PostgreSQL 17.2 is the current release (PostgreSQL 17 shipped on September 26, 2024); MySQL 8.4 LTS is supported until April 2029. On a 16 vCPU / 64 GB RAM instance PostgreSQL 17 reached 12,450 tpmC versus 10,980 tpmC for MySQL 8.4; p95 latency was 14.2 ms vs 18.7 ms. PostgreSQL listens on port 5432, MySQL on 3306. MySQL is licensed under GPLv2.",
   [["PostgreSQL version", "17.2", LT], ["tpmC (PostgreSQL)", "12,450", LT]]), tech, note="EN tech comparison")
run("g11_tech_az", AZ("PostgreSQL 17.2 cari buraxılışdır; hər əsas versiya 5 il dəstəklənir. MySQL 8.4 LTS-in dəstəyi 2029-cu ilin aprelinədək davam edir. 16 vCPU və 64 GB RAM-lı serverdə PostgreSQL 17 12 450 tpmC, MySQL 8.4 isə 10 980 tpmC göstərib; fərq TƏXMİN 13,4%. p95 gecikmə 14,2 ms və 18,7 ms olub. Cədvəlin maksimum ölçüsü 32 TB-dır.",
   [["PostgreSQL versiyası", "17.2", LT], ["Fərq (TƏXMİN)", "13,4%", "hesablama"]]),
   tech + [{"indicator": "Fərq", "value": "13,4", "type": "estimate", "formula": "(PG / MySQL - 1) × 100", "calc": "(12450 / 10980 - 1) * 100", "inputs": ["12,450", "10,980"]}], note="AZ tech report, locale conversions, % diff estimate")
# ---------- 12: RU
RS = page("/rosstat.html", html("<h1>Росстат</h1><p>Оборот розничной торговли в 2025 году составил 55 581,3 млрд рублей, или 102,5% к предыдущему году.</p>"
 "<p>Численность населения на 1 января 2026 года составила 146,0 млн человек. Уровень безработицы – 2,3%. Индекс потребительских цен: 106,8%.</p>"))
UR = A + RS; LR = "[Росстат](%s)" % UR; f = Fx(UR)
run("g12_ru", RU("В 2025 году оборот розничной торговли составил 55 581,3 млрд рублей (102,5% к предыдущему году). Численность населения на 1 января 2026 года – 146,0 млн человек, уровень безработицы – 2,3%. Оборот на душу населения – ОЦЕНКА 380,7 тыс. рублей.",
   [["Оборот розничной торговли", "55 581,3 млрд руб.", LR], ["На душу населения (ОЦЕНКА)", "380,7 тыс. руб.", "расчёт"]]),
   [f("Оборот", "55 581,3", "Оборот розничной торговли в 2025 году составил 55 581,3 млрд рублей, или 102,5% к предыдущему году", key=True),
    f("Индекс", "102,5", "или 102,5% к предыдущему году"), f("Население", "146,0", "Численность населения на 1 января 2026 года составила 146,0 млн человек", period="2026"),
    f("Безработица", "2,3", "Уровень безработицы – 2,3%"),
    {"indicator": "На душу", "value": "380,7", "type": "estimate", "formula": "оборот / население", "calc": "55581.3e9 / 146.0e6 / 1000", "inputs": ["55 581,3", "146,0"]}], note="Russian report; 'X – 2,3%' dash separator")
# ---------- 13: TR
TK = page("/tuik.html", html("<h1>TÜİK</h1><p>Perakende satış hacmi 2025 yılında bir önceki yıla göre %12,4 arttı. İşsizlik oranı %8,6 seviyesinde gerçekleşti.</p>"
 "<p>Türkiye nüfusu 31 Aralık 2025 tarihi itibarıyla 85 664 944 kişi oldu. Yıllık tüketici enflasyonu %30,9 olarak açıklandı. Asgari ücret 2026 yılı için net 28.075,50 TL olarak belirlendi.</p>"))
UK = A + TK; LK = "[TÜİK](%s)" % UK; f = Fx(UK); tk1 = dict(source_tier=1, tier_reason="Türkiye İstatistik Kurumu, resmi istatistik kurumu")
run("g13_tr", TR("Perakende satış hacmi 2025 yılında %12,4 arttı; işsizlik oranı %8,6. Türkiye nüfusu 31 Aralık 2025 itibarıyla 85 664 944 kişidir. Yıllık enflasyon %30,9 oldu; 2026 için net asgari ücret 28.075,50 TL.",
   [["Perakende satış artışı", "%12,4", LK], ["Nüfus", "85 664 944", LK]]),
   [f("Perakende", "12,4", "Perakende satış hacmi 2025 yılında bir önceki yıla göre %12,4 arttı", key=True, **tk1), f("İşsizlik", "8,6", "İşsizlik oranı %8,6 seviyesinde gerçekleşti", **tk1),
    f("Nüfus", "85 664 944", "Türkiye nüfusu 31 Aralık 2025 tarihi itibarıyla 85 664 944 kişi oldu", **tk1), f("Enflasyon", "30,9", "Yıllık tüketici enflasyonu %30,9 olarak açıklandı", **tk1),
    f("Asgari ücret", "28.075,50", "Asgari ücret 2026 yılı için net 28.075,50 TL olarak belirlendi", period="2026", **tk1)], note="Turkish report, %N prefix, 28.075,50")
# ---------- 14: market sizing two methods + brief
MK = page("/market.html", html("<h1>Qəhvə bazarı</h1><p>2025-ci ildə Azərbaycana 6 420 ton qəhvə idxal olunub, idxalın dəyəri 48,3 milyon ABŞ dolları təşkil edib. Yerli istehsal yoxdur, təkrar ixrac 310 ton olub.</p>"
 "<p>Əhalinin sayı 10 224,6 min nəfərdir. Sorğuya görə adambaşına illik qəhvə istehlakı 0,62 kiloqramdır.</p><p>Pərakəndə satışda qəhvənin orta qiyməti kiloqram üçün 38,5 manat olub.</p>"))
UM = A + MK; LM = "[DSK](%s)" % UM; f = Fx(UM)
mk = [f("İdxal", "6 420", "Azərbaycana 6 420 ton qəhvə idxal olunub", key=True), f("İdxal dəyəri", "48,3", "idxalın dəyəri 48,3 milyon ABŞ dolları təşkil edib"),
      f("Təkrar ixrac", "310", "təkrar ixrac 310 ton olub"), f("Əhali", "10 224,6", "Əhalinin sayı 10 224,6 min nəfərdir"),
      f("Adambaşına", "0,62", "adambaşına illik qəhvə istehlakı 0,62 kiloqramdır"), f("Qiymət", "38,5", "qəhvənin orta qiyməti kiloqram üçün 38,5 manat olub"),
      {"indicator": "Görünən istehlak", "value": "6 110", "type": "estimate", "formula": "idxal - təkrar ixrac", "calc": "6420 - 310", "inputs": ["6 420", "310"]},
      {"indicator": "Aşağıdan-yuxarı", "value": "6 339", "type": "estimate", "formula": "əhali × adambaşına istehlak", "calc": "10224.6e3 * 0.62 / 1000", "inputs": ["10 224,6", "0,62"]},
      {"indicator": "Bazar dəyəri", "value": "235,2", "type": "estimate", "formula": "görünən istehlak × qiymət", "calc": "6110 * 1000 * 38.5 / 1e6", "inputs": ["6 110", "38,5"]}]
covm = {"type": "market", "items": dict({d: {"status": "partial", "searched": ["stat.gov.az", "customs.gov.az"], "languages": ["az", "ru"]} for d in DIMS},
        market_size={"status": "found", "methods": [{"method": "apparent_consumption", "value": "6 110"}, {"method": "bottom_up", "value": "6 339"}],
                     "reconciliation": "İki üsul arasında fərq 4%-dən azdır; görünən istehlaka daha çox etibar edilir, çünki gömrük datasına söykənir."})}
mbody = ("2025-ci ildə Azərbaycana 6 420 ton qəhvə idxal olunub (48,3 milyon ABŞ dolları), təkrar ixrac 310 ton olub. Bazar həcmi iki üsulla qiymətləndirilib: görünən istehlak TƏXMİN 6 110 ton; "
         "əhali (10 224,6 min nəfər) və adambaşına 0,62 kq istehlak üzrə TƏXMİN 6 339 ton. Orta pərakəndə qiymət kiloqram üçün 38,5 manatdır, bazarın dəyəri TƏXMİN 235,2 milyon manat.")
mrows = [["İdxal", "6 420 ton", LM], ["Bazar həcmi (TƏXMİN, görünən istehlak)", "6 110 ton", "hesablama"], ["Bazar həcmi (TƏXMİN, aşağıdan-yuxarı)", "6 339 ton", "hesablama"]]
run("g14_market_two_methods", AZ(mbody, mrows), mk, cov=covm, note="market sizing, 2 methods (brief added below)")
d = HERE / "cases" / "g14_market_two_methods" / "reports"
(d / "g14_market_two_methods.brief.json").write_text(json.dumps({"decision": "Şirkət Azərbaycan qəhvə bazarına girib-girməmək barədə qərar verir", "criteria": ["bazar həcmi", "qiymət səviyyəsi"],
   "critical_unknowns": [{"question": "Bazar illik neçə tondur?", "section": "market_size"}, {"question": "Rəqiblər kimdir?", "section": "competitors", "primary_research": {"method": "sahə yoxlaması", "sample": "Bakıda 30 mağaza"}}]}, ensure_ascii=False), encoding="utf-8")
import subprocess
r = subprocess.run([sys.executable, ROOT + "/scripts/verify_report.py", str(d / "g14_market_two_methods.md"), "--delay", "0"], capture_output=True, text=True, env=dict(os.environ, VERIFY_TODAY="2026-12-01", VERIFY_RETRIES="0", VERIFY_LEGACY_MD="1"))
o = r.stdout + r.stderr; res = "PASS" if "YOXLAMA KEÇDİ" in o else "REJECT"
RESULTS[-1] = ("g14_market_two_methods", res, RESULTS[-1][2], [l.strip()[:150] for l in o.splitlines() if "✘" in l]); print("   -> with brief:", res, RESULTS[-1][3][:4])
# ---------- 15-18: more prose styles
run("g15_az_prose_refs", AZ("Cədvəl 2-də göstərildiyi kimi, 2025-ci ildə dövriyyə 57 412,5 milyon manat olub. Son 15 ildə ilk dəfə xarici ticarət saldosu mənfi olub. Bölmə 3.2-də təfərrüatlar verilir; 1-ci rübün məlumatları ayrıca dərc olunub.",
   [["Dövriyyə", "57 412,5 mln manat", LY]]), [fact("Dövriyyə 2025", "57 412,5", UY, "Pərakəndə ticarət dövriyyəsi, milyon manat 51 906,3 54 201,7 57 412,5")], note="prose with 'Cədvəl 2', 'Son 15 ildə', 'Bölmə 3.2'")
run("g16_en_quarters", EN("Acme's FY2025 revenue was $4,812.6 million. Management expects margin recovery in 2H26 after a weak 1Q25; see Table 3 and Note 14 of the annual report. The stock is a member of the S&P 500.",
   [["Revenue FY2025", "$4,812.6 million", LF]]), [fin[0]], note="EN finance jargon: 2H26, 1Q25, Table 3, Note 14")
run("g17_tech_names", EN("PostgreSQL 17.2 is the current release. It supports OAuth 2.0 from this version, SHA-256 password hashing and runs on ARM64; Node.js 22 and H.264 are out of scope. The comparison ran on a 16 vCPU instance.",
   [["PostgreSQL version", "17.2", LT]]), [tech[0], tech[7]], note="tech names: OAuth 2.0, Node.js 22, H.264, SHA-256")
run("g18_az_ranges_ages", AZ("2023–2025-ci illərdə dövriyyə artıb və 2025-ci ildə 57 412,5 milyon manata çatıb. 15–64 yaş qrupu əsas alıcıdır. Hesabat 2025-ci ilin yanvar–dekabr aylarını əhatə edir; 9 ayın yekunu ayrıca verilib. Tel.: +994 12 538 61 21.",
   [["Dövriyyə", "57 412,5 mln manat", LY]]), [fact("Dövriyyə 2025", "57 412,5", UY, "Pərakəndə ticarət dövriyyəsi, milyon manat 51 906,3 54 201,7 57 412,5")], note="age band 15–64, phone number")
json.dump(RESULTS, open(HERE / "r4fr_results.json", "w"), ensure_ascii=False, indent=1)
