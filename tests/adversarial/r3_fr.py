import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
S1 = "2025-ci ildə pərakəndə ticarət dövriyyəsi 57,4 milyard manat təşkil etmişdir."
P = page("/stat.html", html("<p>%s</p><table><tr><th>Göstərici</th><th>2024</th><th>2025</th></tr><tr><td>Pərakəndə dövriyyə</td><td>54,2</td><td>57,4</td></tr></table>"
 "<p>İnflyasiya - 5,4%%. Рост - 12,5%%.</p><p>Dövriyyə illər üzrə: 2023 – 51,9; 2024 – 54,2 milyard manat.</p>"
 "<p>Şirkət 12 may 2011-ci ildə yaradılıb. Qeydiyyat tarixi: 2011-05-12.</p>"
 "<p>In fiscal year 2023–24 exports reached 81,3 billion. The company has 12,345 employees. Rate: 45,2 per 100 000 population.</p>"
 "<p>Onlayn satışın payı 12,5 faiz olub. Əhali 10 180,8 min nəfər. Artım: −3,1%%. Sənaye istehsalı indeksi (2015=100) 134,2 olub.</p>"
 "<p>Maddə 219.1. ƏDV-nin dərəcəsi 18 faizdir. Розничный товарооборот в 2025 г. составил 57,4 млрд манатов, рост на 3,2 %%.</p>"
 "<p>2025 yılında perakende ciro 57,4 milyar manat oldu, büyüme %%3,2.</p>" % S1))
U = A + P; link = "[DSK](%s)" % U
good = fact("Dövriyyə", "57,4", U, S1)
base = "2025-ci ildə dövriyyə 57,4 mlrd manat olub. "
row = [["Dövriyyə", "57,4 mlrd manat", link]]
def T(name, extra, findings=None, rows=None, note="", **kw):
    run(name, md(base + extra, rows or row, **kw), findings or [good], note=note)
