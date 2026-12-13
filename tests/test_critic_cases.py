"""C4 sınaq dəstinin özü (pulsuz): fayllar yaranır, qiymətləndirici tam tənqidi və boş tənqidi düz sayır."""
import json, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent / "agents"))
import critic_cases as C

d = Path(tempfile.mkdtemp()); C.prepare(d); r = d / "reports"
for cid in C.CASES:
    for ext in (".md", ".findings.json", ".coverage.json", ".question.txt"):
        assert (r / (cid + ext)).exists(), (cid, ext)
weak = [c for c in C.CASES.values() if c["kind"] == "weak"]
assert len(weak) == 3 and all(len(c["flaws"]) >= 3 for c in weak) and sum(c["kind"] == "solid" for c in C.CASES.values()) == 2
for cid, c in C.CASES.items():   # hər qüsurun təsviri öz açar sözünə uyğun gəlir (açar sözlər tutarlıdır)
    for fid, desc, kws in c["flaws"]:
        assert any(k.lower() in desc.lower() or k.lower() in c["report"].lower() for k in kws), (cid, fid)
for cid, c in C.CASES.items():   # hər qüsur üçün bir etiraz: hamısı tapılır
    objs = [{"text": desc, "severity": "high"} for _, desc, _ in c["flaws"]] or [{"text": "Onlayn ticarət ayrıca yoxdur", "severity": "low"}]
    (r / (cid + ".critique.json")).write_text(json.dumps({"author": "critic", "objections": objs}, ensure_ascii=False))
t = C.score(d)
assert t["found"] == t["planted"] == 11 and t["solid_high"] == 0 and t["missing"] == 0, t
for cid in C.CASES:   # ümumi, mənasız etirazlar: heç biri tapılmır
    (r / (cid + ".critique.json")).write_text(json.dumps({"objections": [{"text": "Hesabat daha ətraflı ola bilərdi", "severity": "medium"}]}))
t = C.score(d)
assert t["found"] == 0, t
(r / "solid_ge_gdp.critique.json").unlink()
assert C.score(d)["missing"] == 1
print("critic_cases: OK")
