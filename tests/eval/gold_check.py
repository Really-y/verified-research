#!/usr/bin/env python3
# İstifadə: python3 tests/eval/gold_check.py tests/eval/gold.json   (hər faktın sitatını mənbə səhifəsində yenidən yoxlayır; şəbəkə lazımdır)
"""Gold sual faylını yoxlayır: forma + hər faktın sitatı və dəyəri mənbə səhifəsində var."""
import json, re, subprocess, sys
p = sys.argv[1]; d = json.load(open(p)); bad = 0
def norm(s): return re.sub(r"\s+", " ", s).strip().lower()
for q in d["questions"]:
    for k in ("id", "country", "lang", "kind", "question", "facts"):
        if k not in q: print("FORMA", q.get("id"), "yoxdur:", k); bad += 1
    if q.get("kind") == "trap" and not q.get("trap"): print("FORMA", q["id"], "trap obyekti yoxdur"); bad += 1
    if q.get("kind") != "trap" and not q.get("facts"): print("FORMA", q["id"], "facts boşdur"); bad += 1
    if q.get("kind") == "conflict" and len(q.get("facts", [])) < 2: print("FORMA", q["id"], "conflict üçün 2 fakt"); bad += 1
    for f in q.get("facts", []):
        for k in ("name", "value", "unit", "period", "keywords", "source", "quote"):
            if k not in f: print("FORMA", q["id"], f.get("name"), "yoxdur:", k); bad += 1
        try:
            out = subprocess.run([sys.executable, str(__import__("pathlib").Path(__file__).resolve().parents[2] / "scripts" / "fetch_text.py"), f["source"], "--max", "4000000"],
                                 capture_output=True, text=True, timeout=180).stdout
        except Exception as e:
            print("FETCH", q["id"], e); bad += 1; continue
        page = norm(out)
        qt = norm(f.get("quote", ""))
        if qt not in page:
            print("SİTAT YOXDUR", q["id"], f["name"], "|", f["quote"][:100]); bad += 1
        v = f.get("value")
        vs = {("%g" % v)} if isinstance(v, (int, float)) else set()
        qt_nums = {x.replace(" ", "").replace(",", "") for x in re.findall(r"\d[\d ,]*\.?\d*", f.get("quote", ""))} | \
                  {x.replace(" ", "").replace(".", "").replace(",", ".") for x in re.findall(r"\d[\d .]*,?\d*", f.get("quote", ""))}
        ok = False
        for t in qt_nums:
            try:
                if isinstance(v, (int, float)) and abs(float(t) - v) <= 1e-9 * max(1, abs(v)): ok = True
            except ValueError: pass
        if not ok: print("DƏYƏR SİTATDA YOXDUR", q["id"], f["name"], v, "|", f.get("quote", "")[:100]); bad += 1
print("ALL OK" if not bad else "PROBLEMS: %d" % bad)
