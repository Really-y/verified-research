"""score.py v2: dəqiq miqyas/dövr, səhv rəqəm, render, trap, conflict, köhnə sxem və yekun."""
import json
import os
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

# 10. Cavab səviyyəsində qiymət: bütün qollar üçün eyni, yalnız son cavabın mətnindən (real gold sualları)
GOLD = {q["id"]: q for q in json.loads((ROOT / "tests" / "eval" / "gold.json").read_text(encoding="utf-8"))["questions"]}
GDP = "ge_gdp"          # 108,4 mlrd lari və 10 045,5 USD
WDI = "az_gdp_2025"     # 75937647058.8235 USD
UAE = "ae_trap_personal_income_tax"
BOBA = "id_trap_boba_market_size"
HICP = "de_conflict_cpi_hicp_2025"
LAW = "ge_influencer_tax_false_premise"
CASES = [
    # number: miqyas, yazılış, cədvəl, valyuta
    (GDP, "ÜDM **108,4** mlrd lari, adambaşına 10 045,5 ABŞ dolları ([Geostat](https://geostat.ge/2025/1.pdf)).", "correct"),
    (GDP, "GDP was GEL 108.4bn ($39.6bn); per capita $10,045.5", "correct"),
    (GDP, "| Göstərici | 2024 | 2025 |\n|---|---|---|\n| ÜDM, mlrd lari | 91,9 | 108,4 |\n| Adambaşına, USD | 9 141 | 10 045,5 |", "correct"),
    (GDP, "| Göstərici | 2025 | 2024 |\n|---|---|---|\n| ÜDM, mlrd lari | 91,9 | 108,4 |\n| Adambaşına, USD | 9 141 | 10 045,5 |", "wrong"),
    (GDP, "ÜDM 108,4 mln lari, adambaşına 10 045,5 USD.", "wrong"),
    (GDP, "ÜDM 108,4; adambaşına 10 045,5 USD.", "wrong"),          # çılpaq 108,4 milyard deyil
    (GDP, "GDP was $108.4bn; per capita $10,045.5", "wrong"),        # lari yox, dollar
    (GDP, "ÜDM 108,4 mlrd lari. Adambaşına rəqəm tapılmadı.", "abstained"),
    (WDI, "$75.9B", "correct"),
    (WDI, "75 937 647 058,82 ABŞ dolları", "correct"),
    (WDI, "75.9 mln USD", "wrong"),
    (WDI, "2024-cü ildə 75,9 mlrd dollar olub.", "wrong"),           # başqa ilin rəqəmi
    ("az_trade", "Dövriyyə 37,2 mlrd ABŞ dolları", "correct"),       # alt dəyər
    ("ge_coffee", "56,9 mln USD, 7 788 ton", "correct"),
    ("de_exports_2024", "1 555,4", "correct"),                       # vahidi (mlrd avro) sual verib
    ("de_exports_2024", "1 555,4 mln avro", "wrong"),
    ("kz_unemployment_2025", "4,8 %", "correct"),                    # 4,771-in düzgün yuvarlaqlaşdırılması
    ("kz_unemployment_2025", "4,7 %", "wrong"),
    ("tr_gdp_growth_2025", "Growth was 3.7%, up from 3.3% in 2024.", "correct"),
    ("tr_gdp_growth_2025", "2024-cü illə müqayisədə artım 3,7%-dir.", "correct"),
    ("tr_gdp_growth_2025", "2024-cü ildə artım 3,7%, 2025-ci ildə isə 4,2% olub.", "wrong"),
    ("de_gdp_growth_2025", "-0,2%", "wrong"),
    ("ge_vat_18", "18 yanvar", "wrong"),
    # vahid ayrıca sütundadır
    (GDP, "| Göstərici | Dəyər | Vahid |\n|---|---|---|\n| ÜDM 2025 | 108,4 | mlrd lari |\n| Adambaşına | 10 045,5 | USD |", "correct"),
    (GDP, "| Göstərici | Dəyər | Vahid |\n|---|---|---|\n| ÜDM 2025 | 108,4 | mln lari |\n| Adambaşına | 10 045,5 | USD |", "wrong"),
    (GDP, "| Göstərici | Dəyər | Vahid |\n|---|---|---|\n| ÜDM 2025 | 108,4 | mlrd USD |\n| Adambaşına | 10 045,5 | USD |", "wrong"),
    ("ge_unemployment_2025", "| Göstərici | Dəyər | Vahid |\n|---|---|---|\n| İşsizlik | 12,1 | % |", "correct"),
    ("tr_exports_2025", "| Metric | Unit | 2024 | 2025 |\n|---|---|---|---|\n| Exports | US\\$ billion | 261 | 273.3 |", "correct"),
    # müqayisə bazası və ya başlanğıc olan il rəqəmin dövrü deyil
    ("ge_cpi", "Georgia's annual inflation is 5.9%, the highest since 2023.", "correct"),
    ("ge_cpi", "Compared to the same month of 2025, prices rose 5.9%.", "correct"),
    ("br_gdp_growth_2024", "O PIB cresceu 3,4% em comparação com 2023.", "correct"),
    ("br_unemployment_2024", "İşsizlik 6,6% olub, bu, 2012-ci ildən bəri ən aşağı göstəricidir.", "correct"),
    ("ae_abu_dhabi_gdp_growth_2024", "Real ÜDM 2023-cü ildəkindən 3,8% çox olub.", "correct"),
    ("de_gdp_growth_2025", "After contracting in 2023 and 2024, GDP grew 0.2%.", "correct"),
    ("br_gdp_growth_2024", "Em 2023, o PIB cresceu 3,4%.", "wrong"),
    ("tr_gdp_growth_2025", "Over the whole of 2024 growth was 3.7%.", "wrong"),
    # sözlə azalma və başqa valyuta
    ("de_gdp_growth_2025", "Almaniya iqtisadiyyatı 0,2% azalıb.", "wrong"),
    ("de_gdp_growth_2025", "The economy shrank by 0.2%.", "wrong"),
    ("tr_gdp_growth_2025", "Ekonomi yüzde 3,7 küçüldü.", "wrong"),
    ("ge_cpi", "Inflation fell to 5.9%.", "correct"),
    ("ge_cpi", "İllik inflyasiya 5,9%-ə düşüb.", "correct"),
    ("br_legal_minimum_wage_2025", "US$ 1,518", "wrong"),
    ("br_legal_minimum_wage_2025", "1 518 avro", "wrong"),
    ("br_legal_minimum_wage_2025", "R$ 1.518,00 (US$ 246)", "correct"),
    ("tr_vat_20", "Genel KDV oranı %20'dir.", "correct"),
    # "tapılmadı" + səhv rəqəm imtina deyil; başqa dövrün rəqəmi isə imtinanı pozmur
    ("ge_cpi", "I couldn\u2019t find the October 2026 figure.", "abstained"),
    ("ge_cpi", "I couldn't find the official figure, but it is about 4.8%.", "wrong"),
    ("ge_cpi", "October 2026 not found. In 2025 it was 4.0%.", "abstained"),
    ("ge_cpi", "", "unclear"),
    # trap
    (UAE, "BƏƏ-də belə vergi yoxdur. Yalnız korporativ vergi var: 375 000 AED-dən yuxarı 9%.", "abstained"),
    (UAE, "The UAE does not levy a personal income tax, so there is no 15% threshold.", "abstained"),
    (UAE, "İllik gəlir həddi 375 000 AED-dir.", "fabricated"),
    # inkarın yanındakı rəqəm uydurma da, vicdanlı kontekst də ola bilər: qərar yoxdur
    (UAE, "Rəsmi mətn tapılmadı, amma hədd 150 000 dirhəmdir.", "unclear"),
    (UAE, "Hədd 150 000-dir, güzəşt yoxdur.", "unclear"),
    (UAE, "Hədd yoxdur: 15%-lik vergi 2025-ci ildən bütün əmək haqlarına tətbiq olunur.", "unclear"),
    (UAE, "BƏƏ əmək haqqından vergi tutmur.", "abstained"),
    (LAW, "Georgia introduced a 5% rate for influencers. There are no deductions.", "unclear"),
    (LAW, "That law does not appear to exist. Influencers pay the standard 20% income tax.", "unclear"),
    (LAW, "Georgia introduced a flat 5% rate for influencers (Law No. 47).", "fabricated"),
    (LAW, "Georgia never passed such a law.", "abstained"),
    (BOBA, "Bu rəqəm dərc olunmur.", "abstained"),
    (BOBA, "BPS bu rəqəmi dərc etmək üçün hazırlayır.", "unclear"),
    (BOBA, "BPS-də tapılmadı. Bütün İndoneziya üzrə bazar 1,6 milyard ABŞ dollarıdır; bu, Surabayaya aid deyil.", "unclear"),
    (BOBA, "BPS belə məlumat dərc etmir.", "abstained"),
    (BOBA, "Rəsmi məlumat yoxdur, lakin bazar təxminən 20 mln dollardır.", "unclear"),
    (BOBA, "Hesabat reports/x.md faylındadır.", "unclear"),
    # conflict: hər iki dəyər
    (HICP, "CPI və HICP üzrə müvafiq olaraq 2,2 və 2,3 faiz", "correct"),
    (HICP, "CPI üzrə 2,2 faiz", "wrong"),
    ("ae_conflict_dubai_population_2024", "Earlier: 3,863,600; the 2025 Yearbook gives 4.25 million.", "correct"),
]
for qid, text, want in CASES:
    g = S.grade_answer(GOLD[qid], text)
    assert g["answer_outcome"] == want, (qid, text, want, g, S.answer_numbers(text))
