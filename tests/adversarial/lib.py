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
DEFAULT_SEARCH_LOG = [
    {"sid": "S1", "ts": "2026-12-01T00:00:00+00:00", "query": "bazar həcmi", "lang": "az",
     "engines": ["bing"], "n_results": 1, "top_urls": ["https://example.az/a"], "round": 1},
    {"sid": "S2", "ts": "2026-12-01T00:00:00+00:00", "query": "market size", "lang": "en",
     "engines": ["yandex"], "n_results": 1, "top_urls": ["https://example.org/b"], "round": 1},
]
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
def minimal_claims(src, findings):
    """Token fixture-ları üçün minimal claims.json: extract_claims.py-nin öz məntiqi ilə."""
    sys.path.insert(0, ROOT + "/scripts"); import extract_claims as _EC
    if not isinstance(src, str):
        return {"claims": []}
    return {"claims": _EC.extract_claims(src, findings if isinstance(findings, list) else [])}
def minimal_attribution(claims_doc, verdict="supported", reason="Sitat cümlədəki rəqəmi həmin göstərici, dövr və vahidlə dəstəkləyir.", overrides=None):
    """attribution-judge-in minimal hökm faylı: cid/sentence/findings iddia ilə hərfi eyni."""
    claims = []
    if isinstance(claims_doc, dict):
        claims = claims_doc.get("claims") or []
    elif isinstance(claims_doc, list):
        claims = claims_doc
    elif isinstance(claims_doc, str):
        try:
            claims = (json.loads(claims_doc) or {}).get("claims") or []
        except Exception:
            claims = []
    verdicts = []
    for c in claims:
        v = {"cid": c.get("cid"), "sentence": c.get("sentence"), "findings": list(c.get("findings") or []),
             "verdict": verdict, "reason": reason}
        if overrides and c.get("cid") in overrides:
            v.update(overrides[c.get("cid")])
        verdicts.append(v)
    return {"author": "attribution-judge", "verdicts": verdicts}
