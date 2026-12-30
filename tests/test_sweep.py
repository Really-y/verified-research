"""sweep.py və evidence.py map: tapılan ünvanlar itmir, açılmamışlar oxunur, uyğun parça seçilir, ziddiyyət sintezdə buraxılmır."""
import contextlib
import http.server
import io
import json
import os
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.dont_write_bytecode = True
import evidence as E  # noqa: E402
import sweep as W  # noqa: E402

# WebSearch cavabının iki forması: mətn içində JSON və obyekt
raw = 'Web search results\n\nLinks: [{"title":"A \\"b\\" c","url":"https://a.kz/1"},{"title":"D","url":"https://d.kz/2"}]'
assert [u for _, u in W.parse_results(raw)] == ["https://a.kz/1", "https://d.kz/2"]
assert [u for _, u in W.parse_results({"results": [{"content": [{"title": "X", "url": "https://x.kz/"}]}, raw]})] == ["https://x.kz/", "https://a.kz/1", "https://d.kz/2"]

fill = " ".join("dolğu%d" % i for i in range(150))
BODY = {"/robots.txt": "User-agent: *\nDisallow: /gizli", "/good": "<p>%s The property crisis cut fund returns by 31 percent in 2022 after regulators acted. %s</p>" % (fill, fill),
        "/copy": "<p>%s The property crisis cut fund returns by 31 percent in 2022 after regulators acted. %s</p>" % (fill, fill), "/off": "<p>%s</p>" % " ".join("futbol%d" % i for i in range(200)),
        "/gizli": "<p>property crisis %s</p>" % fill, "/used": "<p>property crisis %s</p>" % fill}
hits = []


class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        hits.append(self.path)
        b = BODY.get(self.path)
        self.send_response(200 if b else 404)
        self.send_header("Content-Type", "text/plain" if "robots" in self.path else "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write((b or "").encode())

    def log_message(self, *a):
        pass


s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
threading.Thread(target=s.serve_forever, daemon=True).start()
B = "http://127.0.0.1:%d" % s.server_port
with tempfile.TemporaryDirectory() as t:
    assert W.remember(t, "q", raw) == 0 and not (Path(t) / "research").exists(), "başqa layihəyə fayl yazılır"
    d = Path(t) / "research" / "x"; (d / "ev").mkdir(parents=True)
    hook = {"tool_name": "WebSearch", "cwd": t, "tool_input": {"query": "fund returns property crisis"},
            "tool_response": "Links: " + json.dumps([{"title": p, "url": B + p} for p in ("/good", "/off", "/gizli", "/used", "/yox")])}
    subprocess.run([sys.executable, str(ROOT / "scripts" / "hook_verify.py")], input=json.dumps(hook), text=True, capture_output=True, cwd=t)
    assert len(json.loads((Path(t) / "research/.pages/found.jsonl").read_text(encoding="utf-8"))["r"]) == 5, "hook ünvanları yadda saxlamır"
    F = lambda i, v, u, **k: dict(dict(id=i, claim="Fund return 2022", value=v, unit="%", period="2022", quote=v, url=u, status="ok"), **k)
    (d / "ev" / "a.json").write_text(json.dumps([F("a1", "31", B + "/used", plan="p1"), F("a2", "18", "https://other.kz/z", plan="p1"), F("a3", "5", "https://z.kz/", claim="başqa")]), encoding="utf-8")
    (d / "plan.json").write_text(json.dumps([{"id": "p1", "item": "Gəlir niyə düşdü", "kind": "cause", "terms": ["property crisis", "regulators", "returns"]}, {"id": "p2", "item": "boş", "kind": "risk", "terms": ["zzzz"]}]), encoding="utf-8")
    assert any("sweep.py" in x for x in E.gate(d)), "süpürmə atlananda qapı susur"
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "sweep.py"), "research/x", "--seconds", "20"], cwd=t, capture_output=True, text=True)
    md = (d / "sweep.md").read_text(encoding="utf-8")
    assert r.returncode == 0 and "property crisis cut fund returns by 31 percent" in md and "futbol" not in md and "/used" not in md, r.stdout + r.stderr + md
    assert "/gizli" not in hits and "/used" not in hits and "robots.txt 1" in r.stdout and "boş" in r.stdout, (hits, r.stdout)
    b = io.StringIO()
    with contextlib.redirect_stdout(b):
        E.cmd_map(d)
    out = (d / "map.md").read_text(encoding="utf-8")
    assert "RAZI DEYİL" in b.getvalue() and "BOŞ" in b.getvalue() and len(b.getvalue()) < 900, b.getvalue()
    assert "2 müstəqil mənbə" in out and "RAZI DEYİL: a1 (31) və a2 (18)" in out and "BOŞ" in out and "PLANA DÜŞMƏYƏN FAKTLAR: 1" in out, out
    S = dict(conclusion="n", facts=["a1", "a3"], cause="c", conflict="k", verdict="h", changes_if="i")
    (d / "sintez.json").write_text(json.dumps([S] * 3), encoding="utf-8")
    assert any("a1-ə zidd fakt (a2)" in x for x in E.gate(d)), E.gate(d)
    (d / "sintez.json").write_text(json.dumps([dict(S, conflict="a2 yalnız rübü ölçür")] * 3), encoding="utf-8")
    assert not any("zidd fakt" in x for x in E.gate(d))
    # sınaq: sintezin toxunmadığı fakt siyahıya düşür, nəticəyə qarşı fakt sintezdən kənarda qala bilmir
    rows = json.loads((d / "ev" / "a.json").read_text(encoding="utf-8")) + [F("a4", "7", "https://q.kz/", claim="Əks hal", plan="p2")]
    (d / "ev" / "a.json").write_text(json.dumps(rows), encoding="utf-8")
    assert any("sınanmayıb" in x for x in E.gate(d))
    with contextlib.redirect_stdout(io.StringIO()):
        E.cmd_challenge(d)
    ch = (d / "challenge.md").read_text(encoding="utf-8")
    assert "a4 |" in ch and "a1 |" not in ch and "a2 |" not in ch, ch
    put = lambda *r: (d / "challenge.json").write_text(json.dumps(list(r)), encoding="utf-8")
    put({"id": "a4", "effect": "limits", "hits": "n"}); assert any("a4 nəticəyə qarşıdır" in x for x in E.gate(d))
    put({"id": "zz", "effect": "limits"}); assert any("belə fakt yoxdur" in x for x in E.gate(d))
    put({"id": "a4", "effect": "limits", "hits": "n"})
    (d / "sintez.json").write_text(json.dumps([dict(S, conflict="a2 yalnız rübü ölçür; a4 əksini göstərir")] * 3), encoding="utf-8")
    assert not any("SINAQ" in x for x in E.gate(d)), E.gate(d)
    (d / "report.src.md").write_text("Gəlir 31% düşdü [[a1]].", encoding="utf-8")
    b = io.StringIO()
    with contextlib.redirect_stdout(b):
        E.cmd_render(d / "report.src.md", "az")
    assert "ƏKS SÜBUT HESABATDA YOXDUR: a4" in b.getvalue(), b.getvalue()
s.shutdown()
rows = {"x": F("x", "31", "https://a.kz", claim="Cargill payı 2022"), "y": F("y", "18", "https://b.kz", claim="Olam payı 2022")}
assert not E.clashes(["x", "y"], rows), "fərqli şirkətlər ziddiyyət sayılır"
print("test_sweep: OK")
