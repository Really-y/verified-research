"""next_round.py sınaqları: sınanmamış dillər, istifadə olunmamış rəsmi sayt,
tək-domen bayrağı, ayrılan yanaşmalar, determinizm; verify_report mənbə
müxtəlifliyi statistikası (helper + quality.md inteqrasiyası)."""
import http.server
import json
import os
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.dont_write_bytecode = True
import next_round as NR  # noqa: E402
import verify_report as V  # noqa: E402

SCRIPT = str(ROOT / "scripts" / "next_round.py")


def _run_next_round(work, stem, extra_env=None, args=()):
    env = dict(os.environ)
    env.pop("VERIFIED_RESEARCH_SEARCH_LOG", None)
    if extra_env:
        env.update(extra_env)
    return subprocess.run([sys.executable, SCRIPT, stem, *args],
                          capture_output=True, text=True, cwd=str(work), env=env)


def write_fixture(work):
    reports = work / "reports"
    reports.mkdir(parents=True, exist_ok=True)
    (reports / "sample.coverage.json").write_text(json.dumps({
        "type": "other",
        "items": {
            "market_size": {"status": "partial", "searched": ["yer 1", "yer 2"],
                            "languages": ["az"], "searched_refs": ["S1"]},
            "growth": {"status": "not_found", "searched": ["yer 1", "yer 2"],
                       "languages": ["az"], "searched_refs": ["S1"]},
            "trade": {"status": "found", "finding_ids": ["f2", "f3"]},
            "pricing": {"status": "found", "finding_ids": ["f4"]},
            "risks": {"status": "found"},
        }}, ensure_ascii=False), encoding="utf-8")
    (reports / "sample.findings.json").write_text(json.dumps([
        {"id": "f1", "indicator": "Bazar həcmi", "value": "100", "value_num": 100,
         "unit": "mln manat", "country": "AZ", "period": "2024", "source_url": "https://www.stat.gov.az/a.html",
         "quote": "Bazar həcmi 100 mln manatdır.", "type": "fact", "section": "market_size"},
        {"id": "f2", "indicator": "Xarici ticarət", "value": "300", "value_num": 300,
         "unit": "mln manat", "country": "AZ", "period": "2024", "source_url": "https://www.stat.gov.az/b.html",
         "quote": "Xarici ticarət 300 mln manatdır.", "type": "fact", "section": "trade"},
        {"id": "f3", "indicator": "Gömrük idxalı", "value": "310", "value_num": 310,
         "unit": "mln manat", "country": "AZ", "period": "2024", "source_url": "https://customs.gov.az/c.html",
         "quote": "Gömrük idxalı 310 mln manatdır.", "type": "fact", "section": "trade"},
        {"id": "f4", "indicator": "Orta qiymət", "value": "50", "value_num": 50,
         "unit": "manat", "country": "AZ", "period": "2024", "source_url": "https://www.stat.gov.az/d.html",
         "quote": "Orta qiymət 50 manatdır.", "type": "fact"},
    ], ensure_ascii=False), encoding="utf-8")
    (reports / "sample.angles.json").write_text(json.dumps({
        "question": "Bazar həcmi nə qədərdir?",
        "angles": [
            {"id": "A1", "approach": "top_down", "question": "Ümumi dövriyyədən bazar həcmi necədir?",
             "answer_id": "f1", "status": "answered", "findings": ["f1"]},
            {"id": "A2", "approach": "bottom_up", "question": "Aşağıdan yuxarı bazar həcmi necədir?",
             "answer_id": "f2", "status": "answered", "findings": ["f2"]}],
        "rounds": [],
        "triangulation": {"converged": False,
                          "explanation": "A1 və A2 arasında böyük fərq var, təkrar yoxlama lazımdır."},
    }, ensure_ascii=False), encoding="utf-8")
    (reports / "sample.brief.json").write_text(json.dumps({
        "decision": "Sınaq qərarı üçün bazar araşdırması aparılır.",
        "criteria": ["bazar həcmi"], "critical_unknowns": []}, ensure_ascii=False), encoding="utf-8")
    log_dir = work / "research-data"
    log_dir.mkdir(parents=True, exist_ok=True)
    (log_dir / "search-log.jsonl").write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in [
        {"sid": "S1", "ts": "2026-12-01T00:00:00+00:00", "query": "bazar həcmi", "lang": "az",
         "engines": ["bing"], "n_results": 1, "top_urls": ["https://www.stat.gov.az/x"], "round": 1},
        {"sid": "S2", "ts": "2026-12-01T00:00:00+00:00", "query": "pərakəndə ticarət", "lang": "az",
         "engines": ["bing"], "n_results": 1, "top_urls": ["https://www.stat.gov.az/y"], "round": 2},
    ]) + "\n", encoding="utf-8")
    src_dir = log_dir / "sources"
    src_dir.mkdir(parents=True, exist_ok=True)
    (src_dir / "AZ.md").write_text(
        "# Azərbaycan (AZ)\n\n"
        "| Qurum | URL | Hansı data |\n|---|---|---|\n"
        "| Dövlət Statistika Komitəsi | https://www.stat.gov.az | statistika |\n"
        "| İqtisadiyyat Nazirliyi | https://economy.gov.az | siyasət |\n"
        "| Mərkəzi Bank | https://www.cbar.az | maliyyə |\n", encoding="utf-8")


