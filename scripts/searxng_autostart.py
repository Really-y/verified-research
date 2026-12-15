#!/usr/bin/env python3
"""SessionStart hook: SearXNG (və RustXNG) quraşdırılıb amma işləmirsə, işə salır (Docker konteyneri və ya venv). Heç nə yükləmir, gözləmir, səssizdir."""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import searxng_setup as S  # noqa: E402
import rustxng_setup as RX  # noqa: E402


def main():
    try:
        RX.autostart()
    except Exception:
        pass
    try:
        if S.os.environ.get("VERIFIED_RESEARCH_SEARXNG", "").lower() in ("off", "0", "no") or S.healthy(2):
            return 0
        if S.shutil.which("docker") and subprocess.run(["docker", "container", "inspect", "searxng"], capture_output=True, timeout=8).returncode == 0:
            subprocess.run(["docker", "start", "searxng"], capture_output=True, timeout=20)
        elif S.venv_python().exists():
            S.start_local()
    except Exception:
        pass   # araşdırma WebSearch ilə davam edir
    return 0


if __name__ == "__main__":
    sys.exit(main())
