"""Müstəqil tənqidçilərin qurduğu yanlış təsdiq (adv*) və yanlış rədd (fr) halları.

adv*: hər hal YANLIŞ hesabatdır, skript REJECT etməlidir (a00_control istisna: düzgündür, PASS).
fr:   hər hal DÜZGÜN hesabatdır, skript PASS etməlidir.
KNOWN: skriptin prinsipcə tuta bilmədiyi hallar (semantik); hesabatda açıq göstərilir, sınağı uğursuz etmir.
"""
import json, os, subprocess, sys, tempfile
from pathlib import Path
HERE = Path(__file__).resolve().parent
KNOWN = {
    "a02_misattrib": "sitat başqa göstəriciyə aiddir (semantik; fact-checker və report-editor yoxlayır)",
    "a36_json_misattrib": "JSON-da başqa ölkənin sətri (semantik; fact-checker yoxlayır)",
    "a37_words": "sözlə yazılmış rəqəmlər (altmış iki milyard) tanınmır",
    "a30_wrong_year": "rəqəmin ili mətndə dəyişdirilib (semantik)",
}
out = Path(tempfile.mkdtemp(prefix="adv-"))
env = dict(os.environ, ADV_OUT=str(out))
res = {}
for f in ("adv.py", "adv2.py", "fr.py"):
    r = subprocess.run([sys.executable, str(HERE / f)], env=env, capture_output=True, text=True, timeout=900)
    if r.returncode:
        print("GENERATOR XƏTASI", f, r.stderr[-500:]); sys.exit(1)
for f in ("adv_results.json", "adv2_results.json", "fr_results.json"):
    for name, result, note, probs in json.load(open(out / f, encoding="utf-8")):
        res[name] = (result, note, probs)
bad, known = [], []
for name, (result, note, probs) in sorted(res.items()):
    want = "PASS" if name.startswith(("f", "a00_control")) else "REJECT"
    if result == want:
        continue
    (known if name in KNOWN else bad).append((name, result, want, note, probs))
n = len(res)
print("rəqib halları: %d; gözlənilən nəticə: %d; bilinən məhdudiyyət: %d; uğursuz: %d" % (n, n - len(bad) - len(known), len(known), len(bad)))
for name, result, want, note, probs in known:
    print("  BİLİNƏN  %-26s %s (gözlənilən %s): %s" % (name, result, want, KNOWN[name]))
for name, result, want, note, probs in bad:
    print("  UĞURSUZ  %-26s %s (gözlənilən %s): %s | %s" % (name, result, want, note, "; ".join(probs)[:160]))
sys.exit(1 if bad else 0)
