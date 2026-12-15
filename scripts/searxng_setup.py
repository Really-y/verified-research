#!/usr/bin/env python3
"""SearXNG-ni bir dəfə qurur və işə salır: python3 scripts/searxng_setup.py

Docker varsa: konteyner (127.0.0.1:8888, --restart unless-stopped).
Docker yoxdursa: SearXNG mənbəyi GitHub-dan yüklənir, ayrıca Python venv-də quraşdırılır (təxminən 200 MB)
və fon prosesi kimi işə salınır. Hər iki halda plugin onu hər Claude Code seansının əvvəlində başladır.
--status: yalnız vəziyyət. --start: quraşdırılıbsa işə sal (yeni heç nə yükləmə).
İmtina: VERIFIED_RESEARCH_SEARXNG=off.
"""
import io
import os
import secrets
import shutil
import subprocess
import sys
import time
import urllib.request
import zipfile
from pathlib import Path

NAME, PORT = "searxng", 8888
URL = "http://127.0.0.1:%d" % PORT
CONF = Path.home() / ".config" / "verified-research" / "searxng"
HOME = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".local" / "share") / "verified-research" / "searxng"
SRC_ZIP = "https://github.com/searxng/searxng/archive/refs/heads/master.zip"
SETTINGS = """use_default_settings: true
server:
  bind_address: "127.0.0.1"
  port: %d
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
  - name: ahmia
    disabled: true
"""


def healthy(timeout=3):
    try:
        with urllib.request.urlopen(URL + "/healthz", timeout=timeout) as r:
            return r.status == 200
    except Exception:
        return False


def settings_file():
    CONF.mkdir(parents=True, exist_ok=True)
    f = CONF / "settings.yml"
    if not f.exists():
        f.write_text(SETTINGS % (PORT, secrets.token_hex(32)), encoding="utf-8")
    return f


def docker_ok():
    return bool(shutil.which("docker")) and subprocess.run(["docker", "info"], capture_output=True).returncode == 0


def docker_has_container():
    return subprocess.run(["docker", "container", "inspect", NAME], capture_output=True).returncode == 0


def venv_python():
    return HOME / "venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def start_local():
    """venv-dəki SearXNG-ni fon prosesi kimi başladır (gözləmir)."""
    py, src = venv_python(), HOME / "src"
    if not (py.exists() and (src / "searx").is_dir()):
        return False
    env = dict(os.environ, SEARXNG_SETTINGS_PATH=str(settings_file()))
    kw = {"creationflags": 0x00000008 | 0x00000200} if os.name == "nt" else {"start_new_session": True}   # DETACHED | NEW_GROUP
    log = open(HOME / "searxng.log", "ab")
    subprocess.Popen([str(py), "-m", "searx.webapp"], cwd=str(src), env=env, stdout=log, stderr=log, stdin=subprocess.DEVNULL, **kw)
    return True


SRC_GIT = "https://github.com/searxng/searxng.git"


def fetch_source():
    """ZIP arxivi, alınmasa `git clone --depth 1` (bəzi proksilər arxivi bloklayır, git-i buraxır)."""
    tmp = HOME / "src.tmp"
    shutil.rmtree(tmp, ignore_errors=True)
    try:
        with urllib.request.urlopen(SRC_ZIP, timeout=120) as r:
            zipfile.ZipFile(io.BytesIO(r.read())).extractall(tmp)
        got = next(tmp.iterdir())
    except Exception as e:
        print("ZIP yükləmə alınmadı (%s), git ilə cəhd edilir..." % e)
        shutil.rmtree(tmp, ignore_errors=True)
        if not shutil.which("git") or subprocess.run(
                ["git", "clone", "-q", "--depth", "1", SRC_GIT, str(tmp)]).returncode != 0:
            print("Yükləmə alınmadı: %s və %s" % (SRC_ZIP, SRC_GIT))
            shutil.rmtree(tmp, ignore_errors=True)
            return False
        got = tmp
    shutil.rmtree(HOME / "src", ignore_errors=True)
    if got == tmp:
        tmp.rename(HOME / "src")
    else:
        got.rename(HOME / "src")
        shutil.rmtree(tmp, ignore_errors=True)
    return True


def install_local():
    if sys.version_info < (3, 10):
        print("Docker yoxdur və Python 3.10+ lazımdır (bu: %s). Docker Desktop quraşdırın: https://docs.docker.com/get-docker/" % sys.version.split()[0])
        return False
    HOME.mkdir(parents=True, exist_ok=True)
    if not (HOME / "src" / "searx").is_dir():
        print("SearXNG mənbəyi yüklənir (GitHub)...")
        if not fetch_source():
            return False
    if not venv_python().exists():
        print("Python mühiti yaradılır...")
        subprocess.run([sys.executable, "-m", "venv", str(HOME / "venv")], check=True)
    print("Asılılıqlar quraşdırılır (1-3 dəqiqə)...")
    r = subprocess.run([str(venv_python()), "-m", "pip", "install", "-q", "-r", str(HOME / "src" / "requirements.txt")])
    if r.returncode != 0:
        print("Asılılıqlar quraşdırılmadı (pip xətası yuxarıda).")
    return r.returncode == 0


def wait_healthy(sec=90):
    for _ in range(sec):
        if healthy(2):
            return True
        time.sleep(1)
    return False


def main():
    if os.environ.get("VERIFIED_RESEARCH_SEARXNG", "").lower() in ("off", "0", "no"):
        print("SearXNG söndürülüb (VERIFIED_RESEARCH_SEARXNG=off)")
        return 1
    if healthy():
        print("SearXNG işləyir: %s" % URL)
        return 0
    if "--status" in sys.argv:
        print("SearXNG işləmir. Qurmaq: python3 %s" % Path(__file__).resolve())
        return 1
    started = False
    if docker_ok() and docker_has_container():
        started = subprocess.run(["docker", "start", NAME], capture_output=True).returncode == 0
    elif venv_python().exists():
        started = start_local()
    if not started and "--start" not in sys.argv:
        if docker_ok():
            print("SearXNG Docker-də qurulur (ilk dəfə image yüklənir)...")
            started = subprocess.run(["docker", "run", "-d", "--name", NAME, "--restart", "unless-stopped", "-p", "127.0.0.1:%d:8080" % PORT,
                                      "-v", "%s:/etc/searxng/settings.yml:ro" % settings_file(), "searxng/searxng"]).returncode == 0
        elif install_local():
            started = start_local()
    if started and wait_healthy():
        print("SearXNG işləyir: %s" % URL)
        return 0
    print("SearXNG başlamadı%s. Araşdırma Claude-un daxili axtarışı ilə davam edir."
          % ("; jurnal: %s" % (HOME / "searxng.log") if venv_python().exists() else ""))
    return 1


if __name__ == "__main__":
    sys.exit(main())
