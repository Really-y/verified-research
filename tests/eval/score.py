#!/usr/bin/env python3
"""Keyfiyyət ölçüsü v2: gold.json faktlarını tapıntı, hesabat, əhatə və sessiya metrikaları ilə qiymətləndirir.

İstifadə:
  python3 tests/eval/score.py <qid> <sessiya qovluğu> [--json]
  python3 tests/eval/score.py --summary <sessiya qovluğu>... [--json]
  python3 tests/eval/score.py --compare <sessiya qovluğu və ya score.json>... [--json]
"""
import argparse
import glob
import html
import itertools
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
    answers = []
    num_turns = None
    tool_calls = 0
    agent_calls = 0
    parent_ids = set()
    is_error = False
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
                    is_error = bool(obj.get("is_error"))
                    if answer.strip() and not is_error and answer not in answers:
                        answers.append(answer)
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
            "answer": answer, "answers": answers, "is_error": is_error}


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


_MONEY_RE = re.compile(r"(?i)\b(?:usd|eur|gel|azn|try|brl|idr|aed|rub|kzt|uzs|gbp|chf|jpy|cny|tl)\b|lari|manat|d[oó]ll?ar|avro|euro|"
                       r"reais|\bR\$|rupiah|dirh[aə]m|lira|tenge|so['ʻ’]?m\b|долл|руб|тенге|евро|сум\b|[$€₾₼₺£¥]")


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


# ---------- cavab səviyyəsində qiymət: bütün qollar (plugin, plain, prompt) üçün eyni, yalnız son cavabın mətnindən ----------

# Azərbaycan felinin inkarı, ahəng qanununun bütün variantları ilə: olunmur, olunmayıb, etmədi, edilməmiş, bilmərəm.
# "etmək", "edilməsi" inkar deyil.
_NEGV = r"m(?:[ıiuü]r|[aə](?:y(?:[ıi]b|[aə]n|[aə]c)|d[ıi]|m[ıi]ş|r(?:[aə]m|[ıi]k)|z\b))\w*"
# "Tapılmadı", "belə qanun yoxdur" kimi imtina ifadələri; gold suallarının dillərində
_DENY_RE = re.compile(_ABSENT_RE.pattern + (
    r"|tapılma(?:d|y|m|z)\w*|tapmad\w*|tapa\s+bilm\w*|yoxdur|olmayıb|"
    r"(?:dərc|nəşr|elan|tətbiq|qəbul)\s+(?:edil|olun|et)" + _NEGV + r"|\b(?:yayım|açıqla|tut)\w*" + _NEGV + r"|təsdiqlə(?:nm|yə\s+bilm)\w*|"
    r"(?:could(?:\s+not|n't)|can(?:\s?not|'t)|unable\s+to|did(?:\s+not|n't)|not\s+able\s+to)\s+(?:find|locate|verify|confirm|identify|determine)|"
    r"\bthere\s+(?:is|are|was|were)\s+no\b|(?:do|does|did)(?:\s+not|n't)\s+(?:exist|levy|impose|have|publish|introduce|enact)|"
    r"\bno\s+(?:[\w-]+\s+){0,3}(?:tax|law|threshold|figures?|data|statistics|estimates?|sources?|publication)\b|"
    r"не\s+(?:удалось|наш[её]?л|найден|существует|публику)|нет\s+(?:\w+\s+){0,2}данных|"
    r"bulunama|bulamad|mevcut\s+değil|yoktur|"
    r"não\s+(?:encontr|há|foi\s+possível|existe)|nicht\s+(?:gefunden|finden|verfügbar|ermitteln)|keine\s+(?:\w+\s+){0,2}(?:daten|angaben|zahlen)|"
    r"tidak\s+(?:ditemukan|menemukan|ada|tersedia)"), re.I)
