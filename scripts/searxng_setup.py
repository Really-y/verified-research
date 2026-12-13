#!/usr/bin/env python3
"""SearXNG-ni Docker-də bir əmrlə qurur (bir dəfə): python3 scripts/searxng_setup.py

Ayarları ~/.config/verified-research/searxng/settings.yml-ə yazır, konteyneri 127.0.0.1:8888-də
--restart unless-stopped ilə işə salır. Sonra searx_search.py onu .env olmadan özü tapır.
--status: yalnız vəziyyəti göstərir. Docker lazımdır (https://docs.docker.com/get-docker/).
"""
import secrets
import shutil
import subprocess
import sys
from pathlib import Path

NAME, PORT = "searxng", 8888
CONF = Path.home() / ".config" / "verified-research" / "searxng"
SETTINGS = """use_default_settings: true
server:
  bind_address: "0.0.0.0"
  secret_key: "%s"
  limiter: false
  image_proxy: false
search:
  formats: [html, json]
  safe_search: 1
engines:
  - name: yandex
    disabled: false
  - name: mojeek
    inactive: false
    disabled: false
  - name: marginalia
    disabled: false
  - name: 360search
    disabled: false
"""


def docker(*args):
    return subprocess.run(["docker", *args], capture_output=True, text=True)


def healthy():
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import searx_search
    import os
    os.environ.pop("SEARXNG_URL", None)
    return searx_search.resolve_base()


def main():
    if healthy():
        print("SearXNG artıq işləyir: http://127.0.0.1:%d" % PORT)
        return 0
    if "--status" in sys.argv:
        print("SearXNG işləmir. Qurmaq üçün: python3 %s" % Path(__file__).resolve())
        return 1
    if not shutil.which("docker") or docker("info").returncode != 0:
        print("Docker tapılmadı və ya işləmir. Docker Desktop-u quraşdırıb açın: https://docs.docker.com/get-docker/")
        return 1
    if docker("container", "inspect", NAME).returncode == 0:
        r = docker("start", NAME)
        print("Mövcud konteyner işə salındı." if r.returncode == 0 else "Konteyner başlamadı: %s" % r.stderr.strip())
        return r.returncode
    CONF.mkdir(parents=True, exist_ok=True)
    f = CONF / "settings.yml"
    if not f.exists():
        f.write_text(SETTINGS % secrets.token_hex(32), encoding="utf-8")
    print("SearXNG yüklənir və işə salınır (ilk dəfə image yüklənir, bir neçə dəqiqə çəkə bilər)...")
    r = subprocess.run(["docker", "run", "-d", "--name", NAME, "--restart", "unless-stopped", "-p", "127.0.0.1:%d:8080" % PORT,
                        "-v", "%s:/etc/searxng/settings.yml:ro" % f, "searxng/searxng"])
    if r.returncode != 0:
        return r.returncode
    print("Hazırdır: http://127.0.0.1:%d . Yoxlama: python3 %s --status" % (PORT, Path(__file__).resolve()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
