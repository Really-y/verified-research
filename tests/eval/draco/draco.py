#!/usr/bin/env python3
"""DRACO (perplexity-ai/draco, MIT) üzərində müstəqil müqayisə: tapşırıq seçimi, kor qiymətləndirmə paketi, bal.

  draco.py select  test.jsonl OUT [--per-domain 1]     # sha256(SEED + id) üzrə; meyarlar çap olunmur
  draco.py pack    OUT RUNS GRADE                      # cavabları qolun adı olmadan, təsadüfi kodla GRADE/<kod>/ altına qoyur
  draco.py score   GRADE TASKS                             # GRADE/<kod>/verdict.json -> bal (rəsmi düstur)

RUNS/<qol>/<tapşırıq>/ : session.sh-ın qovluğu. verdict.json: {"<meyar id>": "MET" | "UNMET", ...}
"""
import argparse
import hashlib
import json
import re
import secrets
import sys
from pathlib import Path

SEED = "verified-research 2026-12-28 "
DOMAINS = ("Finance", "Technology", "Academic", "General Knowledge", "Law", "Shopping/Product Comparison")   # pluginin iddia etdiyi sahələr
SKIP = ("evidence.md", "quality.md", "report.src.md", "readme.md", "claude.md")


def select(src, out, per):
    rows = [json.loads(l) for l in Path(src).read_text(encoding="utf-8").splitlines() if l.strip()]
    pick = []
    for d in DOMAINS:
        pick += sorted((r for r in rows if r["domain"] == d), key=lambda r: hashlib.sha256((SEED + r["id"]).encode()).hexdigest())[:per]
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    for r in pick:
        (out / (r["id"][:8] + ".json")).write_text(json.dumps(r, ensure_ascii=False), encoding="utf-8")
        (out / (r["id"][:8] + ".question.txt")).write_text(r["problem"], encoding="utf-8")
        print(r["id"][:8], r["domain"], len(r["problem"]), "simvol")


def answer(run):
    """Qiymətləndirilən mətn: sessiyanın yazdığı ən böyük .md hesabatı, yoxdursa son cavab. (mətn, haradan, xərc)"""
    res = None
    for line in (run / "logs" / "session.jsonl").read_text(encoding="utf-8", errors="replace").splitlines():
        if '"type":"result"' in line.replace(" ", ""):
            res = json.loads(line)
    final, cost = (res or {}).get("result") or "", (res or {}).get("total_cost_usd")
    mds = [p for p in run.rglob("*.md") if "logs" not in p.parts and not any(x.startswith(".") for x in p.relative_to(run).parts) and p.name.lower() not in SKIP
           and "ev" not in p.relative_to(run).parts]
    best = run / "report.md" if (run / "report.md").exists() else max(mds, key=lambda p: p.stat().st_size, default=None)   # hamıdan report.md istənilib
    if best is not None and (best.name == "report.md" or best.stat().st_size > len(final.encode())):
        return best.read_text(encoding="utf-8", errors="replace") + "\n\n---\n\n" + final, str(best.relative_to(run)), cost
    return final, "final", cost


def anonymise(t):
    t = re.sub(r"#:~:text=[^)\s]*", "", t).replace("°", "")
    t = re.sub(r"(?im)^.*\b(?:evidence\.md|quality\.md|sources\.jsonl)\b.*$", "", t)   # yalnız alətin öz sətirləri
    t = re.sub(r"(?i)verified-research|deepsearch-harness|deer-?flow|hyper-?research|gpt-?researcher|/(?:home|root|tmp)/\S+", "", t)      # mövzunun özü (məs. "Claude") silinmir
    return re.sub(r"\n{3,}", "\n\n", t)


def pack(tasks, runs, grade):
    key = {}
    for q in sorted(Path(tasks).glob("*.question.txt")):
        tid = q.name.split(".")[0]
        rub = json.loads(json.loads((Path(tasks) / (tid + ".json")).read_text(encoding="utf-8"))["answer"])
        crit = [dict(id=c["id"], requirement=c["requirement"]) for s in rub["sections"] for c in s["criteria"]]
        for arm in sorted(p for p in Path(runs).iterdir() if (p / tid / "logs" / "session.jsonl").exists()):
            text, where, cost = answer(arm / tid)
            code = secrets.token_hex(3)
            d = Path(grade) / code; d.mkdir(parents=True)
            (d / "question.txt").write_text(q.read_text(encoding="utf-8"), encoding="utf-8")
            (d / "response.md").write_text(anonymise(text), encoding="utf-8")
            (d / "criteria.json").write_text(json.dumps(crit, ensure_ascii=False, indent=1), encoding="utf-8")   # çəkilər verilmir
            key[code] = dict(arm=arm.name, task=tid, where=where, cost=cost)
    (Path(grade).resolve().parent / "KEY.json").write_text(json.dumps(key, indent=1), encoding="utf-8")
    print("%d paket" % len(key))


def score_one(rubric, verdict):
    """Rəsmi düstur: clamp(sum(v*w) / sum(müsbət w), 0, 1) * 100. Hökmü olmayan meyar xətadır, sıfır sayılmır."""
    crit = [(c["id"], c["weight"]) for s in rubric["sections"] for c in s["criteria"]]
    miss = [i for i, _ in crit if verdict.get(i) not in ("MET", "UNMET")]
    if miss:
        raise ValueError("hökm yoxdur: " + ", ".join(miss[:5]))
    raw = sum(w for i, w in crit if verdict[i] == "MET")
    return 100 * min(1.0, max(0.0, raw / sum(w for _, w in crit if w > 0)))


def score(grade, tasks):
    key, tab = json.loads((Path(grade).resolve().parent / "KEY.json").read_text()), {}
    for code, k in key.items():
        rub = json.loads(json.loads((Path(tasks) / (k["task"] + ".json")).read_text(encoding="utf-8"))["answer"])
        tab.setdefault(k["arm"], {})[k["task"]] = (score_one(rub, json.loads((Path(grade) / code / "verdict.json").read_text(encoding="utf-8"))), k["cost"] or 0)
    for arm, t in sorted(tab.items(), key=lambda x: -sum(v[0] for v in x[1].values()) / len(x[1])):
        m = sum(v[0] for v in t.values()) / len(t)
        print("%-12s bal %.1f | itirilən %.1f | xərc %.2f USD | %s" % (arm, m, 100 - m, sum(v[1] for v in t.values()),
                                                                        ", ".join("%s %.0f" % (k, v[0]) for k, v in sorted(t.items()))))


def main():
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest="c", required=True)
    p = sp.add_parser("select"); p.add_argument("src"); p.add_argument("out"); p.add_argument("--per-domain", type=int, default=1)
    p = sp.add_parser("pack"); p.add_argument("tasks"); p.add_argument("runs"); p.add_argument("grade")
    p = sp.add_parser("score"); p.add_argument("grade"); p.add_argument("tasks")
    a = ap.parse_args()
    select(a.src, a.out, a.per_domain) if a.c == "select" else pack(a.tasks, a.runs, a.grade) if a.c == "pack" else score(a.grade, a.tasks)
    return 0


if __name__ == "__main__":
    sys.exit(main())