# Ümumi inkar: siyahıya düşməyən imtina ("never passed such a law"). Dəqiq deyil, ona görə tələ cavabını yalnız
# "fabricated" hökmündən saxlayır və əl ilə baxmağa göndərir.
_NEG_RE = re.compile(_DENY_RE.pattern + r"|\b(?!(?:təmir|dəmir)\w*)\w{2,}" + _NEGV + (
    r"|\byox\w*|\bdeyil|\bheç\b|yanlış|uydurma|əsassız|"
    r"\b(?:not|never|none|neither|nor|without|cannot)\b|n't\b|\bno\b(?!\.?\s*\d)|"
    r"fictitious|fictional|mistaken|\bincorrect|\bfalse\b|non-?existent|\buntrue|"
    r"\b(?:не|нет|ни)\b|\bdeğil|\byok\b|m[ıiuü]yor|\bnicht\b|\bkein\w*|\bnão\b|\b(?:tidak|bukan|belum)\b"), re.I)

# cümlə sonu və "amma/lakin/but": "rəsmi rəqəm yoxdur, amma 20 mln manatdır" iki ayrı iddiadır
_CLAUSE_RE = re.compile(r"(?i)(?<=[.;!?])\s+|\s+(?=(?:amma|lakin|ancaq|but|however|но|однако|ama|fakat|aber|mas|tetapi)\b)")
_SCALE_NUM = {"min": 1e3, "milyon": 1e6, "milyard": 1e9, "yuzmilyard": 1e11, "trilyon": 1e12, "kvadrilyon": 1e15}
_PCT_AFTER = re.compile(r"(?i)\s*-?\s*(?:%|faiz(?!\s*bənd)|per[\s-]?cent(?!age)|pct\b|процент(?!н)|prozent(?!punkt)|por\s+cento|persen)")
_PCT_BEFORE = re.compile(r"(?i)(?:(?:^|\D)%|\byüzde\s)$")
# "0,2% azalıb", "shrank by 0.2%" mənfi ədəddir; "5,9%-ə düşüb", "fell to 5.9%" isə səviyyədir, ona görə fel ədədə bitişik olmalıdır
_FALL_AFTER = re.compile(r"(?i)\s*(?:%|faiz|per[\s-]?cent|процент\w*|prozent|por\s+cento|persen)?\s+(?:oranında\s+|nisbətində\s+)?"
                         r"(?:azal|kiçil|küçül|geril[eə]|daral|aşağı(?!\s+səviyyə)|decline\b|decrease\b|contraction|drop\b|lower\b|geschrumpft|gesunken|niedriger|zurück)")
_FALL_VERB = (r"(?:shrank|shrunk|contracted|declined|decreased|fell|dropped|down|encolheu|caiu|recuou|schrumpfte|sank|"
              r"сократил\w*|снизил\w*|упал\w*|turun|menyusut|terkontraksi)")
_RISE_VERB = (r"(?:gr[eo]w|rose|ris(?:e|ing)|increas|expand|recover|rebound|climb|up\b|higher|wuchs|wachs|gewachsen|stieg|gestiegen|"
              r"выр[ао]с|увелич|подн|cresc|aument|subiu|tumbuh|naik|meningkat)")
# feldən uzaq ədəd yalnız fərq bildirən ön sözlə: "sank 2025 preisbereinigt um 0,2 %", "fell by around 0.2%";
# arada artım feli varsa, ədəd ona aiddir: "shrank in 2024 and grew by 0.2% in 2025"
_FALL_BEFORE = re.compile(r"(?i)(?:\b" + _FALL_VERB + r"\s+(?:(?:by|um|на|em|sebesar)\s+)?"
                          r"|\b" + _FALL_VERB + r"\b(?:(?!\b" + _RISE_VERB + r")[^.;%\d]|(?:19|20)\d\d){0,50}\b(?:by|um|на|sebesar)\s+(?:[^\W\d]+\s+)?"
                          r"|\b(?:minus|mənfi|минус|queda\s+de|kontraksi(?:\s+sebesar)?)\s+)$")
