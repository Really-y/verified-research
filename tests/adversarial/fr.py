import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
S1 = "2025-ci ildə pərakəndə ticarət dövriyyəsi 57,4 milyard manat təşkil etmişdir."
P = page("/stat.html", html("<p>%s</p><p>Proqnoz artım 5–7%% arasındadır. İdxal rüsumu 0 faizdir. Onlayn pay 12,5%% olub. Versiya 8.4 LTS.</p><p>GDP per capita was 5 310 in constant 2015 USD. In fiscal year 2023/24 exports reached 81,3 billion.</p>" % S1))
U = A + P; link = "[DSK](%s)" % U
good = fact("Dövriyyə", "57,4", U, S1)
base = "Dövriyyə 57,4 mlrd manat. "
row = [["Dövriyyə", "57,4", link]]
run("f00_control", md(base, row), [good])
run("f01_range", md(base + "Proqnoz artım 5–7% arasındadır.", row), [good, fact("Artım proqnozu", "5–7", U, "Proqnoz artım 5–7% arasındadır", key=None)], note="value '5–7', report '5–7%'")
run("f02_value_pct", md(base + "Onlayn pay 12,5% olub.", row), [good, fact("Onlayn pay", "12,5%", U, "Onlayn pay 12,5% olub", key=None)], note="value '12,5%' (unit inside value)")
run("f02b_value_unit", md("Dövriyyə 57,4 milyard manat.", [["Dövriyyə", "57,4 milyard", link]]), [fact("Dövriyyə", "57,4 milyard", U, S1)], note="value '57,4 milyard'")
run("f03_names", md(base + "COVID-19 dövründən sonra şirkətlər ISO 9001 sertifikatı alır, G20 ölkələri, 24/7 xidmət, Sənaye 4.0.", row), [good], note="COVID-19, ISO 9001, G20, 24/7, 4.0")
run("f03b_headings", md(base, row, crit="\n## 10. Nəticə\nMətn.\n\n### 2.1 Seqmentlər\nMətn [12].\n" + CRITSEC), [good], note="numbered headings '## 10.', '2.1', footnote [12]")
run("f04_const_usd", md(base + "GDP per capita was 5 310 in constant 2015 USD.", row), [good, fact("GDP pc", "5 310", U, "GDP per capita was 5 310 in constant 2015 USD", key=None)], note="'constant 2015 USD' in report")
run("f04b_fiscal", md(base + "In fiscal year 2023/24 exports reached 81,3 billion.", row), [good, fact("Exports", "81,3", U, "In fiscal year 2023/24 exports reached 81,3 billion", key=None, period="2023/24")], note="fiscal year 2023/24")
ru = "Розничный товарооборот составил 57,4 млрд манатов."
PR = page("/cp1251.html", ("<html><head><meta http-equiv='Content-Type' content='text/html; charset=windows-1251'></head><body><p>%s</p></body></html>" % ru).encode("cp1251"), "text/html")
run("f05_meta_charset", md(base, [["Dövriyyə", "57,4", "[x](%s)" % (A+PR)]]), [fact("Dövriyyə", "57,4", A+PR, ru)], note="cp1251 declared only in <meta>")
PL = page("/lt.html", html("<p>İnflyasiya < 5 faiz hədəfdən aşağıdır; işsizlik 7,1 faiz (hədəf > 6) olub.</p>"))
run("f06_lt_literal", md("İşsizlik 7,1 faiz olub.", [["İşsizlik", "7,1", "[x](%s)" % (A+PL)]]), [fact("İşsizlik", "7,1", A+PL, "işsizlik 7,1 faiz")], note="literal '<' ... '>' in page text")
PZ = page("/zero.html", html("<p>Bu mal üçün gömrük rüsumu dərəcəsi 0 faiz müəyyən edilib.</p>"))
fz = fact("Rüsum", "0", U, "İdxal rüsumu 0 faizdir", source_tier=4, tier_reason=None, value_num=0,
          corroboration=[{"source_url": L + PZ, "quote": "gömrük rüsumu dərəcəsi 0 faiz müəyyən edilib", "value": "0", "value_num": 0, "source_tier": 1, "tier_reason": "rəsmi gömrük qurumu"}])
run("f07_zero_corr", md("İdxal rüsumu 0 faizdir.", [["Rüsum", "0%", link]]), [fz], note="both sources say 0")
for i, w in enumerate(["Tələbin 2027-ci ilə qədər artacağı gözlənilir, bu ən zəif fərziyyədir.", "The main risk is pending litigation against the market leader.", "Todo el mercado depende de un proveedor."]):
    run("f08_%d_placeholder" % i, md(base, row, crit=CRITSEC + w + "\n"), [good], note="critique text: " + w[:45])
run("f09_est_input_year", md(base + "Adambaşına TƏXMİN 5 638 manat.", row + [["Adambaşına (TƏXMİN)", "5 638", "hesablama"]]),
    [good, {"indicator": "Adambaşına", "value": "5 638", "type": "estimate", "formula": "57,4 mlrd / 10,18 mln", "calc": "57.4e9 / 10.18e6", "inputs": ["2025-ci il dövriyyəsi 57,4 mlrd manat"], "assumptions": ["əhali 10,18 mln (fərziyyə)"]}], note="estimate input text mentions year 2025")
run("f10_reflink", md(base, [["Dövriyyə", "57,4", "[DSK][1]"]], crit=CRITSEC + "\n[1]: %s\n" % U), [good], note="reference-style link in key table")
run("f11_heading_variant", md(base, row, key="## Əsas rəqəmlər (2025)"), [good], note="heading '## Əsas rəqəmlər (2025)'")
run("f12_version", md(base + "Cari versiya 8.4 LTS-dir.", row), [good, fact("Versiya", "8.4 LTS", U, "Versiya 8.4 LTS", key=None)], note="text value '8.4 LTS'")
PT = page("/tag.html", html("<p>Pərakəndə ticarət dövriyyəsi<sup>1</sup> 57,4 milyard manat, CO<sub>2</sub> emissiyası 3,2 Mt, sahə 86,6 min km<sup>2</sup>.</p>"))
run("f13_sup", md("Sahə 86,6 min km², CO₂ 3,2 Mt.", [["Sahə", "86,6", "[x](%s)" % (A+PT)]]), [fact("Sahə", "86,6", A+PT, "sahə 86,6 min km 2"), fact("CO2", "3,2", A+PT, "emissiyası 3,2 Mt", key=None)], note="report writes km², CO₂")
run("f14_exp", md(base + "Bu, 57,4 × 10⁹ manat deməkdir.", row), [good], note="'10⁹' in report")
json.dump(RESULTS, open(HERE / "fr_results.json", "w"), ensure_ascii=False, indent=1)
