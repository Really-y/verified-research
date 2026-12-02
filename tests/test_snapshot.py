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