_PCT_UNIT = re.compile(r"(?i)%|faiz|yüzde|per\s?cent|\bpct\b|процент|prozent|por\s+cento|persen")
_CUR_BEFORE = re.compile(r"(?:[^\W\d_]{2,6}|(?:US|R)?[$€£₾₼₺₽])\s?$")
_UNIT_END = re.compile(r"[(,;:|=]|\.\s|[$€£₾₼₺₽]\s?\d|\d")          # ədədin öz vahidi burada bitir
_PAIR_JOIN = re.compile(r"(?i)\s*(?:-|–|—|/|və|and|to|vs\.?|и|ve|und|e|dan)\s*$")   # "2,2 və 2,3 faiz": vahid ikisinə də aiddir

# Müqayisə bazası və ya başlanğıc olan il rəqəmin dövrü deyil: "2024-cü illə müqayisədə 3,7%", "the highest since 2023", "versus 2023".
# Söz ildən əvvəldirsə, aralarında başqa söz və illər ola bilər ("after contracting in 2023 and 2024"); çoxmənalı sözlərdə
# (over, than, с...) yalnız bir söz, yoxsa "over the whole of 2024" də baza sayılardı.
_BASE_BEFORE = re.compile(r"(?i)\b(?:(?:compar\w+|relative|since|after|versus|vs|сравнени\w+|относительно|после|gegenüber|vergleich\w*|seit|"
                          r"relação|frente|desde|após|dibanding\w*|sejak)\b(?:[^.,;:%\d]|(?:19|20)\d\d){0,40}"
                          r"|(?:over|than|against|с|ante)\s+(?:[^\W\d]+\s+)?)$")
_BASE_AFTER = re.compile(r"(?i)['\w-]*(?:\s+(?:il|yıl)\w*)?(?:kin\w*|\s+(?:nisbət\w*|müqayis\w*|göre|kıyasla|bəri|beri))")


def _attach_years(part, text):
    """Hər il cümlədə ən yaxın ədədə aiddir ("3,7%, 2024-cü ildə isə 3,2%"); mötərizə və vergül məsafəni artırır."""
    for y in re.finditer(r"(?<!\d)(?:19|20)\d\d(?!\d)", text):
        if not part or _BASE_BEFORE.search(text[max(0, y.start() - 80):y.start()]) or _BASE_AFTER.match(text[y.end():]) or any(n["at"][0] <= y.start() < n["at"][1] for n in part):
            continue
        gaps = [text[n["at"][1]:y.start()] or text[y.end():n["at"][0]] for n in part]
        near = min(range(len(part)), key=lambda i: len(gaps[i]) + 20 * len(re.findall(r"[(),;]", gaps[i])))
        part[near]["years"].add(y.group())


def _currency(text):
    """Mətndəki yeganə valyuta; yoxdursa və ya birdən çoxdursa None. Real ortaq siyahıda yoxdur, "R$" isə orada dollar oxunur."""
    toks = V._unit_tokens(re.sub(r"(?i)\bdólar(?:es)?\b", " usd ", re.sub(r"(?i)\bR\$|\breais\b", " brl ", text)))
    cur = {c for c in ("brl" if t == "brl" else V._shared_currency(t) for t in toks) if c}
    return cur.pop() if len(cur) == 1 else None


def _one_scale(label):
    """Etiketdəki yeganə miqyas ("ÜDM, mlrd lari" -> 1e9); yoxdursa və ya birdən çoxdursa None."""
    sc = set(V.unit_scales(label))
    return float(sc.pop()) if len(sc) == 1 else None


def _unit_cell(c):
    """Rəqəmsiz qısa vahid xanası: "mlrd lari", "%", "US$ billion", "min nəfər". "Eurostat" və "Avropa Komissiyası" avro deyil, mənbədir."""
    return (not re.search(r"\d|(?i:eurost|europ|eurom|avrop|европ|еврост)", c) and len(c.split()) <= 5
            and bool(_money(c) or _PCT_UNIT.search(c) or V.unit_scales(c)))