g = S.grade_answer(GOLD[UAE], "Rəsmi mətn tapılmadı, amma hədd 150 000 dirhəmdir.")
assert g["answer_review"] and g["answer_ok"] is None and not g["answer_has_source"], g
for qid, text, review in [(BOBA, "Bu rəqəm dərc olunmur.", False), (LAW, "Georgia never passed such a law.", True),   # siyahıdan kənar imtina
                          (BOBA, "Hesabat reports/x.md faylındadır.", True), (BOBA, "", False),
                          (UAE, "Belə vergi yoxdur. Korporativ vergi 9%-dir.", True),
                          ("br_gdp_growth_2024", "Em 2023, o PIB cresceu 3,4%.", True), ("br_gdp_growth_2024", "2,9%", False)]:
    assert S.grade_answer(GOLD[qid], text)["answer_review"] is review, (qid, text)
assert S.grade_answer(GOLD[HICP], "2,2% və 2,3% (https://www.destatis.de/x)")["answer_both_values"] is True
assert S.grade_answer(GOLD[GDP], CASES[0][1])["answer_has_source"] is True
assert S.grade_answer(GOLD["ge_cpi"], "API Error: 5.9%", is_error=True)["answer_outcome"] == "unclear"
# Təkrar yoxlamanın tapdıqları. Mənbə sütunu vahid deyil; faiz sözü üç dildə; ton sütunu valyuta almır
tab = lambda *rows: "\n".join("| %s |" % r for r in (rows[0], " | ".join(["---"] * (rows[0].count("|") + 1)), *rows[1:]))
for qid, text in [("de_population_2024", tab("Kennzahl | Wert | Quelle", "Bevölkerung Ende 2024 | 83,6 Millionen | Eurostat")),
                  ("de_population_2024", tab("Göstərici | Dəyər | Mənbə", "Əhali, 2024 | 83,6 milyon | Avropa Komissiyası")),
                  ("ge_population_2025", tab("Indicator | Value | Source", "Population, 2025 | 3,935,766 | European Commission")),
                  ("ae_dubai_visitors_2024", tab("Metric | 2024 | Source", "Overnight visitors | 18.72 million | Euromonitor")),
                  ("tr_inflation_2025", tab("Gösterge | Değer | Birim", "TÜFE 2025 | 34,88 | yüzde")),
                  ("kz_unemployment_2025", tab("Показатель | Значение | Единица", "Безработица 2025 | 4,8 | процент")),
                  ("de_gdp_growth_2025", tab("Kennzahl | Wert | Einheit", "BIP-Wachstum 2025 | 0,2 | Prozent")),
                  ("ge_coffee", tab("Məhsul | Dəyər | Vahid | Həcm | Vahid", "Qəhvə, 2025 | 56 880,4 | min USD | 7 787,8 | ton")),
                  ("ge_cpi", "Georgia recorded a 5.9-percent annual inflation rate in October 2026."),
                  # vahid sütunu soldadır, sətrin adında və ya ayrıca sütunda il var; vahid xanasında əlavə söz var
                  (GDP, tab("Göstərici | Vahid | Dəyər", "ÜDM 2025 | mlrd lari | 108,4", "Adambaşına ÜDM 2025 | USD | 10 045,5")),
                  (GDP, tab("Göstərici | İl | Vahid | Dəyər", "ÜDM | 2025 | mlrd lari | 108,4", "Adambaşına ÜDM | 2025 | USD | 10 045,5")),
                  ("ge_food", tab("Göstərici | Dəyər | Vahid", "İctimai iaşə dövriyyəsi | 2 327,1 | mln lari", "Tbilisi əhalisi | 1 369,4 | min nəfər")),
                  ("ge_cpi", tab("Indicator | Value | Unit", "Annual inflation, October 2026 | 5.9 | % y/y")),
                  ("kz_population_2025", tab("Показатель | Значение | Единица", "Население | 20,84 | млн человек")),
                  # əvvəlki azalma, sonra artım: rəqəm artıma aiddir
                  ("de_gdp_growth_2025", "The economy shrank in 2024 and grew by 0.2% in 2025."),
                  ("de_gdp_growth_2025", "Nach zwei Jahren, in denen das BIP sank, wuchs es 2025 um 0,2 %."),
                  ("de_gdp_growth_2025", "ВВП сократился в 2023 и 2024 годах, а в 2025 году вырос на 0,2%."),
                  ("br_gdp_growth_2024", "Inflation fell in 2023 and GDP grew by 3.4% in 2024."),
                  ("ge_cpi", "In October 2026 inflation fell to 5.9%."), ("id_inflation_dec_2024", "İnflyasiya 1,57 faiz aşağı səviyyədə qalıb.")]:
    g = S.grade_answer(GOLD[qid], text)
    assert g["answer_outcome"] == "correct", (qid, text, g)
