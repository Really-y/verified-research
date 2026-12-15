"""searxng_autostart: işləmirsə Docker konteynerini və ya venv-i başladır; heç vaxt quraşdırmır."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import searxng_autostart as A
S = A.S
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
import tempfile
S.HOME = Path(tempfile.mkdtemp())
def no_zip(*a, **k): raise OSError("HTTP Error 403: Forbidden")
S.urllib.request.urlopen = no_zip
S.shutil.which = lambda x: "/usr/bin/git"
cloned = []
def fake_git(cmd, **k):
    cloned.append(cmd[:2]); Path(cmd[-1], "searx").mkdir(parents=True); return R(0)
S.subprocess.run = fake_git
assert S.fetch_source() and (S.HOME / "src" / "searx").is_dir() and cloned == [["git", "clone"]]
S.subprocess.run = lambda cmd, **k: R(128); __import__("shutil").rmtree(S.HOME / "src")
assert not S.fetch_source() and not (S.HOME / "src").exists() and not (S.HOME / "src.tmp").exists()
print("searxng git fallback: OK")
