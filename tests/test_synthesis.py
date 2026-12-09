"""synthesis_warnings: mətnin sözləri (artıb, ən böyük, yarısı, bu il, miqyas) tapıntılarla ziddiyyətdə olanda xəbərdarlıq;
düzgün mətndə xəbərdarlıq olmamalıdır (yanlış xəbərdarlıq insanın diqqətini yayındırır). Xəbərdarlıq hesabatı rədd etmir."""
import os, sys
os.environ["VERIFY_TODAY"] = "2026-12-01"
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import verify_report as V
F = [
 {"id": "d24", "indicator": "Pərakəndə ticarət dövriyyəsi", "value": "61,0", "unit": "mlrd manat", "period": "2024", "country": "AZ", "quote": "dövriyyə 61,0 mlrd manat"},
 {"id": "d25", "indicator": "Pərakəndə ticarət dövriyyəsi", "value": "57,4", "unit": "mlrd manat", "period": "2025", "country": "AZ", "quote": "dövriyyə 57,4 mlrd manat"},
 {"id": "ca", "indicator": "Bravo mağaza sayı", "value": "120", "unit": "mağaza", "period": "2025", "quote": "Bravo 120 mağaza"},
 {"id": "cb", "indicator": "Araz mağaza sayı", "value": "310", "unit": "mağaza", "period": "2025", "quote": "Araz 310 mağaza"},
 {"id": "g", "indicator": "Dövriyyənin dəyişməsi", "value": "3,2", "unit": "%", "period": "2025", "quote": "dövriyyə 3,2% azalıb"},
 {"id": "old", "indicator": "Əhali", "value": "10 180,8", "unit": "min nəfər", "period": "2021", "quote": "əhali 10 180,8 min nəfər"},
 {"id": "inv", "indicator": "İnvestisiya", "value": "850", "unit": "mln manat", "period": "2025", "quote": "investisiya 850 mln manat"},
 {"id": "d20", "indicator": "Pərakəndə ticarət dövriyyəsi", "value": "28,7", "unit": "mlrd manat", "period": "2020", "country": "AZ", "quote": "dövriyyə 28,7 mlrd manat"},
 {"id": "inv24", "indicator": "İnvestisiya", "value": "800", "unit": "mln manat", "period": "2024", "quote": "investisiya 800 mln manat"},
 {"id": "t24", "indicator": "Real ÜDM artım tempi", "value": "5,1", "unit": "%", "period": "2024", "country": "AZ", "quote": "artım 5,1% olub"},
 {"id": "t25", "indicator": "Real ÜDM artım tempi", "value": "2,3", "unit": "%", "period": "2025", "country": "AZ", "quote": "artım 2,3% olub"},
 {"id": "tq", "indicator": "Kredit portfelinin artım tempi", "value": "8,0", "unit": "%", "period": "2025", "quote": "kredit portfelinin artımı 8,0%-ə qədər yavaşlayıb"},
 {"id": "rq", "indicator": "Uçot dərəcəsi", "value": "7,25", "unit": "%", "period": "2025", "quote": "Mərkəzi Bank uçot dərəcəsini 7,25%-ə endirib"},
 {"id": "x1", "indicator": "Bazar həcmi", "value": "120", "unit": "mln manat", "period": "2025", "country": "AZ", "quote": "həcm 120"},
 {"id": "x2", "indicator": "Bazar həcmi", "value": "95", "unit": "mln manat", "period": "2025", "country": "AZ", "quote": "həcm 95"},
]
WARN = {
 "artım/azalma": "Dövriyyə {{y:2024}}-cü ildəki {{f:d24}}-dən {{y:2025}}-ci ildə {{f:d25}} mlrd manata artıb.",
 "en grew": "Turnover grew from {{f:d24}} to {{f:d25}} billion manat.",
 "iki dəfə": "Dövriyyə {{y:2024}}-cü ildən bəri iki dəfə artıb: indi {{f:d25}} mlrd manatdır.",
 "tripled": "Online sales have tripled since {{y:2020}}.",
 "lider": "Bravo ({{f:ca}} mağaza) bazar lideridir, Araz ({{f:cb}}) isə geri qalır.",
 "yarısı": "Alıcıların yarısı onlayn alır.",
 "sitat istiqaməti": "{{y:2025}}-ci ildə dövriyyə {{f:g}}% artıb.",
 "bu il köhnə": "Bu il əhali {{f:old}} min nəfərdir.",
 "il uyğunsuz": "{{y:2025}}-ci ildə dövriyyə {{f:d24}} mlrd manat olub.",
 "miqyas": "İnvestisiyalar {{f:inv}} milyard manat olub.",
 "valyuta": "İnvestisiyalar {{f:inv}} mln dollar olub.",
 "ziddiyyət": "Bazar həcmi {{f:x1}} mln manatdır.",
 "qaldırıb": "Mərkəzi Bank uçot dərəcəsini {{f:rq}}%-ə qaldırıb.",
 "iki dəfə tək token": "İnvestisiyalar iki dəfə artaraq {{f:inv}} mln manata çatıb.",
 "sürətlənib (iki token)": "Real ÜDM artım tempi {{f:t24}}%-dən {{f:t25}}%-ə sürətlənib.",
 "sürətlənib (sitat)": "Kredit portfelinin artım tempi {{f:tq}}%-ə qədər sürətlənib.",
 "daha böyük": "Bravo ({{f:ca}} mağaza) Arazdan ({{f:cb}}) daha böyükdür.",
 "larger than": "Bravo ({{f:ca}} stores) is larger than Araz ({{f:cb}}).",
 "daha az": "Arazın ({{f:cb}}) mağazası Bravodan ({{f:ca}}) daha azdır.",
}
OK = {
 "düz azalma": "Dövriyyə {{y:2024}}-cü ildəki {{f:d24}}-dən {{y:2025}}-ci ildə {{f:d25}} mlrd manata azalıb.",
 "düz lider": "Araz ({{f:cb}} mağaza) bazar lideridir, Bravo ({{f:ca}}) ikincidir.",
 "düz sitat": "{{y:2025}}-ci ildə dövriyyə {{f:g}}% azalıb.",
 "düz il": "{{y:2025}}-ci ildə dövriyyə {{f:d25}} mlrd manat olub.",
 "düz vahid": "İnvestisiyalar {{f:inv}} mln manat olub; {{fu:inv}}.",
 "hər iki mənbə": "Bazar həcmi {{f:x1}} və {{f:x2}} mln manat arasında qiymətləndirilir.",
 "neytral": "Bu bölmədə əsas risklər və boşluqlar göstərilir.",
 "düz endirib": "Mərkəzi Bank uçot dərəcəsini {{f:rq}}%-ə endirib.",
 "düz iki dəfə": "Dövriyyə {{f:d25}} mlrd manata çatıb, beş il əvvəlkindən iki dəfə artıb.",
 "düz yavaşlayıb": "Real ÜDM artım tempi {{f:t24}}%-dən {{f:t25}}%-ə yavaşlayıb.",
 "düz sitat temp": "Kredit portfelinin artım tempi {{f:tq}}%-ə qədər yavaşlayıb.",
 "düz daha böyük": "Araz ({{f:cb}} mağaza) Bravodan ({{f:ca}}) daha böyükdür.",
 "düz larger than": "Araz ({{f:cb}} stores) is larger than Bravo ({{f:ca}}).",
 "düz daha az": "Bravonun ({{f:ca}}) mağazası Arazdan ({{f:cb}}) daha azdır.",
 "ildə iki dəfə": "Bravo ({{f:ca}} mağaza) ildə iki dəfə endirim edir.",
 "müxtəlif göstərici": "İnvestisiya ({{f:inv}} mln manat) dövriyyədən ({{f:d25}}) daha azdır.",
}
bad = []
for k, t in WARN.items():
    w = V.synthesis_warnings(t, F)
    if not w:
        bad.append("XƏBƏRDARLIQ YOXDUR: %s" % k)