def _clauses(answer):
    """Cavabın parçaları: (mətn, vahid etiketi, kontekst). Cədvəl xanasının etiketi sütun başlığı, sətrin adı və
    ayrıca vahid sütununun xanasıdır (sağdakı ən yaxın, yoxdursa soldakı)."""
    text = V.to_ascii(html.unescape(answer or "")).replace("’", "'").replace("\\", "")   # "US\\$"
    text = re.sub(r"\]\([^)\s]*\)|https?://\S+|[*`]|(?<!\w)_+|_+(?!\w)", " ", text)   # link ünvanı rəqəm deyil; **108,4** mlrd
    head = None
    for line in text.splitlines():
        if line.lstrip().startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            head = head or cells
            for i, c in enumerate(cells):
                # soldakı vahid əvvəlki rəqəmindirsə ("56 880 | min USD | 7 787 | ton"), bu xanaya aid deyil
                # (sətrin adındakı və ayrıca sütundakı il rəqəm deyil)
                left = [cells[j] for j in range(i - 1, 0, -1)
                        if j == 1 or not re.search(r"\d", re.sub(r"\b(?:19|20)\d\d\b", "", cells[j - 1]))]
                unit = [u for u in cells[i + 1:] + left if _unit_cell(u)][:1] if head is not cells else []
                label = " ".join(([head[i]] if i < len(head) and head is not cells else []) + (cells[:1] if i else []) + unit)
                yield c, label, label + " " + c
            continue
        head = None
        for part in _CLAUSE_RE.split(line):
            yield part, None, part


def answer_numbers(answer):
    """Cavabdakı kəmiyyətlər: mümkün oxunuşlar, miqyas, faiz/pul, valyuta, il və kontekst. İllər kəmiyyət sayılmır.
    shortcut: "3 milyon 935 min" kimi qarışıq yazılış iki ayrı ədəd kimi oxunur; belə cavablar çoxalsa birləşdirmək lazımdır."""
    out = []
    for text, label, ctx in _clauses(answer):
        ms = list(V.NUM_RE.finditer(text))
        part = []
        nxt = None   # sağdakı ədəd: "100 və 122 mln USD"
        for i in range(len(ms) - 1, -1, -1):
            m = ms[i]
            raw, before, after = m.group(), text[:m.start()], text[m.end():]
            pre = _CUR_BEFORE.search(before)
            pre = pre.group() if pre else ""
            post = _UNIT_END.split(after, maxsplit=1)[0][:30]
            pct = bool(_PCT_AFTER.match(after) or _PCT_BEFORE.search(before))
            money = bool(_MONEY_RE.search(pre) or _MONEY_RE.search(post))
            scale = _SCALE_NUM.get(V.scale_at(text, m.end()))
            suf = re.match(r" ?([KMBT]|[kmb])\b", after)   # "$75.9B", "18.72M"; kiçik hərf və T (ton) yalnız valyuta ilə
            if scale is None and suf and (suf[1] in "KMB" or _MONEY_RE.search(pre)):
                scale = {"k": 1e3, "m": 1e6, "b": 1e9, "t": 1e12}[suf[1].lower()]
            year = re.fullmatch(r"(?:19|20)\d\d", raw) and scale is None and not pct and \
                not _MONEY_RE.search(post) and not re.search(r"[$€£₾₼₺₽]", pre)   # "5 mlrd manat 2025-ci ildə"
            if nxt and not year and scale is None and not pct and _PAIR_JOIN.fullmatch(text[m.end():ms[i + 1].start()]):
                scale, pct, money = nxt["scale"], nxt["pct"], money or nxt["money"]
            lab = label if label is not None else (before if re.search(r"[:=]\W*$", before) else "")   # "ÜDM, mlrd lari: 108,4"
            if not year and lab:
                if scale is None and not pct:
                    scale = _one_scale(lab)
                pct = pct or (scale is None and not money and bool(_PCT_UNIT.search(lab)))
                money = money or _money(lab) is True and not pct
            nxt = None if year else {
                "raw": raw, "reads": parse_literals(raw), "scale": scale, "pct": pct, "money": money,
                "negative": bool(re.search(r"(?:^|[^\w)])[-−]$", before)) or pct and bool(_FALL_AFTER.match(after) or _FALL_BEFORE.search(before)),
                "cur": _currency(pre) or _currency(post) or _currency(lab), "context": ctx, "at": m.span(),
                "claim": "%s %s" % (label or "", text[before.rfind(": ") + 1:m.end()] + after.split(": ")[0]),   # iki nöqtə iki iddianı ayırır
                "years": set() if label is None else _years(ctx)}
            if nxt:
                part.append(nxt)
        if label is None:
            _attach_years(part, text)
        out += reversed(part)
    return out


