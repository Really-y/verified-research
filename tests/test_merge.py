"""merge_findings.py: --add stdin siyahını əlavə edir, -o dublikatsız birləşdirir və id verir."""
import json, subprocess, sys, tempfile
from pathlib import Path
M = str(Path(__file__).resolve().parent.parent / "scripts" / "merge_findings.py")
d = Path(tempfile.mkdtemp())
run = lambda args, inp="": subprocess.run([sys.executable, M] + args, input=inp, capture_output=True, text=True, cwd=d)
assert run(["--add", "a.json"], '[{"indicator":"A","value":"1","source_url":"u"},{"indicator":"B","value":"2","source_url":"u"}]').returncode == 0
assert run(["--add", "b.json"], '{"indicator":"A","value":"1","source_url":"u"}').returncode == 0
(d / "o.json").write_text('[{"id":"f1","indicator":"C","value":"3","source_url":"v"}]')
assert run(["-o", "o.json", "a.json", "b.json"]).returncode == 0
got = [(f["id"], f["indicator"]) for f in json.loads((d / "o.json").read_text())]
assert got == [("f1", "C"), ("f2", "A"), ("f3", "B")], got
assert run(["--add", "c.json"], "bad").returncode != 0 and not (d / "c.json").exists()
print("merge_findings: OK")
