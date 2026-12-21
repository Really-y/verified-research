#!/usr/bin/env python3
"""Müstəqil bucaqların ədədi cavablarını triangulyasiya edir.

Hər bucaq eyni kəmiyyəti müstəqil üsulla cavablandırır; bu modul cavabların
bir-birinə yaxınlaşıb-yaxınlaşmadığını (converged) yoxlayır.

Kənar (outlier) qaydası:
- n >= 4: median və MAD (median absolute deviation, 1.4826 ilə miqyalanmış)
  istifadə olunur. |x - median| > 3 * MAD_scaled VƏ |x - median| medianın
  50%-dən böyük olduqda x kənar sayılır.
- n = 2..3: yalnız ±50% median qaydası tətbiq olunur
  (|x - median| > medianın 50%-i).
- Median mənfidirsə faizlər |median|-a görə hesablanır. Median 0 olduqda
  50% həddi 0-dır; yayılma (spread) bütün qiymətlər bərabər deyilsə
  inf olur, hamısı bərabərdirsə 0 olur.

İstifadə: triangulate.py reports/<ad>.angles.json reports/<ad>.findings.json [--json]
Çıxış kodu: 0 yaxınlaşdı, 1 ayrıldı, 2 giriş xətası.
"""
import argparse
import json
import math
import re
import statistics
import sys
from pathlib import Path

__all__ = ["triangulate", "parse_number", "main"]

# Ədədi token: minlik boşluğu ("1 234,5") və ya vergül/nöqtəli yazılış ("1,234.5").
_TOKEN_RE = re.compile(r"-?\d{1,3}(?:\s\d{3})+(?:[.,]\d+)?|-?\d+(?:[.,]\d+)*")
_SPACES_RE = re.compile(r"\s+")


def _parse_token(token):
    """Bir ədədi tokeni float-a çevirir; yaza bilməsə None qaytarır."""
    s = _SPACES_RE.sub("", token.replace("−", "-"))
    sign = "-" if s.startswith("-") else ""
    body = s[1:] if sign else s
    if not body.isdigit() and not any(c in body for c in ",."):
        return None
    try:
        if "," in body and "." in body:
            dec = "," if body.rfind(",") > body.rfind(".") else "."
            other = "." if dec == "," else ","
            ip, fr = body.rsplit(dec, 1)
            if other in ip:
                groups = ip.split(other)
                if not (1 <= len(groups[0]) <= 3 and all(len(g) == 3 for g in groups[1:])):
                    return None
                ip = "".join(groups)
            return float(sign + ip + "." + fr)
        if "," in body:
            parts = body.split(",")
            if len(parts) > 2:  # 1,234,567: vergüllər minlik ayırıcıdır
                if not (1 <= len(parts[0]) <= 3 and all(len(p) == 3 for p in parts[1:])):
                    return None
                return float(sign + "".join(parts))
            ip, fr = parts
            if len(fr) == 3 and 1 <= len(ip) <= 3 and ip != "0":
                return float(sign + ip + fr)  # 1,234: vergül minlik ayırıcıdır
            return float(sign + ip + "." + fr)  # 57,4: vergül onluq ayırıcıdır
        if "." in body:
            parts = body.split(".")
            if len(parts) > 2:  # 1.234.567: nöqtələr minlik ayırıcıdır
                if not (1 <= len(parts[0]) <= 3 and all(len(p) == 3 for p in parts[1:])):
                    return None
                return float(sign + "".join(parts))
            return float(sign + body)  # 12.5: nöqtə onluq ayırıcıdır
        return float(sign + body)
    except ValueError:
        return None


def parse_number(value):
    """Dəyərdəki tək ədədi float-a çevirir; ədəd yoxdur/çəkişəndirsa None.

    "57,4" -> 57.4, "1 234,5" -> 1234.5, "1,234.5" -> 1234.5.
    """
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value) if math.isfinite(value) else None
    if not isinstance(value, str):
        return None
    tokens = _TOKEN_RE.findall(value.replace("−", "-"))
    if len(tokens) != 1:
        return None
    return _parse_token(tokens[0])


def _weight(tier):
    """Səviyyə çəkisi: tier 1 -> 3, tier 2 -> 2, qalanı -> 1."""
    if isinstance(tier, bool):
        return 1
    if isinstance(tier, float) and not tier.is_integer():
        return 1
    try:
        t = int(str(tier).strip()) if isinstance(tier, str) else int(tier)
    except (TypeError, ValueError):
        return 1
    return 3 if t == 1 else 2 if t == 2 else 1


