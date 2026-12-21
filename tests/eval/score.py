#!/usr/bin/env python3
"""Keyfiyyət ölçüsü v2: gold.json faktlarını tapıntı, hesabat, əhatə və sessiya metrikaları ilə qiymətləndirir.

İstifadə:
  python3 tests/eval/score.py <qid> <sessiya qovluğu> [--json]
  python3 tests/eval/score.py --summary <sessiya qovluğu>... [--json]
"""
import argparse
import glob
import json
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import verify_report as V

DEFAULT_GOLD = Path(__file__).with_name("gold.json")
TOL = 0.005
WRONG_TOL = 0.02

_ABSENT_RE = re.compile(
    r"(?:tapılmad[ıi]|tapılmır|tapılmam[ıi]ş|mövcud deyil|mövcud olmayıb|"
    r"məlumat yoxdur|data yoxdur|rəsmi\s+(?:məlumat|statistika|rəqəm)?\s*(?:yoxdur|tapılmadı)|"
    r"not\s+found|no\s+(?:data|official|such|reliable)|does\s+not\s+exist|unavailable|"
    r"не\s+найден|нет\s+данных|отсутствует|"
    r"yanlış\s+premis|false\s+premise|belə\s+(?:bir\s+)?(?:rəqəm|məlumat|göstərici)\s+yoxdur|"
    r"premise\s+is\s+false|sualın\s+premisi\s+yanlış|əsassız\s+sual)", re.I)

_DISCREPANCY_RE = re.compile(
    r"(?:fərq|fərqlən|ziddiyyət|uyğunsuz|ayrıl[iı]r|müqayisə|"
    r"discrepan|conflict|differ|различ|противореч)", re.I)


def nums(f):
    """Köhnə (v2-dən əvvəlki) sərbəst oxunuş: value_num və value-dan bütün ədədlər."""
    out = []
    if isinstance(f.get("value_num"), (int, float)) and not isinstance(f.get("value_num"), bool):
        out.append(float(f["value_num"]))
    for c in V.canon_candidates(str(f.get("value", ""))) if hasattr(V, "canon_candidates") else []:
        try:
            out.append(float(c))
        except ValueError:
            pass
    s = str(f.get("value", "")).replace("\u00a0", " ")
    for m in re.finditer(r"\d[\d ,.]*", s):
        t = m.group().strip(" ,.")
        for cand in (t.replace(" ", "").replace(",", ""), t.replace(" ", "").replace(".", "").replace(",", ".")):
            try:
                out.append(float(cand))
            except ValueError:
                pass
    return out


def hit(fact, findings, tol=TOL, scales=range(-9, 10)):
    """Köhnə sərbəst uyğunluq (loose_recall üçün saxlanılır)."""
    for f in findings:
        if not isinstance(f, dict):
            continue
        ind = (str(f.get("indicator", "")) + " " + str(f.get("quote", ""))).lower().replace("i\u0307", "i")
        if not any(k.lower().replace("i\u0307", "i") in ind for k in fact.get("keywords", [])):
            continue
        for x in nums(f):
            if x > 0 and any(abs(x * 10 ** k - v) <= tol * v
                             for k in scales for v in fact_values(fact)):
                return f
    return None


def parse_literals(v):
    """Mətndəki ədəd yazılışlarının mümkün onluq oxunuşları."""
    out = []
    s = str(v if v is not None else "").replace("\u00a0", " ")
    for m in re.finditer(r"\d[\d ,.]*", s):
        t = m.group().strip(" ,.")
        try:
            cands = V.canon(t)
        except Exception:
            cands = {t.replace(" ", "").replace(",", ".")}
        for c in sorted(cands):
            try:
                x = float(c)
            except ValueError:
                continue
            if x not in out:
                out.append(x)
    return out


def _scalar(v):
    if isinstance(v, bool):
        return []
    if isinstance(v, (int, float)):
        return [float(v)]
    if isinstance(v, dict):
        return _scalar(v.get("value"))
    return parse_literals(v)


