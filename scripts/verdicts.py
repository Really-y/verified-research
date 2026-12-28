#!/usr/bin/env python3
"""Yoxlayıcı agentlərin hökmləri: agent yalnız qərarını yazır, hərfi sahələri (sitat, dəyər, cümlə...) hook doldurur.

Real sessiyada (cog-12152325) fact-checker sitatları hər dəfə yenidən köçürürdü: 4 çağırışda 127 min simvol, ikisi 1-2 tapıntı üçün.

    python3 verdicts.py reports/<ad>.findings.json     # fact-checker üçün giriş: yalnız hökmü olmayan və ya dəyişmiş əsas tapıntılar

Agent `<ad>.factcheck.part.json` / `<ad>.attribution.part.json` yazır, hook merge_part() ilə tam fayla birləşdirib imzalayır.
"batch" girişin hash-ıdır: agent oxuyandan sonra giriş dəyişibsə hökmlər qəbul edilmir.
"""
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_report as V  # noqa: E402

PARTS = {".factcheck.part.json": "fact-checker", ".attribution.part.json": "attribution-judge"}
SKIP = {"accessed", "confidence", "key", "type", "value_num"}   # hökm üçün lazım olmayan sahələr


def batch_of(items):
    return hashlib.sha256(json.dumps(items, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()[:10]


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def trusted_factcheck(fc):
    """İmzası düzgün olan əvvəlki hökmlər (id -> hökm); imzasız fayl nəzərə alınmır."""
    try:
        d = load(fc) if V.receipt_ok(fc) else []
    except (OSError, ValueError):
        return {}
    items = d.get("checked") if isinstance(d, dict) else d
    return {str(x["id"]): x for x in V._lst(items) if isinstance(x, dict) and x.get("id") not in (None, "")}


def write_input(findings_path):
    fp = Path(findings_path)
    stem = fp.name[:-len(".findings.json")]
    old = trusted_factcheck(fp.with_name(stem + ".factcheck.json"))
    keyf = [f for f in load(fp) if isinstance(f, dict) and f.get("key") and f.get("type") != "estimate"]
    noid = [f.get("indicator", "?") for f in keyf if f.get("id") in (None, "")]
    if noid:
        raise ValueError("əsas tapıntının id-si yoxdur: " + "; ".join(map(str, noid)))
    todo = [{k: v for k, v in f.items() if k not in SKIP and v not in (None, "")} for f in keyf
            if V.fc_problem(f, old.get(str(f["id"])))]
    out = fp.with_name(stem + ".factcheck-input.json")
    out.write_text('{"batch": "%s",\n "items": [\n%s\n]}\n' % (
        batch_of(todo), ",\n".join(json.dumps(x, ensure_ascii=False) for x in todo)), encoding="utf-8")
    return out, len(todo), len(keyf)


def _verdicts(part, key, idk, items):
    """Hissə faylını yoxlayır: batch uyğundur, id-lər girişdədir, təkrar yoxdur."""
    got = part.get(key) if isinstance(part, dict) else None
    if not isinstance(got, list) or not all(isinstance(x, dict) for x in got):
        raise ValueError('forma {"batch": "...", "%s": [{...}]} olmalıdır' % key)
    if part.get("batch") != batch_of(items):
        raise ValueError("batch uyğun gəlmir: giriş sən oxuyandan sonra dəyişib və ya səhv köçürülüb. Girişi yenidən oxu")
    ids = [str(x.get(idk)) for x in got]
    known = [str(x.get(idk)) for x in items]
    bad = sorted(set(ids) - set(known)) + sorted({i for i in ids if ids.count(i) > 1})
    if bad:
        raise ValueError("girişdə olmayan və ya təkrarlanan %s: %s" % (idk, ", ".join(bad)))
    return got, [i for i in known if i not in ids]


def merge_part(part_path):
    """Hissə faylını tam hökm faylına birləşdirir. Qaytarır: (tam fayl, hökmü çatışmayan id-lər). Xəta: ValueError/OSError."""
    pp = Path(part_path)
    part = load(pp)
    if pp.name.endswith(".factcheck.part.json"):
        stem = pp.name[:-len(".factcheck.part.json")]
        items = load(pp.with_name(stem + ".factcheck-input.json"))["items"]
        got, missing = _verdicts(part, "checked", "id", items)
        src = {str(x["id"]): x for x in items}
        full = pp.with_name(stem + ".factcheck.json")
        merged = trusted_factcheck(full)
        for x in got:
            f = src[str(x["id"])]
            merged[str(x["id"])] = {**x, **{k: f.get(k) for k in V.FC_BIND}}
        doc = {"author": "fact-checker", "checked": list(merged.values())}
    else:
        stem = pp.name[:-len(".attribution.part.json")]
        items = V._sidecar_list(load(pp.with_name(stem + ".claims.json")), ("claims",)) or []
        got, missing = _verdicts(part, "verdicts", "cid", items)
        src = {str(c["cid"]): c for c in items}
        full = pp.with_name(stem + ".attribution.json")
        doc = {"author": "attribution-judge",
               "verdicts": [{**x, "sentence": src[str(x["cid"])]["sentence"], "findings": src[str(x["cid"])]["findings"]} for x in got]}
    full.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    return full, missing


def main():
    if len(sys.argv) != 2 or not sys.argv[1].endswith(".findings.json"):
        print("İstifadə: verdicts.py reports/<ad>.findings.json")
        return 2
    try:
        out, n, total = write_input(sys.argv[1])
    except (OSError, ValueError) as e:
        print("✘ giriş hazırlanmadı: %s" % e)
        return 1
    print("yazıldı: %s (%d/%d əsas tapıntı yoxlanmalıdır; qalanının imzalı hökmü qüvvədədir)" % (out, n, total))
    return 0


if __name__ == "__main__":
    sys.exit(main())