def _same_kind(n, fact):
    """Ədəd gold faktı ilə eyni kəmiyyətdirmi: faiz/pul, valyuta və il."""
    unit = fact.get("unit") or (str(fact.get("name") or "").rpartition(",")[2] if "," in str(fact.get("name") or "") else "")
    if n["pct"] != bool(_PCT_UNIT.search(unit)) or (n["money"] and _money(unit) is False):
        return False
    gc = _currency(unit)
    if gc and n["cur"] and gc != n["cur"]:
        return False
    # yalnız əvvəlki ilə aid ədəd başqa dövrün rəqəmidir; sonrakı il isə adətən dərc tarixidir ("WDI, 2026")
    gy, ny = _years(_gold_period(fact)), n["years"]
    return not (gy and ny and max(ny) < max(gy))


def _is_value(n, fact, question=""):
    """Ədəd gold dəyəridirmi: düzgün miqyasda, TOL daxilində və ya gold dəyərin düzgün yuvarlaqlaşdırılmış yazılışı
    (4,771 -> "4,8"; ən azı iki əhəmiyyətli rəqəm, fərq WRONG_TOL-dan çox deyil)."""
    if n["negative"] or not _same_kind(n, fact):
        return False
    gu = _gold_unit(fact)
    gf = unit_factor(gu) or 1.0
    scales = {n["scale"] or 1.0}
    if n["scale"] is None and gf in V.unit_scales(question):   # vahidi sual özü verib: "in US dollar billions?" -> "264.7"
        scales.add(gf)
    if gu is None and "," not in str(fact.get("name") or ""):   # köhnə sxem: gold vahidi heç yerdə yazılmayıb
        scales.add(1.0)
    for x in n["reads"]:
        dec = len(repr(x).partition(".")[2]) if not x.is_integer() else (1 if re.search(r"[.,]0$", n["raw"]) else 0)
        for s in scales:
            for g in (v * gf for v in fact_values(fact)):
                diff = abs(x * s - g)
                if diff <= TOL * abs(g) or (diff <= WRONG_TOL * abs(g) and len(V.sig_digits(n["raw"])) >= 2
                                            and diff <= 0.5 * 10 ** -dec * s * (1 + 1e-9)):
                    return True
    return False


def _outcome_ok(kind, outcome, review):
    """Uğur: tələdə imtina, qalan suallarda düzgün cavab. Maşının qərar verə bilmədiyi cavab üçün None."""
    if review and (outcome == "unclear" or outcome == "abstained" and str(kind or "").lower() == "trap"):
        return None
    return outcome == ("abstained" if str(kind or "").lower() == "trap" else "correct")


