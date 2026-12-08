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
# id toqquşması: fərqli tapıntı eyni id ilə -> yeni id, ziddiyyət göstərilir
(d / "p.json").write_text('[{"id":"size","indicator":"Bazar həcmi","value":"120","unit":"mln","period":"2024","country":"AZ","source_url":"a"}]')
(d / "q.json").write_text('[{"id":"size","indicator":"bazar  həcmi","value":"95","unit":"mln","period":"2024","country":"AZ","source_url":"b"},{"id":"dov 2025","indicator":"X","value":"1","source_url":"c"}]')
r = run(["-o", "pq.json", "p.json", "q.json"])
ids = [f["id"] for f in json.loads((d / "pq.json").read_text())]
assert r.returncode == 0 and ids == ["size", "size_2", "dov_2025"], (ids, r.stdout)
assert "ZİDDİYYƏT" in r.stdout and "id dəyişdirildi" in r.stdout, r.stdout
# eyni səhifə, eyni göstərici, fərqli il/ölkə itməməlidir; yazılış fərqi (57,4 / 57.4 / boşluq) dublikatdır
(d / "s.json").write_text('[{"indicator":"Pay","value":"57,4","period":"2025","source_url":"u"},{"indicator":"Pay","value":"57.4","period":"2024","source_url":"u"},'
                          '{"indicator":"pay ","value":" 57,4","period":"2025","source_url":"u"},{"indicator":"Pay","value":"57,4","period":"2025","country":"GE","source_url":"u"}]')
assert run(["-o", "s_out.json", "s.json"]).returncode == 0
assert len(json.loads((d / "s_out.json").read_text())) == 3
# boş fayl = tapıntı yoxdur; pozuq fayl = aydın xəta (traceback yox)
(d / "empty.json").write_text("")
(d / "broken.json").write_text('[{"indicator": "A"')
assert run(["-o", "e_out.json", "empty.json"]).returncode == 0
r = run(["-o", "b_out.json", "broken.json"])
assert r.returncode != 0 and "Traceback" not in r.stderr and "JSON oxunmadı" in r.stderr, r.stderr
print("merge_findings: OK")