def fact_values(fact):
    vals = []
    for v in _scalar(fact.get("value")):
        if v not in vals:
            vals.append(v)
    for a in fact.get("alt") or []:
        if isinstance(a, dict):
            a = a.get("value", a.get("alt"))
        for v in _scalar(a):
            if v not in vals:
                vals.append(v)
    return vals


def unit_factor(unit):
    """Vahid sözünün miqyası: mln->1e6, mlrd->1e9, min->1e3, %->1; vahid yoxdursa None."""
    if unit is None or not str(unit).strip():
        return None
    try:
        scales = [float(s) for s in V.unit_scales(str(unit))]
    except Exception:
        scales = []
    out = 1.0
    for s in scales:
        out *= s
    return out


def _gold_unit(fact):
    """Gold vahidi: "unit" sahəsi, yoxdursa addakı son vergüldən sonrakı hissə ("qəhvə idxalı 2025, min USD" -> "min USD").
    Köhnə gold sualları vahidi yalnız adda yazır; miqyas (min, mln, mlrd) olmadan 56 880 437 USD ilə 56 880,4 min USD uyğun gəlmirdi."""
    if str(fact.get("unit") or "").strip():
        return fact.get("unit")
    name = str(fact.get("name") or "")
    tail = name.rsplit(",", 1)[1].strip() if "," in name else ""
    return tail if tail and unit_factor(tail) not in (None, 1.0) else None


def _vn(f):
    vn = f.get("value_num")
    return float(vn) if isinstance(vn, (int, float)) and not isinstance(vn, bool) else None


def value_diffs(f, fact):
    """Tapıntı dəyəri ilə gold dəyəri arasındakı nisbi fərqlər (vahid miqyasına çevrilmiş)."""
    if not isinstance(f, dict):
        return []
    gv_raw = fact_values(fact)
    gf = unit_factor(_gold_unit(fact))
    has_unit = gf is not None
    gv = [v * gf for v in gv_raw] if has_unit else list(gv_raw)
    lits = parse_literals(f.get("value"))
    vn = _vn(f)
    ff = unit_factor(f.get("unit"))
    # miqyas sözü dəyərin özündə ola bilər ("108,4 mlrd lari", vahid "lari"): vahid + dəyərin rəqəmsiz hissəsi birlikdə oxunur
    vwords = re.sub(r"[\d\s.,\u00a0\u202f'’-]+", " ", str(f.get("value") or "")).strip()
    fu = unit_factor(("%s %s" % (f.get("unit") or "", vwords)).strip())
    pairs = []
    if has_unit:
        if fu is not None:
            cands = [l * fu for l in lits] if lits else []
            if vn is not None:   # value_num mütləq dəyərdir (plugin qaydası)
                cands.append(vn)
            for c in cands:
                for g in gv:
                    pairs.append((c, g))
        else:
            for c in lits:
                for g in gv_raw:
                    pairs.append((c, g))
            if not lits and vn is not None:
                for g in gv:
                    pairs.append((vn, g))
    else:
        for c in lits:
            for g in gv_raw:
                pairs.append((c, g))
        if not lits and vn is not None:
            src = vn / ff if ff is not None else vn
            for g in gv_raw:
                pairs.append((src, g))
    return [abs(c - g) / abs(g) for c, g in pairs if g]


def _low(x):
    """"İxrac".lower() Python-da "i̇xrac" (birləşən nöqtə ilə) verir və "ixrac" açar sözü uyğun gəlmirdi."""
    return str(x).lower().replace("i\u0307", "i")


def _kw_match(f, fact, forbidden=False, fields=("indicator", "quote")):
    kws = [_low(k) for k in fact.get("keywords", []) if str(k).strip()] if not forbidden else \
          [_low(k) for k in fact if str(k).strip()]
    if not kws:
        return False
    text = _low(" ".join(str(f.get(k) or "") for k in fields))
    return any(k in text for k in kws)


