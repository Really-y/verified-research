#!/usr/bin/env python3
"""Sualın yorumları: bir sualın neçə cür başa düşülə biləcəyi, hansılarının araşdırıldığı və cavabın dəyişib-dəyişmədiyi.

İstifadə:
  python3 scripts/readings.py reports/<ad>.readings.json          qərar vəziyyəti və hər yorum üçün araşdırmaçı tapşırığı
  python3 scripts/readings.py reports/<ad>.readings.json --json   eyni plan JSON kimi

Rəqəm yoxlaması yanlış yorumu tuta bilmir: hesabatdakı hər rəqəm təsdiqlənib yenə başqa suala cavab verə bilər.
Ona görə yorumları əsas agent yox, question-interpreter subagenti yazır (hook imzalayır), əsas agent isə hər yoruma
qərar verir: `primary` (bir), `also` (ən çox iki), `dropped` (səbəbi ilə). Araşdırılmayan yorum hesabatda görünür.

Fayl (yorumçunun hissəsi: author, question, single_reason, readings[].id/reading/axis/likelihood/changes_answer/terms, premises[].id/text):
  readings[]: + decision, reason, why, queries [{"q", "lang", "kind"}], findings, answer, answer_id, status, note, searched_refs
  premises[]: + verdict (holds / false / unverified), findings, note
  effect: {"answer_changes": true|false, "explanation": "..."}   (2 və daha çox yorum araşdırılanda)

Bu modul həm CLI, həm verify_report.py-nin yoxlamasıdır (check, table). Çıxış kodu: 0 plan hazırdır, 1 qərar çatışmır, 2 fayl xətası.
"""
import argparse
import json
import re
import sys
from pathlib import Path

HEADINGS = ["Sualın yorumları", "How the question was read", "Как понят вопрос", "Sorunun yorumları"]
MARK = "readings"
TOKEN = re.compile(r"\{\{\s*readings(?:\s*:\s*(\w+))?\s*\}\}")
AXES = ("base", "definition", "place", "period", "population", "unit", "purpose", "premise")
LIKELIHOODS = ("likely", "possible", "far_fetched")
EFFECTS = ("large", "small")
STATUSES = ("answered", "partial", "not_found")
QUERY_KINDS = ("original", "term", "local", "official", "opposite")
VERDICTS = ("holds", "false", "unverified")
MAX_RESEARCHED = 3      # ədəbiyyat: bütün cavabların üstünlüyü yalnız 3 yoruma qədər yekdil idi (CAmbigNQ)
MIN_QUERIES = 2
# atılma səbəbləri; hansının oxucuya "araşdırılmayıb" kimi göstəriləcəyi ayrıca
REASONS = {
    "same_answer": "cavab eynidir (mənbə ilə göstərilib)",
    "no_source": "axtarıldı, bu yorum üzrə mənbə yoxdur",
    "needs_user": "yalnız istifadəçi bilir",
    "over_limit": "3 yorum artıq araşdırılıb",
    "out_of_scope": "istifadəçinin yazdığı çərçivəni dəyişir",
    "low_value": "ehtimalı azdır, araşdırılmadı",
    "far_fetched": "uzaq yorum",
}
HIDDEN_REASONS = ("same_answer", "far_fetched", "out_of_scope")

