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
                                   "source_url": "https://example.org/a"}]}, claims[0]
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
