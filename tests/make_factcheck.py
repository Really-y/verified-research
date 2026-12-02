"""Sınaq köməkçisi: fact-checker-in təsdiq faylını təqlid edir (hər əsas fakta id verir və "confirmed" yazır).
İstifadə: make_factcheck.py reports/<ad>.findings.json"""
import json, sys
p = sys.argv[1]
try:
    F = json.load(open(p, encoding="utf-8"))
except (OSError, ValueError):
    sys.exit(0)   # pozuq findings-i sınayan hallar
if not isinstance(F, list):
    sys.exit(0)
for i, f in enumerate(list(F)):
    if isinstance(f, dict) and f.get("key") and f.get("type") != "estimate" and not f.get("id"):
        F[i] = dict({"id": "k%d" % i}, **f)   # id əvvəldə: digər sınaqlar faylı sed ilə dəyişir ('"key":true}')
json.dump(F, open(p, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
fc = [dict({k: f.get(k) for k in ("quote", "value", "unit", "period", "indicator", "country", "source_url")}, id=f["id"], verdict="confirmed", checks={k: True for k in ("indicator", "period", "unit", "country")})
      for f in F if isinstance(f, dict) and f.get("key") and f.get("type") != "estimate" and isinstance(f.get("quote"), str)]
json.dump({"author": "fact-checker", "checked": fc}, open(p.replace(".findings.json", ".factcheck.json"), "w", encoding="utf-8"), ensure_ascii=False)
sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "..", "scripts"))
import verify_report  # noqa: E402
verify_report.factcheck_receipt(p.replace(".findings.json", ".factcheck.json"))   # hook-un fact-checker qəbzini təqlid edir