def _coerce_value(value, item_id="?"):
    if isinstance(value, bool):
        raise ValueError("bucaq %s: ədədi dəyər yoxdur" % item_id)
    if isinstance(value, (int, float)):
        value = float(value)
        if not math.isfinite(value):
            raise ValueError("bucaq %s: dəyər sonlu ədəd deyil" % item_id)
        return value
    parsed = parse_number(value)
    if parsed is None:
        raise ValueError("bucaq %s: ədədi dəyər yoxdur" % item_id)
    return parsed


def triangulate(items):
    """Eyni vahiddəki bucaq cavablarını triangulyasiya edir.

    items: [{"id": "A1", "value": 123.4, "tier": 1 | None}] (eyni vahid).
    Qaytarır: {"n", "median", "lo", "hi", "spread_pct", "outliers",
    "converged", "weighted_center"}. Bax moduldakı kənar qaydasının izahı.
    """
    ids, values, weights = [], [], []
    for it in items:
        if not isinstance(it, dict):
            raise ValueError("triangulyasiya elementi obyekt olmalıdır")
        item_id = it.get("id") if it.get("id") is not None else ""
        ids.append(item_id)
        values.append(_coerce_value(it.get("value"), item_id))
        weights.append(_weight(it.get("tier")))
    n = len(values)
    if n == 0:
        return {"n": 0, "median": 0.0, "lo": 0.0, "hi": 0.0, "spread_pct": 0.0,
                "outliers": [], "converged": False, "weighted_center": 0.0}
    median = float(statistics.median(values))
    lo, hi = float(min(values)), float(max(values))
    if n < 2:
        spread_pct = 0.0
    elif median == 0:
        spread_pct = 0.0 if hi == lo else math.inf
    else:
        spread_pct = (hi - lo) / abs(median) * 100
    half = 0.5 * abs(median)
    if n >= 4:
        mad_scaled = 1.4826 * float(statistics.median([abs(x - median) for x in values]))
        outliers = [ids[i] for i, x in enumerate(values)
                    if abs(x - median) > 3 * mad_scaled and abs(x - median) > half]
    elif n >= 2:
        outliers = [ids[i] for i, x in enumerate(values) if abs(x - median) > half]
    else:
        outliers = []
    weighted_center = sum(w * x for w, x in zip(weights, values)) / sum(weights)
    converged = n >= 2 and spread_pct <= 30 and not outliers
    return {"n": n, "median": median, "lo": lo, "hi": hi,
            "spread_pct": float(spread_pct), "outliers": outliers,
            "converged": bool(converged), "weighted_center": float(weighted_center)}


class _InputError(Exception):
    pass


def _load_json(path):
    try:
        text = Path(path).read_text(encoding="utf-8")
    except OSError as e:
        raise _InputError("fayl oxunmadı: %s (%s)" % (path, e.strerror or e))
    except UnicodeDecodeError as e:
        raise _InputError("fayl UTF-8 deyil: %s (%s)" % (path, e))
    try:
        return json.loads(text)
    except ValueError as e:
        raise _InputError("JSON oxunmadı: %s (%s)" % (path, e))


def _angles_list(data, path):
    if isinstance(data, list):
        return data
    if isinstance(data, dict) and isinstance(data.get("angles"), list):
        return data["angles"]
    raise _InputError("angles faylında 'angles' siyahısı yoxdur: %s" % path)


def _findings_list(data, path):
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        if isinstance(data.get("findings"), list):
            return data["findings"]
        return [data]
    raise _InputError("findings faylı tapıntı siyahısı olmalıdır: %s" % path)


def _finding_value(finding):
    vn = finding.get("value_num")
    if isinstance(vn, (int, float)) and not isinstance(vn, bool) and math.isfinite(vn):
        return float(vn)
    return parse_number(finding.get("value"))