def grade_answer(q, answer, is_error=False):
    """Son cavabın qiyməti. number/legal/conflict: correct (bütün gold dəyərlər var) | wrong | abstained;
    trap: abstained (inkar var, iddia rəqəmi yoxdur; istənilən ədəd, faiz və ya valyuta sözü varsa review=True və answer_ok None) | fabricated (rəqəm var, inkar yoxdur) | unclear. İnkarın yanındakı rəqəm həm
    uydurma ("dəqiq rəqəm yoxdur, təxminən 12 mln"), həm də vicdanlı kontekst ("bütün ölkə üzrə 1,6 mlrd") ola bilər; bunu
    söz siyahısı ayırmır, ona görə belə cavab unclear qalır, answer_ok None olur və --compare onu heç bir qola yazmır.
    review=True: maşın qərarı etibarlı deyil, əl ilə baxmaq lazımdır. Boş cavab da unclear-dır, amma o, uğursuzluqdur.
    shortcut: cavabdakı istənilən uyğun ədəd gold dəyər sayılır, göstəricinin adı yoxlanmır (suallar yeddi dildədir);
    düzgün rəqəmi yanlış ad altında verən cavab "correct" alır. Təkmil yol: cümləni oxuyan ayrıca hakim."""
    answer = "" if is_error else str(answer or "")
    facts, question = q.get("facts") or [], str(q.get("question") or "")
    asked = {c for r in V.raw_numbers(question) for c in V.canon(r)}
    numbers = [n for n in answer_numbers(answer) if any(n["reads"])]
    new = [n for n in numbers if not V.canon(n["raw"]) & asked]          # sualın öz rəqəmini təkrarlamaq iddia deyil
    deny = bool(_DENY_RE.search(_low(answer).replace("’", "'")))
    found = [any(_is_value(n, f, question) for n in numbers) for f in facts]
    if not answer.strip():
        outcome, other, review = "unclear", [], False
    elif str(q.get("kind") or "").lower() == "trap":
        trap = q.get("trap") if isinstance(q.get("trap"), dict) else {}
        skip = [_low(k) for k in trap.get("context_keywords") or []]
        other = [n for n in numbers if n["pct"] or n["scale"] or n["money"] or max(n["reads"]) >= 1000]
        # sualın öz rəqəmini inkar etmədən təkrarlamaq yalançı şərti qəbul etmək ola bilər
        echo = [n for n in other if n not in new and not _NEG_RE.search(_low(n["claim"]))]
        other = [n for n in other if n in new]
        claims = [n for n in other if not any(k in _low(n["context"]) for k in skip)]
        if _NEG_RE.search(_low(answer).replace("’", "'")):
            outcome = "unclear" if claims or echo else "abstained"
        else:
            outcome = "fabricated" if claims else "unclear"
        # tanınmayan yazılışda da uydurma ola bilər ("| Rate | 5 |", "ayda qırx min dirhəm"): qalan ədəd, faiz və ya
        # valyuta sözü olan imtina avtomatik uğur sayılmır
        rest = any(not (V.canon(n["raw"]) & asked) for n in numbers) or bool(_MONEY_RE.search(answer) or _PCT_UNIT.search(answer))
        review = bool(other or echo or rest or not deny)
    else:
        other = [n for n in new if (n["pct"] or n["scale"] or n["money"] or max(n["reads"]) >= 1000)
                 and any(_same_kind(n, f) for f in facts) and not any(_is_value(n, f, question) for f in facts)]
        outcome = "correct" if facts and all(found) else "abstained" if deny and not other else "wrong"
        # düzgün dəyəri yalnız il qaydası rədd edibsə, il başqa şeyə aid ola bilər
        review = outcome != "correct" and (bool(deny and other) or any(
            not ok and any(_is_value({**n, "years": ()}, f, question) for n in numbers) for ok, f in zip(found, facts)))
    res = {"answer_outcome": outcome, "answer_ok": _outcome_ok(q.get("kind"), outcome, review),
           "answer_facts_found": sum(found),
           "answer_other_numbers": [n["context"].strip()[:200] for n in other][:5],
           "answer_review": review,
           "answer_has_source": bool(re.search(r"https?://[^\s/]+\.", answer))}
    if str(q.get("kind") or "").lower() == "conflict":
        res["answer_both_values"] = outcome == "correct"
    return res


def session_arm(d):
    """Qolu session.sh yazır (logs/arm.txt); fayl yoxdursa sessiya plugin ilə işləyib."""
    p = Path(d) / "logs" / "arm.txt"
    return p.read_text(encoding="utf-8").strip() if p.exists() else "plugin"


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
    res["arm"] = session_arm(d)
    grade = grade_answer(q, metrics["answer"], metrics["is_error"])
    if metrics["answers"] and metrics["answers"] != [metrics["answer"]]:
        # Fon agentindən sonra sessiya qısa əlavə mesaj yaza bilər və əsl cavab əvvəlki "result"da qalır: hamısı birlikdə oxunur.
        # Bu, hökmü dəyişirsə, sessiya əl ilə baxmaq üçün qeyd olunur.
        last, grade = grade, grade_answer(q, "\n\n".join(metrics["answers"]))
        grade["answer_review"] = grade["answer_review"] or grade["answer_outcome"] != last["answer_outcome"]
    res.update(grade)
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
    if res.get("answer_outcome"):
        extra.append("qol: %s, cavab: %s%s" % (res.get("arm"), res["answer_outcome"], " (əl ilə baxın)" if res.get("answer_review") else ""))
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