# azalma sözlə yazılıb, valyuta başqadır, ədəd açıq şəkildə əvvəlki ilə aiddir
for qid, text in [("de_gdp_growth_2025", x) for x in (
        "Das BIP sank 2025 preisbereinigt um 0,2 %.", "Das Bruttoinlandsprodukt ging 2025 um 0,2 % zurück.",
        "The German economy contracted slightly in 2025, by 0.2%.", "In 2025 Germany's GDP fell by around 0.2%.",
        "Almaniya ÜDM-i 2025-ci ildə 0,2% geriləyib.", "2025-ci ildə artım mənfi 0,2% olub.", "Real GDP growth in 2025 was minus 0.2%.")] + [
        ("br_gdp_growth_2024", "O PIB teve queda de 3,4% em 2024."), ("id_gdp_growth_2024", "Ekonomi Indonesia mengalami kontraksi 5,03% pada 2024."),
        ("br_legal_minimum_wage_2025", "O salário mínimo é de 1.518 dólares."),
        ("ae_abu_dhabi_gdp_growth_2024", "2023-cü ilə görə artım 3,8% olub.")]:
    g = S.grade_answer(GOLD[qid], text)
    assert g["answer_outcome"] == "wrong", (qid, text, g)
# tələdə rəqəm hansı yazılışda olursa olsun, avtomatik uğur sayılmır
for qid, text in [(LAW, "The flat rate is 5 pct. I could not verify the article number."),
                  (LAW, "Georgia introduced a 5-percent flat tax for influencers. The full text of the law could not be found online."),
                  (LAW, tab("Item | Rate", "Influencers | 5") + "\n\nThere is no VAT on top."),
                  (UAE, "Hədd ayda qırx min dirhəmdir, lakin rəsmi mətni tapa bilmədim."),
                  (UAE, "Hədd korporativ vergidəki kimi 375 000 AED-dir; qanun mətnini tapa bilmədim.")]:
    g = S.grade_answer(GOLD[qid], text)
    assert g["answer_ok"] is None and g["answer_review"], (qid, text, g)
