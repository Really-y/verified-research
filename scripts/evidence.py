#!/usr/bin/env python3
"""Sübut dəftəri: fakt tapılan anda mənbədə yoxlanır, hesabatda isə linki avtomatik yazılır. Heç nə silinmir, yalnız işarələnir.

  evidence.py verify research/<ad>/ev/<bölmə>.json     # araşdıran yazdığı siyahını yoxlayır, id verir, problemləri göstərir
  evidence.py table  research/<ad>                     # bütün sübutlar, hərəsi bir sətir
  evidence.py render research/<ad>/report.src.md [--lang az|en|ru|tr]   # report.md + evidence.md

ev/<bölmə>.json: [{"claim": "...", "value": "983,1", "unit": "mlrd tenge", "period": "2025", "url": "...", "quote": "mənbədən hərfi",
                   "source": "Proxima / BCCI"}, ...]
Hesablama:       {"kind": "calc", "claim": "...", "value": "191", "unit": "mln tenge", "formula": "bazar1 * pay2 / 100 / say3 * 1000"}
report.src.md-də istinad: [[bazar1]] və ya [[bazar1, pay2]]. Öz fərziyyən olan rəqəm: [[own]].
Ayrıca sətirdə {{sources}} və {{check}} yazılmayıbsa, sona özü əlavə olunur.
"""
import argparse
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_report as V  # noqa: E402

REF_RE = re.compile(r"\[\[([^\[\]]+)\]\](?!\()")
GOOD = ("ok", "calc_ok")
LABELS = {
    "az": ("Mənbələr", "Yoxlama", "hesab", "istinad edilən {n} faktdan {ok}-i mənbə səhifəsində sözbəsöz tapıldı, {calc}-i hesablamadır (düsturları evidence.md-də), "
           "{bad}-i avtomatik təsdiqlənmədi (° işarəli). Hər faktın sitatı: evidence.md"),
    "en": ("Sources", "Check", "calc", "of {n} cited facts, {ok} were found word for word on the source page, {calc} are calculations (formulas in evidence.md), "
           "{bad} could not be confirmed automatically (marked °). Quote for every fact: evidence.md"),
    "ru": ("Источники", "Проверка", "расчёт", "из {n} приведённых фактов {ok} найдены дословно на странице источника, {calc} — расчёты (формулы в evidence.md), "
           "{bad} не подтверждены автоматически (знак °). Цитата для каждого факта: evidence.md"),
    "tr": ("Kaynaklar", "Kontrol", "hesap", "atıf yapılan {n} bilgiden {ok} tanesi kaynak sayfada kelimesi kelimesine bulundu, {calc} tanesi hesaplamadır (formüller evidence.md'de), "
           "{bad} tanesi otomatik doğrulanamadı (° işaretli). Her bilginin alıntısı: evidence.md"),
}


def load(path):
    rows = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows):
        raise ValueError("JSON siyahı olmalıdır: [{...}, ...]")
    return rows


def load_all(folder):
    """Bütün bölmələrin sübutları: {id: sətir}. Yoxlanmamış (id-siz) sətir varsa, xəta."""
    out = {}
    for p in sorted((Path(folder) / "ev").glob("*.json")):
        for r in load(p):
            if not r.get("id"):
                raise ValueError("%s: id yoxdur, əvvəlcə `evidence.py verify %s`" % (p.name, p))
            if r["id"] in out:
                raise ValueError("%s: %s id-si başqa faylda da var; bu faylda həmin sətrin id-sini sil və verify işlət" % (p.name, r["id"]))
            out[r["id"]] = r
    return out


def to_num(value):
    """'983,1' -> 983.1; '4 522' -> 4522.0; birmənalı olmayan '1,234' minlik sayılır."""
    raw = V.raw_numbers(str(value))
    if not raw:
        return None
    try:
        return max(float(x) for x in V.canon(raw[0]))
    except ValueError:
        return None


def close(shown, exact):
    """Göstərilən ədəd dəqiq dəyərin yuvarlağıdırmı: son rəqəmin yarısı qədər və ya 1% fərq olar."""
    a = to_num(shown)
    if a is None or exact is None:
        return False
    s = V.norm_num(V.raw_numbers(str(shown))[0])
    dec = len(s.split(".")[1]) if "." in s else 0
    return abs(a - exact) <= max(0.5 * 10 ** -dec, abs(exact) * 0.01) + 1e-9