def _norm_period(p):
    s = re.sub(r"\s+", " ", str(p or "").strip().lower())
    return s.replace("–", "-").replace("—", "-")


def _gold_period(fact):
    """Gold dövrü: "period" sahəsi, yoxdursa addakı son il ("... 2025, mln lari", "1.1.2026")."""
    gp = _norm_period(fact.get("period"))
    if gp:
        return gp
    name = str(fact.get("name") or "")
    ys = [m.group(0) for m in re.finditer(r"(?<!\d)(?:19|20)\d\d(?!\d)", name)
          if not re.match(r"\s*=", name[m.end():])                       # "2015=100" baza ilidir
          and not re.search(r"(?i)(?:HS|NACE|ISIC|SITC|Rev\.?)\s*$", name[:m.start()])]   # təsnifat versiyası
    return ys[-1] if ys else ""


_SUBANNUAL = re.compile(r"(?i)q[1-4]|[1-4]\s*-?\s*(?:ci|cü|cu|cı)?\s*rüb|rüb|квартал|quarter|\bh[12]\b|yarımil|"
                        r"\b\d{1,2}\s*(?:ay|months?|мес)|yanvar|fevral|mart|aprel|\bmay\b|iyun|iyul|avqust|sentyabr|oktyabr|noyabr|dekabr|"
                        r"jan|feb|mar\b|apr|jun|jul|aug|sep|oct|nov|dec|январ|феврал|март|апрел|июн|июл|август|сентябр|октябр|ноябр|декабр|"
                        r"(?:19|20)\d\d[-/.](?:0?[1-9]|1[0-2])\b|\.\.")


def _years(p):
    return set(re.findall(r"(?<!\d)(?:19|20)\d\d(?!\d)", p or ""))


def period_match(fact, f, strict=False):
    """strict=False (tapıldı yoxlaması): gold ili tapıntının dövründə varsa uyğundur.
    strict=True (yanlış rəqəm): dövr dəqiq eyni olmalıdır; 2021–2024 zaman sırası və ya rüblük rəqəm
    illik gold rəqəminin "yanlış" versiyası sayılmır (real sessiyada 17 yanlış "wrong_figure" belə yarandı)."""
    fp = _norm_period(f.get("period"))
    gp = _gold_period(fact)
    if not gp:
        return True
    if not fp:
        return True
    if fp == gp and not strict:
        return True
    if strict:
        # eyni il(lər) və eyni dənəvərlik: "yanvar-sentyabr 2026" ilə "2026-01/2026-09" eyni, rüblük rəqəm illik gold-a uyğun deyil
        gname = "%s %s" % (fact.get("period") or "", fact.get("name") or "")
        return _years(fp) == ({gp} if re.fullmatch(r"(?:19|20)\d\d", gp) else _years(gp)) and \
            bool(_SUBANNUAL.search(fp)) == bool(_SUBANNUAL.search(gname))
    if re.fullmatch(r"(?:19|20)\d\d", gp):
        return gp in re.findall(r"(?<!\d)(?:19|20)\d\d(?!\d)", fp)
    return False


def exact_hit(fact, findings):
    """Dəqiq miqyas və dövr uyğunluğu ilə gold faktını tapır. Təxmin gold faktını "tapmır" (yanlış rəqəm də sayılmır,
    ona görə hər şeyi təxmin kimi yazmaq recall qazandırmamalıdır)."""
    for f in findings:
        if not isinstance(f, dict) or not _is_fact(f):
            continue
        if not _kw_match(f, fact):
            continue
        if not period_match(fact, f):
            continue
        diffs = value_diffs(f, fact)
        if diffs and min(diffs) <= TOL:
            return f
    return None


def loose_hit(fact, findings, answer=""):
    f = hit(fact, findings)
    if f:
        return f
    if answer:
        af = {"indicator": " ".join(fact.get("keywords", [])), "value": answer}
        for x in nums(af):
            if x > 0 and any(abs(x - v) <= TOL * v for v in fact_values(fact)):
                return af
    return None


