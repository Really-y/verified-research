#!/usr/bin/env python3
"""Hesabatın keyfiyyət ölçüsü: qızıl rəqəmlərdən geniş, deterministik metriklər + LLM qiymətləndirici üçün rubrika.

İstifadə:
  python3 tests/eval/quality.py <qid> <sessiya qovluğu> [--json çıxış.json] [--grader-prompt prompt.md]

Sessiya qovluğu: reports/*.findings.json, *.coverage.json, *.brief.json, *.critique.json, *.src.md, *.md, *.quality.md
(birdən çox hesabat varsa, ən çox tapıntısı olan götürülür).

Avtomatik metriklər (pulsuz, təkrarlanan):
  gold          gold.json-dakı rəsmi rəqəmlərdən neçəsi tapıntılardadır
  checklist     ekspert yoxlama siyahısının "auto" bəndləri: açar sözlər hesabat mətnində varmı
  coverage      found / partial / not_found sayı və found payı
  key           əsas rəqəmlərdə 1-2 səviyyəli mənbə payı, ikinci mənbə ilə təsdiq payı, köhnə data payı
  dropped       tapıntıların neçəsi hesabata düşməyib (yoxlamadan keçmək üçün atılan faktların göstəricisi)
  critique      etiraz sayı, high etirazlar, rədd edilmiş high etirazlar, müəllif
  verify        quality.md-nin birinci sətri (skriptin hökmü)
LLM bəndləri (checklist "llm" + ümumi rubrika) --grader-prompt faylına yazılır; onları ayrıca, kor (blind) qiymətləndirici
işlədir və hər bənd üçün yalnız PASS/FAIL qaytarır. Avtomatik bal LLM balı ilə qarışdırılmır.
"""
import argparse
import glob
import json
import re
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import score  # noqa: E402  (hit(), nums())

F_TOK = re.compile(r"\{\{\s*fu?\s*:\s*([^}\s]+)\s*\}\}")
KT_TOK = re.compile(r"\{\{\s*key_table")

# Hər sual üçün eyni qalan ümumi rubrika (ikili bəndlər; qiymətləndirici hesabatın hansı sistemdən gəldiyini bilmir)
RUBRIC = [
    ("answers_question", "Xülasə sualın özünə birbaşa cavab verir (rəqəm, qərar və ya 'tapılmadı' + ən yaxın göstərici), ümumi mətnlə yayınmır."),
    ("decision_link", "brief.json-da qərar varsa, xülasə həmin qərara aydın tövsiyə və ya şərtli cavab verir. brief.json yoxdursa PASS."),
    ("no_unsupported_claims", "Təhlil və xülasədə rəqəmsiz faktiki iddialar ('ən böyük', 'ən sürətli', səbəb-nəticə) tapıntılara və ya sitatlara söykənir; dəstəksiz iddia yoxdur."),
    ("found_is_honest", "Əhatədə 'found' yazılan hər bölmə hesabatda konkret, mənbəli məzmunla təmsil olunur (boş və ya ümumi cümlə deyil)."),
    ("gaps_actionable", "Tapılmayan və qismən bölmələr üçün oxucu növbəti addımı bilir: harada axtarılıb, hansı ilkin araşdırma və ya mənbə lazımdır."),
    ("definitions_consistent", "Müqayisə olunan rəqəmlər eyni tərif, dövr, valyuta və vahiddədir və ya fərq açıq yazılıb (məs. real və nominal, mln və mlrd)."),
    ("no_internal_contradiction", "Xülasə, cədvəllər və təhlil bir-biri ilə ziddiyyət təşkil etmir."),
    ("critique_addressed", "Ciddi (high) etirazlar ya nəticəni dəyişib, ya da konkret sübutla rədd edilib; rədd səbəbi inandırıcıdır."),
]


def _load(p):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def pick_report(d):
    """Ən çox tapıntısı olan hesabatın kökü (stem) və tapıntıları."""
    best = (None, [])
    for p in glob.glob(str(d / "reports" / "*.findings.json")):
        data = _load(p)
        fl = data if isinstance(data, list) else (data or {}).get("findings", []) if isinstance(data, dict) else []
        fl = [f for f in fl if isinstance(f, dict)]
        if len(fl) > len(best[1]):
            best = (p[:-len(".findings.json")], fl)
    return best


def _text(stem, ext):
    try:
        return Path(stem + ext).read_text(encoding="utf-8")
    except OSError:
        return ""