with tempfile.TemporaryDirectory() as td0:
    work = Path(td0)
    write_fixture(work)

    r = _run_next_round(work, "reports/sample", args=("--json",))
    assert r.returncode == 0, (r.returncode, r.stderr)
    plan = json.loads(r.stdout)
    secs = {s["section"]: s for s in plan["sections"]}

    # partial/not_found bölmələr + found amma tək-domen (pricing); trade (2 domen) və risks yoxdur
    assert set(secs) == {"market_size", "growth", "pricing"}, sorted(secs)

    ms = secs["market_size"]
    assert "az" in ms["languages_searched"], ms
    assert "en" in ms["languages_untried"] and "ru" in ms["languages_untried"], ms
    assert "az" not in ms["languages_untried"], ms
    assert ms["single_domain"] is True and ms["domains"] == ["stat.gov.az"], ms
    assert 2 <= len(ms["queries"]) <= 4, ms["queries"]
    assert {q["lang"] for q in ms["queries"]} >= {"en", "ru"}, ms["queries"]
    assert any(str(q["query"]).startswith("site:economy.gov.az") for q in ms["queries"]), ms["queries"]
    assert all(q.get("lang") and q.get("query") for q in ms["queries"]), ms["queries"]

    assert set(secs["growth"]["languages_untried"]) >= {"en", "ru"}, secs["growth"]
    assert secs["pricing"]["single_domain"] is True and secs["pricing"]["domains"] == ["stat.gov.az"], secs["pricing"]

    unused_hosts = {s["host"] for s in plan["unused_official_sites"]}
    assert "economy.gov.az" in unused_hosts and any(h.endswith("cbar.az") for h in unused_hosts), unused_hosts
    assert "stat.gov.az" not in unused_hosts and "customs.gov.az" not in unused_hosts, unused_hosts
    assert plan["countries"] == ["AZ"] and "az" in plan["country_languages"], plan
    assert plan["saturation_global"] and plan["saturation_global"]["saturated"] is True, plan["saturation_global"]

    assert plan["diverging_angles"] == ["A1", "A2"], plan["diverging_angles"]
    # A1 market_size-ə bağlıdır (bölmənin sorğularındadır), A2 qlobal təkrar yoxlamadadır
    assert secs["market_size"]["diverging_angles"] == ["A1"], secs["market_size"]
    assert any("A1" in q["reason"] for q in ms["queries"]), ms["queries"]
    recheck_ids = {x["id"] for x in plan["diverging_rechecks"]}
    assert recheck_ids == {"A2"}, plan["diverging_rechecks"]
    assert all(x["query"] and x["lang"] for x in plan["diverging_rechecks"]), plan["diverging_rechecks"]
    print("next_round json (untried en/ru, unused site, single-domain, diverging): OK")

    # determinizm: iki iş eyni baytları verir
    r2 = _run_next_round(work, "reports/sample", args=("--json",))
    assert r2.returncode == 0 and r2.stdout == r.stdout, "JSON deterministik deyil"
    m1 = _run_next_round(work, "reports/sample")
    m2 = _run_next_round(work, "reports/sample")
    assert m1.returncode == 0 and m1.stdout == m2.stdout, "Markdown deterministik deyil"
    md = m1.stdout
    assert "## market_size (partial)" in md, md
    assert "Sınanmamış dillər: en, ru" in md, md
    assert "Tək domen: stat.gov.az" in md, md
    assert "## pricing (found)" in md and "## trade" not in md, md
    assert "economy.gov.az" in md and "[ru]" in md, md
    print("next_round markdown + determinism: OK")

    # jurnal söndürülübsə də kod 0, dillər əhatədən götürülür
    r3 = _run_next_round(work, "reports/sample", extra_env={"VERIFIED_RESEARCH_SEARCH_LOG": "off"}, args=("--json",))
    assert r3.returncode == 0, (r3.returncode, r3.stderr)
    plan3 = json.loads(r3.stdout)
    assert plan3["log_found"] is False and plan3["saturation_global"] is None, plan3
    secs3 = {s["section"]: s for s in plan3["sections"]}
    assert set(secs3["market_size"]["languages_untried"]) >= {"en", "ru"}, secs3["market_size"]
    print("next_round log off: OK")

    # olmayan stem də kod 0 və boş plan
    r4 = _run_next_round(work, "reports/ghost", args=("--json",))
    assert r4.returncode == 0 and json.loads(r4.stdout)["coverage_found"] is False, r4.stdout
    print("next_round missing coverage: OK")


