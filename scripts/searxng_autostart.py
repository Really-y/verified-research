#!/usr/bin/env python3
"""SessionStart hook: SearXNG konteyneri quraşdırılıb amma dayanıbsa, işə salır. Heç nə quraşdırmır, səssizdir.
Docker yoxdursa, konteyner yoxdursa və ya SearXNG onsuz da işləyirsə, heç nə etmir."""
import shutil
import subprocess
import sys
import urllib.request


def main():
    try:
        with urllib.request.urlopen("http://127.0.0.1:8888/healthz", timeout=2) as r:
            if r.status == 200:
                return 0
    except Exception:
        pass
    if not shutil.which("docker"):
        return 0
    try:
        if subprocess.run(["docker", "container", "inspect", "searxng"], capture_output=True, timeout=8).returncode == 0:
            subprocess.run(["docker", "start", "searxng"], capture_output=True, timeout=20)
    except Exception:
        pass   # Docker dayanıb və ya cavab vermir: araşdırma WebSearch ilə davam edir
    return 0


if __name__ == "__main__":
    sys.exit(main())