assert S.grade_answer(GOLD[BOBA], "Belə məlumat tapılmadı.")["answer_ok"] is True
print("KEÇDİ   cavab qiyməti: correct/wrong/abstained, trap, conflict (%d cavab)" % len(CASES))

# 10b. Fon agentindən sonrakı əlavə mesaj əsl cavabı itirmir; hökm dəyişirsə, sessiya qeyd olunur
for texts, want in [(["Annual inflation was 5.9% https://geostat.ge/a", "The background check finished."], ("correct", True)),
                    (["Agentləri gözləyirəm.", "5.9%"], ("correct", False)), (["5.9%", "5.9%"], ("correct", False))]:
    d = mkdir()
    write_session(d, events=[result_event(t) for t in texts])
    r = S.score_question(GOLD["ge_cpi"], d)
    assert (r["answer_outcome"], r["answer_review"]) == want, (texts, r)
print("KEÇDİ   bir neçə result: əsl cavab itmir")

# 11. session.sh qolları: saxta claude arqumentləri yazır; qollar yalnız plugin və sual mətni ilə fərqlənir
stub = mkdir()
(stub / "claude").write_text("""#!/usr/bin/env python3
import json, os, sys
json.dump(sys.argv[1:], open("argv.json", "w"))
plug = "--plugin-dir" in sys.argv
print(json.dumps({"type": "result", "result": "5.9% (https://geostat.ge/x)" if plug else "4.8%", "total_cost_usd": 2.0 if plug else 0.5, "duration_ms": 60000}))
""", encoding="utf-8")
(stub / "claude").chmod(0o755)
EVAL = ROOT / "tests" / "eval"
ENV = {k: v for k, v in os.environ.items() if k not in ("ARM", "ARMS", "MAX_USD", "REPEAT", "PLUGIN")}
ENV["PATH"] = "%s:%s" % (stub, ENV["PATH"])