# --- mənbə müxtəlifliyi: helper birbaşa ---
fs = [
    {"id": "a", "type": "fact", "source_url": "https://www.stat.gov.az/x", "section": "market_size"},
    {"id": "b", "type": "fact", "source_url": "https://news.stat.gov.az/y", "section": "market_size"},
    {"id": "c", "type": "fact", "source_url": "https://customs.gov.az/z", "section": "trade"},
    {"id": "e", "type": "fact", "source_url": "https://www.stat.gov.az/w"},
    {"id": "d", "type": "estimate"},
]
dv = V.source_diversity_stats(fs, {"market_size": {}, "trade": {}, "growth": {}})
assert dv["domains"] == 2 and dv["facts"] == 4, dv
assert dv["top_domain"] == "stat.gov.az" and dv["top_count"] == 3 and dv["top_share"] == 0.75, dv
assert dv["per_section"] == {"growth": 0, "market_size": 1, "trade": 1}, dv
assert dv["linked"] is True, dv
# registrable: ikinci səviyyə sonluqlarında üç etiket
assert V.registrable("www.stat.gov.az") == "stat.gov.az"
assert V.registrable("news.bbc.co.uk") == "bbc.co.uk"
assert V.registrable("www.tuik.gov.tr") == "tuik.gov.tr"
assert V.registrable("a.b.gov.ge") == "b.gov.ge"
assert V.registrable("loja.example.com.br") == "example.com.br"
assert V.registrable("data.go.id") == "data.go.id"
# next_round registrable-i ilə uyğunluq
assert NR.registrable("news.bbc.co.uk") == "bbc.co.uk" and NR.registrable("a.b.gov.ge") == "b.gov.ge"
print("source diversity helper: OK")


# --- quality.md inteqrasiyası: minimal legacy hesabat (run_tests.sh good halı kimi) ---
class _Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        body = self.server.page.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