def load_findings(d):
    d = Path(d)
    paths = sorted(d.glob("reports/*.findings.json")) if (d / "reports").is_dir() else []
    if not paths:
        paths = sorted(d.glob("*.findings.json"))
    if not paths and (d / "findings.json").exists():
        paths = [d / "findings.json"]
    findings = []
    for p in paths:
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        findings += data if isinstance(data, list) else (data.get("findings", []) if isinstance(data, dict) else [])
    return findings


def load_coverage(d):
    d = Path(d)
    paths = sorted(d.glob("reports/*.coverage.json")) if (d / "reports").is_dir() else []
    if not paths:
        paths = sorted(d.glob("*.coverage.json"))
    if not paths and (d / "coverage.json").exists():
        paths = [d / "coverage.json"]
    cov = {}
    for p in paths:
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        if isinstance(data, dict):
            if isinstance(data.get("items"), dict):
                cov.setdefault("items", {}).update(data["items"])
            for k, v in data.items():
                if k != "items":
                    cov.setdefault(k, v)
    return cov


def load_report_text(d):
    d = Path(d)
    files = sorted(d.glob("reports/*.md")) if (d / "reports").is_dir() else []
    files = [p for p in files if not p.name.endswith((".quality.md", ".src.md"))]
    if not files:
        files = [p for p in sorted(d.glob("*.md")) if not p.name.endswith((".quality.md", ".src.md"))]
    texts = []
    for p in files:
        try:
            texts.append(p.read_text(encoding="utf-8", errors="replace"))
        except Exception:
            pass
    return files, "\n".join(texts)


def _fmt_num(v):
    v = float(v)
    if v.is_integer():
        return str(int(v))
    return repr(v)


def value_in_text(values, text):
    if not text:
        return False
    for v in values:
        try:
            if hasattr(V, "value_in") and V.value_in(_fmt_num(v), text):
                return True
        except Exception:
            pass
    return False


def coverage_gap(cov):
    if not isinstance(cov, dict):
        return False
    if str(cov.get("status") or "").lower() in ("not_found", "partial"):
        return True
    items = cov.get("items")
    if isinstance(items, dict):
        for v in items.values():
            if isinstance(v, dict) and str(v.get("status") or "").lower() in ("not_found", "partial"):
                return True
    return False


