"""Text-fragment mənbə linkləri (#:~:text=): kodlaşdırma, istisnalar, strip, render + tam yoxlama."""
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import verify_report as V


def frag_of(url):
    assert ":~:text=" in url, url
    return url.split(":~:text=", 1)[1]


def decoded_terms(url):
    # ayırıcı vergül kodlanmamışdır; terminlərin içindəki vergül %2C-dir
    return [urllib.parse.unquote(part) for part in frag_of(url).split(",")]


# --- strip_text_fragment
assert V.strip_text_fragment("https://x.az/p#:~:text=hello") == "https://x.az/p"
assert V.strip_text_fragment("https://x.az/p#section:~:text=hello") == "https://x.az/p#section"
assert V.strip_text_fragment("https://x.az/p#section") == "https://x.az/p#section"
assert V.strip_text_fragment("https://x.az/p") == "https://x.az/p"
assert V.strip_text_fragment("https://x.az/p?q=1#:~:text=a&text=b") == "https://x.az/p?q=1"
assert V.strip_text_fragment(None) is None
print("strip_text_fragment: OK")

# --- kodlaşdırma: -, ,, &, boşluqların yığılması
url = V.add_text_fragment("https://x.az/p", "  a-b,   c &\n d  ", {})
term = frag_of(url)
assert term == "a%2Db%2C%20c%20%26%20d", term
assert decoded_terms(url) == ["a-b, c & d"]
assert url.isascii()
print("encoding - , & spaces: OK")

# --- unicode: azərbaycanca (ə), gürcü, kiril
for q in ("Əhali sayı 10 180,8 min nəfər olub əlavə şərh",
          "მოსახლეობა 2025 წელს გაიზარდა საქართველოში",
          "Население выросло в 2025 году, всего 10 180,8"):
    collapsed = re.sub(r"\s+", " ", q).strip()
    u = V.add_text_fragment("https://x.az/p", q, {})
    assert u.isascii(), u
    assert decoded_terms(u) == [collapsed], (u, collapsed)
    if "ə" in q:
        assert "%C9%99" in u       # ə-nin UTF-8 percent kodu
print("unicode (ə/gürcü/kiril): OK")

# --- uzun sitat: textStart,textEnd (ilk/axır 6 söz)
words = ["w%d" % i for i in range(30)]
long_q = " ".join(words)
assert len(re.sub(r"\s+", " ", long_q)) > 80
u = V.add_text_fragment("https://x.az/p", long_q, {})
assert frag_of(u).count(",") == 1, u
assert decoded_terms(u) == [" ".join(words[:6]), " ".join(words[-6:])], decoded_terms(u)
print("long quote start/end: OK")

# --- mövcud #frag və artıq :~:
assert V.add_text_fragment("https://x.az/p#bolme", "qısa sitat burada", {}).startswith("https://x.az/p#bolme:~:text=")
assert V.strip_text_fragment(V.add_text_fragment("https://x.az/p#bolme", "qısa sitat", {})) == "https://x.az/p#bolme"
already = "https://x.az/p#:~:text=old"
assert V.add_text_fragment(already, "yeni sitat", {}) == already
already2 = "https://x.az/p#bolme:~:text=old"
assert V.add_text_fragment(already2, "yeni sitat", {}) == already2
print("existing #frag / :~:: OK")

# --- əlavə olunmayanlar: PDF, JSON/API/CSV/XLSX, arxiv, data_query, sitatsız, no_fragment
q = "qısa sitat burada keçir"
skipped = [
    ("https://x.az/report.pdf", {}),
    ("https://x.az/report.pdf?download=1", {}),
    ("https://x.az/data.json", {}),
    ("https://x.az/data.csv", {}),
    ("https://x.az/data.xlsx", {}),
    ("https://api.example.com/page", {}),
    ("https://www.api.example.com/page", {}),
    ("https://web.archive.org/web/20260101000000/https://x.az/p", {}),
    ("https://x.az/p", {"data_query": {"provider": "imf"}}),
    ("https://x.az/p", {"no_fragment": True}),
    ("https://x.az/p", {"source_page": "https://x.az/report.pdf"}),
]
for u0, f in skipped:
    assert V.add_text_fragment(u0, q, f) == u0, (u0, f)
