"""searxng_autostart: işləmirsə Docker konteynerini və ya venv-i başladır; heç vaxt quraşdırmır."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import searxng_autostart as A
S = A.S
A.RX.autostart = lambda: None   # RustXNG ayrıca yoxlanır (aşağıda)
calls = []
class R:
    def __init__(s, rc): s.returncode = rc
S.healthy = lambda t=3: False
A.subprocess.run = lambda cmd, **k: (calls.append(cmd[1:3]), R(0))[1]
S.shutil.which = lambda x: "/usr/bin/docker"
assert A.main() == 0 and calls == [["container", "inspect"], ["start", "searxng"]], calls
calls.clear(); A.subprocess.run = lambda cmd, **k: (calls.append(cmd[1:3]), R(1))[1]
started = []; S.start_local = lambda: started.append(1) or True
S.venv_python = lambda: Path(__file__)              # venv var
assert A.main() == 0 and calls == [["container", "inspect"]] and started == [1]   # konteyner yoxdur: venv başladılır
calls.clear(); started.clear(); S.shutil.which = lambda x: None; S.venv_python = lambda: Path("/yoxdur/python")
assert A.main() == 0 and calls == [] and started == []                             # heç nə quraşdırılmayıb: heç nə etmir
S.os.environ["VERIFIED_RESEARCH_SEARXNG"] = "off"; S.venv_python = lambda: Path(__file__)
assert A.main() == 0 and started == []                                             # imtina
print("searxng autostart: OK")
import os, importlib
import searx_search as X
os.environ["VERIFIED_RESEARCH_SEARXNG"] = "off"; os.environ["SEARXNG_URL"] = "http://127.0.0.1:1"
assert X.resolve_base() is None   # imtina SEARXNG_URL-dən də güclüdür
print("searxng opt-out: OK")
import json
# RustXNG: səs-küy motorlarının tək gətirdiyi nəticə atılır, digərləri qalır; imtina işləyir
X.urllib.request.urlopen = lambda req, timeout=0: __import__("io").BytesIO(json.dumps({"results": [
    {"url": "https://developer.mozilla.org/x", "engines": ["mdn"]},
    {"url": "https://geostat.ge/y", "engines": ["naver", "mdn"]}]}).encode())
own, err = X.query_engine("http://rx", "q", "rustxng")
assert [o["url"] for o in own] == ["https://geostat.ge/y"] and err == [], own
os.environ["VERIFIED_RESEARCH_RUSTXNG"] = "off"
assert X.resolve_rustxng() is None
print("rustxng filtr + opt-out: OK")