with tempfile.TemporaryDirectory() as td0:
    w = Path(td0)
    (w / "site").mkdir()
    (w / "reports").mkdir()
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    srv.page = ("<html><head><meta charset='utf-8'></head><body>"
                "<p>2023-cü ildə pərakəndə ticarət dövriyyəsi 57,4 milyard manat təşkil etmişdir.</p>"
                "<p>Ölkə əhalisinin sayı 10 180,8 min nəfər olmuşdur.</p></body></html>")
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        base = "http://127.0.0.1:%d" % srv.server_port
        dims = ["market_size", "growth", "segments", "customers", "competitors", "pricing",
                "channels", "regulation", "trade", "entry_barriers", "trends", "risks"]
        items = {d: {"status": "found"} for d in dims}
        items["market_size"] = {"status": "partial", "searched": ["sınaq: rəsmi statistika", "sınaq: sahə assosiasiyası"],
                                "languages": ["az", "en"]}
        (w / "reports" / "mini.coverage.json").write_text(
            json.dumps({"type": "market", "items": items}, ensure_ascii=False), encoding="utf-8")
        (w / "reports" / "mini.brief.json").write_text(json.dumps({
            "decision": "Sınaq şirkəti bu bazara girib-girməyəcəyinə qərar verir",
            "criteria": ["bazar həcmi", "artım"],
            "critical_unknowns": [{"question": "Bazar nə qədərdir?", "section": "market_size",
                                    "answer": "sınaq: rəsmi dövriyyə"}]}, ensure_ascii=False), encoding="utf-8")
        (w / "reports" / "mini.critique.json").write_text(json.dumps({
            "author": "critic",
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
        (w / "reports" / "mini.findings.json").write_text(json.dumps([
            {"id": "f1", "indicator": "Pərakəndə ticarət dövriyyəsi", "value": "57,4", "unit": "mlrd manat",
             "period": "2023", "source_url": base + "/stat.html",
             "quote": "2023-cü ildə pərakəndə ticarət dövriyyəsi 57,4 milyard manat təşkil etmişdir.",
             "accessed": "2026-11-25", "confidence": "yüksək", "type": "fact", "source_tier": 1,
             "tier_reason": "sınaq mənbəyi", "stale_note": "sınaq", "key": True, "section": "market_size"},
            {"id": "f2", "indicator": "Əhali", "value": "10 180,8", "unit": "min nəfər", "period": "2023",
             "source_url": base + "/stat.html", "quote": "Ölkə əhalisinin sayı 10 180,8 min nəfər olmuşdur.",
             "type": "fact", "source_tier": 1, "tier_reason": "sınaq mənbəyi", "stale_note": "sınaq",
             "key": True, "section": "market_size"},
            {"indicator": "Adambaşına dövriyyə", "value": "5 638", "unit": "manat", "type": "estimate",
             "formula": "57,4 mlrd / 10 180,8 min", "calc": "57.4e9 / 10180.8e3",
             "inputs": ["57,4", "10 180,8"]},
        ], ensure_ascii=False), encoding="utf-8")
        (w / "reports" / "mini.md").write_text(
            "# Pərakəndə ticarət\n\nTarix: 2026-11-25\n\n## Xülasə\n"
            "2023-cü ildə dövriyyə 57,4 mlrd manat olub. Adambaşına TƏXMİN 5 638 manat.\n\n"
            "## Əsas rəqəmlər\n| Göstərici | Dəyər | Dövr | Mənbə | Etibarlılıq |\n|---|---|---|---|---|\n"
            "| Dövriyyə | 57,4 mlrd manat | 2023 | [DSK](%s/stat.html) | yüksək |\n"
            "| Əhali | 10 180,8 min | 2023 | [DSK](%s/stat.html) | yüksək |\n"
            "| Adambaşına dövriyyə (TƏXMİN) | 5 638 manat | 2023 | hesablama | orta |\n"
            "\n## Tənqid və əks mövqe\n"
            "Ən zəif fərziyyə tələbin növbəti üç ildə indiki tempdə artacağıdır. Əks mövqe: bazar artıq doymuş ola bilər, "
            "artım yalnız qiymət artımından gəlir, həcm isə sabitdir. Əsas etirazlar: güclü rəqib qiyməti aşağı sala bilər "
            "(rədd edildi, rəqibin payı kiçikdir), bazar həcmi tək media mənbəyinə söykənir (qəbul edildi, rəsmi mənbə "
            "əlavə olundu), mövsümilik nəzərə alınmayıb (qismən).\n" % (base, base), encoding="utf-8")
        for helper, target in (("make_factcheck.py", w / "reports" / "mini.findings.json"),
                               ("make_critique_receipt.py", w / "reports" / "mini.critique.json")):
            h = subprocess.run([sys.executable, str(ROOT / "tests" / helper), str(target)],
                               capture_output=True, text=True, cwd=str(w))
            assert h.returncode == 0, (helper, h.stderr)
        env = dict(os.environ, VERIFY_LEGACY_MD="1", VERIFY_TODAY="2026-11-26", VERIFY_RETRIES="0",
                   VERIFIED_RESEARCH_KB=str(w / "kb.jsonl"))
        env.pop("VERIFIED_RESEARCH_SEARCH_LOG", None)
        v = subprocess.run([sys.executable, str(ROOT / "scripts" / "verify_report.py"),
                            "reports/mini.md", "--delay", "0"],
                           capture_output=True, text=True, cwd=str(w), env=env)
        out = v.stdout + v.stderr
        assert v.returncode == 0, (v.returncode, out)
        quality = (w / "reports" / "mini.quality.md").read_text(encoding="utf-8")
        assert "## Mənbə müxtəlifliyi" in quality, quality
        assert "- Fərqli registrable domenlər: 1" in quality, quality
        assert "- Fakt tapıntıları: 2" in quality, quality
        assert "- Ən böyük pay: 127.0.0.1 (2/2, 100%)" in quality, quality
        assert "market_size: 1" in quality, quality
        print("quality.md diversity section (verify integration): OK")
    finally:
        srv.shutdown()

# Real sessiyadan (ge_market): müqayisə ölkəsi hədəf sayılmır; elan saytı və əlçatmaz sayt rəsmi sayt kimi təklif olunmur;
# sorğu mövzusu ingiliscə açar yox, ölçünün təsviridir.
import next_round as NR
fs = [{"country": "GE"}] * 20 + [{"country": "AZ"}] * 2 + [{"country": "AM"}]
assert NR.country_codes(fs, {}) == ["GE"], NR.country_codes(fs, {})
assert NR.country_codes(fs, {"countries": ["ge", "az"]}) == ["AZ", "GE"]
with tempfile.TemporaryDirectory() as td:
    mp = Path(td) / "XX.md"
    mp.write_text("| Qurum | URL | Data | Səviyyə | Status |\n|---|---|---|---|---|\n"
                  "| Stat | https://stat.xx | əhali | 1 | işləyir |\n"
                  "| Elan | https://elan.xx | qiymət | 6 | işləyir |\n"
                  "| Bank | https://bank.xx | kredit | 1 | əlçatmaz (403) |\n", encoding="utf-8")
    hosts = [e["host"] for e in NR.parse_country_map(mp)]
    assert hosts == ["stat.xx"], hosts
assert NR.section_label("entry_barriers", {}, {}).startswith("Kapital"), NR.section_label("entry_barriers", {}, {})
assert NR.section_label("x_y", {"question": "Nə qədər?"}, {}) == "Nə qədər?"
print("real-session fixes (countries, map tiers, labels): OK")

# Müstəqil rəy (4-cü dövrə): səviyyə/status yalnız öz sütunundan; atılan sayt mətndə qayıtmır; yanaşma cədvəli etiket deyil
with tempfile.TemporaryDirectory() as td:
    mp = Path(td) / "XX.md"
    mp.write_text("| Qurum | URL | Data | Səviyyə | Status |\n|---|---|---|---|---|\n"
                  "| Stat | https://stat.gov.xx/blocks/data | 3 | 1 | işləyir (API); köhnə /old yolu əlçatmaz |\n"
                  "| Elan | https://ads.xx | qiymət | **6** | işləyir |\n"
                  "| Xəbər | https://news.xx | xəbər | 4 | işləyir |\n\nQeyd: https://news.xx arxivi.\n", encoding="utf-8")
    hosts = [e["host"] for e in NR.parse_country_map(mp)]
    assert hosts == ["stat.gov.xx"], hosts
assert "`" not in NR.section_label("legal", {}, {}, "legal")
assert NR.section_label("x", {}, {"critical_unknowns": 5}, "market") == "x"
print("review-4 fixes (map columns, labels, bad brief): OK")

print("next round tests: OK")
