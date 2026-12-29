"""draco.py: rəsmi bal düsturu, mənfi çəki, çatışmayan hökm, anonimləşdirmə, tapşırıq seçiminin sabitliyi."""
import contextlib
import io
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "eval" / "draco"))
sys.dont_write_bytecode = True
import draco as D  # noqa: E402

rub = {"sections": [{"criteria": [{"id": "a", "weight": 10, "requirement": "x"}, {"id": "b", "weight": 10, "requirement": "y"}]},
                    {"criteria": [{"id": "bad", "weight": -15, "requirement": "z"}]}]}
assert D.score_one(rub, {"a": "MET", "b": "UNMET", "bad": "UNMET"}) == 50
assert D.score_one(rub, {"a": "MET", "b": "UNMET", "bad": "MET"}) == 0
assert D.score_one(rub, {"a": "MET", "b": "MET", "bad": "MET"}) == 25
try:
    D.score_one(rub, {"a": "MET", "b": "MET"}); raise SystemExit("çatışmayan hökm səssiz keçdi")
except ValueError:
    pass
with tempfile.TemporaryDirectory() as t:
    t = Path(t)
    (t / "test.jsonl").write_text("\n".join(json.dumps({"id": "%08d-x" % i, "domain": "Finance", "problem": "q%d" % i, "answer": json.dumps(rub)}) for i in range(9)))
    with contextlib.redirect_stdout(io.StringIO()) as o1:
        D.select(t / "test.jsonl", t / "T", 1)
    tid = o1.getvalue().split()[0]
    for arm in ("ours", "plain"):
        r = t / "R" / arm / tid; (r / "logs").mkdir(parents=True)
        (r / "logs" / "session.jsonl").write_text(json.dumps({"type": "result", "result": "son cavab, fayl: /home/x/report.md", "total_cost_usd": 1.5}))
    ev = t / "R" / "ours" / tid / "research" / "a"; ev.mkdir(parents=True)
    (ev / "report.md").write_text("Hesabat 5% [[1]](http://a)°\n**Yoxlama:** evidence.md\n" + "mətn " * 40); (ev / "evidence.md").write_text("x" * 9999)
    with contextlib.redirect_stdout(io.StringIO()):
        D.pack(t / "T", t / "R", t / "G")
    key = json.loads((t / "KEY.json").read_text())
    texts = {v["arm"]: (t / "G" / c / "response.md").read_text() for c, v in key.items()}
    assert "Hesabat 5%" in texts["ours"] and "°" not in texts["ours"] and "evidence.md" not in texts["ours"] and "/home/" not in texts["plain"]
    assert "weight" not in (t / "G" / next(iter(key)) / "criteria.json").read_text()
    for c, v in key.items():
        (t / "G" / c / "verdict.json").write_text(json.dumps({"a": "MET", "b": "MET" if v["arm"] == "ours" else "UNMET", "bad": "UNMET"}))
    with contextlib.redirect_stdout(io.StringIO()) as o:
        D.score(t / "G", t / "T")
    assert o.getvalue().startswith("ours") and "bal 100.0" in o.getvalue() and "bal 50.0" in o.getvalue()
print("test_draco: OK")
