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
}
OK = {
 "düz azalma": "Dövriyyə {{y:2024}}-cü ildəki {{f:d24}}-dən {{y:2025}}-ci ildə {{f:d25}} mlrd manata azalıb.",
 "düz lider": "Araz ({{f:cb}} mağaza) bazar lideridir, Bravo ({{f:ca}}) ikincidir.",
 "düz sitat": "{{y:2025}}-ci ildə dövriyyə {{f:g}}% azalıb.",
 "düz il": "{{y:2025}}-ci ildə dövriyyə {{f:d25}} mlrd manat olub.",
 "düz vahid": "İnvestisiyalar {{f:inv}} mln manat olub; {{fu:inv}}.",
 "hər iki mənbə": "Bazar həcmi {{f:x1}} və {{f:x2}} mln manat arasında qiymətləndirilir.",
 "neytral": "Bu bölmədə əsas risklər və boşluqlar göstərilir.",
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
for b in bad:
    print("✘ " + b)
print("sintez xəbərdarlıqları: %s (%d xəbərdarlıq halı, %d düzgün hal)" % ("UĞURSUZ" if bad else "OK", len(WARN), len(OK)))
sys.exit(1 if bad else 0)