def near(value, claim, text):
    """Sitat tapılmayanda səhifədə dəyərin ən uyğun yeri: araşdıran sitatı buradan köçürür."""
    text = re.sub(r"\s+", " ", text)
    words = {w[:5] for w in re.findall(r"[^\W\d_]{4,}", claim.lower())}
    best = None
    for m in V.NUM_RE.finditer(V.to_ascii(text)):
        if V.same_number(str(value), m.group()):
            win = text[max(0, m.start() - 110):m.end() + 70]
            score = sum(w in win.lower() for w in words)
            if best is None or score > best[0]:
                best = (score, win)
    return best[1].strip() if best else ""


def check_source(r, page):
    status, text, note, raw = page
    if status != 200 or note:
        return "unreachable", "HTTP %s %s" % (status, note)
    quote, value = str(r.get("quote") or ""), str(r.get("value") or "")
    if not quote.strip():
        return "quote_missing", "sitat yazılmayıb. Səhifədə: " + (near(value, str(r.get("claim")), text) or "dəyər tapılmadı")
    if not (V.quote_in_text(quote, text) or V.quote_in_scripts(quote, raw)):
        hint = near(value, str(r.get("claim")), text)
        return "quote_missing", "sitat səhifədə hərfi yoxdur. " + ("Dəyərin yeri: …%s…" % hint if hint else "Dəyər də səhifədə tapılmadı")
    if not all(V.value_in(n, quote) for n in V.raw_numbers(value)):   # "11,64%", "-17,6", "13,3–18,8": işarə və vahid müqayisəyə girmir
        return "value_mismatch", "dəyər (%s) sitatın içində yoxdur" % value
    return "ok", ""


def check_calc(r, rows):
    expr = str(r.get("formula") or "")
    miss = [i for i in dict.fromkeys(ID_RE.findall(expr)) if i not in rows]
    if not expr or miss:
        return "calc_bad", "düstur yoxdur" if not expr else "düsturda naməlum id: " + ", ".join(miss)
    filled = ID_RE.sub(lambda m: "(%r)" % (to_num(rows[m.group()].get("value")) or 0.0), expr)
    val, _, err = V.safe_calc(filled)
    if err:
        return "calc_bad", err
    return ("calc_ok", "") if close(r.get("value"), val) else ("calc_bad", "düstur %.6g verir, yazılan %s" % (val, r.get("value")))


ID_RE = re.compile(r"[^\W\d_]\w*", re.U)


def fetch_pages(urls):
    def one(u):
        try:
            page = V.fetch_snap(u)
            if page[0] == 200 and not page[2] and V.looks_js_shell(page[3], page[1]):
                page = V.fetch_snap(u, render=True)
            return u, page
        except Exception as e:   # bir səhifənin xətası qalan faktların yoxlanmasını dayandırmamalıdır
            return u, (0, "", "%s: %s" % (type(e).__name__, str(e)[:80]), "")
    by_host = {}
    for u in urls:
        by_host.setdefault(V.host_of(u), []).append(u)   # eyni sayta ardıcıl, fərqli saytlara paralel
    with ThreadPoolExecutor(8) as ex:
        return dict(x for part in ex.map(lambda us: [one(u) for u in us], by_host.values()) for x in part)


def cmd_verify(path):
    path = Path(path)
    rows, name = load(path), re.sub(r"[\W\d]+", "", path.stem) or "f"
    V.SNAP_DIR = V.snap_dir_for(path.resolve().parent.parent.parent.parent)
    known = {}   # qonşu bölmələr: düsturlar onlara istinad edir, eyni adlı fayl isə (bazar-1, bazar-2) id-ləri davam etdirir
    for p in path.parent.glob("*.json"):
        if p.resolve() != path.resolve():
            try:
                known.update({r["id"]: r for r in load(p) if r.get("id")})
            except ValueError:
                pass
    n = max([int(m.group(1)) for i in [*known, *(r.get("id") for r in rows)] for m in [re.fullmatch(re.escape(name) + r"(\d+)", str(i or ""))] if m], default=0)
    for r in rows:
        if not r.get("id"):
            n += 1
            r["id"] = "%s%d" % (name, n)
    src = [r for r in rows if r.get("kind") != "calc"]
    pages = fetch_pages({str(r.get("url") or "") for r in src if r.get("url")})
    for r in src:
        r["status"], r["why"] = check_source(r, pages[r["url"]]) if r.get("url") else ("no_link", "url yazılmayıb")
    known.update({r["id"]: r for r in rows})
    for r in rows:
        if r.get("kind") == "calc":
            r["status"], r["why"] = check_calc(r, known)
    path.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    good = [r for r in rows if r["status"] in GOOD]
    print("%s: %d faktdan %d-i təsdiqləndi" % (path.name, len(rows), len(good)))
    for r in rows:
        if r["status"] not in GOOD:
            print("  %s [%s] %s = %s | %s" % (r["id"], r["status"], str(r.get("claim"))[:80], r.get("value"), r["why"][:330]))
    if len(good) < len(rows):
        print("Bir dəfə düzəlt (sitatı göstərilən yerdən hərfi köçür) və yenidən işlət. Açılmayan səhifəni və düzəlməyən faktı SİLMƏ: işarəli qalır.")
    return 0


