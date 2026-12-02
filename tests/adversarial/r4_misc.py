import sys, os, json, time, subprocess
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib
from lib import *
S1 = "2025-ci ildə pərakəndə ticarət dövriyyəsi 57,4 milyard manat təşkil etmişdir."
P = page("/stat.html", html("<p>%s</p>" % S1)); U = A + P; link = "[DSK](%s)" % U
good = fact("Dövriyyə", "57,4", U, S1); base = "2025-ci ildə dövriyyə 57,4 mlrd manat olub. "; row = [["Dövriyyə", "57,4 mlrd manat", link]]
def timed(name, *a, **kw):
    t = time.time(); r = run(name, *a, **kw); print("      %.1fs" % (time.time() - t))
# ---- perf
words = ("Bazar təhlili göstərir ki dövriyyə 57,4 mlrd manat olub və 2025-ci ildə artım davam edib. " * 7000)
timed("q01_100k_words", md(base + words, row), [good], note="100k-word report")
big = page("/big5.html", html("<p>%s</p>" % S1 + "<table>" + "<tr><td>Rayon</td><td>12 345,6</td><td>7 890</td></tr>" * 100000 + "</table>"))
timed("q02_5mb_page", md(base, [["Dövriyyə", "57,4 mlrd manat", "[b](%s)" % (A + big)]]), [fact("Dövriyyə", "57,4", A + big, S1)], note="5 MB table page")
scr = page("/scr.html", html("<p>%s</p>" % S1 + "<script " * 150000))
timed("q03_unclosed_script", md(base, [["Dövriyyə", "57,4 mlrd manat", "[b](%s)" % (A + scr)]]), [fact("Dövriyyə", "57,4", A + scr, S1)], note="1 MB of unclosed '<script '")
cm = page("/cm.html", html("<p>%s</p>" % S1 + "<!-- " * 200000))
timed("q04_unclosed_comment", md(base, [["Dövriyyə", "57,4 mlrd manat", "[b](%s)" % (A + cm)]]), [fact("Dövriyyə", "57,4", A + cm, S1)], note="1 MB of unclosed '<!--'")
timed("q05_md_unclosed_lt", md(base + "<a " * 60000, row), [good], note="report with 60k unclosed '<a '")
timed("q06_md_unclosed_cmt", md(base + "<!-- " * 60000, row), [good], note="report with 60k unclosed '<!--'")
timed("q07_suffix_backtrack", md(base + "Qiymət 9 milyon" + "ına" * 34 + "z.", row), [good], note="_AZ_SUFFIX nested star: 'milyon'+'ına'*34")
timed("q08_long_digit_run", md(base + " ".join(["123"] * 3000), row), [good], note="3000-group digit run (_sub_runs O(n^2))")
timed("q09_many_findings", md(base, row), [good] + [fact("X%d" % i, "57,4", U, S1, key=None) for i in range(3000)], note="3000 findings")
# ---- odd JSON
def C(name, findings=None, cov=COV, crit=CRIT, note=""):
    run(name, md(base, row), findings if findings is not None else [good], cov=cov, crit=crit, note=note)
C("j01_cov_searched_int", cov={"type": "other", "items": {"a": {"status": "partial", "searched": 5}, "b": {"status": "found"}, "c": {"status": "found"}}}, note="searched: 5")
C("j02_cov_status_list", cov={"type": "other", "items": {"a": {"status": ["found"]}, "b": {"status": "found"}, "c": {"status": "found"}}}, note="status: [..]")
C("j03_crit_severity_list", crit=dict(CRIT, objections=[dict(CRIT["objections"][0], severity=["high"])] + CRIT["objections"][1:]), note="severity: [..]")
C("j04_crit_response_dict", crit=dict(CRIT, objections=[dict(CRIT["objections"][0], response={})] + CRIT["objections"][1:]), note="response: {}")
C("j05_methods_int", cov={"type": "market", "items": dict({d: {"status": "found"} for d in DIMS}, market_size={"status": "found", "methods": 5})}, note="methods: 5")
C("j06_find_weird", findings=[good, {"indicator": ["a"], "value": {"x": 1}, "type": "estimate", "calc": [1], "inputs": 5, "assumptions": {"a": 1}}, 5, None, "x", {"type": "estimate", "value": "1", "calc": 3, "value_num": "x"}], note="weird finding types")
C("j07_find_nan", findings=[dict(good, value_num=float("nan"), corroboration=[{"source_url": 5, "quote": None, "value": 1e400, "value_num": float("inf"), "source_tier": "1"}])], note="NaN/inf/1e400")
C("j08_tier_types", findings=[dict(good, source_tier=1.0, key="yes", period=2025, stale_note=5, country=["AZ"], corroboration={"a": 1})], note="float tier, int period")
C("j09_est_types", findings=[good, {"indicator": "E", "value": 4.78, "type": "estimate", "formula": 1, "calc": "57.4/12", "inputs": [57.4, None, {"a": 1}], "assumptions": [1, [2]], "value_num": True}], note="estimate numeric fields")
C("j10_cov_items_list", cov={"type": {"a": 1}, "items": {"a": 1, "b": None, "c": []}}, note="items values non-dict")
C("j11_crit_list", crit=["x"], note="critique is list"); C("j12_crit_fields", crit={"author": ["critic"], "objections": {"a": 1}, "assumptions": 5, "counter_case": 9}, note="critique odd fields")
def B(name, b, note):
    run(name, md(base, row), [good], cov={"type": "company", "items": {d: {"status": "found"} for d in ["identity","ownership","financials","business_model","market_position","management","legal_issues","risks"]}}, note=note)
    d = HERE / "cases" / name / "reports"; (d / (name + ".brief.json")).write_text(json.dumps(b), encoding="utf-8")
    r = subprocess.run([sys.executable, ROOT + "/scripts/verify_report.py", str(d / (name + ".md")), "--delay", "0"], capture_output=True, text=True, env=dict(os.environ, VERIFY_TODAY="2026-12-01", VERIFY_RETRIES="0"))
    o = r.stdout + r.stderr; res = "PASS" if "YOXLAMA KEÇDİ" in o else ("CRASH" if "Traceback" in o else "REJECT")
    RESULTS[-1] = (name, res, note, [o.strip().splitlines()[-1][:150]]); print("   -> with brief:", res, o.strip().splitlines()[-1][:150] if res == "CRASH" else "")
OKB = {"decision": "Şirkət tərəfdaşla müqavilə bağlamaq barədə qərar verir", "criteria": ["maliyyə vəziyyəti"]}
B("j20_brief_criteria_int", dict(OKB, criteria=5, critical_unknowns=[{"question": "Borc?", "answer": "yox"}]), "criteria: 5")
B("j21_brief_unk_int", dict(OKB, critical_unknowns=5), "critical_unknowns: 5")
B("j22_brief_section_list", dict(OKB, critical_unknowns=[{"question": "Borc?", "section": ["financials"]}]), "section: [..] (unhashable)")
B("j23_brief_plan_str", dict(OKB, critical_unknowns=[{"question": "Borc?", "section": "x", "primary_research": "sorğu"}]), "primary_research: str")
json.dump(RESULTS, open(HERE / "r4misc_results.json", "w"), ensure_ascii=False, indent=1)
