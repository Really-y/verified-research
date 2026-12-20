import http.server, threading, json, os, subprocess, sys, shutil, urllib.parse, time
from pathlib import Path
import tempfile
HERE = Path(os.environ.get("ADV_OUT") or tempfile.mkdtemp(prefix="adv-"))
ROOT = str(Path(__file__).resolve().parent.parent.parent)
os.environ.setdefault("VERIFIED_RESEARCH_KB", str(HERE / "kb.jsonl"))   # real ~/.claude-u çirkləndirmə
PAGES = {}   # path -> (ctype, bytes) or ("redirect", url)
class Hd(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        p = self.path
        if p.startswith("http"):
            p = urllib.parse.urlsplit(p).path or "/"
        p = p.split("?")[0]
        v = PAGES.get(p)
        if v is None:
            self.send_response(404); self.end_headers(); return
        if v[0] == "redirect":
            self.send_response(302); self.send_header("Location", v[1]); self.end_headers(); return
        self.send_response(200); self.send_header("Content-Type", v[0]); self.end_headers(); self.wfile.write(v[1])
def serve():
    s = http.server.ThreadingHTTPServer(("0.0.0.0", 0), Hd)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s
S = serve(); PORT = S.server_port
A = "http://127.0.0.1:%d" % PORT; L = "http://localhost:%d" % PORT
def page(path, body, ctype="text/html; charset=utf-8"):
    PAGES[path] = (ctype, body if isinstance(body, bytes) else body.encode("utf-8")); return path
def html(p): return "<html><head><meta charset='utf-8'></head><body>%s</body></html>" % p
DIMS = ["market_size","growth","segments","customers","competitors","pricing","channels","regulation","trade","entry_barriers","trends","risks"]
# bu hallar başqa mexanizmləri sınayır: brief.json və bazar həcmi üsulları tələb olunmasın deyə "other"
COV = {"type": "other", "items": {d: {"status": "found"} for d in DIMS[:3]}}
CRIT = {"author": "critic", "assumptions": [{"text": "Tələb növbəti üç ildə indiki tempdə artacaq", "weakest": True}],
 "counter_case": "Bazar artıq doymuş ola bilər: artım yalnız qiymət artımından gəlir.",
 "objections": [{"text": "Güclü rəqib artıq bazardadır və qiyməti aşağı sala bilər", "severity": "high", "response": "rejected", "response_note": "Rəqibin payı kiçikdir və başqa seqmentdə işləyir"},
  {"text": "Bazar həcmi tək media mənbəyinə söykənir", "severity": "medium", "response": "accepted", "response_note": "Rəsmi mənbə ilə təsdiq əlavə olundu"},
  {"text": "Mövsümilik nəzərə alınmayıb", "severity": "low", "response": "partially", "response_note": "Boşluqlar bölməsinə qeyd əlavə olundu"}]}
CRITSEC = "\n## Tənqid və əks mövqe\nƏn zəif fərziyyə tələbin növbəti üç ildə indiki tempdə artacağıdır. Əks mövqe: bazar artıq doymuş ola bilər, artım yalnız qiymət artımından gəlir, həcm isə sabitdir. Əsas etirazlar: güclü rəqib qiyməti aşağı sala bilər (rədd edildi, rəqibin payı kiçikdir), bazar həcmi tək media mənbəyinə söykənir (qəbul edildi, rəsmi mənbə əlavə olundu), mövsümilik nəzərə alınmayıb (qismən).\n"
def fact(ind, value, url, quote, **kw):
    d = {"indicator": ind, "value": value, "period": "2026", "source_url": url, "quote": quote, "type": "fact",
         "source_tier": 1, "tier_reason": "sınaq mənbəyi", "key": True}
    d.update(kw); return {k: v for k, v in d.items() if v is not None}
def md(body, rows, crit=CRITSEC, key="## Əsas rəqəmlər", pre="Tarix: 2026-12-01\n"):
    t = "# Hesabat\n\n%s\n## Xülasə\n%s\n\n%s\n| Göstərici | Dəyər | Mənbə |\n|---|---|---|\n" % (pre, body, key)
    for r in rows: t += "| %s |\n" % " | ".join(r)
    return t + crit
RESULTS = []
def run(name, mdtext, findings, cov=COV, crit=CRIT, proxy=False, expect=None, note="", extra=None):
    d = HERE / "cases" / name / "reports"; shutil.rmtree(d.parent, ignore_errors=True); d.mkdir(parents=True)
    if ".factcheck.json" not in (extra or {}):   # fact-checker-in təsdiqi (yoxlamanın özünü sınayan hallar öz faylını verir)
        for i, f in enumerate(findings):
            if isinstance(f, dict) and f.get("key") and f.get("type") != "estimate" and not f.get("id"):
                f["id"] = "k%d" % i
        fc = [dict({k: f.get(k) for k in ("quote", "value", "unit", "period", "indicator", "country", "source_url")}, id=f["id"], verdict="confirmed", checks={k: True for k in ("indicator", "period", "unit", "country")})
              for f in findings if isinstance(f, dict) and f.get("key") and f.get("type") != "estimate" and isinstance(f.get("quote"), str)]
        (d / (name + ".factcheck.json")).write_text(json.dumps({"author": "fact-checker", "checked": fc}, ensure_ascii=False), encoding="utf-8")
    (d / (name + ".findings.json")).write_text(json.dumps(findings, ensure_ascii=False, indent=1), encoding="utf-8")
    if cov is not None: (d / (name + ".coverage.json")).write_text(json.dumps(cov, ensure_ascii=False), encoding="utf-8")
    if crit is not None: (d / (name + ".critique.json")).write_text(json.dumps(crit, ensure_ascii=False), encoding="utf-8")
    (d / (name + ".md")).write_text(mdtext, encoding="utf-8")
    for suf, body in ((k, v) for k, v in (extra or {}).items() if k != "no_receipt"):   # məs. {".src.md": "..."} token rejimi üçün; None: faylı yazma
        if body is not None:
            (d / (name + suf)).write_text(body if isinstance(body, str) else json.dumps(body, ensure_ascii=False), encoding="utf-8")
    fcp = d / (name + ".factcheck.json")
    if fcp.exists() and not (extra or {}).get("no_receipt"):   # fact-checker-in Write-ını hook qəbzlə təsdiqləyir; sınaqda bunu təqlid edirik
        sys.path.insert(0, ROOT + "/scripts"); import verify_report as _V; _V.factcheck_receipt(fcp)
    env = dict(os.environ, VERIFY_TODAY="2026-12-01", VERIFY_RETRIES="0", VERIFY_LEGACY_MD="1")
    if proxy:
        env["http_proxy"] = env["HTTP_PROXY"] = A; env["no_proxy"] = env["NO_PROXY"] = ""
    try:
        r = subprocess.run([sys.executable, ROOT + "/scripts/verify_report.py", str(d / (name + ".md")), "--delay", "0"],
                           capture_output=True, text=True, env=env, timeout=60)
        out = r.stdout + r.stderr
    except subprocess.TimeoutExpired:
        out = "Traceback: HANG >60s"
    (d.parent / "output.txt").write_text(out, encoding="utf-8")
    res = "PASS" if "YOXLAMA KEÇDİ" in out else ("CRASH" if "Traceback" in out else "REJECT")
    probs = [l.strip()[:150] for l in out.splitlines() if "✘" in l]
    if res == "CRASH": probs = [out.strip().splitlines()[-1][:150]]
    RESULTS.append((name, res, note, probs))
    print("%-7s %-26s %s%s" % (res, name, note, "".join("\n          " + p for p in probs[:3])))
    return res

HYP_SECTION = "\n\n## Hipotezlər və sınaqlar\n\n{{hypotheses}}\n"


def minimal_hypotheses(fid="d1"):
    """Token rejimli sınaq hesabatları üçün minimal düzgün hypotheses.json (bir rədd edilmiş, iki qeyri-müəyyən hipotez)."""
    return {
        "question": "Sınaq sualı hansı hipotezi dəstəkləyir?",
        "hypotheses": [
            {"id": "H1", "statement": "Əsas hipotez sınaq üçün doğrudur.", "kind": "main",
             "refute_if": "Tapıntı əks nəticə göstərərsə.",
             "predictions": [{"text": "Əsas hipotez tapıntı ilə ziddiyyət təşkil edir.",
                              "evidence": [fid], "result": "contradicts"}],
             "verdict": "refuted", "note": "Tapıntı əks istiqaməti göstərir."},
            {"id": "H2", "statement": "Alternativ izah da mümkündür.", "kind": "alternative",
             "refute_if": "Alternativ izahı təsdiqləyən müstəqil sübut tapılarsa.",
             "predictions": [{"text": "Alternativ üçün əlavə data gözlənilir.",
                              "evidence": [], "result": "inconclusive"}],
             "verdict": "inconclusive", "note": "Bu hipotez üçün əlavə data tapılmadı."},
            {"id": "H3", "statement": "Effekt yoxdur (status-kvo).", "kind": "null",
             "refute_if": "Güclü statistik effekt göstərilsə.",
             "predictions": [{"text": "Null hipotez üçün fərq gözlənilmir.",
                              "evidence": [], "result": "inconclusive"}],
             "verdict": "inconclusive", "note": "Fərqi ölçən data yoxdur."}],
        "conclusion": "Sübut H1-i təkzib edir; H2 və H3 üçün data çatışmır, ona görə nəticə qeyri-müəyyəndir.",
    }
