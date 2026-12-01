import sys, os, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
import lib, subprocess
S1 = "2025-ci ildə pərakəndə ticarət dövriyyəsi 57,4 milyard manat təşkil etmişdir."
P = page("/stat.html", html("<p>%s</p><p>Göstərici 111 ədəd, digəri 111 111 ədəd.</p>" % S1)); U = A + P; link = "[DSK](%s)" % U
good = fact("Dövriyyə", "57,4", U, S1); base = "2025-ci ildə dövriyyə 57,4 mlrd manat olub. "; row = [["Dövriyyə", "57,4 mlrd manat", link]]
E = lambda **kw: dict({"indicator": "T", "type": "estimate", "formula": "f", "inputs": ["57,4"], "value": "62,1"}, **kw)
def T(name, extra, findings, note="", **kw):
    t0 = time.time()
    try: run(name, md(base + extra, row), findings, note=note, **kw)
    except subprocess.TimeoutExpired: print("HANG    %s (>60s) %s" % (name, note)); RESULTS.append((name, "HANG", note, []))
    print("          %.1fs" % (time.time() - t0))
_r = subprocess.run
subprocess.run = lambda *a, **k: _r(*a, **dict(k, timeout=k.get("timeout", 60)))
T("x01_inf_no_fact", "TƏXMİN 62,1.", [E(calc="1e999")], note="calc inf, no fact findings")
T("x02_complex", "TƏXMİN 62,1.", [good, E(calc="(57.4 - 100) ** 0.5")], note="complex result")
T("x03_deep_unary", "TƏXMİN 62,1.", [good, E(calc="-" * 3000 + "57.4")], note="RecursionError")
T("x04_bad_ipv6_url", "", [fact("Dövriyyə", "57,4", "http://[::1/stat.html", S1)], note="malformed URL")
T("x05_url_list", "", [fact("Dövriyyə", "57,4", [U], S1)], note="source_url is a list")
T("x06_quote_int", "", [fact("Dövriyyə", "57,4", U, 574)], note="quote is a number")
T("x07_value_float", "", [fact("Dövriyyə", 57.4, U, S1.replace("57,4", "57.4"))], note="value JSON number (page has 57,4)")
c = json.loads(json.dumps(CRIT)); c["assumptions"] = 5
T("x08_crit_assump_int", "", [good], crit=c, note="critique assumptions not a list")
c2 = json.loads(json.dumps(CRIT)); c2["objections"] = "abc"
T("x09_crit_obj_str", "", [good], crit=c2, note="objections is a string")
T("x10_corr_str", "", [dict(good, corroboration="http://x")], note="corroboration is a string")
T("x11_tier_bool_period_int", "", [dict(good, source_tier=True, period=2025)], note="tier bool")
T("x12_cov_items_list", "", [good], cov={"type": ["market", ["x"]], "items": {}}, note="coverage type nested list")
T("x13_inputs_dict", "TƏXMİN 62,1.", [good, E(calc="57.4+4.7", inputs={"a": 1}, assumptions=4.7)], note="assumptions is a float")
T("p01_splits_exponential", "Rəqəm 1 " + "111 " * 36 + "222 ədəd.", [good, fact("a", "111", U, "Göstərici 111 ədəd", key=None), fact("b", "111 111", U, "digəri 111 111 ədəd", key=None)], note="splits_into exponential")
T("p02_long_number_run", "Kodlar: 1 " + "234 " * 2500 + ".", [good], note="long digit-group run (value_in/_sub_runs)")
json.dump(RESULTS, open(HERE / "r3cr_results.json", "w"), ensure_ascii=False, indent=1)
