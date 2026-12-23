"""readings.py: imza (hook), plan CLI, cədvəl dilləri, next_round-da yarımçıq yorum."""
import json, os, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
d = Path(tempfile.mkdtemp())
os.environ["HOME"] = str(d)   # qəbz açarı müvəqqəti evdə
import verify_report as V  # noqa: E402
import hook_verify as H  # noqa: E402
import readings as RD  # noqa: E402
import next_round as NR  # noqa: E402

rp = d / "reports" / "x.readings.json"
rp.parent.mkdir()
base = {"author": "question-interpreter", "question": "What is the unemployment rate in Georgia?", "single_reason": "",
        "readings": [
            {"id": "R1", "reading": "Latest official rate in the country of Georgia", "axis": "base", "likelihood": "likely", "changes_answer": "small", "terms": ["Geostat"]},
            {"id": "R2", "reading": "Latest rate in the US state of Georgia", "axis": "place", "likelihood": "likely", "changes_answer": "large", "terms": ["BLS LAUS"]},
            {"id": "R3", "reading": "Youth rate in the country of Georgia", "axis": "population", "likelihood": "possible", "changes_answer": "large", "terms": []}],
        "premises": []}
write = lambda o: rp.write_text(json.dumps(o, ensure_ascii=False), encoding="utf-8")
ev = lambda agent, tool="Write": {"tool_name": tool, "tool_input": {"file_path": str(rp)}, "agent_type": agent}
run = lambda *a: subprocess.run([sys.executable, str(ROOT / "scripts" / "readings.py"), *a], capture_output=True, text=True)
copy = lambda o: json.loads(json.dumps(o))

# 1) imza yalnız question-interpreter yazanda yaranır
write(base)
H.guard_factcheck(ev("")); assert not V.readings_receipt_ok(rp)
H.guard_factcheck(ev("verified-research:researcher")); assert not V.readings_receipt_ok(rp)
assert H.guard_factcheck(ev("verified-research:question-interpreter")) == 0
assert V.readings_receipt_ok(rp)

# 2) plan: qərarsız yorum varsa hazır deyil, vacib olanı göstərir
p = run(str(rp)); assert p.returncode == 1 and "PLAN HAZIR DEYİL" in p.stdout and "R1, R2, R3" in p.stdout, p.stdout
assert "sübutla izah et" in p.stdout and "R2" in p.stdout

# 3) əsas agent qərar verir: imza qalır, hər yorum üçün ayrıca və bir-birini təkrarlamayan tapşırıq çıxır
full = copy(base)
full["readings"][0].update(decision="primary", queries=[{"q": "Geostat unemployment rate", "lang": "en", "kind": "official"}])
full["readings"][1].update(decision="also", queries=[{"q": "BLS Georgia state unemployment rate", "lang": "en", "kind": "official"}])
full["readings"][2].update(decision="dropped", reason="low_value", why="Question does not mention any age group.")
write(full); assert H.guard_factcheck(ev("", "Edit")) == 0 and V.readings_receipt_ok(rp)
p = run(str(rp)); assert p.returncode == 0, p.stdout
j = json.loads(run(str(rp), "--json").stdout)
assert [b["id"] for b in j["briefs"]] == ["R1", "R2"] and j["briefs"][0]["not_yours"] == ["R2: Latest rate in the US state of Georgia"], j
assert j["briefs"][1]["file"].endswith("/R2.json") and not j["must_research_or_explain"]

# 4) yorumu silmək, mətnini, ehtimalını və ya təsirini dəyişmək imzanı pozur; öz yorumunu əlavə etmək pozmur
for m in (lambda o: o["readings"].pop(), lambda o: o["readings"][1].update(reading="x"), lambda o: o["readings"][1].update(likelihood="possible"),
          lambda o: o["readings"][1].update(changes_answer="small"), lambda o: o.update(single_reason="Sual tam aydındır, bəs edir."),
          lambda o: o["readings"].append({"id": "R9", "reading": "gizli əlavə"})):
    bad = copy(full); m(bad); write(bad); assert not V.readings_receipt_ok(rp), bad
own = copy(full); own["readings"].append({"id": "R4", "added_by": "main", "reading": "Rate in Tbilisi only"}); write(own)
assert V.readings_receipt_ok(rp)

# 4a) imza fayl adına bağlıdır: başqa hesabata köçürülmür
write(full); H.guard_factcheck(ev("question-interpreter")); other = rp.with_name("y.readings.json")
other.write_text(rp.read_text()); V.receipt_path(other).write_text(V.receipt_path(rp).read_text())
assert V.readings_receipt_ok(rp) and not V.readings_receipt_ok(other)

# 5) qəbzi birbaşa yazmaq olmur
r = V.receipt_path(rp); r.write_text("fake")
assert H.guard_factcheck({"tool_name": "Write", "tool_input": {"file_path": str(r)}, "agent_type": ""}) == 2 and not r.exists()

# 6) cədvəl: əsas yorum birinci, araşdırılmayan görünür, uzaq yorum gizlidir; token tapıntıdan dolur
F = [{"id": "ge", "value": "13.9", "unit": "%"}, {"id": "us", "value": "3.4", "unit": "%", "type": "estimate"}]
t = copy(full)
t["readings"][0].update(status="answered", answer="{{fu:ge}} | rəsmi")
t["readings"][1].update(status="answered", answer="{{fu:us}}")
t["effect"] = {"answer_changes": True, "explanation": "Two different places share the name."}
t["readings"].append({"id": "R5", "reading": "Rate in a historical Georgia", "likelihood": "far_fetched", "decision": "dropped", "reason": "far_fetched"})
t["readings"].reverse()
for lang, word in (("en", "Readings not researched"), ("az", "Araşdırılmayan yorumlar"), ("ru", "Не исследованные"), ("tr", "Araştırılmayan"), ("de", "Readings not researched")):
    s = RD.table(t, F, lang)
    assert word in s and "13.9% / rəsmi" in s and "3.4% (TƏXMİN)" in s and s.index("**R1**") < s.index("**R2**") and "historical" not in s, s

# 7) pozuq giriş çökdürmür
for junk in ("{", "[]", "{}", '{"readings": "x"}', '{"readings": [1, null, {"id": {"a": 1}, "queries": "q", "findings": 5}], "premises": 3, "effect": []}',
             '{"readings": [{"id": "R1", "reading": "x \\ud83d y", "decision": "dropped", "reason": ["a"], "queries": [{"q": "a", "kind": ["b"]}]}, {"id": "R2", "decision": "primary", "queries": [{"q": "a", "kind": {"b": 1}}]}], "effect": {"answer_changes": [1]}}',
             "[" * 100000):
    rp.write_text(junk, encoding="utf-8"); H.guard_factcheck(ev("question-interpreter"))
    assert run(str(rp)).returncode in (0, 1, 2) and "Traceback" not in run(str(rp)).stderr; NR.build_plan(str(d / "reports" / "x")); RD.payload(rp); RD.table(RD.read(d / "reports" / "x"), F)
assert run(str(d / "yox.readings.json")).returncode == 2

# 8) next_round yarımçıq yorumu və sınanmamış sorğu növlərini göstərir
full["readings"][1]["status"] = "partial"; write(full)
md = NR.render_markdown(NR.build_plan(str(d / "reports" / "x")))
assert "Yarımçıq yorum R2 (partial)" in md and "local" in md and "BLS LAUS" in md, md
print("sualın yorumları: OK")
