"""JavaScript ilə qurulan səhifə: render backend, snapshot açarı, verify_report "render": "js" və JS qabığı ipucu."""
import base64
import http.server
import io
import json
import os
import sys
import tempfile
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.dont_write_bytecode = True
import verify_report as V  # noqa: E402
import render_page as RP  # noqa: E402

QUOTE = "2025-ci ildə dövlət rüsumu 15 manat təşkil edir."
BODY = '<html><head><meta charset="utf-8"><title>JS səhifə</title></head><body>' \
       '<div id="root"></div><script>document.addEventListener("DOMContentLoaded",function(){' \
       'var b=atob("%s");var t=new TextDecoder().decode(Uint8Array.from(b,function(c){return c.charCodeAt(0);}));' \
       'document.body.innerHTML="<h1>"+t+"</h1>";});</script>' \
       '<script src="/app.js"></script></body></html>' % base64.b64encode(QUOTE.encode("utf-8")).decode("ascii")
PAGE = BODY.encode("utf-8")


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.split("?")[0] in ("/js.html", "/js2.html"):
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


if not RP.has_backend():
    print("SKIP test_render: JavaScript render backend yoxdur (Playwright/Chrome quraşdırılmayıb)")
    sys.exit(0)

srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
port = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = "http://127.0.0.1:%d/js.html" % port

