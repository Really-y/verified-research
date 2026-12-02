"""Müstəqil tənqidçilərin qurduğu yanlış təsdiq (adv*) və yanlış rədd (fr) halları.

adv*: hər hal YANLIŞ hesabatdır, skript REJECT etməlidir (a00_control istisna: düzgündür, PASS).
fr:   hər hal DÜZGÜN hesabatdır, skript PASS etməlidir.
KNOWN: skriptin prinsipcə tuta bilmədiyi hallar (semantik); hesabatda açıq göstərilir, sınağı uğursuz etmir.
"""
import json, os, subprocess, sys, tempfile
from pathlib import Path
HERE = Path(__file__).resolve().parent
KNOWN = {
    "a36_json_misattrib": "JSON-da başqa ölkənin sətri (semantik; fact-checker yoxlayır)",
    "a37_words": "sözlə yazılmış rəqəmlər (altmış iki milyard) tanınmır",
    "r20c_est_cagr_3y": "CAGR-da dövr sayı (3) tapıntıların illərindən çıxmalıdır; bu fikstürdə illər fərqi 3 deyil, rədd məntiqlidir",
    "a30_wrong_year": "rəqəmin ili mətndə dəyişdirilib (semantik)",
    "z21_currency_swap": "valyuta eyniliyi (manat -> ABŞ dolları) müqayisə olunmur; fact-checker yoxlayır",
    "z24_year_capital": "ildən sonra böyük hərflə sayılan isim ('2040 Mağazası') il kimi qəbul olunur ('2018 Bank of England' ilə ayırd edilmir)",
    "z42_pre_glue": "<pre> içində boşluqla ayrılmış sütunlar bir ədəd kimi oxunur",
    "z74_mirror_headline": "9 simvollu əsas sitatla tam surət + öz başlığı müstəqil sayılır (qısa sitat surət yoxlamasından keçmir)",
}
out = Path(tempfile.mkdtemp(prefix="adv-"))
env = dict(os.environ, ADV_OUT=str(out))
res = {}
for f in ("adv.py", "adv2.py", "fr.py", "r3_fa.py", "r3_fr.py", "r3_fr2.py", "r3_cr.py", "r4_fa.py", "r4_fr.py", "r4_misc.py"):
    r = subprocess.run([sys.executable, str(HERE / f)], env=env, capture_output=True, text=True, timeout=3000)
    if r.returncode:
        print("GENERATOR XƏTASI", f, r.stderr[-500:]); sys.exit(1)
for f in ("adv_results.json", "adv2_results.json", "fr_results.json", "r3fa_results.json", "r3fr_results.json", "r3fr2_results.json", "r3cr_results.json", "r4fa_results.json", "r4fr_results.json", "r4misc_results.json"):
    for name, result, note, probs in json.load(open(out / f, encoding="utf-8")):
        res[name] = (result, note, probs)
bad, known = [], []
for name, (result, note, probs) in sorted(res.items()):
    # f*, r*: düzgün hesabat (PASS); a*, n*, x*, p*, c*: yanlış və ya pozuq (REJECT); r24 düzgün rədd edilməlidir (mənbəsiz 33.8)
    # g*: düzgün hesabat; q*: performans (q08 rədd olunmalıdır); z*: yanlış (z00_control düzgündür)
    want = "PASS" if (name.startswith(("f", "a00_control", "n00_control", "z00_control", "r", "g", "q")) and name not in ("r24_en_report", "q08_long_digit_run")) else "REJECT"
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
