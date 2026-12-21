#!/usr/bin/env python3
"""RustXNG-ni (SearXNG-in Rust versiyası) "full" profili ilə qurur və işə salır: python3 scripts/rustxng_setup.py

SearXNG-ə əlavə ikinci axtarış mənbəyidir (2026-12-15 benchmarkı: +906 yeni URL, birlikdə qızıl sənəd 4/8 → 5/8; tests/RESULTS.md).
Docker varsa: konteyner (127.0.0.1:29484, --restart unless-stopped). Yoxdursa, Rust (cargo) varsa: mənbədən qurulur (~8 dəq).
İkisi də yoxdursa, atlanır: araşdırma SearXNG və WebSearch ilə davam edir.
--status: yalnız vəziyyət. --start: quraşdırılıbsa işə sal (yeni heç nə yükləmə).
İmtina: VERIFIED_RESEARCH_RUSTXNG=off.
"""
import os
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

NAME, PORT, VERSION = "rustxng", 29484, "0.41.0"
URL = "http://127.0.0.1:%d" % PORT
IMAGE = "ghcr.io/sahenjp/rustxng:" + VERSION
GIT = "https://github.com/sahenjp/rustxng.git"
HOME = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".local" / "share") / "verified-research" / "rustxng"
ARGS = ["--profile", "full"]


def off():
    return os.environ.get("VERIFIED_RESEARCH_RUSTXNG", "").lower() in ("off", "0", "no")


def healthy(timeout=3):
    try:
        with urllib.request.urlopen(URL + "/healthz", timeout=timeout) as r:
            return r.status == 200
    except Exception:
        return False


def binary():
    return HOME / "bin" / ("rustxng.exe" if os.name == "nt" else "rustxng")


def docker_ok():
    return bool(shutil.which("docker")) and subprocess.run(["docker", "info"], capture_output=True).returncode == 0


def docker_has_container():
    return subprocess.run(["docker", "container", "inspect", NAME], capture_output=True).returncode == 0


def start_local():
    """Qurulmuş binarı fon prosesi kimi başladır (gözləmir)."""
    if not binary().exists():
        return False
    kw = {"creationflags": 0x00000008 | 0x00000200} if os.name == "nt" else {"start_new_session": True}
    log = open(HOME / "rustxng.log", "ab")
    subprocess.Popen([str(binary())] + ARGS + ["--bind", "127.0.0.1", "--port", str(PORT)], cwd=str(HOME),
                     stdout=log, stderr=log, stdin=subprocess.DEVNULL, **kw)
    return True


def install_local():
    if not shutil.which("cargo"):
        print("RustXNG atlandı: Docker və Rust (cargo) yoxdur. SearXNG və WebSearch kifayətdir.")
        return False
    HOME.mkdir(parents=True, exist_ok=True)
    print("RustXNG mənbədən qurulur (v%s, ~8 dəqiqə)..." % VERSION)
    # paket adı məcburidir: repoda bir neçə binar paket var (rustxng, rustxng-fuzz), adsız cargo install imtina edir
    r = subprocess.run(["cargo", "install", "--git", GIT, "--tag", "v" + VERSION, "--locked", "--root", str(HOME), "rustxng"])
    return r.returncode == 0 and binary().exists()


def wait_healthy(sec=60):
    for _ in range(sec):
        if healthy(2):
            return True
        time.sleep(1)
    return False


def autostart():
    """SessionStart üçün: quraşdırılıbsa başladır, heç vaxt quraşdırmır."""
    if off() or healthy(2):
        return
    if shutil.which("docker") and subprocess.run(["docker", "container", "inspect", NAME], capture_output=True, timeout=8).returncode == 0:
        subprocess.run(["docker", "start", NAME], capture_output=True, timeout=20)
    elif binary().exists():
        start_local()


def main():
    if off():
        print("RustXNG söndürülüb (VERIFIED_RESEARCH_RUSTXNG=off)")
        return 1
    if healthy():
        print("RustXNG işləyir: %s" % URL)
        return 0
    if "--status" in sys.argv:
        print("RustXNG işləmir. Qurmaq: python3 %s" % Path(__file__).resolve())
        return 1
    started = False
    if docker_ok() and docker_has_container():
        started = subprocess.run(["docker", "start", NAME], capture_output=True).returncode == 0
    elif binary().exists():
        started = start_local()
    if not started and "--start" not in sys.argv:
        if docker_ok():
            print("RustXNG Docker-də qurulur...")
            started = subprocess.run(["docker", "run", "-d", "--name", NAME, "--restart", "unless-stopped", "-p", "127.0.0.1:%d:29483" % PORT,
                                      IMAGE] + ARGS + ["--bind", "0.0.0.0", "--port", "29483"]).returncode == 0
        elif install_local():
            started = start_local()
    if started and wait_healthy():
        print("RustXNG işləyir: %s" % URL)
        return 0
    print("RustXNG başlamadı. Araşdırma SearXNG və WebSearch ilə davam edir.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