old_env = {k: os.environ.get(k) for k in ("VERIFY_TODAY", "VERIFY_LEGACY_MD")}
old_snap_dir, old_live = V.SNAP_DIR, V.LIVE
try:
    os.environ["VERIFY_TODAY"] = "2026-11-26"
    V.LIVE = False

    # 1. Statik HTML-də mətn yoxdur, render-də var
    st, static_text, note, raw = V.fetch(URL)
    assert st == 200 and QUOTE not in static_text, (st, static_text[:200], note)
    rst, rhtml, rnote, rfinal = RP.render(URL, timeout=20)
    assert rst == 200 and QUOTE in V.html_to_text(rhtml), (rst, rnote, rfinal, rhtml[:200])
    print("statik mətn yoxdur, render mətni gətirir: OK")

    # 2. Snapshot açarı statik və render üçün fərqlidir
    with tempfile.TemporaryDirectory() as td0:
        V.SNAP_DIR = Path(td0)
        assert V.snap_path(URL, False) != V.snap_path(URL, True), "render arxiv açarı statikdən ayrı olmalıdır"
    print("snapshot açarı ayrıdır: OK")

    # 3. JS qabığı evristikası: normal məqalədə ipucu çıxmır
    article = ("<html><body><article><h1>Bazar icmalı</h1>" +
               "<p>Bu normal statik məqalədir və kifayət qədər görünən mətn ehtiva edir. " * 12 +
               "</article><script src='/analytics.js'></script></body></html>")
    atext = V.html_to_text(article)
    assert not V.looks_js_shell(article, atext), "normal məqalə JS qabığı sayılmamalıdır"
    assert not V.looks_js_only(article, atext), "normal məqalə JS səhifəsi sayılmamalıdır"
    R0 = V.Run(0)
    R0.page = lambda url, render=False: (200, atext, "", article)
    R0.check_source("Göstərici", "99", "http://example.test/article", "mənbədə olmayan sitat 99")
    assert not any('"render": "js"' in p for p in R0.problems), R0.problems
    assert V.looks_js_shell(BODY, V.html_to_text(BODY)), "JS qabığı tanınmalıdır"
    print("JS qabığı evristikası (normal məqalə ipucusuz): OK")

    def run_report(render_js, subdir):
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            reports = base / "reports"
            reports.mkdir(parents=True)
            finding = {"id": "r1", "indicator": "Dövlət rüsumu", "value": "15", "unit": "manat", "period": "2025",
                       "source_url": URL, "quote": QUOTE, "type": "fact", "key": True,
                       "source_tier": 1, "tier_reason": "sınaq rəsmi mənbəyi", "stale_note": "sınaq"}
            if render_js:
                finding["render"] = "js"
            angle_finding = dict(finding, id="a2", indicator="Dövlət rüsumu (ikinci baxış)", key=False,
                                 source_url=URL.replace("/js.html", "/js2.html"))
            fpath = reports / ("%s.findings.json" % subdir)
            fpath.write_text(json.dumps([finding, angle_finding], ensure_ascii=False), encoding="utf-8")
            import subprocess
            r = subprocess.run([sys.executable, str(ROOT / "tests" / "make_factcheck.py"), str(fpath)],
                               capture_output=True, text=True)
            assert r.returncode == 0, r.stderr
            (reports / ("%s.coverage.json" % subdir)).write_text(json.dumps(
                {"type": "other", "items": {"a": {"status": "found"}, "b": {"status": "found"}, "c": {"status": "found"}}},
                ensure_ascii=False), encoding="utf-8")
            (reports / ("%s.critique.json" % subdir)).write_text(json.dumps(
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
            __import__("verify_report").critique_receipt(reports / ("%s.critique.json" % subdir))   # hook-un critic imzasını təqlid edir
            (reports / ("%s.hypotheses.json" % subdir)).write_text(json.dumps({
                "question": "Rüsum nə qədərdir?",
                "hypotheses": [
                    {"id": "H1", "statement": "Rüsum 15 manatdır.", "kind": "main",
                     "refute_if": "Rəsmi mənbə başqa rəqəm göstərərsə.",
                     "predictions": [{"text": "Rüsum 15 manatdır.", "evidence": ["r1"], "result": "contradicts"}],
                     "verdict": "refuted", "note": "Test sübutu əks nəticəni göstərir."},
                    {"id": "H2", "statement": "Rüsum azalır.", "kind": "alternative",
                     "refute_if": "Ardıcıl illər eyni qalarsa.",
                     "predictions": [{"text": "Azalma gözlənilir.", "evidence": [], "result": "inconclusive"}],
                     "verdict": "inconclusive", "note": "Dinamika üçün data tapılmadı."},
                    {"id": "H3", "statement": "Rüsum dəyişmir.", "kind": "null",
                     "refute_if": "Dəyişiklik qeydə alınarsa.",
                     "predictions": [{"text": "Fərq yoxdur.", "evidence": [], "result": "inconclusive"}],
                     "verdict": "inconclusive", "note": "Müqayisə datası yoxdur."}],
                "conclusion": "H1 təkzib olunur, qalanları üçün data yoxdur."}, ensure_ascii=False), encoding="utf-8")
            (reports / ("%s.readings.json" % subdir)).write_text(json.dumps({
                "author": "question-interpreter", "question": "Göstərici nə qədərdir?",
                "single_reason": "Yer, dövr, göstərici və tərif sualda açıq yazılıb.",
                "readings": [{"id": "R1", "reading": "Göstəricinin rəsmi dəyəri nə qədərdir?", "axis": "base",
                              "likelihood": "likely", "changes_answer": "small", "decision": "primary"}],
                "premises": []}, ensure_ascii=False), encoding="utf-8")
            __import__("verify_report").readings_receipt(reports / ("%s.readings.json" % subdir))   # hook-un question-interpreter imzasını təqlid edir
            (reports / ("%s.angles.json" % subdir)).write_text(json.dumps({
                "question": "Dövlət rüsumu nə qədərdir?",
                "angles": [
                    {"id": "A1", "approach": "top_down", "question": "Ümumi göstəricidən payı necə hesablamaq olar?",
                     "findings": ["r1"], "answer": "Rəsmi rüsum təyin olunub.", "status": "answered"},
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
            (reports / ("%s.brainstorm.json" % subdir)).write_text(json.dumps({
                "question": "Dövlət rüsumu nə qədərdir?",
                "ideas": [{"id": "I%d" % (n + 1), "text": _btx[n],
                           "kind": _bk[n], "technique": _bt[n], "selected": n < 6,
                           "used_in": _bu[n] if n < 6 else None,
                           "why": "Seçildi və araşdırma xəttinə bağlandı." if n < 6 else "Təkrar və ya az dəyərlidir, atıldı."}
                          for n in range(15)]}, ensure_ascii=False), encoding="utf-8")
            src = ("# Rüsum\n\nTarix: 2026-11-25\n\n## Xülasə\n"
                   "{{y:2025}}-ci ildə dövlət rüsumu {{fu:r1}} təşkil edir.\n\n"
                   "## Əsas rəqəmlər\n{{key_table}}\n\n"
                   "## Hipotezlər və sınaqlar\n{{hypotheses}}\n\n"
                   "## Fərqli yanaşmalar\n{{angles}}\n\n"
                   "## Tənqid və əks mövqe\n"
                   "Ən zəif fərziyyə tələbin növbəti üç ildə indiki tempdə artacağıdır. Əks mövqe: bazar artıq doymuş ola bilər, "
                   "artım yalnız qiymət artımından gəlir, həcm isə sabitdir. Əsas etirazlar: güclü rəqib qiyməti aşağı sala bilər "
                   "(rədd edildi, rəqibin payı kiçikdir), bazar həcmi tək media mənbəyinə söykənir (qəbul edildi, rəsmi mənbə "
                   "əlavə olundu), mövsümilik nəzərə alınmayıb (qismən).\n")
            spath = reports / ("%s.src.md" % subdir)
            spath.write_text(src, encoding="utf-8")
            r = subprocess.run([sys.executable, str(ROOT / "scripts" / "render_report.py"), str(spath)],
                               capture_output=True, text=True)
            assert r.returncode == 0, (r.stdout, r.stderr)
            r = subprocess.run([sys.executable, str(ROOT / "tests" / "make_attribution.py"), str(spath)],
                               capture_output=True, text=True)
            assert r.returncode == 0, (r.stdout, r.stderr)
            md_path = reports / ("%s.md" % subdir)
            out = io.StringIO()
            rc = V.verify(md_path, delay=0, out=out)
            return rc, out.getvalue()

    rc, out = run_report(True, "withrender")
    assert rc == 0 and "YOXLAMA KEÇDİ" in out, out
    rc, out = run_report(False, "static")
    assert rc == 1 and "SİTAT TAPILMADI" not in out and "SƏHİFƏ JAVASCRIPT" in out, out
    assert 'səhifə JavaScript ilə qurulur; tapıntıya "render": "js" əlavə et' in out, out
    print('verify_report: "render": "js" keçir, olmadan ipucu ilə uğursuz olur: OK')
finally:
    srv.shutdown()
    srv.server_close()
    V.SNAP_DIR, V.LIVE = old_snap_dir, old_live
    for k, v in old_env.items():
        if v is None:
            os.environ.pop(k, None)
        else:
            os.environ[k] = v
print("test_render: OK")