def _year(period):
    ys = re.findall(r"(?<!\d)(19\d\d|20\d\d)(?!\d)", str(period or ""))
    return max(int(y) for y in ys) if ys else None


def _fold(s):
    """Hərf registri: "İcarə".lower() = "i̇carə" (U+0307 ilə) olur, açar söz tapılmırdı."""
    return s.replace("İ", "i").lower().replace("\u0307", "")


def checklist_auto(items, text):
    low = _fold(text)
    out = []
    for it in items:
        if it.get("mode", "auto") != "auto":
            continue
        groups = it.get("all") or [it.get("any", [])]   # "all": hər qrupdan ən azı bir söz
        ok = all(any(_fold(k) in low for k in g) for g in groups if g)
        out.append({"id": it["id"], "text": it["text"], "pass": bool(ok)})
    return out


def metrics(q, d, today=None):
    today = today or date.today()
    stem, findings = pick_report(d)
    res = {"qid": q["id"], "report": Path(stem).name if stem else None}
    if not stem:
        res["error"] = "findings.json tapılmadı"
        return res, "", ""
    md, src = _text(stem, ".md"), _text(stem, ".src.md")

    # 1. qızıl rəqəmlər
    gold = [{"name": f["name"], "hit": bool(score.hit(f, findings))} for f in q.get("facts", [])]
    res["gold"] = {"found": sum(g["hit"] for g in gold), "total": len(gold), "items": gold}

    # 2. ekspert yoxlama siyahısı (avtomatik hissə)
    ca = checklist_auto(q.get("checklist", []), md)
    res["checklist_auto"] = {"pass": sum(c["pass"] for c in ca), "total": len(ca), "items": ca}
    res["checklist_llm_total"] = sum(1 for it in q.get("checklist", []) if it.get("mode") == "llm")

    # 3. əhatə
    cov = _load(stem + ".coverage.json")
    cnt = {"found": 0, "partial": 0, "not_found": 0}
    covs = cov if isinstance(cov, list) else [cov] if isinstance(cov, dict) else []
    for c in covs:
        for v in (c.get("items") or {}).values() if isinstance(c, dict) else []:
            s = v.get("status") if isinstance(v, dict) else None
            if s in cnt:
                cnt[s] += 1
    tot = sum(cnt.values())
    res["coverage"] = dict(cnt, total=tot, found_share=round(cnt["found"] / tot, 3) if tot else None)

    # 4. əsas rəqəmlər
    facts = [f for f in findings if f.get("type", "fact") == "fact"]
    key = [f for f in facts if f.get("key") is True]

    def share(xs, pred):
        return round(sum(1 for x in xs if pred(x)) / len(xs), 3) if xs else None

    def tier(f):
        t = f.get("source_tier")
        return t if isinstance(t, int) and not isinstance(t, bool) else 9

    def stale(f):
        y = _year(f.get("period"))
        return y is not None and today.year - y > 2

    res["key"] = {
        "n": len(key), "facts": len(facts), "estimates": len(findings) - len(facts),
        "tier12_share": share(key, lambda f: tier(f) <= 2),
        "corroborated_share": share(key, lambda f: isinstance(f.get("corroboration"), list) and len(f["corroboration"]) > 0),
        "stale_share": share(key, stale),
        "all_facts_tier12_share": share(facts, lambda f: tier(f) <= 2),
    }

    # 5. hesabata düşməyən tapıntılar
    if src:
        used = set(F_TOK.findall(src))
        kt = bool(KT_TOK.search(src))
        dropped = [f for f in findings if f.get("id") not in used and not (kt and f.get("key") is True)]
        mode = "token"
    else:
        dropped = [f for f in findings if str(f.get("value", "")).strip() and str(f.get("value")) not in md]
        mode = "text"
    res["dropped"] = {"n": len(dropped), "of": len(findings), "mode": mode,
                      "share": round(len(dropped) / len(findings), 3) if findings else None,
                      "key_dropped": sum(1 for f in dropped if f.get("key") is True)}

    # 6. tənqid
    cr = _load(stem + ".critique.json") or {}
    objs = [o for o in cr.get("objections", []) if isinstance(o, dict)] if isinstance(cr, dict) else []
    high = [o for o in objs if o.get("severity") == "high"]
    res["critique"] = {"author": cr.get("author") if isinstance(cr, dict) else None, "objections": len(objs),
                       "high": len(high), "high_rejected": sum(1 for o in high if o.get("response") == "rejected"),
                       "accepted": sum(1 for o in objs if o.get("response") in ("accepted", "partially"))}

    # 7. skriptin hökmü
    qm = _text(stem, ".quality.md")
    res["verify"] = qm.splitlines()[0].strip() if qm.strip() else "quality.md yoxdur"
    res["brief"] = Path(stem + ".brief.json").exists()
    pv = d / "logs" / "plugin_version.txt"
    res["plugin_version"] = " ".join(pv.read_text().split()) if pv.exists() else None
    return res, md, stem


