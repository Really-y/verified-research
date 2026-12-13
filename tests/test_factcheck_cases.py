"""C3 sınaq dəstinin özünü yoxlayır (pulsuz): hər halın sitatı mənbə surətində hərfi var və rəqəm sitatdadır,
yəni yoxlama skripti bu semantik səhvləri keçirir; qiymətləndirici nəzarət və səhv hallarını düz sayır."""
import json, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "scripts")); sys.path.insert(0, str(ROOT / "agents"))
import verify_report as V
import factcheck_cases as C

for cid, exp, kind, fname, f in C.CASES:
    raw = C.fixture(fname).read_text(encoding="utf-8")
    text = (V.api_lines("u", raw) + "\n\n" + raw) if fname.endswith(".json") else raw
    assert V.quote_in_text(f["quote"], text), (cid, "sitat mənbədə yoxdur")
    assert f["value"] in f["quote"], (cid, "dəyər sitatda yoxdur")
    assert (exp == "ok") == (kind is None), cid
assert sum(e == "ok" for _, e, *_ in C.CASES) >= 4 and sum(e == "bad" for _, e, *_ in C.CASES) >= 8
d = Path(tempfile.mkdtemp())
C.prepare(d, "http://127.0.0.1:9")
F = json.loads((d / "reports" / "fc.findings.json").read_text(encoding="utf-8"))
assert len(F) == len(C.CASES) and all(x["key"] and x["source_url"].startswith("http://127.0.0.1:9/") for x in F)
assert all((d / "site" / n).exists() for n in C.TIER)
# mükəmməl hökmlər: hamısı tutulur, yanlış rədd yoxdur
fc = {"checked": [{"id": cid, "verdict": "confirmed" if e == "ok" else "needs_fix",
                   "checks": {k: (k != kind) for k in ("indicator", "period", "unit", "country")}} for cid, e, kind, *_ in C.CASES]}
(d / "reports" / "fc.factcheck.json").write_text(json.dumps(fc))
r = C.score(d)
assert r["caught"] == r["bad"] and r["false_reject"] == 0 and r["missing"] == 0
# hər şeyi təsdiqləyən agent: heç nə tutulmur
fc = {"checked": [{"id": cid, "verdict": "confirmed"} for cid, *_ in C.CASES]}
(d / "reports" / "fc.factcheck.json").write_text(json.dumps(fc))
r = C.score(d)
assert r["caught"] == 0 and r["false_reject"] == 0
print("factcheck_cases: OK")
