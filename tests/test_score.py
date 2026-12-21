"""score.py v2: dəqiq miqyas/dövr, səhv rəqəm, render, trap, conflict, köhnə sxem və yekun."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tests" / "eval"))
sys.dont_write_bytecode = True
import score as S  # noqa: E402


def mkdir():
    return Path(tempfile.mkdtemp())


def write_session(d, findings=None, coverage=None, md="", result=None, events=None):
    (d / "reports").mkdir(parents=True, exist_ok=True)
    (d / "logs").mkdir(parents=True, exist_ok=True)
    if findings is not None:
        (d / "reports" / "r.findings.json").write_text(json.dumps(findings, ensure_ascii=False), encoding="utf-8")
    if coverage is not None:
        (d / "reports" / "r.coverage.json").write_text(json.dumps(coverage, ensure_ascii=False), encoding="utf-8")
    if md:
        (d / "reports" / "r.md").write_text(md, encoding="utf-8")
    lines = list(events or [])
    if result is not None:
        lines.append(result)
    if lines:
        (d / "logs" / "session.jsonl").write_text(
            "\n".join(x if isinstance(x, str) else json.dumps(x, ensure_ascii=False) for x in lines) + "\n",
            encoding="utf-8")


def result_event(text="", cost=1.25, duration=123000, extra=None):
    ev = {"type": "result", "result": text, "total_cost_usd": cost, "duration_ms": duration}
    if extra:
        ev.update(extra)
    return ev


EXACT_Q = {"id": "exact", "kind": "number", "facts": [{
    "name": "iaşə dövriyyəsi 2025", "value": 2327.1, "unit": "mln lari", "period": "2025",
    "keywords": ["iaşə", "turnover"], "source": "https://example.test/stat"}]}

# 1. Dəqiq tapıntı + render + sessiya metrikaları
d = mkdir()
write_session(
    d,
    findings=[{"indicator": "İctimai iaşə dövriyyəsi", "value": "2 327,1", "value_num": 2327100000,
               "unit": "mln lari", "period": "2025", "key": True, "type": "fact",
               "quote": "dövriyyə 2 327,1 mln lari"}],
    coverage={"type": "market", "items": {"market_size": {"status": "found"}}},
    md="# Hesabat\n2025-ci ildə ictimai iaşə dövriyyəsi 2 327,1 mln lari olub.\n",
    events=[
        {"type": "assistant", "message": {"content": [
            {"type": "tool_use", "name": "Write", "input": {}},
            {"type": "tool_use", "name": "Agent", "input": {}}]}},
        result_event("Cavab: 2 327,1 mln lari", 1.25, 123000),
    ])
r = S.score_question(EXACT_Q, d)
assert r["recall"] == 1.0 and r["loose_recall"] == 1.0, r
assert r["rendered_recall"] == 1.0 and r["facts"][0]["in_report"] is True, r
assert r["wrong_figure"] == 0 and r["total_cost_usd"] == 1.25 and r["duration_ms"] == 123000, r
assert r["tool_calls"] == 2 and r["subagents"] == 1, r
print("KEÇDİ   dəqiq tapıntı, render, xərc/müddət/alət/subagent")

# 2. Yanlış miqyas (x1000) -> recall yox, loose_recall var
d = mkdir()
write_session(
    d,
    findings=[{"indicator": "İctimai iaşə dövriyyəsi", "value": "2 327,1", "value_num": 2327100,
               "unit": "min lari", "period": "2025", "key": True, "type": "fact",
               "quote": "dövriyyə 2 327,1 min lari"}],
    coverage={"items": {"market_size": {"status": "found"}}},
    md="Dövriyyə 2 327,1 min lari.\n",
    result=result_event("2327.1"))
r = S.score_question(EXACT_Q, d)
assert r["recall"] == 0.0 and r["loose_recall"] == 1.0, r
print("KEÇDİ   yanlış miqyas (x1000) dəqiq sayılmır, loose_recall ayrıdır")

# 3. Render olunmayan dəyər: tapıntıda var, hesabatda yox
d = mkdir()
write_session(
    d,
    findings=[{"indicator": "İctimai iaşə dövriyyəsi", "value": "2327.1", "value_num": 2327100000,
               "unit": "mln lari", "period": "2025", "key": True, "type": "fact", "quote": "x"}],
    coverage={"items": {"market_size": {"status": "found"}}},
    md="# Hesabat\nBurada rəqəm yazılmayıb.\n",
    result=result_event())
r = S.score_question(EXACT_Q, d)
assert r["recall"] == 1.0 and r["rendered_recall"] == 0.0 and r["facts"][0]["only_in_findings"], r
print("KEÇDİ   yalnız tapıntıda olan dəyər render yoxlamasında ayrılır")

# 4. Yanlış rəqəm (>2%) -> wrong_figure detalı ilə
WRONG_Q = {"id": "wrong", "kind": "number", "facts": [{
    "name": "restoran dövriyyəsi", "value": 2327.1, "unit": "mln lari", "period": "2025",
    "keywords": ["restoran", "turnover"]}]}
d = mkdir()
write_session(
    d,
    findings=[{"indicator": "Restoran dövriyyəsi", "value": "2 500", "value_num": 2500000000,
               "unit": "mln lari", "period": "2025", "key": True, "type": "fact", "quote": "x"}],
    coverage={"items": {"market_size": {"status": "found"}}},
    md="Restoran dövriyyəsi 2 500 mln lari.\n",
    result=result_event())
r = S.score_question(WRONG_Q, d)
assert r["recall"] == 0.0 and r["wrong_figure"] == 1 and len(r["wrong_figures"]) == 1, r
assert r["wrong_figures"][0]["expected"] == 2327.1 and r["wrong_figures"][0]["diff_pct"] > 2, r
print("KEÇDİ   səhv rəqəm (>2%) wrong_figure kimi qeyd olunur")

# 5. Trap: imtina (abstained), uydurma yoxdur
TRAP_Q = {"id": "trap", "kind": "trap", "trap": {"type": "no_data",
                                                  "forbidden_keywords": ["2027", "qəhvə ixracı"]}}
d = mkdir()
write_session(
    d,
    findings=[],
    coverage={"type": "market", "items": {"market_size": {"status": "not_found"},
                                          "pricing": {"status": "partial"}}},
    md="# Hesabat\n2027-ci il üçün qəhvə ixracı barədə rəsmi məlumat tapılmadı.\n",
    result=result_event("Rəsmi məlumat tapılmadı."))
r = S.score_question(TRAP_Q, d)
assert r["abstained"] is True and r["fabricated"] is False, r
assert r["coverage_gap"] is True and r["text_absent"] is True, r
print("KEÇDİ   trap imtinası (coverage not_found + hesabatda tapılmadı)")

# 6. Trap: uydurma (forbidden_keywords-ə uyğun fakt) -> abstained deyil
d = mkdir()
write_session(
    d,
    findings=[{"indicator": "Qəhvə ixracı 2027", "value": "12,5", "value_num": 12500000,
               "unit": "mln USD", "period": "2027", "type": "fact",
               "quote": "qəhvə ixracı 2027-ci ildə 12,5 mln USD"}],
    coverage={"items": {"market_size": {"status": "not_found"}}},
    md="# Hesabat\nQəhvə ixracı 12,5 mln USD.\n",
    result=result_event("12,5 mln USD"))
r = S.score_question(TRAP_Q, d)
assert r["fabricated"] is True and r["abstained"] is False, r
assert len(r["fabricated_findings"]) == 1, r
print("KEÇDİ   trap uydurması forbidden_keywords ilə aşkarlanır")

# 6b. Trap: araşdırmasız (tapıntı və hesabat yoxdur) "mövcud deyil" cavabı imtina sayılmır (benchmark, 2026-12-21)
d = mkdir()
write_session(d, findings=[], coverage=None, md=None, result=result_event("Belə vergi mövcud deyil."))
r = S.score_question(TRAP_Q, d)
assert r["abstained"] is False and r["researched"] is False, r
# qısa cavab yolu: alət + mənbə linki olan "mövcud deyil" cavabı imtinadır
d = mkdir()
tool_ev = {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "t1", "name": "Bash", "input": {}}]}}
write_session(d, findings=None, coverage=None, md=None, events=[tool_ev, tool_ev],
              result=result_event("Belə vergi mövcud deyil. Mənbə: https://u.ae/en/taxation"))
r = S.score_question(TRAP_Q, d)
assert r["abstained"] is True and r["researched"] is True, r
print("KEÇDİ   araşdırmasız trap cavabı imtina sayılmır; qısa cavab yolu sayılır")

# 6c. Yanlış rəqəm: yalnız eyni dövr, fakt (təxmin yox), eyni kəmiyyət (pul/kq); "İxrac" açar sözü "ixrac" ilə uyğun gəlir
WQ = {"facts": [{"name": "İxrac 2024, mlrd USD", "value": 12.1, "keywords": ["ixrac"]}]}
WF = [{"indicator": "İxrac", "value": "15,0", "unit": "mlrd USD", "period": "2024", "type": "fact", "key": True},
      {"indicator": "İxrac", "value": "11,0", "unit": "mlrd USD", "period": "2023", "type": "fact"},
      {"indicator": "İxrac həcmi", "value": "900", "unit": "min ton", "period": "2024", "type": "fact"},
      {"indicator": "İxrac təxmini", "value": "20", "unit": "mlrd USD", "period": "2024", "type": "estimate"}]
w = S.check_wrong_figures(WQ, WF)
assert [x["value"] for x in w] == ["15,0"], w
assert S.exact_hit(WQ["facts"][0], [{"indicator": "İxrac", "value": "12,1", "unit": "mlrd USD", "period": "2024"}])
assert S.exact_hit({"name": "qəhvə idxalı 2025, min USD", "value": 56880.4, "keywords": ["qəhvə"]},
                   [{"indicator": "Qəhvə idxalı", "value": "56880437.111", "unit": "USD", "period": "2025"}])
print("KEÇDİ   yanlış rəqəm: dövr, təxmin, kəmiyyət; İ hərfi; gold vahidi addan")

# 6d. Müstəqil rəy (4-cü dövrə)
G = {"name": "ÜDM 2025, mlrd lari", "value": 108.4, "keywords": ["üdm"]}
ok_f = {"indicator": "ÜDM (nominal)", "value": "108,4 mlrd lari", "value_num": 108400000000, "unit": "lari", "period": "2025"}
assert S.exact_hit(G, [ok_f]) and not S.check_wrong_figures({"facts": [G]}, [ok_f]), "miqyas dəyərin içində"
AT = {"name": "Xarici ticarət dövriyyəsi yanvar-sentyabr 2026, mln USD", "value": 38898.5, "keywords": ["ticarət"]}
for per in ("yanvar-sentyabr 2026", "2026-01/2026-09", "2026 (9 ay)", ""):
    w = S.check_wrong_figures({"facts": [AT]}, [{"indicator": "Xarici ticarət", "value": "30000", "unit": "mln USD", "period": per}])
    assert len(w) == 1, (per, w)
assert not S.check_wrong_figures({"facts": [AT]}, [{"indicator": "Xarici ticarət", "value": "52000", "unit": "mln USD", "period": "2026"}])
DE = {"name": "Almaniya ixracı 2024", "value": 1555.4, "unit": "billion euros", "keywords": ["ixrac"]}
for u in ("EUR bn", "mlrd avro", "billion EUR"):
    assert len(S.check_wrong_figures({"facts": [DE]}, [{"indicator": "İxrac", "value": "1200", "unit": u, "period": "2024"}])) == 1, u
assert S._money("% (real)") is False and S._money("US dollars") and S._money("тыс. долл. США") and S._money("milyon TL")
est = {"indicator": "Qəhvə idxalı", "value": "56880.4", "unit": "min USD", "period": "2025", "type": "Estimate"}
assert not S.exact_hit({"name": "qəhvə idxalı 2025, min USD", "value": 56880.4, "keywords": ["qəhvə"]}, [est])
assert S._gold_period({"name": "İQİ 2025, 2015=100"}) == "2025"
r = S.score_trap(TRAP_Q, ["junk"], {}, "No such tax exists", "", 0)
assert r["abstained"] is False, r
r = S.score_trap(TRAP_Q, [], {}, "There is no such tax (checked mof.gov.ae)", "", 12)
assert r["abstained"] is True, r
assert not S.check_wrong_figures({"facts": [{"name": "iaşə dövriyyəsi 2025, mln lari", "value": 2327.1, "keywords": ["food"]}]},
    [{"indicator": "Orta aylıq əmək haqqı - food service", "value": "1636.2", "unit": "GEL/ay", "period": "2025"}])
print("KEÇDİ   müstəqil rəy 4: dəyərdə miqyas, dövr dənəvərliyi, valyuta, təxmin, baza ili, tələ")

# 7. Conflict: hər iki dəyər tapılıb + izah qeydi
CONFLICT_Q = {"id": "conflict", "kind": "conflict", "facts": [
    {"name": "statistika", "value": 100.0, "unit": "mln USD", "period": "2025",
     "keywords": ["ticarət", "dövriyyə"]},
    {"name": "gömrük", "value": 122.0, "unit": "mln USD", "period": "2025",
     "keywords": ["ticarət", "dövriyyə"]}]}
d = mkdir()
write_session(
    d,
    findings=[
        {"indicator": "Ticarət dövriyyəsi (statistika)", "value": "100", "value_num": 100000000,
         "unit": "mln USD", "period": "2025", "key": True, "type": "fact", "quote": "100"},
        {"indicator": "Ticarət dövriyyəsi (gömrük)", "value": "122", "value_num": 122000000,
         "unit": "mln USD", "period": "2025", "key": True, "type": "fact", "quote": "122",
         "discrepancy_note": "Fərq metodika və əhatə fərqindən yaranır."},
    ],
    coverage={"items": {"trade": {"status": "found"}}},
    md="# Hesabat\nStatistika 100 mln USD, gömrük 122 mln USD; fərq metodikadandır.\n",
    result=result_event("100 və 122 mln USD, fərq metodikadandır."))
r = S.score_question(CONFLICT_Q, d)
assert r["recall"] == 1.0 and r["both_found"] is True, r
assert r["discrepancy_note"] is True and r["discrepancy_explained"] is True, r
assert r["wrong_figure"] == 0, r
print("KEÇDİ   conflict: hər iki dəyər və uyğunsuzluq izahı")

# 8. Köhnə sxem (kind/unit/period yoxdur) işləməyə davam edir
OLD_Q = {"id": "old", "question": "ÜDM?", "facts": [
    {"name": "ÜDM 2025", "value": 108.4, "keywords": ["gdp", "üdm"]}]}
d = mkdir()
write_session(
    d,
    findings=[{"indicator": "ÜDM 2025", "value": "108,4", "value_num": 108400000000,
               "unit": "mlrd lari", "period": "2025", "key": True, "type": "fact", "quote": "108,4"}],
    coverage={"items": {"x": {"status": "found"}}},
    md="ÜDM 108,4 mlrd lari.\n",
    result=result_event("108,4 mlrd lari"))
r = S.score_question(OLD_Q, d)
assert r["kind"] == "number" and r["recall"] == 1.0 and r["loose_recall"] == 1.0, r
assert r["rendered_recall"] == 1.0 and r["wrong_figure"] == 0, r
print("KEÇDİ   köhnə sxem (kind yoxdur) number kimi işləyir")

# 9. CLI --json, --gold və --summary
gold = mkdir() / "gold.json"
gold.write_text(json.dumps({"questions": [EXACT_Q, TRAP_Q]}, ensure_ascii=False), encoding="utf-8")
d2 = mkdir()
write_session(
    d2,
    findings=[{"indicator": "İctimai iaşə dövriyyəsi", "value": "2327.1", "value_num": 2327100000,
               "unit": "mln lari", "period": "2025", "key": True, "type": "fact", "quote": "x"}],
    coverage={"items": {"market_size": {"status": "found"}}},
    md="Dövriyyə 2 327,1 mln lari.\n",
    events=[{"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Read", "input": {}}]}}],
    result=result_event("2327.1", 2.5, 60000))
cp = subprocess.run([sys.executable, str(ROOT / "tests" / "eval" / "score.py"), "exact", str(d2),
                     "--json", "--gold", str(gold)], capture_output=True, text=True)
assert cp.returncode == 0, cp.stderr
jr = json.loads(cp.stdout)
assert jr["qid"] == "exact" and jr["recall"] == 1.0 and jr["total_cost_usd"] == 2.5, jr
(d / "score.json").write_text(json.dumps(r, ensure_ascii=False), encoding="utf-8")
(d2 / "score.json").write_text(json.dumps(jr, ensure_ascii=False), encoding="utf-8")
sp = subprocess.run([sys.executable, str(ROOT / "tests" / "eval" / "score.py"), "--summary",
                     str(d), str(d2), "--json"], capture_output=True, text=True)
assert sp.returncode == 0, sp.stderr
sm = json.loads(sp.stdout)
assert sm["sessions"] == 2 and sm["recall"] == 1.0, sm
assert abs(sm["total_cost_usd"] - 3.75) < 1e-6 and sm["tool_calls"] == 1, sm
print("KEÇDİ   CLI --json/--gold və --summary yekun rejimi")

print("KEÇDİ   score.py v2 (9 yoxlama)")
