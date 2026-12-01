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
E = lambda **kw: dict({"indicator": "T", "type": "estimate", "formula": "f", "inputs": ["57,4"]}, **kw)
T("r20b_est_cagr3", "2024-cü ildə 54,2 mlrd. Orta illik artım TƏXMİN 2,9%.", [good, F("D2024", "54,2", "54,2 milyard manat", period="2024"), E(value="2,9", calc="((57.4 / 54.2) ** (1/2) - 1) * 100", inputs=["57,4", "54,2"])], note="CAGR with exponent")
T("r20c_est_cagr_3y", "2024-cü ildə 54,2 mlrd. İllik artım TƏXMİN 1,9%.", [good, F("D2024", "54,2", "54,2 milyard manat", period="2024"), E(value="1,9", calc="((57.4 / 54.2) ** (1/3) - 1) * 100", inputs=["57,4", "54,2"])], note="CAGR over 3 periods: literal 3 not a constant")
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
json.dump(RESULTS, open(HERE / "r3fr2_results.json", "w"), ensure_ascii=False, indent=1)
