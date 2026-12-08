#!/usr/bin/env python3
"""Araşdırmaçıların tapıntılarını fayla yazır və birləşdirir (əsas sessiya JSON-u yenidən yazmasın deyə).

Əlavə et (subagent):  merge_findings.py --add research-data/findings/<sahə>.json  < JSON siyahı (stdin)
Birləşdir (əsas):     merge_findings.py -o reports/<ad>.findings.json research-data/findings/*.json
Birləşdirmədə eyni (source_url, dəyər, göstərici, dövr, ölkə) bir dəfə saxlanır (dəyər və göstərici normallaşdırılır),
id-si olmayana id verilir, başqa tapıntının id-sini təkrarlayan tapıntının id-si dəyişdirilir (çıxışda göstərilir).
Eyni göstərici/dövr/ölkə üçün 10%-dən çox fərqli dəyərlər ZİDDİYYƏT kimi göstərilir: hesabatda birini seçmə,
hər ikisini göstər (corroboration + discrepancy_note) və ya fərqin səbəbini (tərif, dövr, vahid) tap.
"""
import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_report as V  # noqa: E402


def load(p):
    try:
        t = Path(p).read_text(encoding="utf-8")
        if not t.strip():
            return []   # heç nə tapmayan araşdırmaçının boş faylı
        d = json.loads(t)
    except FileNotFoundError:
        return []
    except IsADirectoryError:
        sys.exit("✘ %s: qovluqdur, tapıntı faylı (JSON) ver: %s/*.json" % (p, p))
    except ValueError as e:   # boş və ya yarımçıq yazılmış araşdırmaçı faylı
        sys.exit("✘ %s: JSON oxunmadı (%s). Faylı düzəlt və ya araşdırmaçını yenidən işə sal" % (p, e))
    if not isinstance(d, list) or not all(isinstance(x, dict) for x in d):
        sys.exit("✘ %s: tapıntılar obyekt siyahısı olmalıdır" % p)
    return d


def _norm(t):
    t = unicodedata.normalize("NFKC", str(t if t is not None else "")).lower()
    return re.sub(r"\s+", " ", t).strip()


def _num(v):
    """'57,4' / '57.4' / ' 57,4' -> 57.4 (birmənalı yazılış); başqa hallarda None."""
    r = V.raw_numbers(str(v))
    c = V.canon(r[0]) if len(r) == 1 else set()   # raw_numbers işarəsizdir; işarə aşağıda bir dəfə tətbiq olunur
    if len(c) != 1:
        return None
    try:
        x = float(next(iter(c)))
    except ValueError:
        return None
    return -x if re.match(r"\s*[-−–]", str(v)) else x


def _unit(u):
    return re.sub(r"[.\s]+", " ", _norm(u)).strip()   # "mln. manat" = "mln manat"


def dedup_key(f):
    n = _num(f.get("value"))
    return (str(f.get("source_url") or "").strip(), n if n is not None else _norm(f.get("value")),
            _norm(f.get("indicator")), _norm(f.get("period")), _norm(f.get("country")), _unit(f.get("unit")))


def conflicts(findings):
    """Eyni (göstərici, dövr, ölkə, vahid) üçün fərqli mənbədə >10% fərqli dəyərlər."""
    groups = {}
    for f in findings:
        if f.get("type") == "estimate" or not f.get("indicator"):
            continue
        n = _num(f.get("value"))
        if n is None:
            continue
        groups.setdefault((_norm(f.get("indicator")), _norm(f.get("period")), _norm(f.get("country")), _unit(f.get("unit"))), []).append((n, f))
    msgs = []
    for (ind, per, c, u), fs in groups.items():
        vals = [n for n, _ in fs]
        lo, hi = min(vals), max(vals)
        if len(fs) > 1 and hi and abs(hi - lo) / max(abs(hi), abs(lo)) > 0.10:
            msgs.append("! ZİDDİYYƏT: \"%s\" %s %s: %s. Birini səssizcə seçmə: fərqin səbəbini tap (tərif, dövr, vahid, metod), "
                        "əsas tapıntıya digərini corroboration kimi əlavə et və discrepancy_note yaz"
                        % (ind, per, c, "; ".join("%s=%s (%s)" % (f.get("id") or "?", f.get("value"), f.get("source_url")) for _, f in fs)))
    return msgs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--add", help="stdin-dəki JSON siyahını bu fayla əlavə et")
    ap.add_argument("-o", "--out", help="birləşdirilmiş findings.json")
    ap.add_argument("inputs", nargs="*")
    a = ap.parse_args()
    if a.add:
        try:
            new = json.loads(sys.stdin.read())
        except ValueError as e:
            sys.exit("✘ JSON oxunmadı: %s" % e)
        if isinstance(new, dict):
            new = [new]
        if not isinstance(new, list) or not all(isinstance(x, dict) for x in new):
            sys.exit("✘ tapıntılar obyekt siyahısı olmalıdır")
        p = Path(a.add)
        p.parent.mkdir(parents=True, exist_ok=True)
        allf = load(p) + new
        p.write_text(json.dumps(allf, ensure_ascii=False, indent=1), encoding="utf-8")
        print("✔ %d tapıntı əlavə olundu (%s-də cəmi %d)" % (len(new), p, len(allf)))
        return
    if not a.out:
        ap.error("--add və ya -o lazımdır")
    out, seen = load(a.out), {}
    for f in out:
        seen[dedup_key(f)] = f
    ids = {str(f.get("id")) for f in out if f.get("id")}
    added, renamed = 0, []
    for p in a.inputs:
        for f in load(p):
            k = dedup_key(f)
            if k in seen:
                kept = seen[k].get("id")
                if f.get("id") not in (None, "") and kept and str(f["id"]) != str(kept):
                    print("! təkrar tapıntı: %s-dəki \"%s\" artıq \"%s\" kimi var; tokenlərdə {{f:%s}} işlət" % (p, f["id"], kept, kept))
                continue
            seen[k] = f
            i = str(f.get("id")) if f.get("id") not in (None, "") else None
            if i is not None and not re.fullmatch(r"[\w.-]+", i):   # {{f:id}} tokeni yalnız hərf, rəqəm, _ . - qəbul edir
                f["id"] = re.sub(r"[^\w.-]+", "_", i.strip()).strip("_") or None
                print("! id dəyişdirildi: %s-də \"%s\" tokendə işlənə bilmir (yalnız hərf, rəqəm, _ . -) -> \"%s\"" % (p, i, f["id"] or "(avtomatik)"))
                i = f["id"]
            if i is not None and i in ids:   # başqa fayldakı fərqli tapıntı eyni id ilə: {{f:id}} birmənalı olmalıdır
                n = 2
                while "%s_%d" % (i, n) in ids:
                    n += 1
                f["id"] = "%s_%d" % (i, n)
                renamed.append((p, i, f["id"]))
            if f.get("id") not in (None, ""):
                ids.add(str(f["id"]))
            out.append(f)
            added += 1
    n = 1
    for f in out:
        if not f.get("id"):
            while "f%d" % n in ids:
                n += 1
            f["id"] = "f%d" % n
            ids.add(f["id"])
    for p, old, new in renamed:
        print("! id dəyişdirildi: %s-də \"%s\" artıq başqa tapıntıdadır -> \"%s\" (bu tapıntıya istinad edən tokenləri yenilə)" % (p, old, new))
    for msg in conflicts(out):
        print(msg)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("✔ %d yeni tapıntı birləşdirildi, %s-də cəmi %d" % (added, a.out, len(out)))


if __name__ == "__main__":
    main()
