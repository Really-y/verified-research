"""searxng_autostart: işləmirsə və konteyner varsa `docker start`; Docker yoxdursa heç nə; heç vaxt quraşdırmır."""
import sys, subprocess, shutil, urllib.request
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import searxng_autostart as A
calls = []
def down(*a, **k): raise OSError("down")
class R:
    def __init__(s, rc): s.returncode = rc
urllib.request.urlopen = down
subprocess.run = lambda cmd, **k: (calls.append(cmd[1:3]), R(0))[1]
shutil.which = lambda x: "/usr/bin/docker"
assert A.main() == 0 and calls == [["container", "inspect"], ["start", "searxng"]], calls
calls.clear(); subprocess.run = lambda cmd, **k: (calls.append(cmd[1:3]), R(1))[1]
assert A.main() == 0 and calls == [["container", "inspect"]]           # konteyner yoxdur: run/pull yoxdur
calls.clear(); shutil.which = lambda x: None
assert A.main() == 0 and calls == []                                    # Docker yoxdur
print("searxng autostart: OK")