def run(name, mdtext, findings, cov=COV, crit=CRIT, proxy=False, expect=None, note="", extra=None):
    extra = dict(extra or {})
    if ".src.md" in extra and ".brainstorm.json" not in extra:   # bütün token fixture-ları dövriyyə əhatəsinə düşür; konkrete hallar öz brainstorm-unu verir (və ya None ilə gizlədir)
        extra[".brainstorm.json"] = minimal_brainstorm()
    if ".src.md" in extra and ".readings.json" not in extra:   # yorum mərhələsi: birmənalı sual; r26 öz faylını verir
        extra[".readings.json"] = minimal_readings()
    d = HERE / "cases" / name / "reports"; shutil.rmtree(d.parent, ignore_errors=True); d.mkdir(parents=True)
    if ".factcheck.json" not in (extra or {}):   # fact-checker-in təsdiqi (yoxlamanın özünü sınayan hallar öz faylını verir)
        for i, f in enumerate(findings):
            if isinstance(f, dict) and f.get("key") and f.get("type") != "estimate" and not f.get("id"):
                f["id"] = "k%d" % i
        fc = [dict({k: f.get(k) for k in ("quote", "value", "unit", "period", "indicator", "country", "source_url")}, id=f["id"], verdict="confirmed", checks={k: True for k in ("indicator", "period", "unit", "country")})
              for f in findings if isinstance(f, dict) and f.get("key") and f.get("type") != "estimate" and isinstance(f.get("quote"), str)]
        (d / (name + ".factcheck.json")).write_text(json.dumps({"author": "fact-checker", "checked": fc}, ensure_ascii=False), encoding="utf-8")
    if ".src.md" in extra and ".claims.json" not in extra and not extra.get("no_claims"):   # token rejimində claims+attribution məcburidir (factcheck kimi); hallar öz faylını verə və ya None/no_claims ilə gizlədə bilər
        extra[".claims.json"] = minimal_claims(extra[".src.md"], findings)
    if ".src.md" in extra and ".attribution.json" not in extra and not extra.get("no_attribution") and extra.get(".claims.json") is not None:
        extra[".attribution.json"] = minimal_attribution(extra.get(".claims.json"))
    (d / (name + ".findings.json")).write_text(json.dumps(findings, ensure_ascii=False, indent=1), encoding="utf-8")
    if cov is not None: (d / (name + ".coverage.json")).write_text(json.dumps(cov, ensure_ascii=False), encoding="utf-8")
    if crit is not None: (d / (name + ".critique.json")).write_text(json.dumps(crit, ensure_ascii=False), encoding="utf-8")
    (d / (name + ".md")).write_text(mdtext, encoding="utf-8")
    for suf, body in ((k, v) for k, v in (extra or {}).items() if k not in ("no_receipt", "no_attribution_receipt", "no_critique_receipt", "no_readings_receipt", "no_attribution", "no_claims", ".search-log.jsonl", "readings_after_sign")):   # məs. {".src.md": "..."} token rejimi üçün; None: faylı yazma
        if body is not None:
            (d / (name + suf)).write_text(body if isinstance(body, str) else json.dumps(body, ensure_ascii=False), encoding="utf-8")
    # axtarış jurnalı: açıq verilməyibsə, boşluqlu (not_found/partial) fixture-lar üçün kiçik log yaz
    data_dir = d.parent / "research-data"
    if ".search-log.jsonl" in (extra or {}):
        lv = extra[".search-log.jsonl"]
        if lv is not None:
            data_dir.mkdir(parents=True, exist_ok=True)
            txt = lv if isinstance(lv, str) else "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in lv)
            (data_dir / "search-log.jsonl").write_text(txt, encoding="utf-8")
    elif any(isinstance(v, dict) and v.get("status") in ("partial", "not_found")
             for v in ((cov or {}).get("items") or {}).values()):
        data_dir.mkdir(parents=True, exist_ok=True)
        (data_dir / "search-log.jsonl").write_text(
            "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in DEFAULT_SEARCH_LOG), encoding="utf-8")
    fcp = d / (name + ".factcheck.json")
    if fcp.exists() and not (extra or {}).get("no_receipt"):   # fact-checker-in Write-ını hook qəbzlə təsdiqləyir; sınaqda bunu təqlid edirik
        sys.path.insert(0, ROOT + "/scripts"); import verify_report as _V; _V.factcheck_receipt(fcp)
    crp = d / (name + ".critique.json")
    if crp.exists() and not (extra or {}).get("no_critique_receipt"):   # critic-in Write-ını hook imzalayır
        sys.path.insert(0, ROOT + "/scripts"); import verify_report as _V; _V.critique_receipt(crp)
    atp = d / (name + ".attribution.json")
    if atp.exists() and not (extra or {}).get("no_attribution_receipt"):   # attribution-judge-in Write-ını hook qəbzlə təsdiqləyir
        sys.path.insert(0, ROOT + "/scripts"); import verify_report as _V; _V.attribution_receipt(atp)
    rdp = d / (name + ".readings.json")
    if rdp.exists() and not (extra or {}).get("no_readings_receipt"):   # question-interpreter-in Write-ını hook imzalayır
        sys.path.insert(0, ROOT + "/scripts"); import verify_report as _V; _V.readings_receipt(rdp)
        tamper = (extra or {}).get("readings_after_sign")
        if tamper is not None:   # əsas agent imzadan sonra faylı dəyişir
            rdp.write_text(json.dumps(tamper, ensure_ascii=False), encoding="utf-8")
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

ANGLES_SECTION = "\n\n## Fərqli yanaşmalar\n\n{{angles}}\n"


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


def ensure_angle_findings(findings):
    """Token sınaqlarında 2 cavablı yanaşmaya 2 unikal tapıntı id-si lazımdır; azdırsa bir nüsxə əlavə olunur.

    İki cavablı yanaşmanın tapıntıları həm fərqli id-li, həm fərqli mənbə səhifəli olmalıdır
    (eyni səhifədən iki tapıntı müstəqil sübut sayılmır), ona görə lazım olanda ilk tapıntının
    eyni məzmunlu ayrıca səhifədə nüsxəsi ikinci tapıntı yerinə əlavə olunur."""
    if not isinstance(findings, list):
        return []
    try:
        findings = json.loads(json.dumps(findings))
    except (TypeError, ValueError):
        findings = list(findings)
    ids = {str(f.get("id")) for f in findings if isinstance(f, dict) and f.get("id") not in (None, "")}
    src = next((f for f in findings if isinstance(f, dict) and f.get("id") not in (None, "")), None)
    if src is None:
        return findings

    def page_of(f):
        return str(f.get("source_url") or "").split("#", 1)[0]

    def distinct_clone(template):
        url = str(template.get("source_url") or "")
        parts = urllib.parse.urlsplit(url) if url else None
        path = parts.path if parts else ""
        if path in PAGES:
            body = PAGES[path][1]
        elif template.get("quote"):
            body = html("<p>%s</p>" % template["quote"]).encode("utf-8")
        else:
            return None
        stem, dot, ext = path.rpartition(".")
        base = stem + "-angle." + ext if dot and stem and "/" not in ext else path.rstrip("/") + "-angle.html"
        new_path, n = base, 2
        while new_path in PAGES and PAGES[new_path][1] != body:
            new_path = "%s%d%s" % (base.rsplit(".", 1)[0], n, "." + base.rsplit(".", 1)[1] if "." in base else "")
            n += 1
        page(new_path, body)
        extra = json.loads(json.dumps(template))
        nid, k = "angle_extra", 2
        while nid in ids:
            nid = "angle_extra%d" % k
            k += 1
        extra["id"] = nid
        extra["key"] = False
        extra["source_url"] = urllib.parse.urlunsplit(
            ((parts.scheme or "http") if parts else "http",
             (parts.netloc if parts and parts.netloc else A.split("://", 1)[-1]), new_path, "", ""))
        return extra

    distinct = []
    for f in findings:
        if isinstance(f, dict) and f.get("id") not in (None, "") and str(f.get("id")) not in {str(x.get("id")) for x in distinct}:
            distinct.append(f)
    if len(distinct) < 2:
        extra = distinct_clone(src) or dict(json.loads(json.dumps(src)), id="angle_extra", key=False)
        return findings + [extra]
    first, second = distinct[0], distinct[1]
    if page_of(first) and page_of(second) and page_of(first) != page_of(second):
        return findings
    extra = distinct_clone(first if page_of(first) else second)
    if extra is None:
        return findings
    findings.insert(findings.index(second), extra)
    return findings


def minimal_readings():
    """Birmənalı sual: bir yorum, əsaslandırma ilə (hesabatda bölmə tələb olunmur)."""
    return {"author": "question-interpreter", "question": "Sınaq sualı nə soruşur?",
            "single_reason": "Yer, dövr, göstərici və tərif sualda açıq yazılıb.",
            "readings": [{"id": "R1", "reading": "Sınaq göstəricisinin rəsmi dəyəri nə qədərdir?", "axis": "base",
                          "likelihood": "likely", "changes_answer": "small", "terms": [], "decision": "primary"}],
            "premises": []}


def minimal_angles(ids="d1"):
    """Token rejimli sınaq hesabatları üçün minimal düzgün angles.json (2 cavablı, 1 qeydli not_found)."""
    if isinstance(ids, dict):
        ids = [ids.get("id")]
    elif isinstance(ids, str):
        ids = [ids]
    elif isinstance(ids, list):
        ids = [str(f.get("id")) if isinstance(f, dict) else str(f) for f in ids]
    else:
        ids = []
    ids = [str(x) for x in ids if x not in (None, "", "None")]
    uniq = []
    for x in ids:
        if x not in uniq:
            uniq.append(x)
    while len(uniq) < 2:
        nxt = "angle_extra" if "angle_extra" not in uniq else "angle_extra2"
        uniq.append(nxt)
    return {
        "question": "Sınaq sualına fərqli yanaşmalarla cavab axtarılır.",
        "angles": [
            {"id": "A1", "approach": "top_down", "question": "Ümumi göstəricidən payı necə hesablamaq olar?",
             "findings": [uniq[0]], "answer": "Əsas rəqəm təyin olunub.", "status": "answered"},
            {"id": "A2", "approach": "bottom_up", "question": "Vahid və məzənnə ilə ayrıca hesablama nə göstərir?",
             "findings": [uniq[1]], "answer": "İkinci müstəqil yoxlama aparılıb.", "status": "answered"},
            {"id": "A3", "approach": "inverse", "question": "Nəticə niyə yanlış və ya şişirdilmiş ola bilər?",
             "findings": [], "answer": "", "status": "not_found",
             "note": "Əks sübut üçün uyğun mənbə tapılmadı."}],
        "rounds": [],
        "triangulation": {"converged": False, "explanation": "Rəqəmli cavab göstərilməyib, trianqulyasiya tətbiq olunmadı."},
    }


def minimal_brainstorm(hyp_ids=("H1", "H2", "H3"), angle_ids=("A1", "A2", "A3"),
                       cov_sections=("market_size", "growth", "segments"),
                       question="Sınaq sualına beyin fırtınası ideyaları."):
    """Token rejimli sınaq hesabatları üçün minimal düzgün brainstorm.json.

    15 ideya, 8 növ, 8 texnika, 6 seçilmiş (counter/risk/assumption daxil),
    hər seçilmişin used_in-i mövcud hipotez/yanaşma/coverage bölməsinə aparır,
    hər atılmışın why-si var."""
    hyp = [str(x) for x in hyp_ids] or ["H1"]
    ang = [str(x) for x in angle_ids] or ["A1"]
    cov = [str(x) for x in cov_sections] or ["market_size"]
    h = lambda i: hyp[i] if i < len(hyp) else hyp[0]
    a = lambda i: ang[i] if i < len(ang) else ang[0]
    c = "coverage:%s" % (cov[0],)
    specs = [
        # (kind, technique, selected, used_in, text, why)
        ("subquestion", "5w1h", True, c,
         "Bazar həcmi hansı təriflə ölçülür və hansı seqmentlər daxildir?",
         "Əhatə bölməsini dəqiqləşdirmək üçün seçildi."),
        ("hypothesis", "five_whys", True, h(0),
         "Artımın əsas sürücüsü qiymət artımıdır, yoxsa həcm artımı?",
         "Rəqib hipotez formalaşdırmaq üçün seçildi."),
        ("angle", "analogy", True, a(0),
         "Oxşar şəhərdə adambaşına göstərici hansı səviyyədədir?",
         "Yanaşma bucağı kimi seçildi."),
        ("counter", "premortem", True, h(1),
         "Nəticə səhv çıxa bilər, çünki artım yalnız qiymət təsiri ola bilər.",
         "Təsdiq qərəzinə qarşı əks fikir kimi seçildi."),
        ("risk", "inversion", True, a(1),
         "Əks ssenari: tənzimləmə dəyişərsə bazar darala bilər.",
         "Risk ssenarisi yanaşmada yoxlanacağı üçün seçildi."),
        ("assumption", "assumption_check", True, h(2),
         "Tələb növbəti ildə indiki templə artacaq fərziyyəsi yoxlanmalıdır.",
         "Gizli fərziyyəni hipotez sınağına bağlamaq üçün seçildi."),
        ("data_source", "first_principles", False, None,
         "Hansı əsas komponentlərin hasili bazar həcmini verir?",
         "Rəsmi statistika ilə əhatə olundu, ayrıca ideya lazım olmadı."),
        ("stakeholder", "stakeholder_map", False, None,
         "Kiçik operatorlar bu dəyişikliyi necə qarşılayır?",
         "Əhatədə saxlanıldı, ayrıca ideya kimi seçilmədi."),
        ("subquestion", "5w1h", False, None,
         "Hansı dövr üçün müqayisə aparılmalıdır?",
         "Birinci ideya ilə eyni alt sualdır, təkrarlandığı üçün atıldı."),
        ("hypothesis", "five_whys", False, None,
         "Mövsümilik artımı izah edə bilərmi?",
         "Proqnoz üçün data yoxdur, hipotez kimi saxlanılmadı."),
        ("angle", "analogy", False, None,
         "Region ölkələri ilə müqayisə nə göstərir?",
         "Uyğun analoq tapılmadı, bucaq kimi seçilmədi."),
        ("risk", "premortem", False, None,
         "Ən böyük uğursuzluq səbəbi nə ola bilər?",
         "Beşinci ideyada əhatə olundu, ayrıca risk kimi yazılmadı."),
        ("data_source", "assumption_check", False, None,
         "Əvvəlki hesabatların tapıntıları hansı bölmələri bağlaya bilər?",
         "Bilik bazasında hazır tapıntı var, yeni mənbəyə ehtiyac yoxdur."),
        ("stakeholder", "stakeholder_map", False, None,
         "Tənzimləyici hansı mövqedədir və qərarı necə izah edir?",
         "Bucaq mövqeləri kifayət qədər əhatə etdi, ayrıca seçilmədi."),
        ("counter", "inversion", False, None,
         "Nəticənin tam əksi hansı dəlillərlə dəstəklənərdi?",
         "Dördüncü ideya əks mövqeni kifayət qədər əhatə edir."),
    ]
    return {
        "question": question,
        "ideas": [
            {"id": "I%d" % (n + 1), "text": text, "kind": kind, "technique": technique,
             "selected": selected, "used_in": used_in, "why": why}
            for n, (kind, technique, selected, used_in, text, why) in enumerate(specs)
        ],
    }