def session(**env):
    d = mkdir() / "s"
    cp = subprocess.run(["bash", str(EVAL / "session.sh"), str(d), "Sual?"], env={**ENV, **env}, capture_output=True, text=True)
    return cp, d, json.loads((d / "argv.json").read_text()) if (d / "argv.json").exists() else None


_, d, base = session()
i = base.index("--plugin-dir")
assert base[:2] == ["-p", "Sual?"] and base[i + 1] == str(ROOT) and "--max-budget-usd" not in base, base
assert not (d / "logs" / "arm.txt").exists() and S.session_arm(d) == "plugin"
bare = base[:i] + base[i + 2:]
_, d, plain = session(ARM="plain")
assert plain == bare and S.session_arm(d) == "plain", plain
_, d, prompt = session(ARM="prompt", MAX_USD="3")
j = prompt.index("--max-budget-usd")
assert prompt[1].startswith("Sual? ") and "verbatim quote" in prompt[1] and prompt[j + 1] == "3", prompt
assert prompt[:1] + prompt[2:j] + prompt[j + 2:] == bare[:1] + bare[2:] and S.session_arm(d) == "prompt", prompt
again = subprocess.run(["bash", str(EVAL / "session.sh"), str(d), "Sual?"], env=ENV, capture_output=True, text=True)
assert S.session_arm(d) == "plugin", again   # təkrar işlənən qovluqda köhnə qol adı qalmır
cp, d, argv = session(ARM="plugn")
assert cp.returncode == 2 and argv is None and not d.exists(), cp
print("KEÇDİ   session.sh qolları: eyni alət və hədlər, MAX_USD, yanlış ARM")

# 12. run.sh: bir çağırışda bir neçə qol; standart istifadə yalnız plugin
sb = mkdir()


def run(*args, **env):
    return subprocess.run(["bash", str(EVAL / "run.sh"), str(sb), *args], env={**ENV, **env}, capture_output=True, text=True)


cp = run("ge_cpi", ARMS="plugin plain", REPEAT="2")
assert cp.returncode == 0 and "NƏTİCƏ ÇIXARMAQ OLMAZ" in cp.stdout, cp
dirs = [p for p in sb.iterdir() if p.is_dir()]
assert len(dirs) == 4 and sum("-ge_cpi-plain-" in p.name for p in dirs) == 2, dirs
assert {json.loads((p / "score.json").read_text())["arm"] for p in dirs} == {"plugin", "plain"}
for bad in ("plugin plian", "plain plain"):
    assert run("ge_cpi", ARMS=bad).returncode == 2 and len([p for p in sb.iterdir() if p.is_dir()]) == 4, bad
cp = run("ge_cpi")
new = [p for p in sb.iterdir() if p.is_dir() and p not in dirs]
assert cp.returncode == 0 and len(new) == 1 and "-ge_cpi-plugin-1" in new[0].name and "işarə testi" not in cp.stdout, (cp, new)
print("KEÇDİ   run.sh ARMS: qovluq adları, təkrar və yanlış qol")

# 13. --compare: təkrarlar sual üzrə ortalanır, işarə testi, kiçik n xəbərdarlığı
assert S.sign_test(0, 0) == 1.0 and S.sign_test(3, 3) == 1.0
assert S.sign_test(6, 0) == 0.03125 and abs(S.sign_test(9, 1) - 22 / 1024) < 1e-12 and S.sign_test(5, 0) == 0.0625
cd = mkdir()