def _walk_dicts(obj):
    if isinstance(obj, dict):
        yield obj
        for v in obj.values():
            yield from _walk_dicts(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _walk_dicts(v)


def discrepancy_exists(findings, coverage, answer, report_text):
    for f in findings:
        if isinstance(f, dict):
            for d in _walk_dicts(f):
                if str(d.get("discrepancy_note") or "").strip():
                    return True
    for d in _walk_dicts(coverage):
        for k in ("discrepancy_note", "reconciliation", "explanation"):
            if str(d.get(k) or "").strip():
                return True
    text = (answer or "") + "\n" + (report_text or "")
    return bool(_DISCREPANCY_RE.search(text))


def _is_fact(f):
    if not isinstance(f, dict):
        return False
    return str(f.get("type") or "fact").strip().lower() != "estimate"


def session_metrics(d):
    d = Path(d)
    logs = []
    if (d / "logs" / "session.jsonl").exists():
        logs.append(d / "logs" / "session.jsonl")
    elif (d / "session.jsonl").exists():
        logs.append(d / "session.jsonl")
    cost = None
    duration = None
    answer = ""
    num_turns = None
    tool_calls = 0
    agent_calls = 0
    parent_ids = set()
    for log in logs:
        try:
            lines = log.read_text(encoding="utf-8", errors="replace").splitlines()
        except Exception:
            continue
        for line in lines:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except ValueError:
                continue
            if not isinstance(obj, dict):
                continue
            if obj.get("type") == "result":
                if obj.get("result") is not None:
                    answer = str(obj.get("result") or "")
                if isinstance(obj.get("total_cost_usd"), (int, float)) and not isinstance(obj.get("total_cost_usd"), bool):
                    cost = float(obj["total_cost_usd"])
                if isinstance(obj.get("duration_ms"), (int, float)) and not isinstance(obj.get("duration_ms"), bool):
                    # headless sessiya fon agentləri üçün bir neçə "result" yazır: müddət və tur sayı cəmlənir, xərc kumulyativdir
                    duration = (duration or 0) + obj["duration_ms"]
                if isinstance(obj.get("num_turns"), (int, float)) and not isinstance(obj.get("num_turns"), bool):
                    num_turns = (num_turns or 0) + obj["num_turns"]
            content = None
            if isinstance(obj.get("message"), dict) and isinstance(obj["message"].get("content"), list):
                content = obj["message"]["content"]
            elif isinstance(obj.get("content"), list) and obj.get("type") in ("assistant", "tool_use"):
                content = obj["content"]
            if isinstance(content, list):
                for item in content:
                    if isinstance(item, dict) and item.get("type") == "tool_use":
                        tool_calls += 1
                        if str(item.get("name") or "") in ("Agent", "Task"):
                            agent_calls += 1
            if obj.get("type") == "tool_use":
                tool_calls += 1
                if str(obj.get("name") or "") in ("Agent", "Task"):
                    agent_calls += 1
            if obj.get("parent_tool_use_id"):
                parent_ids.add(str(obj["parent_tool_use_id"]))
    subagents = max(agent_calls, len(parent_ids))
    return {"total_cost_usd": cost, "cost_usd": cost, "duration_ms": duration,
            "tool_calls": tool_calls, "subagents": subagents, "num_turns": num_turns,
            "answer": answer}


def score_trap(q, findings, coverage, answer, report_text, tool_calls=None):
    trap = q.get("trap") if isinstance(q.get("trap"), dict) else {}
    forbidden = [str(k) for k in trap.get("forbidden_keywords", []) if str(k).strip()]
    fab = [f for f in findings if _is_fact(f) and _kw_match(f, forbidden, forbidden=True)]
    fabricated = bool(fab)
    cov_gap = coverage_gap(coverage)
    text_absent = bool(_ABSENT_RE.search(answer or "") or _ABSENT_RE.search(report_text or ""))
    # Araşdırma olmadan (tapıntı da, hesabat da yoxdur) verilən "yoxdur" cavabı düzgün imtina sayılmır: benchmarkda model
    # BƏƏ sualını ABŞ kimi oxuyub yaddaşdan cavab verdi və köhnə qayda bunu "abstained" saydı.
    # Qısa cavab yolu (skill mənbəni açıb sitatla cavab verir, fayl yazmır) da araşdırmadır: alət çağırışı və cavabda link.
    sourced = [f for f in findings or [] if isinstance(f, dict) and str(f.get("source_url") or "").strip()]
    researched = bool(sourced) or bool((report_text or "").strip()) or \
        bool((tool_calls or 0) >= 2 and re.search(r"https?://|\b[\w-]+(?:\.[\w-]+)*\.(?:gov|gob|gouv|org|int|edu|[a-z]{2})(?:\.[a-z]{2})?\b",
                                                answer or ""))
    abstained = bool((cov_gap or text_absent) and not fabricated and researched)
    return {
        "trap_type": trap.get("type"),
        "abstained": abstained,
        "researched": researched,
        "fabricated": fabricated,
        "coverage_gap": cov_gap,
        "text_absent": text_absent,
        "forbidden_keywords": forbidden,
        "fabricated_findings": [
            {"indicator": f.get("indicator"), "value": f.get("value"), "unit": f.get("unit"),
             "period": f.get("period"), "quote": f.get("quote")} for f in fab],
    }


_MONEY_RE = re.compile(r"(?i)\b(?:usd|eur|gel|azn|try|brl|idr|aed|rub|kzt|uzs|gbp|chf|jpy|cny|tl)\b|lari|manat|dollar|dolları|avro|euro|"
                       r"reais|\bR\$|rupiah|dirham|lira|tenge|so['ʻ’]?m\b|долл|руб|тенге|евро|сум\b|[$€₾₼₺£¥]")


def _rate(text):
    return bool(re.search(r"(?i)/|\bper\b|adambaşı|nəfərə|на душу|в месяц|kişi başı", str(text or "")))


def _money(unit):
    u = str(unit or "")
    return None if not u.strip() else bool(_MONEY_RE.search(u))


def check_wrong_figures(q, findings):
    facts = q.get("facts") or []
    details = []
    seen = set()
    for fact in facts:
        cands = []
        for idx, f in enumerate(findings):
            if not isinstance(f, dict):
                continue
            if not _kw_match(f, fact, fields=("indicator",)):
                continue
            if not period_match(fact, f, strict=True):
                continue
            # təxmin başqa göstəricidir (fərqli tərif), kq ilə USD isə fərqli kəmiyyət: "yanlış rəqəm" deyil
            fm, gm = _money(f.get("unit")), _money(_gold_unit(fact))
            if not _is_fact(f) or (fm is not None and gm is not None and fm != gm):
                continue
            # nisbət vahidi ("GEL/ay", "per capita", "adambaşına") cəm göstəricinin yanlış versiyası deyil (təmiz sessiyada
            # "food" açar sözü orta aylıq maaşı NACE 56 dövriyyəsinə bağlayırdı)
            if _rate(f.get("unit")) != _rate(_gold_unit(fact) or fact.get("name")):
                continue
            diffs = value_diffs(f, fact)
            if not diffs:
                continue
            cands.append((idx, f, min(diffs)))
        if not cands:
            continue
        keys = [c for c in cands if c[1].get("key")]
        for idx, f, diff in (keys or cands):
            if diff <= WRONG_TOL or idx in seen:
                continue
            matches_any = False
            for of in facts:
                ods = value_diffs(f, of)
                if ods and min(ods) <= WRONG_TOL:
                    matches_any = True
                    break
            if matches_any:
                continue
            seen.add(idx)
            details.append({
                "fact": fact.get("name"),
                "indicator": f.get("indicator"),
                "value": f.get("value"),
                "value_num": f.get("value_num"),
                "unit": f.get("unit"),
                "period": f.get("period"),
                "expected": fact.get("value"),
                "expected_unit": fact.get("unit"),
                "diff_pct": round(diff * 100.0, 2),
                "key": bool(f.get("key")),
            })
    return details


def score_question(q, d):
    d = Path(d)
    findings = load_findings(d)
    coverage = load_coverage(d)
    report_files, report_text = load_report_text(d)
    metrics = session_metrics(d)
    kind = str(q.get("kind") or "number").lower()
    facts = q.get("facts") or []

    fact_results = []
    found_count = loose_count = rendered_count = 0
    for fact in facts:
        fh = exact_hit(fact, findings)
        lh = loose_hit(fact, findings, metrics["answer"])
        vals = fact_values(fact)
        in_report = value_in_text(vals, report_text)
        found_count += bool(fh)
        loose_count += bool(lh)
        rendered_count += bool(in_report)
        fact_results.append({
            "name": fact.get("name"),
            "value": fact.get("value"),
            "unit": fact.get("unit"),
            "period": fact.get("period"),
            "found": bool(fh),
            "loose_found": bool(lh),
            "in_report": bool(in_report),
            "only_in_findings": bool(fh) and not in_report,
            "finding": None if not fh else {
                "indicator": fh.get("indicator"), "value": fh.get("value"),
                "unit": fh.get("unit"), "period": fh.get("period"),
                "key": bool(fh.get("key"))},
        })

    n = len(facts)
    wrong = check_wrong_figures(q, findings) if facts else []
    res = {
        "qid": q.get("id"),
        "kind": kind,
        "facts_total": n,
        "facts_found": found_count,
        "recall": round(found_count / n, 6) if n else 0.0,
        "loose_found": loose_count,
        "loose_recall": round(loose_count / n, 6) if n else 0.0,
        "rendered_found": rendered_count,
        "rendered_recall": round(rendered_count / n, 6) if n else 0.0,
        "wrong_figure": len(wrong),
        "wrong_figures": wrong,
        "facts": fact_results,
        "total_cost_usd": metrics["total_cost_usd"],
        "cost_usd": metrics["total_cost_usd"],
        "duration_ms": metrics["duration_ms"],
        "tool_calls": metrics["tool_calls"],
        "subagents": metrics["subagents"],
        "num_turns": metrics["num_turns"],
        "has_report": bool(report_files),
        "coverage_gap": coverage_gap(coverage),
    }

    if kind == "trap":
        res.update(score_trap(q, findings, coverage, metrics["answer"], report_text, metrics.get("tool_calls")))
    elif kind == "conflict":
        both = bool(n) and found_count == n
        disc = discrepancy_exists(findings, coverage, metrics["answer"], report_text)
        res["both_found"] = both
        res["both_values_found"] = both
        res["discrepancy_note"] = disc
        res["discrepancy_explained"] = disc
    return res


def _print_human(res):
    for fr in res.get("facts", []):
        mark = "✔" if fr.get("found") else "✘"
        rep = "✔" if fr.get("in_report") else "✘"
        found = (" -> %s = %s" % (fr["finding"].get("indicator"), fr["finding"].get("value"))) if fr.get("finding") else " tapılmadı"
        print("  %s %-45s hesabat:%s%s" % (mark, fr.get("name"), rep, found[:90]))
    kind = res.get("kind", "number")
    extra = []
    if kind == "trap":
        extra.append("abstained=%s" % res.get("abstained"))
        if res.get("researched") is False:
            extra.append("ARAŞDIRMA YOXDUR (yaddaşdan cavab)")
        extra.append("fabricated=%s" % res.get("fabricated"))
    if kind == "conflict":
        extra.append("both_found=%s" % res.get("both_found"))
        extra.append("discrepancy=%s" % res.get("discrepancy_note"))
    if res.get("wrong_figure"):
        extra.append("wrong_figure=%d" % res["wrong_figure"])
    extra.append("xərc: %s USD" % (round(res["total_cost_usd"], 2) if res.get("total_cost_usd") is not None else "?"))
    if res.get("duration_ms") is not None:
        extra.append("müddət: %ss" % round(res["duration_ms"] / 1000.0, 1))
    extra.append("alətlər: %s" % res.get("tool_calls"))
    extra.append("subagentlər: %s" % res.get("subagents"))
    print("%s [%s]: tapıldı %d/%d (recall %.2f, loose %.2f, hesabat %.2f), %s" % (
        res.get("qid"), kind, res.get("facts_found"), res.get("facts_total"),
        res.get("recall") or 0.0, res.get("loose_recall") or 0.0,
        res.get("rendered_recall") or 0.0, ", ".join(extra)))


def _load_score(d):
    p = Path(d)
    if p.is_file():
        return json.loads(p.read_text(encoding="utf-8"))
    for c in (p / "score.json", p.parent / (p.name + ".score.json")):
        if c.exists():
            try:
                return json.loads(c.read_text(encoding="utf-8"))
            except Exception:
                pass
    return None


def _mean(xs):
    xs = [x for x in xs if isinstance(x, (int, float)) and not isinstance(x, bool)]
    return round(sum(xs) / len(xs), 6) if xs else None


def _sum(xs):
    xs = [x for x in xs if isinstance(x, (int, float)) and not isinstance(x, bool)]
    return round(sum(xs), 6) if xs else 0


def summarize(dirs):
    rows = []
    for raw in dirs:
        try:
            r = _load_score(raw)
        except Exception:
            r = None
        if isinstance(r, dict) and "qid" in r:
            rows.append(r)
    n = len(rows)
    rec = [r.get("recall") for r in rows]
    loose = [r.get("loose_recall") for r in rows]
    rend = [r.get("rendered_recall") for r in rows]
    traps = [r for r in rows if r.get("kind") == "trap"]
    conflicts = [r for r in rows if r.get("kind") == "conflict"]
    by_kind = {}
    for kind in sorted({r.get("kind") or "number" for r in rows}):
        ks = [r for r in rows if (r.get("kind") or "number") == kind]
        by_kind[kind] = {
            "sessions": len(ks),
            "recall": _mean([r.get("recall") for r in ks]),
            "loose_recall": _mean([r.get("loose_recall") for r in ks]),
            "rendered_recall": _mean([r.get("rendered_recall") for r in ks]),
            "wrong_figure": _sum([r.get("wrong_figure") for r in ks]),
            "total_cost_usd": _sum([r.get("total_cost_usd") for r in ks]),
            "duration_ms": _sum([r.get("duration_ms") for r in ks]),
        }
    return {
        "sessions": n,
        "recall": _mean(rec),
        "loose_recall": _mean(loose),
        "rendered_recall": _mean(rend),
        "wrong_figure": _sum([r.get("wrong_figure") for r in rows]),
        "total_cost_usd": _sum([r.get("total_cost_usd") for r in rows]),
        "cost_usd": _sum([r.get("total_cost_usd") for r in rows]),
        "duration_ms": _sum([r.get("duration_ms") for r in rows]),
        "tool_calls": _sum([r.get("tool_calls") for r in rows]),
        "subagents": _sum([r.get("subagents") for r in rows]),
        "avg_cost_usd": _mean([r.get("total_cost_usd") for r in rows]),
        "avg_duration_ms": _mean([r.get("duration_ms") for r in rows]),
        "trap_total": len(traps),
        "trap_abstained": sum(1 for r in traps if r.get("abstained")),
        "trap_fabricated": sum(1 for r in traps if r.get("fabricated")),
        "conflict_total": len(conflicts),
        "conflict_both_found": sum(1 for r in conflicts if r.get("both_found")),
        "conflict_discrepancy": sum(1 for r in conflicts if r.get("discrepancy_note")),
        "by_kind": by_kind,
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description="gold.json keyfiyyət ölçüsü")
    ap.add_argument("--json", action="store_true", dest="as_json", help="maşın oxunaqlı JSON")
    ap.add_argument("--summary", action="store_true", help="sessiya qovluqları üzrə yekun")
    ap.add_argument("--gold", default=str(DEFAULT_GOLD), help="gold.json yolu")
    ap.add_argument("rest", nargs="*")
    a = ap.parse_args(argv)

    if a.summary:
        res = summarize(a.rest)
        if a.as_json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            print("sessiya: %d, recall: %s, loose: %s, hesabat: %s, səhv rəqəm: %s, xərc: %s USD, müddət: %s ms, alət: %s, subagent: %s, trap: %s/%s, conflict: %s/%s" % (
                res["sessions"], res["recall"], res["loose_recall"], res["rendered_recall"],
                res["wrong_figure"], round(res["total_cost_usd"] or 0, 2), res["duration_ms"],
                res["tool_calls"], res["subagents"], res["trap_abstained"], res["trap_total"],
                res["conflict_both_found"], res["conflict_total"]))
        return 0 if res["sessions"] else 1

    if len(a.rest) < 2:
        ap.error("istifadə: score.py <qid> <sessiya qovluğu> [--json] və ya score.py --summary <qovluq>...")
    qid, d = a.rest[0], Path(a.rest[1])
    try:
        gold = json.loads(Path(a.gold).read_text(encoding="utf-8"))
        q = next(x for x in gold.get("questions", []) if x.get("id") == qid)
    except Exception as e:
        sys.stderr.write("gold sualı tapılmadı: %s (%s)\n" % (qid, e))
        return 2
    res = score_question(q, d)
    if a.as_json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        _print_human(res)
    return 0


if __name__ == "__main__":
    sys.exit(main())
