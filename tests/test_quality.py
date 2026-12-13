"""tests/eval/quality.py: sintetik sessiyada metriklər düz hesablanır, LLM rubrikası yazılır, sistem adı sızmır."""
import json, sys, tempfile
from datetime import date
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent / "eval"))
import quality as Q

d = Path(tempfile.mkdtemp()); r = d / "reports"; r.mkdir()
F = [
 {"id": "turn", "indicator": "Turnover NACE I56", "value": "2,327.1", "value_num": 2327.1e6, "unit": "mln GEL", "period": "2025",
  "key": True, "source_tier": 1, "type": "fact", "quote": "I56 2,327.1",
  "corroboration": [{"source_url": "x", "quote": "q", "value": "2 327", "value_num": 2327e6, "source_tier": 2}]},
 {"id": "pop", "indicator": "Tbilisi population", "value": "1,369.4", "value_num": 1369.4e3, "period": "2026",
  "key": True, "source_tier": 4, "type": "fact", "quote": "Tbilisi 1,369.4"},
 {"id": "old", "indicator": "Cafes count", "value": "812", "period": "2021", "key": True, "source_tier": 1, "type": "fact", "quote": "cafes 812"},
 {"id": "unused", "indicator": "Something", "value": "77", "period": "2025", "source_tier": 5, "type": "fact", "quote": "77"},
 {"id": "est", "indicator": "Per capita", "value": "1 699", "type": "estimate", "calc": "2327.1e6 / 1369.4e3"},
]
(r / "x.findings.json").write_text(json.dumps(F))
(r / "x.src.md").write_text("# X\n\n{{key_table}}\n\nPer capita {{f:est}} lari; icarə yüksəkdir; vergi rejimi sadədir.\n")
(r / "x.md").write_text("# X\n\nTurnover 2,327.1 mln GEL. Per capita 1 699 lari. İcarə yüksəkdir; vergi rejimi sadədir.\n")
(r / "x.coverage.json").write_text(json.dumps({"type": "market", "items": {
    "a": {"status": "found"}, "b": {"status": "found"}, "c": {"status": "partial"}, "d": {"status": "not_found"}}}))
(r / "x.critique.json").write_text(json.dumps({"author": "critic", "objections": [
    {"severity": "high", "response": "rejected"}, {"severity": "high", "response": "accepted"}, {"severity": "low", "response": "partially"}]}))
(r / "x.quality.md").write_text("✔ YOXLAMA KEÇDİ\nqalan\n")
(r / "tiny.findings.json").write_text(json.dumps([F[0]]))   # daha az tapıntılı hesabat seçilməməlidir

q = {"id": "t", "question": "Tbilisi cafe market?", "facts": [
        {"name": "turn", "value": 2327.1, "keywords": ["i56"]}, {"name": "miss", "value": 999.0, "keywords": ["nothing"]}],
     "checklist": [{"id": "rent", "text": "rent", "any": ["icarə", "rent"]},
                   {"id": "both", "text": "both", "all": [["vergi"], ["registration", "qeydiyyat"]]},
                   {"id": "judge", "mode": "llm", "text": "LLM-only item"}]}
m, md, stem = Q.metrics(q, d, today=date(2026, 12, 13))
assert m["report"] == "x", m["report"]
assert (m["gold"]["found"], m["gold"]["total"]) == (1, 2), m["gold"]
assert [c["pass"] for c in m["checklist_auto"]["items"]] == [True, False], m["checklist_auto"]
assert m["checklist_llm_total"] == 1
assert m["coverage"] == {"found": 2, "partial": 1, "not_found": 1, "total": 4, "found_share": 0.5}, m["coverage"]
k = m["key"]
assert (k["n"], k["facts"], k["estimates"]) == (3, 4, 1), k
assert k["tier12_share"] == round(2 / 3, 3) and k["corroborated_share"] == round(1 / 3, 3) and k["stale_share"] == round(1 / 3, 3), k
assert m["dropped"]["n"] == 1 and m["dropped"]["mode"] == "token" and m["dropped"]["key_dropped"] == 0, m["dropped"]   # yalnız "unused"
assert m["critique"] == {"author": "critic", "objections": 3, "high": 2, "high_rejected": 1, "accepted": 2}, m["critique"]
assert m["verify"].startswith("✔") and m["brief"] is False
p = Q.grader_prompt(q, md, stem)
assert "LLM-only item" in p and "found_is_honest" in p and "Per capita 1 699" in p and "coverage.json" in p
assert "verified-research" not in p and "plugin" not in p.lower()   # kor qiymətləndirmə: sistemin adı verilmir
assert "rent" not in [l.split("`")[1] for l in p.splitlines() if l.startswith("- `")]   # avtomatik bənd LLM-ə getmir
# mətn rejimi (src.md yoxdur): dəyəri hesabatda olmayan tapıntı düşmüş sayılır
(r / "x.src.md").unlink()
m2, _, _ = Q.metrics(q, d, today=date(2026, 12, 13))
assert m2["dropped"]["mode"] == "text" and m2["dropped"]["n"] == 3, m2["dropped"]   # pop, old, unused
# boş qovluq
e, _, _ = Q.metrics(q, Path(tempfile.mkdtemp()))
assert "error" in e
# gold.json-dakı hər checklist bəndi düzgün formadadır
g = json.load(open(Path(__file__).resolve().parent / "eval" / "gold.json", encoding="utf-8"))
for qq in g["questions"]:
    ids = [c["id"] for c in qq.get("checklist", [])]
    assert ids and len(ids) == len(set(ids)), qq["id"]
    for c in qq["checklist"]:
        assert c.get("mode", "auto") in ("auto", "llm") and c["text"], c
        if c.get("mode", "auto") == "auto":
            assert c.get("any") or c.get("all"), c
print("quality: OK")
