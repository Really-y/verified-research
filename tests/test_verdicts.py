"""Hökm hissələri: agent qısa yazır, hook doldurub imzalayır; dəyişən tapıntı, köhnə batch, başqa agent və saxta imza keçmir."""
import json, sys, tempfile
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import hook_verify as H, verdicts as D, verify_report as V
d = Path(tempfile.mkdtemp()) / "reports"; d.mkdir()
fnd, inp, part, full = (d / ("r" + x) for x in (".findings.json", ".factcheck-input.json", ".factcheck.part.json", ".factcheck.json"))
F = [{"id": i, "indicator": "Dövriyyə " + i, "value": "57,4", "unit": "mlrd", "period": "2024", "country": "AZ", "key": True, "type": "fact",
      "source_url": "https://x.az/" + i, "quote": "dövriyyə 57,4"} for i in "ab"] + [{"id": "c", "indicator": "yan", "value": "1"}]
class R:
    def __init__(s): s.p, s.lines = [], []
    def bad(s, m): s.p.append(m)
    def ok(s, m): pass
def prep(): fnd.write_text(json.dumps(F), encoding="utf-8"); D.write_input(fnd); return json.loads(inp.read_text(encoding="utf-8"))
def write(p, doc, agent):
    p.write_text(json.dumps(doc), encoding="utf-8")
    return H.guard_factcheck({"tool_name": "Write", "tool_input": {"file_path": str(p)}, "agent_type": agent})
def check(): r = R(); return V.check_factcheck(r, d / "r", F), r.p
OK = {"indicator": True, "period": True, "unit": True, "country": True}
ver = lambda *ids, v="confirmed": [{"id": i, "verdict": v, "checks": OK, "note": "", "quote": "SAXTA"} for i in ids]
FC = "deepsearch-harness:fact-checker"
g = prep(); assert [x["id"] for x in g["items"]] == ["a", "b"]
assert write(part, {"batch": g["batch"], "checked": ver("a", "b")}, "") == 2 and not part.exists() and not full.exists(), "əsas agent yaza bilməz"
assert write(part, {"batch": "yanlis", "checked": ver("a", "b")}, FC) == 2 and not full.exists()
assert write(part, {"batch": g["batch"], "checked": ver("a", "zz")}, FC) == 2 and not full.exists()
assert write(part, {"batch": g["batch"], "checked": ver("a")}, FC) == 2 and check()[0] == (1, 2), "çatışmayan hökm bildirilir"
assert write(part, {"batch": g["batch"], "checked": ver("a", "b")}, FC) == 0 and not part.exists()
assert check() == ((2, 2), []) and "SAXTA" not in full.read_text(encoding="utf-8")
assert prep()["items"] == []                                        # hamısı qüvvədədir
F[1]["value"] = "58,1"; old = g["batch"]; assert check()[0] == (1, 2), "dəyişən tapıntının hökmü köhnədir"
g = prep(); assert [x["id"] for x in g["items"]] == ["b"]           # yalnız dəyişən
assert write(part, {"batch": old, "checked": ver("b")}, FC) == 2 and check()[0] == (1, 2), "köhnə batch"
assert write(part, {"batch": g["batch"], "checked": ver("b", v="needs_fix")}, FC) == 0 and check()[0] == (1, 2)
g = prep(); assert write(part, {"batch": g["batch"], "checked": ver("b")}, FC) == 0 and check()[0] == (2, 2)
full.write_text(full.read_text(encoding="utf-8") + " ", encoding="utf-8")
assert len(prep()["items"]) == 2, "imzası pozulmuş hökmlər təkrar istifadə olunmur"
# attribution
cl = [{"cid": "C1", "sentence": "Cümlə 57,4.", "findings": ["a"], "evidence": []}]
(d / "r.claims.json").write_text(json.dumps({"batch": D.batch_of(cl), "claims": cl}), encoding="utf-8")
ap = d / "r.attribution.part.json"; doc = {"batch": D.batch_of(cl), "verdicts": [{"cid": "C1", "verdict": "supported", "reason": "x"}]}
assert write(ap, doc, FC) == 2 and not (d / "r.attribution.json").exists()
assert write(ap, doc, "attribution-judge") == 0 and V.receipt_ok(d / "r.attribution.json")
v = json.loads((d / "r.attribution.json").read_text(encoding="utf-8"))["verdicts"][0]
assert (v["sentence"], v["findings"]) == ("Cümlə 57,4.", ["a"])
print("verdicts: OK")