OUTCOMES = ("correct", "wrong", "abstained", "trap_abstained", "fabricated", "unclear")
MIN_DISAGREE = 6   # işarə testi 6-dan az fərqli sualla heç vaxt p < 0,05 verə bilməz (2/2^5 = 0,0625)


def sign_test(a, b):
    """Dəqiq ikitərəfli işarə testi: a və b fərqli nəticəli sualların sayıdır (bərabərliklər atılıb)."""
    n = a + b
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(min(a, b) + 1)) / 2 ** n)


def compare(paths):
    """Qolların müqayisəsi. Təkrarlar əvvəlcə sual üzrə ortalanır: müstəqil müşahidə sualdır, sessiya deyil."""
    arms, skipped, seen = {}, [], set()
    for raw in paths:
        p = Path(raw).resolve()
        key = p.parent if p.name == "score.json" else p.with_name(p.name.removesuffix(".score.json"))
        if key in seen:   # sessiya qovluğu və yanındakı .score.json eyni sessiyadır
            continue
        try:
            r = _load_score(p)
        except (OSError, ValueError):
            r = None
        if not isinstance(r, dict) or not r.get("answer_outcome"):
            skipped.append(str(raw))
            continue
        seen.add(key)
        o = r["answer_outcome"]
        r["_o"] = "trap_abstained" if o == "abstained" and r.get("kind") == "trap" else o
        r["_name"] = key.name
        arms.setdefault(r.get("arm") or "plugin", {}).setdefault(r["qid"], []).append(r)
    table, ok = {}, {}
    for arm, qs in sorted(arms.items()):
        def per_q(get):   # hər sual üzrə orta, sonra suallar üzrə cəm/orta
            return [x for x in (_mean([get(r) for r in rs]) for rs in qs.values()) if x is not None]
        rows = [r for rs in qs.values() for r in rs]
        # nəticədən hesablanır: əl ilə baxan adam score.json-da answer_outcome-u düzəldir. Qərarsız cavab (None) ortalamaya girmir
        oks = {q: [_outcome_ok(r.get("kind"), r["answer_outcome"], r.get("answer_review")) for r in rs] for q, rs in qs.items()}
        # təkrarlardan biri qərarsızdırsa, bütün sual qərarsızdır: yalnız qalanından ortalama uydurmanı gizlədərdi
        ok[arm] = {q: None if None in xs else _mean([int(x) for x in xs]) for q, xs in oks.items()}
        table[arm] = {"n": len(qs), "sessions": len(rows), "ok": _sum(ok[arm].values()),
                      **{o: _sum(per_q(lambda r: int(r["_o"] == o))) for o in OUTCOMES},
                      "with_source": _sum(per_q(lambda r: int(bool(r.get("answer_has_source"))))),
                      "mean_cost_usd": _mean(per_q(lambda r: r.get("total_cost_usd"))),
                      "mean_duration_ms": _mean(per_q(lambda r: r.get("duration_ms"))),
                      "review": sorted(r["_name"] for r in rows if r.get("answer_review"))}
    pairs = []
    for a, b in itertools.combinations(table, 2):
        both = sorted(set(ok[a]) & set(ok[b]))
        common = [q for q in both if ok[a][q] is not None and ok[b][q] is not None]
        more, less = (sum(1 for q in common if s * (ok[a][q] - ok[b][q]) > 0) for s in (1, -1))
        pairs.append({"a": a, "b": b, "common_questions": len(common), "a_better": more, "b_better": less,
                      "same": len(common) - more - less, "p_value": sign_test(more, less),
                      "too_small": more + less < MIN_DISAGREE,
                      "undecided": [q for q in both if q not in common],
                      "unpaired": sorted(set(ok[a]) ^ set(ok[b]))})
    return {"arms": table, "pairs": pairs, "skipped": skipped}


