"""harvest.py və corpus_search.py sınaqları (şəbəkəsiz, lokal server)."""
import http.server, sys, tempfile, threading, io
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))
import harvest as H, corpus_search as C  # noqa: E402

FILL = " ".join("söz%d" % i for i in range(60))
PAGES = {
    "/robots.txt": "User-agent: *\nDisallow: /private/\n",
    "/stat": "<html><title>Statistika</title><body><p>Mineral su ixracı 2025-ci ildə 172 163,5 min dollar olub. %s</p></body></html>" % FILL,
    "/news": "<html><title>Xəbər</title><body><p>Agentliyin məlumatına görə mineral su ixracı 172 163,5 min dollar təşkil edib. %s</p></body></html>" % FILL,
    "/other": "<html><title>Başqa</title><body><p>Fındıq idxalı haqqında tamam başqa mövzu. %s</p></body></html>" % FILL,
    "/private/x": "<html><body>gizli %s</body></html>" % FILL,
}
class Hd(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        body = PAGES.get(self.path)
        self.send_response(200 if body else 404)
        self.send_header("Content-Type", "text/plain" if self.path == "/robots.txt" else "text/html; charset=utf-8")
        self.end_headers(); self.wfile.write((body or "").encode())
def serve():
    s = http.server.HTTPServer(("0.0.0.0", 0), Hd)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s
a, b = serve(), serve()   # iki "domen": fərqli port
A, B = "http://127.0.0.1:%d" % a.server_port, "http://localhost:%d" % b.server_port
n = 0
def ok(c, m):
    global n
    assert c, m
    n += 1
H.USE_WAYBACK = False
with tempfile.TemporaryDirectory() as d:
    (Path(d) / "mine").mkdir()
    (Path(d) / "mine" / "report.txt").write_text("Ödənişli hesabat: bazar həcmi 69,6 mln dollar. " + FILL, encoding="utf-8")
    db = H.connect(d + "/research-data/corpus.db")
    cands = [(A + "/stat", "trade", "urls", ""), (B + "/news", "trade", "urls", ""), (A + "/other", "pricing", "urls", ""),
             (A + "/private/x", "trade", "urls", ""), (A + "/yox", "trade", "urls", ""), (A + "/pic.jpg", "trade", "urls", ""),
             ("https://facebook.com/x", "trade", "urls", "")] + [(u, "market_size", "local", "") for u in H.local_docs(d + "/mine")]
    todo, done = H.harvest(db, cands, time_limit=60, workers=4, log=io.StringIO())
    st = H.stats(db)
    ok(todo == 6 and done == 6, "şəkil və sosial şəbəkə linkləri atılır, qalanı endirilir")
    ok(st["robots_blocked"] == 1 and st["ok"] == 4, "robots.txt-in qadağan etdiyi səhifə endirilmir (%s)" % st)
    r = C.search(db, "mineral su ixracı 2025", k=5)
    ok(r and {x["url"] for x in r[:2]} == {A + "/stat", B + "/news"}, "uyğun keçidlər birinci gəlir")
    ok(all(x["url"] != A + "/private/x" for x in r), "bloklanan səhifə nəticədə yoxdur")
    ok([x["url"] for x in C.search(db, "fındıq idxalı", section="pricing")] == [A + "/other"], "bölmə süzgəci işləyir")
    c = C.corroborate(db, "172 163,5", exclude="127.0.0.1")
    ok(len(c) == 1 and c[0]["domain"].startswith("localhost"), "eyni rəqəm başqa domendə tapılır, əsas domen çıxarılır")
    ok(C.corroborate(db, "172 163,9") == [], "fərqli rəqəm təsdiq sayılmır")
    ok(C.search(db, "bazar həcmi ödənişli hesabat")[0]["url"].startswith("file://"), "öz fayllarınız korpusa düşür")
    t2, d2 = H.harvest(db, cands, time_limit=60, workers=4, log=io.StringIO())
    ok(t2 == 0, "24 saatlıq keş: təkrar endirmə yoxdur")
    # keyfiyyət: eyni mətni təkrarlayan saytlar, qısa dəyər, surət işarəsi
    try:
        C.corroborate(db, "25"); ok(False, "qısa dəyər rədd edilməlidir")
    except SystemExit:
        ok(True, "qısa dəyərlə çarpaz təsdiq rədd edilir")
    PAGES["/copy"] = PAGES["/news"]
    H.harvest(db, [(B.replace("localhost", "127.0.0.2") + "/copy", "trade", "urls", "")], time_limit=30, workers=2, log=io.StringIO())
    c2 = C.corroborate(db, "172 163,5", exclude="127.0.0.1")
    ok(len(c2) == 2 and [x["same_wording_as"] for x in c2].count(None) == 1, "eyni ifadəli ikinci sayt surət kimi işarələnir")
    r2 = C.search(db, "agentliyin məlumatına görə mineral su ixracı", k=10)
    ok(sum(1 for x in r2 if "Agentliyin" in x["text"]) == 1, "eyni mətn axtarışda bir dəfə göstərilir")
    # yuvarlaqlaşdırılmış variantlar: yalnız kontekstlə və rəqəmin yanında
    ok("1399" in C.variants("1399043.46") and "100" not in C.variants("99800.0") and "1" not in C.variants("1399043.46"),
       "variantlar: miqyas dəyişir, ilk rəqəmlər saxlanılır, qısa variant yoxdur")
    PAGES["/round"] = "<html><body><p>Mineral su ixracı təxminən 172,2 min dollar olub, rəqəm yuvarlaqlaşdırılıb. %s</p></body></html>" % FILL
    PAGES["/noise"] = "<html><body><p>Bu səhifədə 172,2 başqa bir şeydir. %s mineral su ixracı burada uzaqda yazılıb.</p></body></html>" % (FILL + " " + FILL)
    db3 = H.connect(d + "/research-data/c3.db")
    H.harvest(db3, [(B + "/round", "trade", "urls", ""), (A + "/noise", "trade", "urls", "")], time_limit=30, workers=2, log=io.StringIO())
    ok(not any(o["rounded"] for o in C.corroborate(db3, "172 163,5", exclude="x")), "kontekstsiz yuvarlaqlaşdırılmış variant axtarılmır")
    rr = [o for o in C.corroborate(db3, "172 163,5", exclude="x", context="mineral ixracı") if o["rounded"]]
    ok([o["url"].split("/")[-1] for o in rr] == ["round"], "yuvarlaqlaşdırılmış variant yalnız rəqəmin yanında kontekst sözləri olanda tapılır")
    # mövzu süzgəci: bölmə sözlərini ehtiva etməyən sənəd indeksə düşmür
    db4 = H.connect(d + "/research-data/c4.db")
    H.harvest(db4, [(A + "/stat", "trade", "urls", ""), (A + "/other", "trade", "urls", "")], time_limit=30, workers=2,
              log=io.StringIO(), topics={"trade": H.topic_terms(["mineral su ixracı"])})
    st4 = H.stats(db4)
    ok(st4["off_topic"] == 1 and [x["url"] for x in C.search(db4, "fındıq")] == [], "mövzudan kənar sənəd indeksə düşmür")
    ok(C.search(db4, "mineral su ixracı")[0]["url"] == A + "/stat", "mövzuya aid sənəd indeksdədir")
    ok(H.on_topic("Fındıq ixracı artıb", None, core=["hazelnut", "fındıq"]) and not H.on_topic("Saudi Arabia imports dates", {"saudi", "arabia"}, core=["hazelnut", "fındıq"]),
       "planın topic siyahısı: əsas mövzu sözü olmayan sənəd atılır, dildən asılı olmayaraq")
    # ikinci müstəqil tənqidin tapdıqları
    ok(not H.on_topic("soil and boiler", None, core=["oil"]) and H.on_topic("olive oil price", None, core=["oil"]), "mövzu sözü söz sərhədi ilə (oil != soil)")
    ok(H.on_topic("İxrac artıb", None, core=["ixrac"]) and C.terms("İxrac") == ["ixrac"], "İ hərfi axtarışı və mövzu süzgəcini pozmur")
    db5 = H.connect(d + "/research-data/c5.db")
    H.store(db5, A + "/stat", 200, PAGES["/stat"], "", "t", terms={"mineral"})
    H.store(db5, A + "/stat", 200, PAGES["/stat"], "", "t", core=["fındıq"])
    ok(C.search(db5, "mineral su") != [], "başqa bölmə üçün indeksdəki sənəd mövzudan kənar ilə əvəz edilmir")
    t5, _ = H.harvest(db5, [("http://[bad", "trade", "urls", ""), (A + "/other", "trade", "urls", "")], time_limit=30, workers=2, log=io.StringIO())
    ok(t5 == 1, "pozuq URL toplamanı dayandırmır")
    H.store(db5, "https://web.archive.org/web/2025/" + A + "/news", 200, PAGES["/news"], "", "t", kind="wayback")
    ok(all(not o["url"].startswith("https://web.archive.org") for o in C.corroborate(db5, "172 163,5", exclude=A + "/stat")), "arxiv surəti orijinal saytın özü sayılır")
    ok("1 399 043,46" in C.variants("1399043.46") and "172" not in C.variants("172 163,5"), "dəqiq dəyərin başqa yazılışları; qısa yuvarlaq variant yoxdur")
    # əlçatanlıq: əlçatmaz səhifə üçün arxiv nüsxəsi (şəbəkəsiz, saxta arxiv)
    H.USE_WAYBACK = True
    H.wayback = lambda u: A + "/stat" if u.endswith("/gone") else None
    db2 = H.connect(d + "/research-data/c2.db")
    H.harvest(db2, [(A + "/gone", "trade", "urls", "")], time_limit=30, workers=2, log=io.StringIO())
    st2 = H.stats(db2)
    ok(st2["from_archive"] == 1 and C.search(db2, "mineral su ixracı", section="trade")[0]["kind"] == "wayback", "404 səhifənin arxiv nüsxəsi korpusa düşür")
    # rəsmi domenlər ölkə xəritəsindən oxunur
    ok("stat.gov.az" in H.official_domains("AZ"), "rəsmi domenlər ölkə xəritəsindən götürülür")
    multi = H.official_domains("AZ,US")
    ok(any(x.endswith(".az") for x in multi) and any(x.endswith(".gov") for x in multi), "regional planda hər ölkədən domen götürülür")
a.shutdown(); b.shutdown()
print("KEÇDİ   toplayıcı və korpus axtarışı (%d yoxlama)" % n)
