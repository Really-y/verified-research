"""Real sessiyadan (ge_market, 2026-12-21): indeks bazası tapıntı sahəsində mənbəsiz rəqəm sayılmamalıdır;
yarımçıq yüklənmiş PDF bir dəfə yenidən yüklənməlidir."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import verify_report as v


def bad(t):
    return [d for d in v.stray_field_digits(t) if not v.field_digit_ok(d, t, {})]


fails = 0
def check(name, cond):
    global fails
    print(("  ✔ " if cond else "  ✘ ") + name)
    fails += 0 if cond else 1


check("indeks bazası 'əvvəlki il = 100' keçir", bad("İstehlak qiymətləri indeksi, illik orta (əvvəlki il = 100)") == [])
check("CPI (2015=100) keçir", bad("CPI (2015=100)") == [])
check("indeks sözü olmadan '= 100' rədd", bad("Satış = 100 mln") == ["100"])
check("indeksdə '100 points' rədd (bərabərlik yoxdur)", bad("Index, 100 points") == ["100"])
check("indeksdə başqa rəqəm rədd", bad("Qiymət indeksi = 250") == ["250"])

calls = []
def once(url, timeout=25):
    calls.append(url)
    return (200, "", "PDF oxunmadı: Invalid object in /Pages", "") if len(calls) == 1 else (200, "mətn", "", "")
v._fetch_once = once
v.time.sleep = lambda s: None
r = v.fetch("https://example.org/a.pdf")
check("yarımçıq PDF ikinci cəhddə oxunur", r[1] == "mətn" and len(calls) == 2)
calls.clear()
v._fetch_once = lambda url, timeout=25: (calls.append(url), (200, "", "PDF oxunmadı: bad", ""))[1]
r = v.fetch("https://example.org/b.pdf")
check("xarab PDF yalnız 1 dəfə təkrarlanır", len(calls) == 2 and r[2].startswith("PDF oxunmadı"))

import io, urllib.error
err = urllib.error.HTTPError("https://x", 400, "Bad Request", {}, io.BytesIO(b'{"error":"Maximum number of periods for preview is 1","details":null}'))
check("API-nin JSON xəta mesajı göstərilir", v._api_error_text(err) == ' (server: "Maximum number of periods for preview is 1")')
err = urllib.error.HTTPError("https://x", 403, "Forbidden", {}, io.BytesIO(b"<html>Access denied</html>"))
check("HTML xəta səhifəsi göstərilmir", v._api_error_text(err) == "")

for t in ("bazar həcmi = 100 mln manat", "rəqibin bazar payı = 100%", "database row: tariff = 100 AZN",
          "baseline scenario, capacity = 100 MW", "CPI, artım = 100 faiz", "İQİ (2015=100), rəqibdə = 100 mlrd"):
    check("mənbəsiz 100 rədd: %s" % t, "100" in bad(t))
check("Index (previous year = 100) keçir", bad("Index (previous year = 100)") == [])
err = urllib.error.HTTPError("https://x", 400, "Bad", {}, io.BytesIO(b"[" * 1999))
check("dərin JSON xəta gövdəsi çökdürmür", v._api_error_text(err) == "")
err = urllib.error.HTTPError("https://x", 403, "F", {}, io.BytesIO('{"error":"bad key: /v1?api_key=SECRET123 \u202eevil"}'.encode()))
check("əks olunan açar gizlədilir, bidi silinir", "SECRET123" not in v._api_error_text(err) and "\u202e" not in v._api_error_text(err))

print("NƏTİCƏ: %s" % ("KEÇDİ" if not fails else "%d UĞURSUZ" % fails))
sys.exit(1 if fails else 0)