L = {
    "az": {"head": ("Yorum", "Bu yorumla cavab", "Status"), "primary": "əsas", "answered": "cavablandı",
           "partial": "qismən", "not_found": "tapılmadı", "changes": "Cavab yorumdan asılıdır",
           "same": "Cavab yorumdan asılı deyil", "rest": "Araşdırılmayan yorumlar", "false": "Sualdakı fərziyyə doğru deyil",
           "unverified": "Sualdakı fərziyyə təsdiqlənmədi",
           "why": {"no_source": "mənbə tapılmadı", "needs_user": "yalnız siz bilirsiniz", "over_limit": "araşdırılmadı",
                   "low_value": "ehtimalı az, araşdırılmadı"}},
    "en": {"head": ("Reading", "Answer under this reading", "Status"), "primary": "main", "answered": "answered",
           "partial": "partly", "not_found": "not found", "changes": "The answer depends on the reading",
           "same": "The answer does not depend on the reading", "rest": "Readings not researched",
           "false": "The question assumes something that is not true", "unverified": "The question assumes something that could not be confirmed",
           "why": {"no_source": "no source found", "needs_user": "only you can say", "over_limit": "not researched",
                   "low_value": "less likely, not researched"}},
    "ru": {"head": ("Как понят вопрос", "Ответ при таком понимании", "Статус"), "primary": "основное", "answered": "есть ответ",
           "partial": "частично", "not_found": "не найдено", "changes": "Ответ зависит от понимания вопроса",
           "same": "Ответ не зависит от понимания вопроса", "rest": "Не исследованные понимания",
           "false": "Вопрос исходит из неверной предпосылки", "unverified": "Предпосылку вопроса подтвердить не удалось",
           "why": {"no_source": "источник не найден", "needs_user": "знаете только вы", "over_limit": "не исследовалось",
                   "low_value": "менее вероятно, не исследовалось"}},
    "tr": {"head": ("Yorum", "Bu yorumla cevap", "Durum"), "primary": "ana", "answered": "cevaplandı",
           "partial": "kısmen", "not_found": "bulunamadı", "changes": "Cevap yoruma bağlı",
           "same": "Cevap yoruma bağlı değil", "rest": "Araştırılmayan yorumlar",
           "false": "Sorudaki varsayım doğru değil", "unverified": "Sorudaki varsayım doğrulanamadı",
           "why": {"no_source": "kaynak bulunamadı", "needs_user": "yalnızca siz bilirsiniz", "over_limit": "araştırılmadı",
                   "low_value": "olasılığı düşük, araştırılmadı"}},
}


def s(x):
    return re.sub(r"\s+", " ", x).strip() if isinstance(x, str) else ("" if x is None or isinstance(x, (dict, list)) else str(x))


def dicts(x):
    return [i for i in x if isinstance(i, dict)] if isinstance(x, list) else []


def ids(x):
    return [s(i) for i in x if s(i)] if isinstance(x, list) else []