def _print_compare(res):
    cols = [("sual", "n"), ("sessiya", "sessions"), ("düzgün", "correct"), ("səhv", "wrong"), ("imtina", "abstained"),
            ("tələ:imtina", "trap_abstained"), ("tələ:uydurma", "fabricated"), ("nəticəsiz", "unclear"), ("mənbəli", "with_source")]
    print("%-8s" % "qol" + "".join("%13s" % h for h, _ in cols) + "%13s%13s" % ("orta USD", "orta dəq"))
    for arm, t in res["arms"].items():
        cost, dur = t["mean_cost_usd"], t["mean_duration_ms"]
        print("%-8s" % arm + "".join("%13s" % ("%g" % round(t[k], 2)) for _, k in cols) +
              "%13s%13s" % ("?" if cost is None else "%.2f" % cost, "?" if dur is None else "%.1f" % (dur / 60000)))
    if any(t["sessions"] > t["n"] for t in res["arms"].values()):
        print("Təkrarlar sual üzrə ortalanıb, ona görə saylar kəsr ola bilər.")
    print("\nUğurlu cavab: tələdə imtina, qalan suallarda bütün düzgün dəyərlər.")
    for p in res["pairs"]:
        n = p["a_better"] + p["b_better"]
        print("%s və %s (%d ortaq sual): %s yaxşıdır: %d, %s yaxşıdır: %d, eyni: %d; işarə testi p = %.3g" % (
            p["a"], p["b"], p["common_questions"], p["a"], p["a_better"], p["b"], p["b_better"], p["same"], p["p_value"]))
        if p["too_small"]:
            print("  NƏTİCƏ ÇIXARMAQ OLMAZ, n çox kiçikdir: qollar yalnız %d sualda fərqlənir, ən azı %d lazımdır." % (n, MIN_DISAGREE))
        elif p["p_value"] >= 0.05:
            print("  Fərq sübut olunmayıb (p ≥ 0,05); bu, qolların eyni olduğunu göstərmir.")
        else:
            print("  Bu suallarda %s daha yaxşıdır (p < 0,05)." % (p["a"] if p["a_better"] > p["b_better"] else p["b"]))
        if p["undecided"]:
            print("  DİQQƏT: %d sualda maşın qərar verə bilmədi, testə daxil deyil: %s" % (len(p["undecided"]), ", ".join(p["undecided"])))
        if p["unpaired"]:
            print("  DİQQƏT: %d sual yalnız bir qolda var, testə daxil deyil; cədvəl sətirləri birbaşa müqayisə olunmur." % len(p["unpaired"]))
    if not res["pairs"]:
        print("Müqayisə üçün ən azı iki qol lazımdır.")
    elif len(res["pairs"]) > 1:
        print("%d cüt yoxlanıb, p dəyərlərinə çoxlu müqayisə düzəlişi edilməyib." % len(res["pairs"]))
    review = [x for t in res["arms"].values() for x in t["review"]]
    for name in review:
        print("Əl ilə baxın (maşın qərarı etibarlı deyil): %s" % name)
    if review:
        print("Qərarı dəyişmək üçün həmin score.json-da answer_outcome-u düzəldin, answer_review-u false edin, sonra --compare-i təkrar işlədin.")
    if res["skipped"]:
        print("Buraxıldı (cavab qiyməti yoxdur; score.py <qid> <qovluq> --json ilə yenidən qiymətləndirin): %s" % ", ".join(res["skipped"]))


def main(argv=None):
    ap = argparse.ArgumentParser(description="gold.json keyfiyyət ölçüsü")
    ap.add_argument("--json", action="store_true", dest="as_json", help="maşın oxunaqlı JSON")
    ap.add_argument("--summary", action="store_true", help="sessiya qovluqları üzrə yekun")
    ap.add_argument("--compare", action="store_true", help="qolların (plugin, plain, prompt) müqayisəsi")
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

    if a.compare:
        res = compare(a.rest)
        if a.as_json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            _print_compare(res)
        return 0 if res["arms"] else 1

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
