"""stop_gate.py: hesabat yazılıb addım atlananda bir dəfə dayandırır; qalan hallarda susur. copies() və recall."""
import contextlib
import gzip
import io
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.dont_write_bytecode = True
os.environ.pop("VERIFIED_RESEARCH_STOP_GATE", None)
import evidence as E  # noqa: E402
import stop_gate as G  # noqa: E402

with tempfile.TemporaryDirectory() as t:
    d = Path(t) / "research" / "kz"; (d / "ev").mkdir(parents=True)
    tr = Path(t) / "t.jsonl"; tr.write_text("... research/kz/ev/a.json ...", encoding="utf-8")
    fact = lambda i, u, c="x": dict(id=i, claim=c, value="1", quote="1", url=u, status="ok")
    (d / "ev" / "a.json").write_text(json.dumps([fact("a1", "https://a.kz/1", "Kakao gəliri"), fact("a2", "https://b.kz/2")]), encoding="utf-8")
    P = {"cwd": t, "transcript_path": str(tr)}
    assert G.decide(P) is None, "hesabat yazılmamış dayandırır (fon agentləri gözlənilir)"
    (d / "report.src.md").write_text("x [[a1]]", encoding="utf-8")
    assert G.decide(dict(P, stop_hook_active=True)) is None and G.decide({"cwd": t}) is None
    tr.write_text("başqa iş", encoding="utf-8"); assert G.decide(P) is None, "başqa sessiyaya qarışır"
    tr.write_text("research/kz", encoding="utf-8"); assert G.decide(P, now=time.time() + 7 * 3600) is None
    os.environ["VERIFIED_RESEARCH_STOP_GATE"] = "off"; assert G.decide(P) is None; os.environ.pop("VERIFIED_RESEARCH_STOP_GATE")
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "stop_gate.py")], input=json.dumps(P), capture_output=True, text=True)
    out = json.loads(r.stdout)
    assert out["decision"] == "block" and "plan.json" in out["reason"] and "yazı yoxlaması" in out["reason"] and "report.md" in out["reason"], out
    assert G.decide(P) is None, "eyni qovluq üçün ikinci dəfə dayandırır"
    bad = subprocess.run([sys.executable, str(ROOT / "scripts" / "stop_gate.py")], input="pozuq", capture_output=True, text=True)
    assert bad.returncode == 0 and not bad.stdout

    # plan və hesabat var, amma skriptlər heç işləməyib: bir dəfə dayandır
    with tempfile.TemporaryDirectory() as t3:
        q = Path(t3) / "research" / "az"; q.mkdir(parents=True); P3 = {"cwd": t3, "transcript_path": str(tr)}
        tr.write_text("research/az", encoding="utf-8"); (q / "plan.json").write_text("[]", encoding="utf-8")
        assert G.decide(P3) is None, "hesabatsız dayandırır"
        (Path(t3) / "report.md").write_text("x", encoding="utf-8"); os.utime(Path(t3) / "report.md", (time.time() + 5,) * 2)
        r3 = G.decide(P3); assert r3 and "avtomatik yoxlamadan keçməyib" in r3["reason"] and G.decide(P3) is None, r3

    # surətlər: fərqli saytda eyni press-reliz bir mənbədir, fərqli mətn iki mənbədir
    E.V.SNAP_DIR = Path(t) / "research" / ".pages"; E.V.SNAP_DIR.mkdir()
    pr = " ".join("söz%d" % i for i in range(300))
    page = lambda u, x: E.V.snap_path(u).write_bytes(gzip.compress(json.dumps({"text": x}).encode()))
    page("https://a.kz/1", "Menyu Ana səhifə " + pr); page("https://b.kz/2", pr + " Bizi izləyin"); page("https://c.kz/3", " ".join("başqa%d" % i for i in range(300)))
    g = E.copies(["https://a.kz/1", "https://b.kz/2", "https://c.kz/3", "https://yox.kz/"])
    assert g["https://a.kz/1"] == g["https://b.kz/2"] != g["https://c.kz/3"] and len(set(g.values())) == 3, g
    (d / "plan.json").write_text("[]", encoding="utf-8")
    (d / "sintez.json").write_text(json.dumps([dict(conclusion="n", facts=["a1", "a2"], cause="c", conflict="k", verdict="h", changes_if="i")] * 3), encoding="utf-8")
    assert any("surətləridir" in x for x in E.gate(d)), E.gate(d)
    new = Path(t) / "research" / "yeni"; (new / "ev").mkdir(parents=True)
    b = io.StringIO()
    with contextlib.redirect_stdout(b):
        E.cmd_recall(new, ["kakao"])
    assert "kz/a1" in b.getvalue() and "a2" not in b.getvalue() and "cəmi 1 fakt" in b.getvalue(), b.getvalue()
print("test_stop_gate: OK")
