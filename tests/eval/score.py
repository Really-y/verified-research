#!/usr/bin/env python3
"""Keyfiyyət ölçüsü: real sessiyanın tapıntılarında gold.json-dakı rəsmi rəqəmlər tapılıbmı.
İstifadə: python3 tests/eval/score.py <qid> <sessiya qovluğu>   (sessiya: reports/*.findings.json, logs/session.jsonl)"""
import json, sys, re, glob, math
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import verify_report as V


def nums(f):
    """Tapıntının ədədi dəyərləri: value_num və value-nun bütün lokal oxunuşları."""
    out = []
    if isinstance(f.get("value_num"), (int, float)):
        out.append(float(f["value_num"]))
    for c in V.canon_candidates(str(f.get("value", ""))) if hasattr(V, "canon_candidates") else []:
        try:
            out.append(float(c))
        except ValueError:
            pass
    s = str(f.get("value", "")).replace(" ", " ")
    for m in re.finditer(r"\d[\d ,.]*", s):
        t = m.group().strip(" ,.")
        for cand in (t.replace(" ", "").replace(",", ""), t.replace(" ", "").replace(".", "").replace(",", ".")):
            try:
                out.append(float(cand))
            except ValueError:
                pass
    return out


def hit(fact, findings, tol=0.005, scales=range(-9, 10)):
    for f in findings:
        if not isinstance(f, dict):
            continue
        ind = (str(f.get("indicator", "")) + " " + str(f.get("quote", ""))).lower()
        if not any(k in ind for k in fact["keywords"]):
            continue
        for x in nums(f):
            if x > 0 and any(abs(x * 10 ** k - v) <= tol * v for k in scales for v in [fact["value"]] + fact.get("alt", [])):
                return f
    return None


def main():
    qid, d = sys.argv[1], Path(sys.argv[2])
    q = next(x for x in json.load(open(Path(__file__).with_name("gold.json")))["questions"] if x["id"] == qid)
    findings = []
    for p in glob.glob(str(d / "reports" / "*.findings.json")):
        data = json.load(open(p))
        findings += data if isinstance(data, list) else data.get("findings", [])
    answer = ""   # qısa cavab yolu: findings.json yazılmaya bilər, rəqəm son cavabdadır
    log = d / "logs" / "session.jsonl"
    if log.exists():
        for l in open(log):
            if '"type":"result"' in l.replace(" ", ""):
                try:
                    answer = str(json.loads(l).get("result") or "")
                except ValueError:
                    pass
    found = 0
    for fact in q["facts"]:
        f = hit(fact, findings) or hit(fact, [{"indicator": " ".join(fact["keywords"]), "value": answer}], scales=(0,))
        found += bool(f)
        print("  %s %-45s %s" % ("✔" if f else "✘", fact["name"], ("-> %s = %s" % (f.get("indicator"), f.get("value")))[:90] if f else "tapılmadı"))
    qual = [p for p in glob.glob(str(d / "reports" / "*.quality.md"))]
    status = open(qual[0]).readline().strip() if qual else "quality.md yoxdur"
    cost = None
    log = d / "logs" / "session.jsonl"
    if log.exists():
        for l in open(log):
            if '"type":"result"' in l.replace(" ", ""):
                try:
                    cost = json.loads(l).get("total_cost_usd", cost)
                except ValueError:
                    pass
    print("%s: tapıldı %d/%d, yoxlama: %s, xərc: %s USD" % (qid, found, len(q["facts"]), status, round(cost, 2) if cost else "?"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
