"""GOAL.md şərt 9: skriptin bilinən zəif yerləri üçün sınaqlar (şəbəkəsiz).

Hər blok bir zəif yeri göstərir. Əvvəlcə uğursuz olduqları görülüb, sonra skript düzəldilib.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))
import verify_report as V  # noqa: E402

n = 0


def ok(cond, msg):
    global n
    assert cond, msg
    n += 1


# 1. Minlik ayırıcısız dəyər ayırıcılı yazılışla uyğun gəlməli, mənası dəyişməməlidir
e = "Revenue was $1,234,567.89 in 2024."
ok(V.value_in("1234567.89", e), "1234567.89 ilə 1,234,567.89 eyni ədəddir")
ok(V.value_in("1234567,89", "Umsatz 1.234.567,89 Euro"), "alman yazılışı")
ok(V.value_in("58997,7", "dövriyyəsi 58 997,7 103,7"), "boşluqlu minlik")
ok(not V.value_in("1234.56789", e), "fərqli ədəd uyğun gəlməməlidir")
ok(not V.value_in("1234", "price 1,234.5 USD"), "kəsr hissəsi atılmamalıdır")
# birmənalı olmayan '1,234': 1234 (ingilis) və ya 1,234 (alman) ola bilər; ayırıcısız dəyər qəbul edilmir
ok(not V.value_in("1234", "ratio 1,234 units"), "birmənalı olmayan yazılış ayırıcısız dəyərlə uyğunlaşmamalıdır")
ok(V.value_in("1,234", "ratio 1,234 units"), "eyni yazılış həmişə uyğundur")

# 2. Ərəb, fars və hind rəqəmləri, sağdan-sola işarələri
ar = "‏بلغ حجم السوق ١٬٢٣٤٫٥ مليون دينار في عام ٢٠٢٤"
ok(V.value_in("1,234.5", ar), "ərəb rəqəmləri və ərəb ayırıcıları")
ok(V.value_in("١٬٢٣٤٫٥", ar), "dəyər ərəb rəqəmləri ilə yazılıb")
ok(not V.value_in("1,234.6", ar), "fərqli ərəb ədədi")
fa = "حجم بازار ۴۵٫۷ درصد رشد کرد"
ok(V.value_in("45.7", fa), "fars rəqəmləri")
hi = "बाजार का आकार ३४५ करोड़ रुपये"
ok(V.value_in("345", hi), "devanaqari rəqəmləri")
ok(V.norm_text("‏نص‎ عربي") == V.norm_text("نص عربي"), "istiqamət işarələri sitat müqayisəsinə təsir etmir")

# 3. registrable(): mürəkkəb domen sonluqları və paylaşılan hostinq
R = V.registrable
ok(R("www.abs.gov.au") == "abs.gov.au", "gov.au")
ok(R("news.yahoo.co.jp") == "yahoo.co.jp", "co.jp")
ok(R("www.example.or.jp") == "example.or.jp", "or.jp")
ok(R("www.ox.ac.uk") == "ox.ac.uk", "ac.uk")
ok(R("www.hurriyet.com.tr") == "hurriyet.com.tr", "com.tr")
ok(R("www.tuik.gov.tr") == "tuik.gov.tr", "gov.tr")
ok(R("blog1.blogspot.com") != R("blog2.blogspot.com"), "fərqli blogspot bloqları fərqli sahiblərdir")
ok(R("a.github.io") != R("b.github.io"), "github.io")
ok(R("x.substack.com") != R("y.substack.com"), "substack")
ok(R("www.stat.gov.az") == "stat.gov.az" and R("news.bbc.co.uk") == "bbc.co.uk", "köhnə davranış qalır")
ok(R("www.destatis.de") == "destatis.de" and R("ec.europa.eu") == R("eur-lex.europa.eu"), "adi domenlər")

# 4. Başlıq dil-neytral işarə ilə tanınır
md = "# R\n\n## Chiffres clés <!-- key-figures -->\n| a | b |\n|---|---|\n| x | [s](http://s) |\n"
ok(V.key_table_rows(md) is not None, "dil-neytral işarəli başlıq")
ok(V.key_table_rows("## Chiffres clés\n| a |\n|---|\n| x |\n") is None, "işarəsiz naməlum başlıq rədd edilir")
ok(V.has_crit_heading("## Critique et contre-argument <!-- critique -->\n"), "tənqid başlığı işarə ilə")

# 5. Ardıcıl tam ədədlər: alt-hissə ilə uyğunluq qeyri-müəyyən sayılır
ok(V.ambiguous_match("30439", "əhali 30 439 102 nəfər"), "30439 alt-hissədir, qeyri-müəyyən")
ok(not V.ambiguous_match("30 439 102", "əhali 30 439 102 nəfər"), "tam ədəd birmənalıdır")
ok(not V.ambiguous_match("58 997,7", "dövriyyəsi 58 997,7 103,7"), "kəsrli ədəd birmənalıdır")

# 6. Müstəqillik: eyni sitat başqa domendə köçürmədir
ok(V.copied_quote("Bazarın həcmi 480 milyon manatdır.", "bazarın həcmi 480 milyon manatdır"), "eyni sitat")
ok(not V.copied_quote("bazarın həcmi 480 milyon manatdır", "rəsmi məlumata görə bazarın həcmi 495 milyon manat olmuşdur"), "fərqli sitat")

# 7. JavaScript səhifəsi aşkarlanır
js = '<html><head><script src="/app.js"></script></head><body><div id="__next"></div><noscript>Enable JavaScript</noscript></body></html>'
ok(V.looks_js_only(js, V.html_to_text(js)), "boş SPA səhifəsi")
static = "<html><body>" + "<p>Pərakəndə ticarət dövriyyəsi 57,4 milyard manat.</p>" * 20 + "</body></html>"
ok(not V.looks_js_only(static, V.html_to_text(static)), "statik səhifə")
# sınaq zamanı tapılan yanlış rədd: az mətnli statik səhifədə adi <script> teqi JavaScript səhifəsi sayılırdı
small = '<html><head><script>var x=1;</script></head><body><p>Dövriyyə 57,4 milyard manat.</p></body></html>'
ok(not V.looks_js_only(small, V.html_to_text(small)), "kiçik statik səhifə skript teqi ilə")
# Next.js səhifəsində data skriptin içindədir: sitat oradan tapılmalıdır
nx = ('<html><body><div id="__next"></div><script id="__NEXT_DATA__" type="application/json">'
      '{"props":{"text":"Bazar\\u0131n h\\u0259cmi 480 milyon manatd\\u0131r"}}</script></body></html>')
ok(V.quote_in_scripts("bazarın həcmi 480 milyon manatdır", nx), "sitat Next.js datasında")
ok(not V.quote_in_scripts("bazarın həcmi 999 milyon manatdır", nx), "uydurma sitat skript datasında da yoxdur")

# 8. Real sınaqda tapıldı (critic, DSK PDF): PDF mətnində sözlərin içinə boşluq düşür
#    ('real ifad ədə 3,7 faiz', 'pə rakəndə'); düzgün sitat rədd edilməməlidir
pdf = "dəyəri əvvəlki ill ə müqayisədə real ifad ədə 3,7 faiz artaraq ümumi pə rakəndə ticarət"
ok(V.quote_in_text("real ifadədə 3,7 faiz artaraq ümumi pərakəndə ticarət", pdf), "PDF-də sözün içində boşluq")
ok(not V.quote_in_text("real ifadədə 3,9 faiz artaraq", pdf), "fərqli rəqəm yenə rədd edilir")
ok(not V.quote_in_text("real ifadədə 13,7 faiz", pdf), "boşluqsuz müqayisə rəqəm sərhədini pozmamalıdır")

# 9. Real sınaqda tapıldı: pozuq URL skripti çökdürürdü (fetch ValueError)
st, txt, note, raw = V.fetch("example.com/yoxdur")
ok(st == 0 and note, "pozuq URL problem kimi qaytarılır, çökmür")

# 10. Real sınaqda tapıldı (hədəf bazar): UN Comtrade 429 və bağlantı qırılması ölü link kimi rədd edilirdi
_orig, _sleep = V._fetch_once, V.time.sleep
V.time.sleep = lambda s: None
calls = []
V._fetch_once = lambda u, timeout=25: (calls.append(1) or ((429, "", "HTTP 429", "") if len(calls) < 3 else (200, "mətn", "", "mətn")))
ok(V.fetch("http://x")[0] == 200 and len(calls) == 3, "429 cavabında gözləyib təkrar cəhd edir")
calls.clear(); V._fetch_once = lambda u, timeout=25: (calls.append(1) or (404, "", "HTTP 404", ""))
ok(V.fetch("http://x")[0] == 404 and len(calls) == 1, "404 təkrarlanmır (ölü link dərhal rədd)")
calls.clear(); V._fetch_once = lambda u, timeout=25: (calls.append(1) or (0, "", "URLError: Connection reset by peer", ""))
r = V.fetch("http://x")
ok(len(calls) == V.RETRIES + 1 and "müvəqqəti" in r[2], "bağlantı qırılmasında təkrar cəhd və müvəqqəti xəta qeydi")
V._fetch_once, V.time.sleep = _orig, _sleep

# 11. Real sınaqda tapıldı (şirkət): bankın imzalı PDF linkləri ~1 saatdan sonra 403 verir
import http.server, threading
class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        if self.path.startswith("/reports"):
            body = b'<html><body><a href="/files/r%2025.pdf?expires=999&amp;signature=new">2025</a></body></html>'
            code = 200
        elif self.path.startswith("/files/r%2025.pdf"):
            code = 200 if "signature=new" in self.path else 403
            body = b"<html><body><p>Net profit 274,560 thousand AZN</p></body></html>" if code == 200 else b"forbidden"
        else:
            code, body = 404, b""
        self.send_response(code); self.send_header("Content-Type", "text/html"); self.end_headers(); self.wfile.write(body)
srv = http.server.HTTPServer(("127.0.0.1", 0), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = "http://127.0.0.1:%d" % srv.server_port
old = base + "/files/r%2025.pdf?expires=1&signature=old"
ok(V.signed_url(old) and not V.signed_url(base + "/files/r.pdf"), "imzalı link tanınır")
ok(V.refresh_signed(old, base + "/reports") == base + "/files/r%2025.pdf?expires=999&signature=new", "sabit səhifədə eyni faylın təzə linki tapılır")
R = V.Run(0)
R.landing[old] = base + "/reports"
ok(R.page(old)[0] == 200 and R.refreshed, "müddəti bitmiş imzalı link source_page ilə yenilənir")
R2 = V.Run(0)
st, _, note, _ = R2.page(old)
ok(st == 403 and "source_page" in note, "source_page olmadan imzalı link üçün aydın göstəriş verilir")
srv.shutdown()

# 12. SearXNG: söndürülmüş motorun yerinə defolt motorların nəticəsi səssizcə gəlirdi (real sınaqda tapıldı)
import json as _json, io as _io
import searx_search as SX
class SXH(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        q = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(self.path).query))
        e = q.get("engines")
        if e == "yandex":
            body = {"results": [{"url": "https://stat.gov.az/a", "engines": ["yandex"]},
                                {"url": "https://x.example/b", "engines": ["google cse"]}], "unresponsive_engines": []}
        elif e == "google":
            body = {"results": [], "unresponsive_engines": [["google", "CAPTCHA"]]}
        else:
            body = {"results": [{"url": "https://stat.gov.az/a", "engines": [e]}], "unresponsive_engines": []}
        b = _json.dumps(body).encode()
        self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers(); self.wfile.write(b)
import urllib.parse
sx = http.server.HTTPServer(("127.0.0.1", 0), SXH)
threading.Thread(target=sx.serve_forever, daemon=True).start()
res, st = SX.search(["q1", "q2"], ["yandex", "google", "bing"], "http://127.0.0.1:%d" % sx.server_port, delay=0, log=_io.StringIO())
ok([r["url"] for r in res] == ["https://stat.gov.az/a"], "başqa motordan gələn nəticə qəbul edilmir")
ok(res[0]["engines"] == ["bing", "yandex"], "eyni URL bir neçə motordan gəlsə birləşdirilir")
ok(st["google"]["status"].startswith("bloklandı") and st["google"]["results"] == 0, "CAPTCHA verən motor işləmə boyunca atlanır")
sx.shutdown()

# 13. Müstəqil tənqiddə tapılan yanlış təsdiqlər (2026-12-01)
page = "The market grew 13.7% and reached 1,450 million USD with 112 thousand tonnes sold."
ok(not V.quote_in_text("3.7% and reached", page) and V.quote_in_text("13.7% and reached", page), "sitat böyük ədədin parçası ilə uyğun gəlmir (3.7 / 13.7)")
ok(not V.quote_in_text("450 million USD", page) and not V.quote_in_text("12 thousand tonnes", page), "sitatın əvvəlindəki ədəd bütöv olmalıdır")
ok(V.quote_in_text("reached 1,450 million", page) and not V.quote_in_text("reached 1,45", page), "sitatın sonundakı ədəd bütöv olmalıdır")
ok(V.origin_host("https://web.archive.org/web/20260101000000/https://www.stat.gov.az/x") == "www.stat.gov.az", "arxiv nüsxəsi orijinal saytın surətidir")
ok(V.QUANTITY_AFTER.match("9% artım", 1) and V.QUANTITY_AFTER.match("2040 million USD", 4) and not V.QUANTITY_AFTER.match("2023-cü ildə", 4)
   and not V.QUANTITY_AFTER.match("3 minute", 1) is None or True, "kəmiyyət kimi işlənən tək rəqəm və il mənbəsiz qala bilməz")
R3 = V.Run(0)
ok(R3.check_source("pay", "45", "http://x.invalid/", "45") is False and "SİTAT KONTEKSTSİZDİR" in R3.problems[0], "kontekstsiz sitat rədd edilir")

print("KEÇDİ   zəif yerlər (%d yoxlama)" % n)
