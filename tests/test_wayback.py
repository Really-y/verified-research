"""Wayback: silinmiş səhifə (404) üçün arxiv nüsxəsi; 403 üçün arxivə müraciət yoxdur; dəqiq tarixli URL qaytarılır."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import verify_report as V
calls = []
def fake(url):
    calls.append(url)
    if "web.archive.org" in url:
        V.RESOLVED[url] = "https://web.archive.org/web/20250314101010id_/https://x.gov/stat"
        return 200, "Turnover 2 327.1", "", ""
    return 404, "", "HTTP 404", ""
V.fetch_snap = fake; V.WAYBACK_DIRECT = False
r = V.wayback_snapshot("https://x.gov/stat")
assert r and r[0] == "https://web.archive.org/web/20250314101010id_/https://x.gov/stat" and r[2] == "Turnover 2 327.1", r
assert V.wayback_date(r[0]) == "2025-03-14"
assert V.origin_host(r[0]) == "x.gov"   # müstəqillik yoxlaması orijinal saytı görür
def nosnap(url):
    V.RESOLVED[url] = "https://web.archive.org/"   # nüsxə yoxdursa arxiv başqa yerə aparır
    return 200, "Wayback Machine", "", ""
V.fetch_snap = nosnap
assert V.wayback_snapshot("https://x.gov/none") is None
assert 403 not in V.ARCHIVE_STATUSES and 404 in V.ARCHIVE_STATUSES
print("wayback: OK")