def _fmt(v):
    if math.isinf(v):
        return "∞"
    if v != 0 and abs(v) < 1e-6 or abs(v) >= 1e15:
        return "%.10g" % v
    return ("%.6f" % v).rstrip("0").rstrip(".") or "0"


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Müstəqil bucaq cavablarını triangulyasiya edir")
    ap.add_argument("angles", help="reports/<ad>.angles.json")
    ap.add_argument("findings", help="reports/<ad>.findings.json")
    ap.add_argument("--json", dest="as_json", action="store_true",
                    help="nəticəni JSON kimi çap et")
    a = ap.parse_args(argv)
    try:
        angles = _angles_list(_load_json(a.angles), a.angles)
        findings = _findings_list(_load_json(a.findings), a.findings)
    except _InputError as e:
        print("✘ XƏTA: %s" % e, file=sys.stderr)
        return 2

    by_id = {}
    for f in findings:
        if isinstance(f, dict) and f.get("id") not in (None, ""):
            by_id.setdefault(str(f["id"]), f)

    groups, skipped = {}, []
    for i, angle in enumerate(angles):
        angle_id = str(angle.get("id") or "#%d" % (i + 1)) if isinstance(angle, dict) else "#%d" % (i + 1)
        if not isinstance(angle, dict):
            skipped.append({"angle": angle_id, "reason": "bucaq yazısı obyekt deyil"})
            continue
        answer_id = angle.get("answer_id")
        if answer_id is None or (isinstance(answer_id, str) and not answer_id.strip()):
            skipped.append({"angle": angle_id, "reason": "answer_id yoxdur"})
            continue
        finding = by_id.get(str(answer_id))
        if finding is None:
            skipped.append({"angle": angle_id, "reason": "tapıntı tapılmadı: %s" % answer_id})
            continue
        value = _finding_value(finding)
        if value is None:
            skipped.append({"angle": angle_id, "reason": "ədədi dəyər tapılmadı: %s" % answer_id})
            continue
        unit = str(finding.get("unit") or "").strip()
        groups.setdefault(unit, []).append(
            {"id": angle_id, "value": value, "tier": finding.get("source_tier"),
             "answer_id": str(answer_id)})
    if not groups:
        print("✘ XƏTA: triangulyasiya üçün ədədi cavabı olan bucaq tapılmadı", file=sys.stderr)
        for s_ in skipped:
            print("  - %s: %s" % (s_["angle"], s_["reason"]), file=sys.stderr)
        print("  Hər bucağın cavabı findings.json-dakı tapıntıdır (fact və ya estimate): bucağa \"answer_id\": \"<tapıntı id>\" yaz. "
              "Rəqəmi bucağın özünə (value, value_num) yazma: skript onu oxumur, dəyər tapıntıdan gəlir.", file=sys.stderr)
        return 2

    units, all_converged = [], True
    for unit, items in groups.items():
        try:
            r = triangulate(items)
        except ValueError as e:
            print("✘ XƏTA: %s" % e, file=sys.stderr)
            return 2
        if r["outliers"]:
            diverging = list(r["outliers"])
        elif r["n"] >= 2 and r["spread_pct"] > 30:
            diverging = [it["id"] for it in items]
        else:
            diverging = []
        units.append(dict({"unit": unit}, **r, diverging=diverging,
                          angles=[{"id": it["id"], "value": it["value"],
                                   "tier": it.get("tier"), "answer_id": it["answer_id"]}
                                  for it in items]))
        all_converged = all_converged and r["converged"]

    result = {"converged": bool(all_converged), "units": units, "skipped": skipped}
    if a.as_json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print("Triangulyasiya: %s" % ("yaxınlaşdı" if all_converged else "yaxınlaşmadı"))
        for u in units:
            spread = "∞" if math.isinf(u["spread_pct"]) else _fmt(u["spread_pct"]) + "%"
            print('Vahid "%s": n=%d, median=%s, aralıq %s–%s, yayılma (spread) %s, '
                  'kənar bucaqlar (outliers): %s, converged: %s'
                  % (u["unit"] or "(vahid göstərilməyib)", u["n"], _fmt(u["median"]),
                     _fmt(u["lo"]), _fmt(u["hi"]), spread,
                     ", ".join(u["outliers"]) or "yoxdur",
                     "bəli" if u["converged"] else "xeyr"))
            print("  Ayrılan bucaqlar: %s" % (", ".join(u["diverging"]) or "yoxdur"))
        for s in skipped:
            print("Atlandı %s: %s" % (s["angle"], s["reason"]))
    return 0 if all_converged else 1


if __name__ == "__main__":
    sys.exit(main())