for empty in ("", "   ", None):
    assert V.add_text_fragment("https://x.az/p", empty, {}) == "https://x.az/p"
# quote tapıntıdan gəlir
assert ":~:text=" in V.add_text_fragment("https://x.az/p", None, {"quote": q})
assert V.add_text_fragment("https://x.az/p", None, {"quote": q, "no_fragment": True}) == "https://x.az/p"
print("PDF/API/archive/no-quote/no_fragment skipped: OK")

# --- fetching fragmenti göndərmir
orig_fetch_once, orig_sleep = V._fetch_once, V.time.sleep
try:
    seen = []
    V._fetch_once = lambda uu, timeout=25, headers=None: (seen.append(uu), (200, "ok", "", ""))[1]
    V.fetch("https://x.az/p#:~:text=hello%20world")
    assert seen == ["https://x.az/p"], seen
finally:
    V._fetch_once, V.time.sleep = orig_fetch_once, orig_sleep
assert ":~:" not in V.safe_url("https://x.az/p#:~:text=hello")
assert V.safe_url("https://x.az/p#:~:text=hello").split("#")[0] == "https://x.az/p"
assert V.host_of("https://x.az/p#:~:text=hello") == "x.az"
assert V.origin_host("https://web.archive.org/web/20260101/https://www.stat.gov.az/x#:~:text=hello") == "www.stat.gov.az"
print("fetch strips fragment: OK")

# arxiv açarı da fragmentdən asılı deyil
orig_snap_dir, orig_live = V.SNAP_DIR, V.LIVE
try:
    with tempfile.TemporaryDirectory() as td:
        V.SNAP_DIR = Path(td)
        assert V.snap_path("https://x.az/p#:~:text=hello") == V.snap_path("https://x.az/p")
        # fetch_snap canlı sorğuya fragmenti vermir
        orig_fetch = V.fetch
        try:
            got = []
            V.fetch = lambda uu, timeout=25, headers=None: (got.append(uu), (200, "mətn 57,4", "", ""))[1] if headers is None else (got.append(uu), (200, "mətn 57,4", "", ""))[1]
            V.LIVE = False
            V.SNAP_USED.clear()
            V.fetch_snap("https://x.az/p#:~:text=hello")
            assert got == ["https://x.az/p"], got
            V.fetch_snap("https://x.az/p#:~:text=hello")   # ikinci oxuma arxivdən
            assert got == ["https://x.az/p"], got
            assert "https://x.az/p" in V.SNAP_USED, V.SNAP_USED
        finally:
            V.fetch = orig_fetch
            V.SNAP_USED.clear()
finally:
    V.SNAP_DIR, V.LIVE = orig_snap_dir, orig_live
print("snapshot/fetch_snap strips fragment: OK")

# --- key_table: HTML-ə fragment, PDF-ə yox
f_html = {"id": "a", "key": True, "indicator": "Göstərici", "value": "57,4", "unit": "mlrd", "period": "2023",
          "source_url": "https://x.az/p", "quote": q, "type": "fact"}
f_pdf = dict(f_html, id="b", source_url="https://x.az/r.pdf")
f_noq = dict(f_html, id="c", source_url="https://x.az/noq", quote="")
table = V.key_table([f_html, f_pdf, f_noq])
assert "https://x.az/p#:~:text=" in table, table
assert "https://x.az/r.pdf#:~:" not in table and "(https://x.az/r.pdf)" in table, table
assert "(https://x.az/noq)" in table, table
print("key_table: OK")

# --- end-to-end: token rejimi render + tam verifier
import http.server
import threading

QUOTE = "2023-cü ildə dövriyyə 57,4 milyard manat olub."
PAGE = ("<html><head><meta charset='utf-8'></head><body><p>%s</p></body></html>" % QUOTE).encode("utf-8")


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.split("?")[0] in ("/stat.html", "/stat2.html"):
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(PAGE)))
            self.end_headers()
            self.wfile.write(PAGE)
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, *a):
        pass


srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
port = srv.server_address[1]
thread = threading.Thread(target=srv.serve_forever, daemon=True)
thread.start()
old_env = {k: os.environ.get(k) for k in ("VERIFY_TODAY", "VERIFY_LEGACY_MD", "VERIFIED_RESEARCH_KB")}
old_snap_dir, old_live = V.SNAP_DIR, V.LIVE
try:
    os.environ["VERIFY_TODAY"] = "2026-11-26"
    os.environ["VERIFIED_RESEARCH_KB"] = str(Path(tempfile.mkdtemp(prefix="kb-frag-")) / "kb.jsonl")
    os.environ.pop("VERIFY_LEGACY_MD", None)
    V.LIVE = False
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        reports = base / "reports"
        reports.mkdir(parents=True)
        source_url = "http://127.0.0.1:%d/stat.html" % port
        finding = {"id": "d1", "indicator": "Dövriyyə", "value": "57,4", "unit": "mlrd manat", "period": "2023",
                   "source_url": source_url, "quote": QUOTE, "type": "fact", "key": True,
                   "source_tier": 1, "tier_reason": "sınaq mənbəyi", "stale_note": "sınaq"}
        angle_finding = dict(finding, id="a2", indicator="Dövriyyə (ikinci baxış)", key=False,
                             source_url=source_url.replace("/stat.html", "/stat2.html"))
        fpath = reports / "e2e.findings.json"
        fpath.write_text(json.dumps([finding, angle_finding], ensure_ascii=False), encoding="utf-8")
        # make_factcheck.py naxışı: factcheck.json + qəbz
        r = subprocess.run([sys.executable, str(ROOT / "tests" / "make_factcheck.py"), str(fpath)],
                           capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        (reports / "e2e.coverage.json").write_text(json.dumps(
            {"type": "other", "items": {"a": {"status": "found"}, "b": {"status": "found"}, "c": {"status": "found"}}},
            ensure_ascii=False), encoding="utf-8")
        (reports / "e2e.critique.json").write_text(json.dumps(
            {"author": "critic",
             "assumptions": [{"text": "Tələb növbəti üç ildə indiki tempdə artacaq", "weakest": True},
                             {"text": "Tənzimləmə dəyişməyəcək"}],
             "counter_case": "Bazar artıq doymuş ola bilər: artım yalnız qiymət artımından gəlir, həcm sabitdir.",
             "objections": [
                 {"text": "Güclü rəqib artıq bazardadır və qiyməti aşağı sala bilər", "severity": "high",
                  "response": "rejected", "response_note": "Rəqibin payı kiçikdir və başqa seqmentdə işləyir"},
                 {"text": "Bazar həcmi tək media mənbəyinə söykənir", "severity": "medium",
                  "response": "accepted", "response_note": "Rəsmi mənbə ilə təsdiq əlavə olundu, hər iki rəqəm göstərilir"},
                 {"text": "Mövsümilik nəzərə alınmayıb", "severity": "low",
                  "response": "partially", "response_note": "Boşluqlar bölməsinə qeyd əlavə olundu, data tapılmadı"}]},
            ensure_ascii=False), encoding="utf-8")
        __import__("verify_report").critique_receipt(reports / "e2e.critique.json")   # hook-un critic imzasını təqlid edir
        (reports / "e2e.hypotheses.json").write_text(json.dumps({
            "question": "Dövriyyə nə qədərdir?",
            "hypotheses": [
                {"id": "H1", "statement": "Dövriyyə 57,4 mlrd manatdır.", "kind": "main",
                 "refute_if": "Mənbə başqa rəqəm göstərərsə.",
                 "predictions": [{"text": "Dövriyyə böyükdür.", "evidence": ["d1"], "result": "contradicts"}],
                 "verdict": "refuted", "note": "Sınaq sübutu əks nəticəni göstərir."},
                {"id": "H2", "statement": "Dövriyyə azalır.", "kind": "alternative",
                 "refute_if": "Ardıcıl artım görünərsə.",
                 "predictions": [{"text": "Azalma gözlənilir.", "evidence": [], "result": "inconclusive"}],
                 "verdict": "inconclusive", "note": "Dinamika üçün data tapılmadı."},
                {"id": "H3", "statement": "Dövriyyə dəyişmir.", "kind": "null",
                 "refute_if": "Dəyişiklik qeydə alınarsa.",
                 "predictions": [{"text": "Fərq yoxdur.", "evidence": [], "result": "inconclusive"}],
                 "verdict": "inconclusive", "note": "Müqayisə datası yoxdur."}],
            "conclusion": "H1 təkzib olunur, qalanları üçün data yoxdur."}, ensure_ascii=False), encoding="utf-8")
        (reports / "e2e.angles.json").write_text(json.dumps({
            "question": "Pərakəndə ticarət dövriyyəsi nə qədərdir?",
            "angles": [
                {"id": "A1", "approach": "top_down", "question": "Ümumi göstəricidən payı necə hesablamaq olar?",
                 "findings": ["d1"], "answer": "Rəsmi dövriyyə təyin olunub.", "status": "answered"},
                {"id": "A2", "approach": "bottom_up", "question": "Ayrıca hesablama hansı nəticəni verir?",
                 "findings": ["a2"], "answer": "İkinci yoxlama aparılıb.", "status": "answered"},
                {"id": "A3", "approach": "inverse", "question": "Nəticə niyə yanlış ola bilər?",
                 "findings": [], "answer": "", "status": "not_found",
                 "note": "Əks sübut üçün uyğun mənbə tapılmadı."}],
            "rounds": [],
            "triangulation": {"converged": False, "explanation": "Rəqəmli cavab göstərilməyib, trianqulyasiya tətbiq olunmadı."},
        }, ensure_ascii=False), encoding="utf-8")
        _bk = ["subquestion", "hypothesis", "angle", "counter", "risk", "assumption", "data_source",
               "stakeholder", "subquestion", "hypothesis", "angle", "risk", "data_source", "stakeholder", "counter"]
        _bt = ["5w1h", "five_whys", "analogy", "premortem", "inversion", "assumption_check",
               "first_principles", "stakeholder_map", "5w1h", "five_whys", "analogy", "premortem",
               "first_principles", "stakeholder_map", "inversion"]
        _bu = ["coverage:a", "H1", "A1", "H2", "A2", "H3"]
        _btx = ["Bazar həcmi hansı təriflə ölçülür və hansı seqmentlər daxildir?",
                "Artımın əsas sürücüsü qiymət artımıdır, yoxsa həcm artımı?",
                "Oxşar şəhərdə adambaşına göstərici hansı səviyyədədir?",
                "Nəticə səhv çıxa bilər, çünki artım yalnız qiymət təsiri ola bilər.",
                "Əks ssenari: tənzimləmə dəyişərsə bazar darala bilər.",
                "Tələb növbəti ildə indiki templə artacaq fərziyyəsi yoxlanmalıdır.",
                "Hansı əsas komponentlərin hasili bazar həcmini verir?",
                "Kiçik operatorlar bu dəyişikliyi necə qarşılayır?",
                "Hansı dövr üçün müqayisə aparılmalıdır?",
                "Mövsümilik artımı izah edə bilərmi?",
                "Region ölkələri ilə müqayisə nə göstərir?",
                "Ən böyük uğursuzluq səbəbi nə ola bilər?",
                "Əvvəlki hesabatların tapıntıları hansı bölmələri bağlaya bilər?",
                "Tənzimləyici hansı mövqedədir və qərarı necə izah edir?",
                "Nəticənin tam əksi hansı dəlillərlə dəstəklənərdi?"]
        (reports / "e2e.brainstorm.json").write_text(json.dumps({
            "question": "Pərakəndə ticarət dövriyyəsi nə qədərdir?",
            "ideas": [{"id": "I%d" % (n + 1), "text": _btx[n],
                       "by": ("asker", "skeptic", "insider", "outsider", "after_findings")[n % 5], "kind": _bk[n], "technique": _bt[n], "selected": n < 6,
                       "used_in": _bu[n] if n < 6 else None,
                       "why": "Seçildi və araşdırma xəttinə bağlandı." if n < 6 else "Təkrar və ya az dəyərlidir, atıldı."}
                      for n in range(15)]}, ensure_ascii=False), encoding="utf-8")
        src = ("# Pərakəndə ticarət\n\nTarix: 2026-11-25\n\n## Xülasə\n"
               "{{y:2023}}-cü ildə dövriyyə {{fu:d1}} olub.\n\n## Əsas rəqəmlər\n{{key_table}}\n\n"
               "## Hipotezlər və sınaqlar\n{{hypotheses}}\n\n"
               "## Fərqli yanaşmalar\n{{angles}}\n\n"
               "## Tənqid və əks mövqe\n"
               "Ən zəif fərziyyə tələbin növbəti üç ildə indiki tempdə artacağıdır. Əks mövqe: bazar artıq doymuş ola bilər, "
               "artım yalnız qiymət artımından gəlir, həcm isə sabitdir. Əsas etirazlar: güclü rəqib qiyməti aşağı sala bilər "
               "(rədd edildi, rəqibin payı kiçikdir), bazar həcmi tək media mənbəyinə söykənir (qəbul edildi, rəsmi mənbə "
               "əlavə olundu), mövsümilik nəzərə alınmayıb (qismən).\n")
        spath = reports / "e2e.src.md"
        spath.write_text(src, encoding="utf-8")
        r = subprocess.run([sys.executable, str(ROOT / "scripts" / "render_report.py"), str(spath)],
                           capture_output=True, text=True)
        assert r.returncode == 0, (r.stdout, r.stderr)
        r = subprocess.run([sys.executable, str(ROOT / "tests" / "make_attribution.py"), str(spath)],
                           capture_output=True, text=True)
        assert r.returncode == 0, (r.stdout, r.stderr)
        md_path = reports / "e2e.md"
        md = md_path.read_text(encoding="utf-8")
        links = re.findall(r"\]\((https?://[^)\s]+)\)", md)
        frag_links = [x for x in links if ":~:text=" in x]
        assert frag_links, md
        print("example rendered link: %s" % frag_links[0])
        assert V.strip_text_fragment(frag_links[0]) == source_url, frag_links[0]
        assert decoded_terms(frag_links[0]) == [QUOTE], decoded_terms(frag_links[0])
        out = io.StringIO()
        rc = V.verify(md_path, delay=0, out=out)
        text = out.getvalue()
        assert rc == 0 and "YOXLAMA KEÇDİ" in text, text
        # bilik bazası: keçən token hesabatı yan fayl yazır və indeksə düşür
        assert (reports / "e2e.verified.json").exists(), "verified sidecar yoxdur"
        kbp = Path(os.environ["VERIFIED_RESEARCH_KB"])
        assert kbp.exists() and '"report": "e2e"' in kbp.read_text(encoding="utf-8").replace('"report":"', '"report": "'), kbp
        print("bilik bazası e2e: OK")
        # bloklamayan siqnal keçən hesabatı uğursuz etmir (scripts/signals.py)
        hist = reports / ".e2e.history.json"
        assert '"d1"' in hist.read_text(encoding="utf-8"), "render tarixçə yazmadı"
        hist.write_text(json.dumps({"cited": {"köhnə": {"indicator": "Köhnə göstərici", "value": "12"}}}), encoding="utf-8")
        out = io.StringIO()
        assert V.verify(md_path, delay=0, out=out) == 0 and "İTMİŞ FAKT: Köhnə göstərici" in out.getvalue(), out.getvalue()
        q = (reports / "e2e.quality.md").read_text(encoding="utf-8").split("\n")
        assert q[0].startswith("<!-- verified-research: ok") and "olmayan fakt: 1" in q[1], q[:3]
        assert out.getvalue().rstrip().split("\n")[-1] == q[1]
        print("bloklamayan siqnallar e2e: OK")
finally:
    srv.shutdown()
    srv.server_close()
    V.SNAP_DIR, V.LIVE = old_snap_dir, old_live
    for k, v in old_env.items():
        if v is None:
            os.environ.pop(k, None)
        else:
            os.environ[k] = v
print("end-to-end token render + verifier: OK")
print("test_fragments: OK")