def grader_prompt(q, md, stem):
    """Kor qiymətləndirici üçün mətn: sistemin adı və yoxlama nəticələri verilmir, yalnız sual, hesabat və artefaktlar."""
    llm_items = [(it["id"], it["text"]) for it in q.get("checklist", []) if it.get("mode") == "llm"]
    brief = _text(stem, ".brief.json") if stem else ""
    cov = _text(stem, ".coverage.json") if stem else ""
    crit = _text(stem, ".critique.json") if stem else ""
    lines = [
        "Sən araşdırma hesabatlarını qiymətləndirən sərt ekspertsən. Hesabatın kim və ya hansı alətlə yazıldığı sənə məlum deyil və önəmli deyil.",
        "Hər bənd üçün yalnız hesabata və verilən fayllara əsasən PASS və ya FAIL ver. Şübhədə FAIL. Bənd üçün bir cümlə səbəb yaz.",
        "Cavabı yalnız JSON kimi qaytar: {\"items\": [{\"id\": \"...\", \"verdict\": \"PASS|FAIL\", \"reason\": \"...\"}]}",
        "", "## Sual", q["question"], "", "## Bəndlər",
    ]
    for i, t in RUBRIC + llm_items:
        lines.append("- `%s`: %s" % (i, t))
    lines += ["", "## Hesabat", md or "(hesabat yoxdur)"]
    for name, body in (("brief.json", brief), ("coverage.json", cov), ("critique.json", crit)):
        if body:
            lines += ["", "## " + name, "```json", body.strip(), "```"]
    return "\n".join(lines) + "\n"


def summary(r):
    if "error" in r:
        return "%s: %s" % (r["qid"], r["error"])
    k, c, dr, cr = r["key"], r["coverage"], r["dropped"], r["critique"]

    def pct(x):
        return "—" if x is None else "%d%%" % round(100 * x)
    return "\n".join([
        "%s (%s)" % (r["qid"], r["report"]),
        "  qızıl rəqəmlər      %d/%d" % (r["gold"]["found"], r["gold"]["total"]),
        "  ekspert siyahısı    avtomatik %d/%d, LLM bəndləri %d (ayrıca qiymətləndirilir)" % (
            r["checklist_auto"]["pass"], r["checklist_auto"]["total"], r["checklist_llm_total"]),
        "  əhatə               %d tapıldı, %d qismən, %d tapılmadı (found %s)" % (
            c["found"], c["partial"], c["not_found"], pct(c["found_share"])),
        "  əsas rəqəmlər       %d; 1-2 səviyyə %s, ikinci mənbə %s, köhnə %s" % (
            k["n"], pct(k["tier12_share"]), pct(k["corroborated_share"]), pct(k["stale_share"])),
        "  hesabata düşməyən   %d/%d tapıntı (%s), o cümlədən əsas %d" % (dr["n"], dr["of"], pct(dr["share"]), dr["key_dropped"]),
        "  tənqid              %d etiraz, %d high, %d high rədd edilib, müəllif %s" % (
            cr["objections"], cr["high"], cr["high_rejected"], cr["author"]),
        "  yoxlama             %s" % r["verify"],
    ])


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("qid")
    ap.add_argument("session")
    ap.add_argument("--json")
    ap.add_argument("--grader-prompt")
    ap.add_argument("--gold", default=str(HERE / "gold.json"))
    ap.add_argument("--today")
    a = ap.parse_args(argv)
    qs = json.load(open(a.gold, encoding="utf-8"))["questions"]
    q = next((x for x in qs if x["id"] == a.qid), None)
    if not q:
        print("sual tapılmadı: %s" % a.qid)
        return 2
    today = date.fromisoformat(a.today) if a.today else None
    r, md, stem = metrics(q, Path(a.session), today)
    print(summary(r))
    if a.json:
        Path(a.json).write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
    if a.grader_prompt:
        Path(a.grader_prompt).write_text(grader_prompt(q, md, stem), encoding="utf-8")
    return 0 if "error" not in r else 1


if __name__ == "__main__":
    sys.exit(main())
