"""Səhifə arxivi: ikinci oxuma şəbəkəyə getmir, --live gedir, uğursuz cavab arxivlənmir."""
import sys, tempfile
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import verify_report as V
calls = []
V.fetch = lambda url, timeout=25: (calls.append(url), (200, "mətn 57,4", "", "<p>mətn 57,4</p>"))[1] if "ok" in url else (calls.append(url), (403, "", "HTTP 403", ""))[1]
V.SNAP_DIR = Path(tempfile.mkdtemp()) / "pages"
assert V.fetch_snap("https://x.az/ok")[1] == "mətn 57,4" and len(calls) == 1
assert V.fetch_snap("https://x.az/ok")[1] == "mətn 57,4" and len(calls) == 1, "arxivdən oxunmalı idi"
assert "https://x.az/ok" in V.SNAP_USED
V.LIVE = True; V.fetch_snap("https://x.az/ok"); assert len(calls) == 2, "--live şəbəkəyə getməli idi"
V.LIVE = False; V.fetch_snap("https://x.az/no"); V.fetch_snap("https://x.az/no"); assert len(calls) == 4, "403 arxivlənməməli idi"
print("səhifə arxivi: OK")

# canlı yoxlamada sayt 5xx qaytarırsa, araşdırma zamanı saxlanmış nüsxə işlənir (ok-archive); 404 isə nüsxə ilə gizlədilmir
import tempfile as _tf, gzip as _gz, json as _js
V.SNAP_DIR = Path(_tf.mkdtemp()); V.LIVE = True; V.SNAP_USED.clear()
for _u in ("https://down.example/a", "https://gone.example/b"):
    V.SNAP_DIR.mkdir(parents=True, exist_ok=True)
    V.snap_path(_u).write_bytes(_gz.compress(_js.dumps({"url": _u, "fetched": V.today().isoformat(), "status": 200, "note": "", "text": "Turnover 2 327.1", "raw": "", "final": None}).encode()))
_orig = V.fetch
V.fetch = lambda u: (502, "", "HTTP 502", "") if "down" in u else (404, "", "HTTP 404", "")
assert V.fetch_snap("https://down.example/a")[1] == "Turnover 2 327.1" and "https://down.example/a" in V.SNAP_USED
assert V.fetch_snap("https://gone.example/b")[0] == 404
V.fetch = _orig
print("snapshot 5xx fallback: OK")

# arxivdə 200 kimi qalmış CAPTCHA səhifəsi işlədilmir (real sessiya, PMC)
V.LIVE = False; V.SNAP_USED.clear()
_u = "https://captcha.example/a"
V.snap_path(_u).write_bytes(_gz.compress(_js.dumps({"url": _u, "fetched": V.today().isoformat(), "status": 200, "note": "", "text": "Checking your browser - reCAPTCHA", "raw": "", "final": None}).encode()))
V.fetch = lambda u: (200, "Turnover 2 327.1", "", "")
assert V.fetch_snap(_u)[1] == "Turnover 2 327.1" and _u not in V.SNAP_USED
V.fetch = _orig
print("arxivdə CAPTCHA: OK")
