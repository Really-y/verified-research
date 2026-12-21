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
# --from: Write ilə yazılmış fayl (heredoc məhdud icazəli sessiyada rədd edilir; real sessiyada 12 dəfə rədd olundu)
(d / "incoming").mkdir()
(d / "incoming" / "x-1.json").write_text('[{"indicator":"D","value":"4","source_url":"w"}]')
r = run(["--add", "a.json", "--from", "incoming/x-1.json"])
assert r.returncode == 0, r.stderr
assert [f["indicator"] for f in json.loads((d / "a.json").read_text())] == ["A", "B", "D"]
assert not (d / "incoming" / "x-1.json").exists()          # əlavə olunandan sonra silinir
r = run(["--add", "a.json", "--from", "incoming/yoxdur.json"])
assert r.returncode != 0 and "tapılmadı" in (r.stderr + r.stdout)
(d / "incoming" / "bad.json").write_text("bad")
assert run(["--add", "a.json", "--from", "incoming/bad.json"]).returncode != 0
assert (d / "incoming" / "bad.json").exists()               # səhvdə silinmir
print("merge_findings: OK")