def read(stem):
    """reports/<ad>.readings.json -> dict və ya None (fayl yoxdur və ya pozuqdur)."""
    try:
        d = json.loads(Path(str(stem) + ".readings.json").read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else None
    except (OSError, ValueError):
        return None


def payload(path):
    """Yorumçunun imzalanan hissəsi. Əsas agentin əlavə etdiyi sahələr və `"added_by": "main"` yorumları daxil deyil:
    əlavə etmək olar, yorumu silmək, mətnini və ya ehtimalını dəyişmək olmaz."""
    try:
        d = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return b""
    if not isinstance(d, dict):
        return b""
    pick = lambda o, ks: {k: o.get(k) for k in ks}
    return json.dumps({
        "author": d.get("author"), "question": d.get("question"), "single_reason": d.get("single_reason"),
        "readings": [pick(r, ("id", "reading", "axis", "likelihood", "changes_answer"))
                     for r in dicts(d.get("readings")) if r.get("added_by") != "main"],
        "premises": [pick(p, ("id", "text")) for p in dicts(d.get("premises")) if p.get("added_by") != "main"],
    }, ensure_ascii=False, sort_keys=True).encode("utf-8")


def researched(doc):
    return [r for r in dicts((doc or {}).get("readings")) if r.get("decision") in ("primary", "also")]


def needs_section(doc):
    """Birmənalı sualda (bir yorum, yanlış fərziyyə yoxdur) hesabata bölmə lazım deyil."""
    if not isinstance(doc, dict):
        return False
    return len(dicts(doc.get("readings"))) > 1 or any(p.get("verdict") in ("false", "unverified") for p in dicts(doc.get("premises")))


# ---------- hesabat cədvəli ----------

def fill(text, by_id, unit_fmt):
    """{{f:id}} / {{fu:id}} -> tapıntının dəyəri. Cavabdakı rəqəm yalnız belə yazıla bilər."""
    def sub(m):
        f = by_id.get(m.group(2))
        if f is None:
            return m.group(0)
        v = s(f.get("value"))
        v += unit_fmt(s(f.get("unit"))) if m.group(1) == "fu" else ""
        return v + (" (TƏXMİN)" if f.get("type") == "estimate" else "")
    return re.sub(r"\{\{\s*(fu|f)\s*:\s*([\w.-]+)\s*\}\}", sub, s(text))


def table(doc, findings, lang="az"):
    t = L.get(lang, L["en"])
    by_id = {str(f.get("id")): f for f in dicts(findings) if f.get("id") not in (None, "")}
    unit = lambda u: "" if not u else ("%" if u == "%" else " " + u)
    cell = lambda x: fill(x, by_id, unit).replace("|", "/")
    out = []
    for p in dicts((doc or {}).get("premises")):
        if p.get("verdict") in ("false", "unverified"):
            out.append("**%s:** %s%s" % (t[p["verdict"]], cell(p.get("text")), (" — " + cell(p.get("note"))) if s(p.get("note")) else ""))
    rs = sorted(researched(doc), key=lambda r: r.get("decision") != "primary")
    if len(dicts((doc or {}).get("readings"))) > 1 and rs:
        if out:
            out.append("")
        out += ["| %s |" % " | ".join(t["head"]), "|---|---|---|"]
        for r in rs:
            tag = " (%s)" % t["primary"] if r.get("decision") == "primary" else ""
            st = s(r.get("status"))
            out.append("| **%s**%s %s | %s | %s |" % (cell(r.get("id")), tag, cell(r.get("reading")),
                                                      cell(r.get("answer")) or cell(r.get("note")) or "—", t.get(st, st or "—")))
        eff = doc.get("effect") if isinstance(doc.get("effect"), dict) else {}
        if len(rs) > 1 and isinstance(eff.get("answer_changes"), bool):
            out += ["", "**%s.** %s" % (t["changes" if eff["answer_changes"] else "same"], cell(eff.get("explanation")))]
    rest = [r for r in dicts((doc or {}).get("readings")) if r.get("decision") == "dropped" and r.get("reason") not in HIDDEN_REASONS]
    if rest:
        out += ["", "%s:" % t["rest"]] + ["- %s (%s)" % (cell(r.get("reading")), t["why"].get(r.get("reason"), s(r.get("reason")))) for r in rest]
    return "\n".join(out).strip()


# ---------- yoxlama ----------

def check(R, stem, findings, md, src, report_path, V):
    """Token rejimində məcburidir. V: verify_report modulu (köməkçi funksiyalar oradandır)."""
    p = Path(str(stem) + ".readings.json")
    doc = read(stem)
    if not p.exists():
        R.bad("YORUM FAYLI YOXDUR: %s. Axtarışdan əvvəl verified-research:question-interpreter subagentini çağır: "
              "sualın hansı mənalarda başa düşülə biləcəyini o yazır" % p.name)
        return None
    if doc is None:
        R.bad("YORUM FAYLI OXUNMUR: %s (obyekt JSON olmalıdır)" % p.name)
        return None
    n0 = len(R.problems)
    if not V.readings_receipt_ok(p):
        R.bad("YORUMLAR İMZASIZDIR: %s question-interpreter subagenti tərəfindən yazılmayıb və ya sonra yorumun mətni, ehtimalı, "
              "təsiri və ya fərziyyə dəyişdirilib/silinib. Sən yalnız qərar və nəticə sahələrini doldura və "
              "\"added_by\": \"main\" ilə yeni yorum əlavə edə bilərsən" % p.name)
    rs = dicts(doc.get("readings"))
    if not s(doc.get("question")):
        R.bad("YORUM SUALI YOXDUR: readings.json-da \"question\" yaz")
    if not rs:
        R.bad("YORUM YOXDUR: readings.json-da ən azı bir yorum olmalıdır")
        return None
    by_id = {str(f.get("id")): f for f in dicts(findings) if f.get("id") not in (None, "")}
    single = len(rs) == 1
    if single and len(s(doc.get("single_reason")).split()) < 4:
        R.bad("TƏK YORUM ƏSASLANDIRILMAYIB: bir yorum varsa, single_reason ilə sualın niyə birmənalı olduğunu yaz (ən azı 4 söz)")

    def bad_refs(label, o):
        for fid in ids(o.get("findings")):
            if fid not in by_id:
                R.bad("YORUM TAPINTISI TAPILMADI: %s, findings \"%s\" findings.json-da yoxdur" % (label, fid))

    def bad_digits(label, field, text):
        """Cədvəl hesabata yoxlanmadan köçür: rəqəm yalnız {{f:id}} ilə gələ bilər."""
        raw = re.sub(r"\{\{\s*fu?\s*:\s*[\w.-]+\s*\}\}", " ", s(text))
        for m in re.finditer(r"\{\{\s*fu?\s*:\s*([\w.-]+)\s*\}\}", s(text)):
            if m.group(1) not in by_id:
                R.bad("YORUM TOKENİNİN TAPINTISI YOXDUR: %s, %s-də {{f:%s}}" % (label, field, m.group(1)))
        d = [x for x in V.stray_field_digits(raw) if not V.field_digit_ok(x, raw, {})]
        if d:
            R.bad("YORUM MƏTNİNDƏ MƏNBƏSİZ RƏQƏM: %s, %s (%s). Rəqəmi {{f:<id>}} ilə tapıntıdan götür" % (label, field, ", ".join(d)))

    seen_ids, seen_txt = set(), {}
    for i, r in enumerate(rs, 1):
        rid = s(r.get("id"))
        lab = rid or "#%d" % i
        if not rid or rid in seen_ids:
            R.bad("YORUM ID-Sİ YOXDUR VƏ YA TƏKRARLANIR: %s" % lab)
        seen_ids.add(rid)
        txt = V.norm_text(s(r.get("reading")))
        if len(txt.split()) < 4:
            R.bad("YORUM MƏTNİ QISADIR: %s (nə, harada, nə vaxt, hansı təriflə: bir cümlə)" % lab)
        elif txt in seen_txt:
            R.bad("YORUM TƏKRARLANIR: %s və %s eyni mətndir" % (seen_txt[txt], lab))
        seen_txt.setdefault(txt, lab)
        for k, allowed in (("axis", AXES), ("likelihood", LIKELIHOODS), ("changes_answer", EFFECTS), ("decision", ("primary", "also", "dropped"))):
            if r.get(k) not in allowed:
                R.bad("YORUM SAHƏSİ YANLIŞDIR: %s, %s = %s (%s olmalıdır)" % (lab, k, json.dumps(r.get(k), ensure_ascii=False), " / ".join(allowed)))
        bad_digits(lab, "reading", r.get("reading"))
    chosen = researched(doc)
    prim = [r for r in chosen if r.get("decision") == "primary"]
    if len(prim) != 1:
        R.bad("ƏSAS YORUM BİR OLMALIDIR: decision \"primary\" olan yorum sayı %d" % len(prim))
    if len(chosen) > MAX_RESEARCHED:
        R.bad("YORUM ÇOXDUR: ən çox %d yorum araşdırılır (indiki: %d); qalanını \"dropped\", reason \"over_limit\" et və ya "
              "istifadəçidən soruş" % (MAX_RESEARCHED, len(chosen)))

    for r in rs:
        lab, reason = s(r.get("id")) or "?", r.get("reason")
        if r.get("decision") != "dropped":
            continue
        if reason not in REASONS:
            R.bad("YORUMUN ATILMA SƏBƏBİ YOXDUR: %s (reason: %s)" % (lab, " / ".join(REASONS)))
            continue
        if len(s(r.get("why")).split()) < 4:
            R.bad("YORUMUN ATILMASI İZAHSIZDIR: %s (why: ən azı 4 söz)" % lab)
        if reason == "over_limit" and len(chosen) < MAX_RESEARCHED:
            R.bad("YORUM LİMİTİ DOLMAYIB: %s \"over_limit\" ilə atılıb, amma cəmi %d yorum araşdırılıb" % (lab, len(chosen)))
        if reason == "no_source":
            V.check_search_refs(R, "yorum %s" % lab, r, report_path)
        if reason == "same_answer":
            if not ids(r.get("findings")):
                R.bad("YORUM EYNİ CAVAB SÜBUTSUZDUR: %s \"same_answer\" ilə atılıb; bunu göstərən tapıntını findings-ə yaz" % lab)
            bad_refs(lab, r)
        if r.get("likelihood") == "likely" and r.get("changes_answer") == "large" and reason in ("low_value", "far_fetched", "out_of_scope"):
            R.bad("VACİB YORUM ATILIB: %s ehtimalı yüksəkdir və cavabı ciddi dəyişir; araşdır, istifadəçidən soruş (needs_user) və ya "
                  "axtarıb tapmadığını göstər (no_source). \"%s\" kifayət deyil" % (lab, reason))
        if reason == "far_fetched" and r.get("likelihood") == "possible" and r.get("changes_answer") == "large":
            R.bad("YORUM GİZLƏDİLİR: %s yorumçunun hökmü ilə mümkündür və cavabı dəyişir; \"far_fetched\" oxucuya göstərilmir, "
                  "\"low_value\" yaz" % lab)

    qseen = {}
    for r in chosen if not single else []:
        lab = s(r.get("id")) or "?"
        qs = [q for q in dicts(r.get("queries")) if s(q.get("q"))]
        uniq = {V.norm_text(s(q.get("q"))) for q in qs}
        if len(uniq) < MIN_QUERIES or len({q.get("kind") for q in qs}) < 2:
            R.bad("YORUM SORĞUSU AZDIR: %s üçün ən azı %d fərqli sorğu və 2 fərqli növ lazımdır (kind: %s). "
                  "Eyni sorğunun başqa sözlərlə təkrarı yeni mənbə vermir" % (lab, MIN_QUERIES, " / ".join(QUERY_KINDS)))
        for q in qs:
            if q.get("kind") not in QUERY_KINDS:
                R.bad("YORUM SORĞUSUNUN NÖVÜ YANLIŞDIR: %s, \"%s\" (kind: %s)" % (lab, s(q.get("q"))[:60], " / ".join(QUERY_KINDS)))
        own = {u for u in uniq if qseen.setdefault(u, lab) == lab}
        if uniq and not own:
            R.bad("YORUM AYRICA AXTARILMAYIB: %s-in bütün sorğuları başqa yorumun sorğuları ilə eynidir" % lab)
        st = r.get("status")
        if st not in STATUSES:
            R.bad("YORUM STATUSU YANLIŞDIR: %s (answered / partial / not_found)" % lab)
        bad_refs(lab, r)
        if st in ("answered", "partial"):
            if not ids(r.get("findings")):
                R.bad("YORUM TAPINTISI YOXDUR: %s (%s)" % (lab, st))
            if len(s(r.get("answer")).split()) < 2:
                R.bad("YORUM CAVABI YOXDUR: %s (answer: ən azı 2 söz)" % lab)
        if st in ("partial", "not_found") and len(s(r.get("note")).split()) < 3:
            R.bad("YORUM QEYDİ YOXDUR: %s (note: nə çatışmır)" % lab)
        if st == "not_found":
            V.check_search_refs(R, "yorum %s" % lab, r, report_path)
        aid = s(r.get("answer_id"))
        if aid and aid not in ids(r.get("findings")):
            R.bad("YORUM CAVABI ÖZ TAPINTISI DEYİL: %s, answer_id \"%s\" bu yorumun findings siyahısında yoxdur" % (lab, aid))
        for k in ("answer", "note"):
            bad_digits(lab, k, r.get(k))
    # Hər cavablanmış yorumun öz sübutu olmalıdır, yoxsa eyni araşdırma iki ad altında göstərilir
    ans = [r for r in chosen if r.get("status") == "answered" and ids(r.get("findings"))]
    for r in ans if not single else []:
        others = {x for o in ans if o is not r for x in ids(o.get("findings"))}
        if len(ans) > 1 and not set(ids(r.get("findings"))) - others:
            R.bad("YORUM MÜSTƏQİL ARAŞDIRILMAYIB: %s-in öz tapıntısı yoxdur, hamısı başqa yorumundur. Cavab həqiqətən eynidirsə, "
                  "yorumu \"dropped\", reason \"same_answer\" et" % s(r.get("id")))

    if not single and len(chosen) > 1:
        eff = doc.get("effect") if isinstance(doc.get("effect"), dict) else {}
        flag, expl = eff.get("answer_changes"), s(eff.get("explanation"))
        if not isinstance(flag, bool) or len(expl.split()) < 5:
            R.bad("YORUMLARIN TƏSİRİ YAZILMAYIB: effect.answer_changes (true/false) və effect.explanation (ən azı 5 söz): "
                  "cavab yoruma görə dəyişirmi və necə")
        bad_digits("effect", "explanation", expl)
        items, mixed, _ = V._angle_answer_items([{"id": r.get("id"), "answer_id": r.get("answer_id")} for r in chosen], findings)
        vals = [it["value"] for it in (items or [])] if not mixed else []
        if len(vals) > 1 and flag is False and max(abs(v) for v in vals) > 0:
            gap = (max(vals) - min(vals)) / max(abs(v) for v in vals)
            if gap > 0.10:
                R.bad("YORUM TƏSİRİ RƏQƏMLƏ ZİDDİYYƏTDƏDİR: answer_changes false yazılıb, amma yorumların cavabları %.0f%% fərqlənir" % (gap * 100))

    for i, pr in enumerate(dicts(doc.get("premises")), 1):
        lab = s(pr.get("id")) or "P%d" % i
        v = pr.get("verdict")
        if v not in VERDICTS:
            R.bad("FƏRZİYYƏ YOXLANMAYIB: %s \"%s\" (verdict: holds / false / unverified)" % (lab, s(pr.get("text"))[:80]))
            continue
        if v != "unverified" and not ids(pr.get("findings")):
            R.bad("FƏRZİYYƏ HÖKMÜ SÜBUTSUZDUR: %s \"%s\" deyilir, amma tapıntı yoxdur. Yaddaşdan hökm vermə: tapıntı göstər və ya unverified yaz" % (lab, v))
        if v == "unverified":
            V.check_search_refs(R, "fərziyyə %s" % lab, pr, report_path)
        if v in ("false", "unverified") and len(s(pr.get("note")).split()) < 3:
            R.bad("FƏRZİYYƏ QEYDİ YOXDUR: %s (note: mənbə nə göstərir)" % lab)
        bad_refs(lab, pr)
        for k in ("text", "note"):
            bad_digits(lab, k, pr.get(k))

    if needs_section(doc):
        m = re.search(r"(?m)^\s*\{\{\s*readings(?:\s*:\s*\w+)?\s*\}\}\s*$", src)
        if not m:
            R.bad("YORUM TOKENİ YOXDUR: src.md-də xülasədən sonra ayrıca sətirdə {{readings}} yaz (cədvəl readings.json-dan yaranır)")
        else:
            k = V.KT_TOKEN.search(src)
            if k and k.start() < m.start():
                R.bad("YORUM BÖLMƏSİ GECDİR: {{readings}} əsas rəqəmlərdən ƏVVƏL olmalıdır; oxucu hansı suala cavab aldığını rəqəmdən əvvəl bilməlidir")
        if not re.search("(?m)" + V.heading_re(HEADINGS, MARK), md):
            R.bad("YORUM BÖLMƏSİ YOXDUR: başlıq bunlardan biri olmalıdır: %s" % ", ".join("## " + h for h in HEADINGS))
    info = {"n": len(rs), "researched": len(chosen), "single": single,
            "changes": (doc.get("effect") or {}).get("answer_changes") if isinstance(doc.get("effect"), dict) else None,
            "false_premises": [s(x.get("text")) for x in dicts(doc.get("premises")) if x.get("verdict") == "false"],
            "open": ["%s: %s (%s)" % (s(r.get("id")), s(r.get("reading")), REASONS.get(r.get("reason"), r.get("reason")))
                     for r in rs if r.get("decision") == "dropped" and r.get("likelihood") != "far_fetched" and r.get("reason") not in ("same_answer",)]}
    if len(R.problems) == n0:
        R.ok("yorumlar: %d yorum, %d araşdırılıb" % (len(rs), len(chosen)))
    return info


# ---------- CLI: orkestrator üçün plan ----------

def plan(doc):
    rs = dicts(doc.get("readings"))
    chosen = researched(doc)
    undecided = [r for r in rs if r.get("decision") not in ("primary", "also", "dropped")]
    need = [r for r in rs if r.get("likelihood") == "likely" and r.get("changes_answer") == "large"]
    briefs = []
    for r in chosen:
        others = [o for o in rs if o is not r and o.get("decision") in ("primary", "also")]
        briefs.append({
            "id": s(r.get("id")), "decision": r.get("decision"), "reading": s(r.get("reading")), "terms": ids(r.get("terms")),
            "queries": [q for q in dicts(r.get("queries")) if s(q.get("q"))],
            "not_yours": ["%s: %s" % (s(o.get("id")), s(o.get("reading"))) for o in others],
            "file": "research-data/findings/%s.json" % (s(r.get("id")) or "R")})
    return {"question": s(doc.get("question")), "undecided": [s(r.get("id")) for r in undecided],
            "must_research_or_explain": [s(r.get("id")) for r in need if r.get("decision") not in ("primary", "also")],
            "unchecked_premises": [s(x.get("id")) for x in dicts(doc.get("premises")) if x.get("verdict") not in VERDICTS],
            "primary": [s(r.get("id")) for r in chosen if r.get("decision") == "primary"], "briefs": briefs}


def main(argv=None):
    ap = argparse.ArgumentParser(description="Yorumların qərar vəziyyəti və hər yorum üçün araşdırmaçı tapşırığı.")
    ap.add_argument("file", help="reports/<ad>.readings.json")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    f = a.file[:-len(".readings.json")] if a.file.endswith(".readings.json") else a.file
    doc = read(f)
    if doc is None:
        print("XƏTA: %s.readings.json oxunmadı" % f, file=sys.stderr)
        return 2
    pl = plan(doc)
    ready = not pl["undecided"] and len(pl["primary"]) == 1 and len(pl["briefs"]) <= MAX_RESEARCHED
    if a.json:
        print(json.dumps(pl, ensure_ascii=False, indent=2))
        return 0 if ready else 1
    print("Sual: %s" % pl["question"])
    for r in dicts(doc.get("readings")):
        print("  %s [%s, cavaba təsiri %s] %s -> %s" % (s(r.get("id")), s(r.get("likelihood")), s(r.get("changes_answer")), s(r.get("reading")),
                                                       s(r.get("decision")) or "QƏRAR YOXDUR"))
    if pl["must_research_or_explain"]:
        print("Araşdır və ya sübutla izah et (ehtimalı yüksək, cavabı dəyişir): %s" % ", ".join(pl["must_research_or_explain"]))
    for x in dicts(doc.get("premises")):
        print("  %s fərziyyə: %s -> %s" % (s(x.get("id")), s(x.get("text")), s(x.get("verdict")) or "YOXLANMAYIB"))
    if not ready:
        print("PLAN HAZIR DEYİL: qərarsız yorum: %s; primary sayı: %d; araşdırılan: %d (ən çox %d)"
              % (", ".join(pl["undecided"]) or "yoxdur", len(pl["primary"]), len(pl["briefs"]), MAX_RESEARCHED))
        return 1
    if len(dicts(doc.get("readings"))) == 1:
        print("Tək yorum: adi axınla davam et, ayrıca yorum araşdırmaçısı lazım deyil.")
        return 0
    for b in pl["briefs"]:
        print("\n--- researcher tapşırığı: %s (%s)" % (b["id"], b["decision"]))
        print("Yorum: %s — %s" % (b["id"], b["reading"]))
        if b["terms"]:
            print("Terminlər: %s" % "; ".join(b["terms"]))
        for q in b["queries"]:
            print("Sorğu [%s, %s]: %s" % (s(q.get("lang")) or "?", s(q.get("kind")) or "?", s(q.get("q"))))
        if not b["queries"]:
            print("Sorğu: hələ yazılmayıb (2–3 fərqli növ: %s)" % ", ".join(QUERY_KINDS))
        for o in b["not_yours"]:
            print("Sənin deyil (başqa araşdırmaçıdadır): %s" % o)
        print("Tapıntı faylı: %s" % b["file"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