for k, t in OK.items():
    w = V.synthesis_warnings(t, [f for f in F if not (k != "hər iki mənbə" and f["id"] in ("x1", "x2"))])
    if w:
        bad.append("YANLIŞ XƏBƏRDARLIQ: %s: %s" % (k, w))
# dövr sahəsində ay/rüb sayı iddia deyil ("2025-ci ilin 9 ayı"), amma başqa rəqəm iddiadır
for t, d, e in [("2025-ci ilin 9 ayı", "9", True), ("2025 Q3", "3", True), ("2025 yılının 3. çeyreği", "3", True),
                ("за 9 месяцев 2025", "9", True), ("2025, 15 ay", "15", False), ("2025, 300 mağaza", "300", False), ("Q7 2025", "7", False)]:
    if V.period_part_ok(d, t) != e:
        bad.append("DÖVR SAHƏSİ: %r -> %s" % (t, not e))
# təkrar nəşr: ölkənin öz Comtrade hesabatı və WB müstəqil təsdiq sayılmır, güzgü datası sayılır
for u, e in [("https://comtradeapi.un.org/public/v1/preview/C/A/HS?reporterCode=268&cmdCode=0901&flowCode=M&partnerCode=0", True),
             ("https://comtradeapi.un.org/public/v1/preview/C/A/HS?reporterCode=76&cmdCode=0901&flowCode=X&partnerCode=268", False),
             ("https://api.worldbank.org/v2/country/GE/indicator/NY.GDP.MKTP.CD", True), ("https://geostat.ge/media/1.pdf", False),
             ("https://www.imf.org/en/Publications/WEO", False)]:
    if V.is_reprint(u) != e:
        bad.append("TƏKRAR NƏŞR: %s -> %s" % (u, not e))
for b in bad:
    print("✘ " + b)
print("sintez xəbərdarlıqları: %s (%d xəbərdarlıq halı, %d düzgün hal)" % ("UĞURSUZ" if bad else "OK", len(WARN), len(OK)))
sys.exit(1 if bad else 0)