def F(ind, v, q, **kw): return fact(ind, v, U, q, key=None, **kw)
T("r00_control", "")
run("r01_table_row", md(base, row), [fact("Dövriyyə", "57,4", U, "Pərakəndə dövriyyə 54,2 57,4")], note="quote = table row with name + two numeric cells (SKILL allows)")
T("r02_dash_separator", "İnflyasiya 5,4% olub.", [good, F("İnflyasiya", "5,4", "İnflyasiya - 5,4%")], note="'X - 5,4%' hyphen as separator, positive value")
T("r03_year_dash_value", "2024-cü ildə dövriyyə 54,2 mlrd olub.", [good, F("Dövriyyə 2024", "54,2", "2024 – 54,2 milyard manat", period="2024")], note="'2024 – 54,2' time-series line")
T("r04_founding_year", "Şirkət 2011-ci ildə yaradılıb.", [good, F("Yaranma ili", "2011", "Şirkət 12 may 2011-ci ildə yaradılıb", period="2011", stale_note="dəyişməz fakt")], note="year taken from a full date")
T("r05_fiscal_endash", "2023–24 maliyyə ilində ixrac 81,3 mlrd olub.", [good, F("İxrac", "81,3", "In fiscal year 2023–24 exports reached 81,3 billion", period="2023/24", stale_note="son")], note="fiscal year '2023–24'")
T("r06_locale_thousands", "Şirkətdə 12 345 işçi çalışır.", [good, F("İşçi", "12,345", "The company has 12,345 employees")], note="EN '12,345' written AZ-style '12 345'")
T("r07_per_100000", "Hər 100 000 nəfərə 45,2 hal düşür.", [good, F("Rate", "45,2", "Rate: 45,2 per 100 000 population")], note="denominator 100 000 from the quote")
T("r08_numeric_date", "Hesabat 15.11.2026 tarixinə olan vəziyyəti əks etdirir; qayda 01.01.2025-ci ildən qüvvədədir.", note="dd.mm.yyyy dates in prose")
T("r09_az_date", "Qərar 2025-ci il martın 15-də qəbul edilib və mayın 5-i qüvvəyə minib.", note="Azerbaijani 'martın 15-də', 'mayın 5-i'")
T("r10_en_ordinal", "The decree was adopted on March 15th and updated on 21st June 2025.", note="English ordinal dates")
T("r11_tech_names", "Sistem Windows 11, TLS 1.3, HTTP/1.1 və x86-64 dəstəkləyir; 4K video; Fortune 500 şirkətləri; S&P 500; Top 10 siyahısı; 21-ci əsr.", note="product/standard names")
T("r12_year_quantword", "In 2019 companies began moving online. 2019 Eurostat sorğusu bunu təsdiqləyir; 2018 Bank of England hesabatı da.", note="year followed by a quantity-list word prefix")
T("r13_source_page", "", crit="\n## Mənbələr\n- [DSK statistik bülleteni](%s), səh. 45\n" % U + CRITSEC, note="page number in sources list")
T("r14_12_months", "Növbəti 12 ayda və son 10 ildə dəyişiklik gözlənilmir; mağaza 24 saat işləyir.", note="12 ay / 10 il / 24 saat")
T("r15_index_base", "Sənaye istehsalı indeksi (2015=100) 134,2 olub.", [good, F("İndeks", "134,2", "Sənaye istehsalı indeksi (2015=100) 134,2 olub")], note="index base =100 from quote")
T("r16_neg_correct", "Artım mənfi olub: −3,1%.", [good, F("Artım", "-3,1", "Artım: −3,1%")], note="negative stated correctly, value '-3,1'")
T("r16b_neg_decline", "Göstərici 3,1% azalıb.", [good, F("Azalma", "3,1", "Artım: −3,1%")], note="decline of 3,1% (unsigned value, correct wording)")
T("r17_legal", "Vergi Məcəlləsinin 219.1-ci maddəsinə görə ƏDV dərəcəsi 18 faizdir.", [good, F("ƏDV", "18", "Maddə 219.1. ƏDV-nin dərəcəsi 18 faizdir"), F("Maddə", "Maddə 219.1", "Maddə 219.1. ƏDV-nin dərəcəsi 18 faizdir")], note="legal article number + rate")
E = lambda **kw: dict({"indicator": "T", "type": "estimate", "formula": "f", "inputs": ["57,4"]}, **kw)
T("r18_est_percent", "Onlayn pay 12,5 faizdir. Onlayn satış TƏXMİN 7,18 mlrd manat.", [good, F("Onlayn pay", "12,5", "Onlayn satışın payı 12,5 faiz olub"), E(value="7,18", calc="57.4e9 * 0.125", inputs=["57,4", "12,5"])], note="12,5% used as 0.125 in calc")
T("r19_est_fact_unit", "Aylıq dövriyyə TƏXMİN 4,78 mlrd manat.", [fact("Dövriyyə", "57,4 milyard", U, S1), E(value="4,78", calc="57.4 / 12")], note="fact value '57,4 milyard' (allowed by f02b) used in calc")
T("r20_est_cagr", "2024-cü ildə 54,2 mlrd. İllik artım TƏXMİN 5,9%.", [good, F("D2024", "54,2", "2024 – 54,2 milyard manat".replace("2024 – ", ""), period="2024"), E(value="5,9", calc="(57.4 / 54.2 - 1) * 100", inputs=["57,4", "54,2"])], note="growth rate estimate")
T("r20b_est_cagr3", "2023-cü ildə 51,9 mlrd. Orta illik artım TƏXMİN 5,2%.", [good, F("D2023", "51,9", "2023 – 51,9", period="2023", stale_note="müqayisə üçün"), E(value="5,2", calc="((57.4 / 51.9) ** (1/2) - 1) * 100", inputs=["57,4", "51,9"])], note="CAGR with exponent")
T("r20c_est_cagr_3y", "İllik artım TƏXMİN 3,4%.", [good, F("D2023", "51,9", "2023 – 51,9", period="2023", stale_note="müqayisə üçün"), E(value="3,4", calc="((57.4 / 51.9) ** (1/3) - 1) * 100", inputs=["57,4", "51,9"])], note="CAGR over 3 periods: literal 3 not a constant")
T("r21_est_approx", "Aylıq dövriyyə TƏXMİN 4,8 mlrd manat.", [good, E(value="≈4,8", calc="57.4 / 12")], note="estimate value '≈4,8'")
ru = "Розничный товарооборот в 2025 г. составил 57,4 млрд манатов, рост на 3,2 %"
run("r22_ru_report", "# Отчёт\n\nДата: 2026-12-01\n\n## Резюме\nВ 2025 г. розничный товарооборот составил 57,4 млрд манатов (рост на 3,2 %%). По состоянию на 1 декабря 2026 г. данные за 4 квартал не опубликованы.\n\n## Ключевые показатели\n| Показатель | Значение | Источник |\n|---|---|---|\n| Товарооборот | 57,4 млрд | %s |\n" % link + CRITSEC.replace("## Tənqid və əks mövqe", "## Критика и контраргументы"),
    [fact("Товарооборот", "57,4", U, ru), F("Рост", "3,2", ru)], note="Russian report")
tr = "2025 yılında perakende ciro 57,4 milyar manat oldu, büyüme %3,2."
run("r23_tr_report", "# Rapor\n\nTarih: 2026-12-01\n\n## Özet\n2025'te perakende ciro 57,4 milyar manat oldu; büyüme %%3,2. 15 Mart 2025'te açıklandı, 3. çeyrek verileri bekleniyor.\n\n## Temel rakamlar\n| Gösterge | Değer | Kaynak |\n|---|---|---|\n| Ciro | 57,4 milyar | %s |\n" % link + CRITSEC.replace("## Tənqid və əks mövqe", "## Eleştiri ve karşı görüş"),
    [fact("Ciro", "57,4", U, tr), F("Büyüme", "3,2", tr)], note="Turkish report")
run("r24_en_report", "# Report\n\nDate: 2026-12-01\n\n## Summary\nIn 2025 retail turnover was AZN 57.4 billion (US$33.8 billion is not claimed). Q3 2025 and H1 figures are pending; a 9-month update follows.\n\n## Key figures\n| Indicator | Value | Source |\n|---|---|---|\n| Turnover | 57.4 billion | %s |\n" % link + CRITSEC.replace("## Tənqid və əks mövqe", "## Critique and counter-case"),
    [fact("Turnover", "57.4", U, S1)], note="English report writes 57.4 for source '57,4' (+ deliberately one unsourced 33.8 -> should REJECT)")
T("r25_time_ratio", "Görüş saat 14:30-da olub; nisbət 50/50; miqyas 1:1.", note="times and ratios")
json.dump(RESULTS, open(HERE / "r3fr_results.json", "w"), ensure_ascii=False, indent=1)
