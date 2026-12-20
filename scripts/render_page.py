#!/usr/bin/env python3
"""JavaScript ilə qurulan səhifələri render edir: (status, html, note, final_url).

Birinci backend: Node + Playwright (scripts/render_page.mjs, Chromium).
Ehtiyat backend: Chrome/Chromium --headless=new --dump-dom (HTTP statusu məlum deyil).
Yalnız http/https URL-lər; müvəqqəti profil saxlanılır və sonra silinir.
"""
import html as html_mod
import json
import os
import re
import shutil
import subprocess
import tempfile
import urllib.parse
from pathlib import Path

MJS = Path(__file__).with_name("render_page.mjs")
CHROME_NAMES = ("google-chrome", "chromium", "chromium-browser")
INSTALL_NOTE = ('JavaScript render üçün backend yoxdur: Node+Playwright quraşdırın '
                '(`npm i -g playwright` və `npx playwright install chromium`) və ya Chrome/Chromium '
                'quraşdırın (ve ya VERIFIED_RESEARCH_CHROME ilə göstərin)')


def _valid_url(url):
    try:
        p = urllib.parse.urlsplit(str(url or "").strip())
    except ValueError:
        return False
    return p.scheme.lower() in ("http", "https") and bool(p.hostname)


def _node():
    return shutil.which("node")


def _node_has_playwright(node):
    if not node:
        return False
    try:
        r = subprocess.run([node, "-e", "require.resolve('playwright')"], capture_output=True,
                           text=True, timeout=8)
        return r.returncode == 0
    except Exception:
        return False


def _chrome():
    env = os.environ.get("VERIFIED_RESEARCH_CHROME")
    if env:
        p = shutil.which(env) or env
        if p and os.path.exists(p):
            return p
    for name in CHROME_NAMES:
        p = shutil.which(name)
        if p:
            return p
    return None


def has_backend():
    return _node_has_playwright(_node()) or bool(_chrome())


def _visible_text(doc):
    s = re.sub(r"(?is)<(script|style|noscript)\b.*?</\1\s*>", " ", doc or "")
    s = re.sub(r"(?s)<[^>]+>", " ", s)
    s = html_mod.unescape(s)
    return re.sub(r"\s+", " ", s).strip()


def _parse_json(stdout):
    text = (stdout or "").strip()
    if not text:
        return None
    try:
        return json.loads(text)
    except ValueError:
        pass
    for line in reversed(text.splitlines()):
        line = line.strip()
        if line.startswith("{"):
            try:
                return json.loads(line)
            except ValueError:
                continue
    return None


def _render_node(url, timeout):
    node = _node()
    if not node or not _node_has_playwright(node):
        return None
    profile = tempfile.mkdtemp(prefix="vr-render-")
    try:
        env = os.environ.copy()
        env["VERIFIED_RESEARCH_RENDER_PROFILE"] = profile
        ms = max(1000, int((timeout - 2) * 1000))
        try:
            r = subprocess.run([node, str(MJS), url, str(ms)], capture_output=True, text=True,
                               timeout=timeout, env=env)
        except subprocess.TimeoutExpired:
            return (0, "", "Render vaxtı bitdi (%.0f san)" % timeout, url)
        data = _parse_json(r.stdout)
        if r.returncode == 0 and isinstance(data, dict):
            status = int(data.get("status") or 0)
            return (status, str(data.get("html") or ""), str(data.get("note") or ""),
                    str(data.get("finalUrl") or url))
        return (0, "", (r.stderr or r.stdout or "Node render xətası").strip()[:300], url)
    except OSError as e:
        return (0, "", "Node işləmədi: %s" % e, url)
    finally:
        shutil.rmtree(profile, ignore_errors=True)


def _render_chrome(url, timeout, chrome):
    profile = tempfile.mkdtemp(prefix="vr-chrome-")
    try:
        cmd = [chrome, "--headless=new", "--dump-dom", "--disable-gpu", "--no-sandbox",
               "--user-data-dir=" + profile, url]
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, env=os.environ.copy())
        except subprocess.TimeoutExpired:
            return (0, "", "Chrome render vaxtı bitdi (%.0f san)" % timeout, url)
        html = r.stdout or ""
        if r.returncode == 0 and html.strip():
            if _visible_text(html):
                return (200, html, "HTTP statusu məlum deyil (Chrome --dump-dom)", url)
            return (0, html, "HTTP statusu məlum deyil; DOM-da mətn yoxdur (Chrome --dump-dom)", url)
        err = (r.stderr or "").strip()[:300]
        return (0, html, "Chrome --dump-dom xətası: %s" % (err or "çıxış boşdur"), url)
    except OSError as e:
        return (0, "", "Chrome işləmədi: %s" % e, url)
    finally:
        shutil.rmtree(profile, ignore_errors=True)


def render(url, timeout=30):
    """Səhifəni JS ilə render edir: (status, html, note, final_url)."""
    url = str(url or "").strip()
    if not _valid_url(url):
        return (0, "", "Yalnız http/https URL render olunur", url)
    timeout = max(1, float(timeout))
    r = _render_node(url, timeout)
    if r is not None:
        status, html, note, final_url = r
        if status != 0 or not note:
            return r
        # Node mövcud deyil/Playwright yoxdur/brauzer açılmadı: Chrome ehtiyatına keç
        chrome = _chrome()
        if chrome:
            return _render_chrome(url, timeout, chrome)
        return r
    chrome = _chrome()
    if chrome:
        return _render_chrome(url, timeout, chrome)
    return (0, "", INSTALL_NOTE, url)