def cmd_table(folder):
    rows = load_all(folder)
    for i, r in rows.items():
        print("%s | %s %s | %s | %s | %s%s" % (i, r.get("value", ""), r.get("unit", ""), r.get("period", ""), str(r.get("claim"))[:140],
                                              "calc" if r.get("kind") == "calc" else V.host_of(str(r.get("url") or "")),
                                              "" if r["status"] in GOOD else " | " + r["status"]))
    print("cəmi %d, təsdiqlənən %d" % (len(rows), sum(r["status"] in GOOD for r in rows.values())))
    return 0


SENT_RE = re.compile(r"(?<=[.!?])\s+(?=[^\W\d_a-zəöüçşığа-я]|\*\*)", re.U)
SKIP_NUM = re.compile(r"\]\([^)]*\)|`[^`]*`|https?://\S+|\b\d{4}-\d{2}(?:-\d{2})?\b|\b(?:19|20)\d{2}\s*[–-]\s*(?:19|20)?\d{2}\b")


def loose_numbers(seg):
    """Cümlədəki yoxlanmalı ədədlər: illər və ölçü vahidi olmayan kiçik saylar (3 addım) sayılmır."""
    s, out = SKIP_NUM.sub(" ", REF_RE.sub(" ", seg)), []
    s = re.sub(r"^\s*(?:[-*]\s+|\d+[.)]\s+|#+.*$)", " ", s)
    for m in V.NUM_RE.finditer(V.to_ascii(s)):
        raw, rest = m.group(), s[m.end():m.end() + 3]
        if re.search(r"[^\W\d_]$", s[:m.start()]):   # Q3, B2B
            continue
        plain = re.fullmatch(r"\d+", raw)
        if plain and (1900 <= int(raw) <= 2100 or (int(raw) <= 12 and "%" not in rest)):
            continue
        out.append(raw)
    return out


def segments(src):
    """(mətn, bu mətnə aid id-lər). Cədvəldə sətrin, sütun başlığının və cədvəlin bitişik yazısının istinadı sayılır."""
    lines, i = src.split("\n"), 0
    ids = lambda t: [x.strip() for m in REF_RE.finditer(t) for x in m.group(1).split(",")]
    while i < len(lines):
        if lines[i].lstrip().startswith("|"):
            j = i
            while j < len(lines) and lines[j].lstrip().startswith("|"):
                j += 1
            around = [x for x in lines[max(0, i - 2):i] + lines[j:j + 2] if x.strip() and not x.startswith("#")]
            shared = ids(" ".join(around)) + ids(lines[i])
            for row in lines[i + 2:j]:
                yield row, ids(row) + shared
            i = j
            continue
        if not lines[i].startswith("#"):
            for s in SENT_RE.split(lines[i]):
                yield s, ids(s)
        i += 1


def audit(src, rows):
    """Bloklamayan xəbərdarlıqlar: linksiz rəqəm, istinadla uyğun gəlməyən rəqəm."""
    nolink, differ = [], []
    for seg, ids in segments(src):
        nums = loose_numbers(seg)
        if not nums or "own" in ids:
            continue
        cited = [rows[i] for i in ids if i in rows]
        if not cited:
            nolink.append((nums, seg))
            continue
        pool = cited + [rows[x] for r in cited if r.get("kind") == "calc" for x in ID_RE.findall(str(r.get("formula"))) if x in rows]
        text = " \n ".join(str(r.get(k) or "") for r in pool for k in ("value", "claim", "quote", "unit", "period", "formula"))
        bad = [n for n in nums if not V.value_in(n, text) and not any(close(n, to_num(r.get("value"))) for r in pool)]
        if bad:
            differ.append((bad, seg))
    return nolink, differ