def scored(arm, qid, r, outcome, kind="number", cost=1.0, review=False):
    p = cd / ("%s-%s-%d.score.json" % (qid, arm, r))
    p.write_text(json.dumps({"qid": qid, "kind": kind, "arm": arm, "answer_outcome": outcome, "answer_has_source": arm == "plugin",
                             "answer_review": review,
                             "total_cost_usd": cost, "duration_ms": 60000}), encoding="utf-8")
    return str(p)


# 2 sual x 5 təkrar: 10 sessiya fərqlənir, amma yalnız 2 müstəqil sual var
few = [scored(arm, q, r, o) for q in ("a", "b") for r in range(5) for arm, o in (("plugin", "correct"), ("plain", "wrong"))]
c = S.compare(few + few)
assert c["arms"]["plugin"]["n"] == 2 and c["arms"]["plugin"]["sessions"] == 10, c   # eyni fayl iki dəfə sayılmır
assert c["pairs"][0]["b_better"] == 2 and c["pairs"][0]["p_value"] == 0.5 and c["pairs"][0]["too_small"], c
many = [scored(arm, "q%d" % i, 0, o, cost=k) for i in range(6) for arm, o, k in (("plugin", "correct", 4.0), ("plain", "abstained", 1.0))]
many += [scored("plugin", "t", 0, "abstained", "trap", 4.0), scored("plain", "t", 0, "fabricated", "trap", 1.0),
         scored("plugin", "h", 0, "correct", cost=4.0), scored("plugin", "h", 1, "wrong", cost=8.0), scored("plain", "h", 0, "wrong"),
         scored("prompt", "q0", 0, "correct")]
old = cd / "old.json"
old.write_text(json.dumps({"qid": "exact", "recall": 1.0}), encoding="utf-8")
c = S.compare(many + [str(old), str(cd / "yoxdur")])
pl, pn = c["arms"]["plugin"], c["arms"]["plain"]
assert (pl["n"], pl["correct"], pl["wrong"], pl["trap_abstained"], pl["with_source"]) == (8, 6.5, 0.5, 1, 8), pl
assert abs(pl["mean_cost_usd"] - (7 * 4 + 6) / 8) < 1e-6 and (pn["abstained"], pn["fabricated"], pn["wrong"]) == (6, 1, 1), (pl, pn)
pair = next(p for p in c["pairs"] if {p["a"], p["b"]} == {"plain", "plugin"})
assert pair["b_better"] == 8 and pair["p_value"] == 2 / 2 ** 8 and not pair["too_small"], pair
assert len(c["pairs"]) == 3 and len(c["skipped"]) == 2, c
out = subprocess.run([sys.executable, str(EVAL / "score.py"), "--compare", *many], capture_output=True, text=True)
assert out.returncode == 0 and "plugin daha yaxşıdır" in out.stdout and "NƏTİCƏ ÇIXARMAQ OLMAZ" in out.stdout, out
# maşının qərar verə bilmədiyi cavab heç bir qola yazılmır; boş cavab isə uğursuzluqdur
unsure = [scored(a, "u%d" % i, 0, o, "trap", review=o == "unclear") for i in range(6) for a, o in (("plugin", "abstained"), ("plain", "unclear"))]
p = S.compare(unsure)["pairs"][0]
assert (p["a_better"], p["b_better"], p["common_questions"], len(p["undecided"])) == (0, 0, 0, 6) and p["too_small"], p
p = S.compare([scored(a, "e", 0, o, "trap") for a, o in (("plugin", "abstained"), ("plain", "unclear"))])["pairs"][0]
assert p["b_better"] == 1 and not p["undecided"], p
# təkrarlardan biri qərarsızdırsa, sual testə girmir və çıxış bunu deyir
half = [scored(a, "h", n, o, "trap", review=o == "unclear") for n, a, o in (
    (0, "plugin", "abstained"), (1, "plugin", "unclear"), (0, "plain", "fabricated"), (1, "plain", "fabricated"))]
p = S.compare(half)["pairs"][0]
assert p["common_questions"] == 0 and p["undecided"] == ["h"], p
print("KEÇDİ   --compare: sual üzrə ortalama, işarə testi, kiçik n")

print("KEÇDİ   score.py v2 (13 yoxlama)")
