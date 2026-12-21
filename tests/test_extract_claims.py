"""extract_claims.py: cümlə bölgüsü (onluq/qısaltma/token), claims.json, köhnəlmə."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import extract_claims as EC

F = [
    {"id": "d1", "indicator": "Dövriyyə", "value": "57,4", "unit": "mlrd manat", "period": "2025",
     "country": "AZ", "quote": "dövriyyə 57,4 milyard manat", "source_url": "https://example.org/a", "key": True},
    {"id": "p1", "indicator": "Onlayn pay", "value": "12.5", "unit": "%", "period": "2025",
     "country": "AZ", "quote": "pay 12.5 faiz", "source_url": "https://example.org/b"},
    {"id": "big", "indicator": "Ümumi", "value": "1.234.567,89", "unit": "manat", "period": "2024",
     "quote": "cəmi 1.234.567,89 manat", "source_url": "https://example.org/c"},
]

# 1) Onluq nöqtə/vergül cümləni bölmür; nöqtə ilə bitən cümlə bölünür
s = EC.split_sentences("Dövriyyə 57.4 milyard, cəmi 1.234.567,89 manat olmuşdur. Növbəti cümlə budur!")
assert s == ["Dövriyyə 57.4 milyard, cəmi 1.234.567,89 manat olmuşdur.", "Növbəti cümlə budur!"], s
s = EC.split_sentences("Tarix 15.03.2025-ci ildədir və versiya 8.4 belədir. Sonra davam edir.")
assert len(s) == 2 and "15.03.2025" in s[0] and "8.4" in s[0], s
print("decimal splitting: OK")

# 2) Qısaltmalar: mln., mlrd., məs., və s. cümləni bölmür
s = EC.split_sentences("Bazar 57,4 mln. manat və 12 mlrd. dollar, məs. pərakəndə təşkil edir. Sonra və s. qeydlər yazılıb.")
assert len(s) == 2, s
assert "mln. manat" in s[0] and "məs. pərakəndə" in s[0] and "və s. qeydlər" in s[1], s
print("abbreviations: OK")

# 3) Tokenlərin içi (nöqtəli id, {{n:U.S.A.}}) bölünmür; ? ! və ... sonluqdur
s = EC.split_sentences("Qiymət {{n:U.S.A.}} dolları ilə {{f:d.1}} təşkil edir! Artım rekorddurmu? Bəli... Görəsən.")
assert s[0].startswith("Qiymət {{n:U.S.A.}}"), s
assert len(s) == 4, s
print("tokens: OK")

# 4) Claim çıxarılması: render, findings sırası/təkrarı, evidence sahələri
src = ("# Hesabat\n\n## Xülasə\n"
       "{{y:2025}}-ci ildə dövriyyə {{f:d1}} mlrd manat olub. "
       "Onlayn pay {{fu:p1}} və yenidən {{f:p1}} təşkil edir. "
       "Bu cümlədə token yoxdur.\n\n"
       "## Əsas rəqəmlər\n| Dövriyyə | {{f:d1}} mlrd manat |\n{{key_table}}\n\n"
       "- {{f:big}} manatlıq siyahı qeydi\n")
claims = EC.extract_claims(src, F)
assert [c["cid"] for c in claims] == ["C1", "C2", "C3", "C4"], claims
assert claims[0] == {"cid": "C1", "sentence": "2025-ci ildə dövriyyə 57,4 mlrd manat olub.",
                     "findings": ["d1"],
                     "evidence": [{"id": "d1", "indicator": "Dövriyyə", "value": "57,4", "unit": "mlrd manat",
                                   "period": "2025", "country": "AZ", "quote": "dövriyyə 57,4 milyard manat",
                                   "source_url": "https://example.org/a",
                                   "page_context": None, "page_context_missing": True}]}, claims[0]
assert claims[1]["findings"] == ["p1"] and claims[1]["sentence"] == "Onlayn pay 12.5% və yenidən 12.5 təşkil edir.", claims[1]
# v0.10.4: fakt tokenli cədvəl sətri də iddiadır (əvvəl atlanırdı və hakimdən yayınırdı); {{key_table}} yox
assert claims[2]["findings"] == ["d1"] and claims[2]["sentence"].startswith("Dövriyyə"), claims[2]
assert claims[3]["findings"] == ["big"], claims[3]   # siyahı bəndi iddia olur
print("claims: OK")

# 4b) Başlıq, kod bloku, istinad sətrinə bənzəyən sətir: fakt tokeni varsa iddia olur (3-cü müstəqil rəy)
src2 = ("# Hesabat\n\n### 2025 dövriyyə {{f:d1}} olub\n\n```\nonlayn {{f:p1}}\n```\n\n"
        "[1]: https://example.org dövriyyə {{f:d1}} olub.\n\n[2]: https://example.org/a\n\n"
        "| İl | Göstərici | Dəyər |\n|---|---|---|\n| 2025 | idxal | {{f:d1}} |\n")
c2 = EC.extract_claims(src2, F)
assert len(c2) == 4, c2
assert c2[0]["sentence"].startswith("2025 dövriyyə") and c2[1]["findings"] == ["p1"], c2
assert c2[3]["sentence"] == "İl: 2025; Göstərici: idxal; Dəyər: 57,4", c2[3]
print("headings/fences/tables: OK")

# 5) Bilinməyən id: claim qalır, evidence sahələri None olur
claims = EC.extract_claims("Dəyər {{f:yoxdur}} olub.", F)
assert claims[0]["findings"] == ["yoxdur"] and claims[0]["evidence"][0]["value"] is None, claims
assert claims[0]["evidence"][0]["page_context"] is None and claims[0]["evidence"][0]["page_context_missing"] is True, claims
print("unknown id: OK")

# 6) Köhnəlmə: src-də cümlə dəyişəndə yeni çıxarış köhnə claims ilə uyğun gəlmir
old = EC.extract_claims("Dövriyyə {{f:d1}} mlrd manat olub.", F)
assert EC.extract_claims("Dövriyyə {{f:d1}} mlrd manat olub.", F) == old
new = EC.extract_claims("Dövriyyə {{f:d1}} mlrd manat təşkil edib.", F)
assert new != old and new[0]["sentence"] != old[0]["sentence"]
print("staleness (re-extract differs): OK")

with tempfile.TemporaryDirectory() as td:
    td = Path(td)
    rep = td / "reports"
    rep.mkdir()
    (rep / "x.findings.json").write_text(json.dumps(F, ensure_ascii=False), encoding="utf-8")
    (rep / "x.src.md").write_text("# H\n\nDövriyyə {{fu:d1}} olub. Pay {{fu:p1}}dir.\n", encoding="utf-8")

    # 7) CLI: claims.json yazılır
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "extract_claims.py"), str(rep / "x.src.md")],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    doc = json.loads((rep / "x.claims.json").read_text(encoding="utf-8"))
    assert [c["cid"] for c in doc["claims"]] == ["C1", "C2"], doc
    assert doc["claims"][0]["sentence"] == "Dövriyyə 57,4 mlrd manat olub.", doc
    assert doc["claims"][1]["sentence"] == "Pay 12.5%dir.", doc
    print("CLI: OK")

    # 8) CLI səhvləri: .src.md olmayan arqument (2), findings olmayan src (1)
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "extract_claims.py"), str(rep / "x.findings.json")],
                       capture_output=True, text=True)
    assert r.returncode == 2, (r.returncode, r.stdout)
    (rep / "y.src.md").write_text("Dəyər {{f:d1}}.", encoding="utf-8")
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "extract_claims.py"), str(rep / "y.src.md")],
                       capture_output=True, text=True)
    assert r.returncode == 1 and "findings.json" in r.stdout, (r.returncode, r.stdout)
    print("CLI errors: OK")

print("extract_claims tests: OK")

# 9) page_context: arxiv snapshotından başlıq/heading/cədvəl başlığı/ətraf mətn; deterministik; snapshot yoxdursa missing
import gzip as _gz
import verify_report as _VR


def _write_snap(snap_dir, url, raw):
    snap_dir.mkdir(parents=True, exist_ok=True)
    old = _VR.SNAP_DIR
    _VR.SNAP_DIR = snap_dir
    try:
        p = _VR.snap_path(url)
    finally:
        _VR.SNAP_DIR = old
    p.write_bytes(_gz.compress(json.dumps(
        {"url": url, "fetched": _VR.today().isoformat(), "status": 200, "note": "",
         "text": _VR.html_to_text(raw), "raw": raw, "final": None}, ensure_ascii=False).encode("utf-8")))


RAW_TABLE = ("<html><head><title>Ticarət statistikası 2024</title></head><body>"
             "<h1>Azərbaycan ticarəti</h1><p>Əvvəlki qeyd mətni buradadır.</p>"
             "<h2>Ölkələr üzrə ixrac və idxal</h2>"
             "<table><tr><th>Ölkə</th><th>İxrac</th><th>Idxal</th></tr>"
             "<tr><td>Azərbaycan</td><td>58 997,7</td><td>103,7</td></tr></table>"
             "<p>Sonrakı qeyd mətni.</p></body></html>")
FT = [{"id": "x", "indicator": "İxrac", "value": "58 997,7", "unit": "mlrd ABŞ dolları", "period": "2024",
       "country": "AZ", "quote": "58 997,7 103,7", "source_url": "https://example.org/table"}]
with tempfile.TemporaryDirectory() as td:
    snap_dir = Path(td) / "pages"
    _write_snap(snap_dir, "https://example.org/table", RAW_TABLE)
    got = EC.extract_claims("İxrac {{fu:x}} olub.", FT, snap_dir=snap_dir)
    ev = got[0]["evidence"][0]
    ctx = ev["page_context"]
    assert ev["page_context_missing"] is False and ctx is not None, ev
    assert ctx["title"] == "Ticarət statistikası 2024", ctx
    assert ctx["heading"] == "Ölkələr üzrə ixrac və idxal", ctx
    assert ctx["table_header_row"] == "Ölkə | İxrac | Idxal", ctx
    assert "azərbaycan" in ctx["before"] and "sonrakı qeyd" in ctx["after"], ctx
    assert EC.extract_claims("İxrac {{fu:x}} olub.", FT, snap_dir=snap_dir) == got, "kontekst deterministik olmalıdır"
    # snapshot yoxdur -> missing
    miss = EC.extract_claims("İxrac {{fu:x}} olub.", FT, snap_dir=Path(td) / "empty")[0]["evidence"][0]
    assert miss["page_context"] is None and miss["page_context_missing"] is True, miss
    # snapshot var, amma sitat orada yoxdur -> yenə missing (judge ehtiyatlı olsun)
    absent = EC.extract_claims("İxrac {{fu:x}} olub.",
                               [dict(FT[0], quote="burada olmayan sitat 999")], snap_dir=snap_dir)[0]["evidence"][0]
    assert absent["page_context"] is None and absent["page_context_missing"] is True, absent
    print("page_context (cədvəl/determinizm/missing): OK")

    # uzun mətn: before/after 400 simvoldan çox deyil
    raw_long = ("<html><head><title>Uzun səhifə</title></head><body><p>" + "ə" * 600 +
                " əvvəl 57,4 sonra " + "ə" * 600 + "</p></body></html>")
    _write_snap(snap_dir, "https://example.org/long", raw_long)
    fl = [{"id": "l", "indicator": "Dövriyyə", "value": "57,4", "quote": "əvvəl 57,4 sonra",
           "source_url": "https://example.org/long"}]
    ctxl = EC.extract_claims("{{f:l}}", fl, snap_dir=snap_dir)[0]["evidence"][0]["page_context"]
    assert ctxl["title"] == "Uzun səhifə" and ctxl["table_header_row"] is None, ctxl
    assert len(ctxl["before"]) <= 400 and len(ctxl["after"]) <= 400, (len(ctxl["before"]), len(ctxl["after"]))
    print("page_context (uzun mətn həddi): OK")

    # CLI: reports/<ad>.src.md üçün arxiv valideyn qovluğundadır (snap_dir_for) — claims.json-da kontekst olur
    base = Path(td) / "work"
    (base / "reports").mkdir(parents=True)
    (base / "reports" / "c.findings.json").write_text(json.dumps(FT, ensure_ascii=False), encoding="utf-8")
    (base / "reports" / "c.src.md").write_text("İxrac {{fu:x}} olub.\n", encoding="utf-8")
    _write_snap(base / "research-data" / "pages", "https://example.org/table", RAW_TABLE)
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "extract_claims.py"), str(base / "reports" / "c.src.md")],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    doc = json.loads((base / "reports" / "c.claims.json").read_text(encoding="utf-8"))
    assert doc["claims"][0]["evidence"][0]["page_context"]["table_header_row"] == "Ölkə | İxrac | Idxal", doc
    print("page_context (CLI): OK")

# köhnəlmə: konteksti əl ilə dəyişmək köhnə claim sayılır; bir tərəfdə yoxdursa yox (snapshot sonradan düşə bilər)
_exp = {"evidence": [{"page_context": {"table_header_row": "Ölkə | İxrac"}}]}
assert _VR._ctx_differs(_exp, {"evidence": [{"page_context": {"table_header_row": "Ölkə | Idxal"}}]})
assert not _VR._ctx_differs(_exp, {"evidence": [{"page_context": None}]})
assert not _VR._ctx_differs(_exp, _exp)
# canlı yoxlama arxivi yeniləyir: ətraf mətndə saat/rəqəm dəyişməsi köhnəlmə sayılmır, söz dəyişməsi sayılır
_e2 = {"evidence": [{"source_url": "u", "page_context": {"title": "T", "heading": "H", "table_header_row": "Ölkə | İxrac",
                                                       "before": "Yenilənib 21:05. Gürcüstan ixrac cədvəli", "after": "mln dollar"}}]}
_pg = lambda u: "T H Yenilənib 21:05. Gürcüstan ixrac cədvəli mln dollar"
_old = json.loads(json.dumps(_e2)); _old["evidence"][0]["page_context"]["before"] = "Yenilənib 21:03. Gürcüstan ixrac cədvəli"
assert not _VR._ctx_differs(_e2, _old, _pg)
_fake = json.loads(json.dumps(_e2)); _fake["evidence"][0]["page_context"]["before"] = "Yenilənib 21:05. Azərbaycan ixrac cədvəli"
assert _VR._ctx_differs(_e2, _fake, _pg)
print("page_context dinamik səhifə tolerantlığı: OK")
print("page_context köhnəlmə müqayisəsi: OK")

# --- Claude yoxlaması: attribution qəbzi claims.json-a bağlıdır. Tapıntı dəyişib extract_claims yenidən işlədilsə,
#     köhnə hökm (köhnə sübuta verilmiş "supported") keçməməlidir.
import tempfile as _tf
from pathlib import Path as _P
sys.path.insert(0, str(_P(__file__).resolve().parent.parent / "scripts"))
import verify_report as _V
_d = _P(_tf.mkdtemp())
(_d / "r.claims.json").write_text('{"claims": [{"cid": "C1", "evidence": [{"period": "2024"}]}]}', encoding="utf-8")
(_d / "r.attribution.json").write_text('{"verdicts": [{"cid": "C1", "verdict": "supported"}]}', encoding="utf-8")
_V.attribution_receipt(_d / "r.attribution.json")
assert _V.receipt_ok(_d / "r.attribution.json")
(_d / "r.claims.json").write_text('{"claims": [{"cid": "C1", "evidence": [{"period": "2019"}]}]}', encoding="utf-8")
assert not _V.receipt_ok(_d / "r.attribution.json"), "claims dəyişəndən sonra köhnə hökm qəbul olunmamalıdır"
print("attribution qəbzi claims-ə bağlıdır: OK")