def cmd_render(path, lang):
    path = Path(path)
    src, rows = path.read_text(encoding="utf-8"), load_all(path.parent)
    head, chk, calc_word, line = LABELS[lang]
    order, cited = {}, {}
    unknown = sorted({x.strip() for m in REF_RE.finditer(src) for x in m.group(1).split(",")} - set(rows) - {"own"})
    if unknown:
        print("✘ naməlum id: %s. `evidence.py table %s` ilə bax" % (", ".join(unknown), path.parent))
        return 1

    def link(r):
        u = str(r.get("url") or "")
        k = order.setdefault(u, len(order) + 1)
        return "[[%d]](%s)%s" % (k, u.replace(" ", "%20").replace("(", "%28").replace(")", "%29"), "" if r["status"] == "ok" else "°")

    def leaves(r, seen=()):
        for x in dict.fromkeys(ID_RE.findall(str(r.get("formula") or ""))):
            if x in rows and x not in seen:
                yield from leaves(rows[x], seen + (x,)) if rows[x].get("kind") == "calc" else [rows[x]]

    def sub(m):
        out = []
        for i in (x.strip() for x in m.group(1).split(",")):
            if i == "own":
                continue
            r = cited[i] = rows[i]
            if r.get("kind") == "calc":
                out.append("(%s%s: %s)" % (calc_word, "" if r["status"] == "calc_ok" else "°", ", ".join(dict.fromkeys(map(link, leaves(r)))) or "–"))
            elif r.get("url"):
                out.append(link(r))
        return " ".join(dict.fromkeys(out))
    body = REF_RE.sub(sub, re.sub(r"[ \t]*\[\[own\]\]", "", src))
    names = {str(r["url"]): V.host_of(str(r["url"])) for r in rows.values() if r.get("url")}
    names.update({str(r["url"]): str(r["source"]) for r in reversed(rows.values()) if r.get("url") and r.get("source")})
    sources = "\n".join("%d. [%s](%s)" % (k, names[u].replace("[", "(").replace("]", ")"), u.replace(" ", "%20").replace("(", "%28").replace(")", "%29"))
                        for u, k in order.items())
    c = {"n": len(cited), "ok": sum(r["status"] == "ok" for r in cited.values()), "calc": sum(r["status"] == "calc_ok" for r in cited.values())}
    c["bad"] = c["n"] - c["ok"] - c["calc"]
    check = "**%s:** %s." % (chk, line.format(**c))
    body = body.replace("{{sources}}", sources) if "{{sources}}" in body else body.rstrip() + "\n\n## %s\n\n%s\n" % (head, sources)
    body = body.replace("{{check}}", check) if "{{check}}" in body else body.rstrip() + "\n\n%s\n" % check
    path.with_name("report.md").write_text(body, encoding="utf-8")
    cell = lambda s: str(s or "").replace("|", "/").replace("\n", " ")
    ev = ["| id | № | Claim | Value | Period | Quote / formula | Link | Status |", "|---|---|---|---|---|---|---|---|"]
    for i, r in rows.items():
        u = str(r.get("url") or "")
        ev.append("| %s | %s | %s | %s | %s | %s | %s | %s |" % (i, order.get(u, "") if i in cited else "", cell(r.get("claim")), cell("%s %s" % (r.get("value", ""), r.get("unit", ""))),
                                                              cell(r.get("period")), cell(r.get("formula") or r.get("quote")), u, r["status"]))
    path.with_name("evidence.md").write_text("\n".join(ev) + "\n", encoding="utf-8")
    nolink, differ = audit(src, rows)
    print("yazıldı: %s\n%s" % (path.with_name("report.md"), check))
    for title, items in (("LİNKSİZ RƏQƏM (istinad əlavə et və ya öz fərziyyəndirsə [[own]] yaz)", nolink), ("İSTİNADLA UYĞUN GƏLMİR (rəqəmi və ya istinadı düzəlt)", differ)):
        if items:
            print("⚠ %s: %d" % (title, len(items)))
            for nums, seg in items[:20]:
                print("   %s | %s" % (", ".join(nums), seg.strip()[:150]))
    unused = [r for i, r in rows.items() if i not in cited and r["status"] in GOOD]
    if unused:
        print("Hesabatda işlənməyən təsdiqlənmiş fakt: %d (suala aiddirsə əlavə et)" % len(unused))
        for r in unused[:30]:
            print("   %s | %s %s | %s" % (r["id"], r.get("value", ""), r.get("unit", ""), str(r.get("claim"))[:110]))
    return 0


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    sp.add_parser("verify").add_argument("path")
    sp.add_parser("table").add_argument("folder")
    p = sp.add_parser("render")
    p.add_argument("path")
    p.add_argument("--lang", default="en", choices=sorted(LABELS))
    a = ap.parse_args()
    try:
        return cmd_verify(a.path) if a.cmd == "verify" else cmd_table(a.folder) if a.cmd == "table" else cmd_render(a.path, a.lang)
    except (OSError, ValueError) as e:
        print("✘ %s" % e)
        return 1


if __name__ == "__main__":
    sys.exit(main())
