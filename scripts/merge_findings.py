#!/usr/bin/env python3
"""Araşdırmaçıların tapıntılarını fayla yazır və birləşdirir (əsas sessiya JSON-u yenidən yazmasın deyə).

Əlavə et (subagent):  merge_findings.py --add research-data/findings/<sahə>.json --from research-data/findings/incoming/<sahə>-1.json
                      (JSON-u əvvəlcə Write aləti ilə incoming/ faylına yaz; heredoc/stdin məhdud icazəli
                      sessiyada rədd edilir. --from olmadan stdin oxunur.)
Birləşdir (əsas):     merge_findings.py -o reports/<ad>.findings.json research-data/findings/*.json
Birləşdirmədə eyni (source_url, value, indicator) bir dəfə saxlanır, id-si olmayana id verilir.
"""
import argparse
import json
import sys
from pathlib import Path


def load(p):
    try:
        d = json.loads(Path(p).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return []
    if not isinstance(d, list) or not all(isinstance(x, dict) for x in d):
        sys.exit("✘ %s: tapıntılar obyekt siyahısı olmalıdır" % p)
    return d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--add", help="JSON siyahını (--from faylından və ya stdin-dən) bu fayla əlavə et")
    ap.add_argument("--from", dest="src", help="əlavə ediləcək JSON faylı (Write ilə yazılmış); uğurla əlavə olunanda silinir")
    ap.add_argument("-o", "--out", help="birləşdirilmiş findings.json")
    ap.add_argument("inputs", nargs="*")
    a = ap.parse_args()
    if a.add:
        try:
            raw = Path(a.src).read_text(encoding="utf-8") if a.src else sys.stdin.read()
            new = json.loads(raw)
        except FileNotFoundError:
            sys.exit("✘ --from faylı tapılmadı: %s" % a.src)
        except ValueError as e:
            sys.exit("✘ JSON oxunmadı (%s): %s" % (a.src or "stdin", e))
        if isinstance(new, dict):
            new = [new]
        if not isinstance(new, list) or not all(isinstance(x, dict) for x in new):
            sys.exit("✘ tapıntılar obyekt siyahısı olmalıdır")
        p = Path(a.add)
        p.parent.mkdir(parents=True, exist_ok=True)
        allf = load(p) + new
        p.write_text(json.dumps(allf, ensure_ascii=False, indent=1), encoding="utf-8")
        if a.src and Path(a.src).resolve() != p.resolve():
            Path(a.src).unlink()   # təkrar əlavə olunmasın
        print("✔ %d tapıntı əlavə olundu (%s-də cəmi %d)" % (len(new), p, len(allf)))
        return
    if not a.out:
        ap.error("--add və ya -o lazımdır")
    out, seen = load(a.out), set()
    for f in out:
        seen.add((f.get("source_url"), str(f.get("value")), f.get("indicator")))
    added = 0
    for p in a.inputs:
        for f in load(p):
            k = (f.get("source_url"), str(f.get("value")), f.get("indicator"))
            if k in seen:
                continue
            seen.add(k)
            out.append(f)
            added += 1
    ids = {str(f.get("id")) for f in out if f.get("id")}
    n = 1
    for f in out:
        if not f.get("id"):
            while "f%d" % n in ids:
                n += 1
            f["id"] = "f%d" % n
            ids.add(f["id"])
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("✔ %d yeni tapıntı birləşdirildi, %s-də cəmi %d" % (added, a.out, len(out)))


if __name__ == "__main__":
    main()
