#!/usr/bin/env python3
"""Sübut dəftəri: fakt tapılan anda mənbədə yoxlanır, hesabatda isə linki avtomatik yazılır. Heç nə silinmir, yalnız işarələnir.

  evidence.py verify research/<ad>/ev/<bölmə>.json     # araşdıran yazdığı siyahını yoxlayır, id verir, problemləri göstərir
  evidence.py table  research/<ad>                     # bütün sübutlar, hərəsi bir sətir
  evidence.py context research/<ad>                    # check.json: fakt + sitatın səhifədəki ətrafı; checker agenti mənanı buradan yoxlayır, doubt.json yazır
  evidence.py map research/<ad>                        # plan bəndi üzrə mənbələr yan-yana: müstəqil mənbə sayı, razılaşmayan rəqəmlər
  evidence.py challenge research/<ad>                  # sintezin toxunmadığı faktlar: hansı nəticəni yıxır və ya məhdudlaşdırır
  evidence.py gate research/<ad>                       # plan.json və sintez.json-un boş yerləri; boşluq varsa çıxış kodu 1
  evidence.py recall research/<ad> "kakao" "gəlir"     # əvvəlki araşdırmaların təsdiqlənmiş faktları
  evidence.py against research/<ad> "battery" "UPS"    # tövsiyə etdiyin şey oxunmuş sənədlərdə qadağan və ya şərtlidirmi
  evidence.py risks research/<ad>                      # route-lardakı maddə, alət və prosedurların xəbərdarlıqları oxunmuş bütün səhifələrdən
  evidence.py absent research/<ad>                     # hesabatın "tapılmadı" cümlələri oxunmuş səhifələrlə təkzib olunurmu
  evidence.py wording research/<ad>                    # wording.json: hesabatın sətri + faktları; checker cümlənin faktı təhrif etdiyini tapır
  evidence.py render research/<ad>/report.src.md [--lang az|en|ru|tr]   # report.md + evidence.md

ev/<bölmə>.json: [{"claim": "...", "value": "983,1", "unit": "mlrd tenge", "period": "2025", "url": "...", "quote": "mənbədən hərfi",
                   "source": "Proxima / BCCI"}, ...]
Hesablama:       {"kind": "calc", "claim": "...", "value": "191", "unit": "mln tenge", "formula": "bazar1 * pay2 / 100 / say3 * 1000"}
report.src.md-də istinad: [[bazar1]] və ya [[bazar1, pay2]]. Öz fərziyyən olan rəqəm: [[own]].
Ayrıca sətirdə {{sources}} və {{check}} yazılmayıbsa, sona özü əlavə olunur.
"""
import argparse
import gzip
import hashlib
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_report as V  # noqa: E402

REF_RE = re.compile(r"\[\[([^\[\]]+)\]\](?!\()")
GOOD = ("ok", "calc_ok")
# shortcut: ünvana görə təxmin; adi domendəki bloq tutulmur, siyahı lazım olanda genişlənir
VOICES = ("official", "independent", "self", "repeat")   # mənbə kimin adından danışır
WEAK_RE = re.compile(r"(?i)//(?:[^/]*\.)?(?:wikipedia\.org|reddit\.com|quora\.com|medium\.com|substack\.com|(?:forums?|community|discuss|blogs?)\.[^/]+)(?:/|$)|//[^/]+/(?:forums?|blogs?)/")
FIELDS = ("claim", "value", "unit", "period", "url", "quote")
SCALE = {"min": 1e3, "milyon": 1e6, "milyard": 1e9, "yuzmilyard": 1e11, "trilyon": 1e12, "kvadrilyon": 1e15}
YEAR_RE = re.compile(r"(?<!\d)(?:19|20)\d{2}(?!\d)")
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


def sig(r):
    """Faktın qısa izi: checker-dən sonra düzəldilib-düzəldilmədiyini göstərir."""
    return hashlib.sha1("\x1f".join(str(r.get(k) or "") for k in FIELDS + ("column",)).encode("utf-8")).hexdigest()[:8]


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
    read = lambda n, d: json.loads((Path(folder) / n).read_text(encoding="utf-8")) if (Path(folder) / n).exists() else d
    seen = {c["id"]: c for c in read("check.json", [])}
    for i, why in read("doubt.json", {}).items():   # sətir sonra düzəldilibsə, köhnə şübhə ona aid deyil
        if i in out and i in seen and sig(out[i]) == seen[i].get("sig"):
            out[i].update(status="doubt", why=str(why))
        elif i in out and i in seen and in_table(out[i]) and not out[i].get("column"):   # yalnız ifadəni dəyişmək cədvəl şübhəsini bağlamır
            out[i].update(status="doubt", why="%s (sütun hələ yazılmayıb)" % why)
    for r in out.values():
        if r.get("kind") == "calc" and r["status"] == "calc_ok" and any(x["status"] != "ok" for x in leaves(r, out)):
            r.update(status="calc_weak", why="girişlərdən biri təsdiqlənməyib")
    return out


def leaves(r, rows, seen=()):
    """Hesablamanın söykəndiyi mənbəli faktlar."""
    for x in dict.fromkeys(ID_RE.findall(str(r.get("formula") or ""))):
        if x in rows and x not in seen:
            yield from leaves(rows[x], rows, seen + (x,)) if rows[x].get("kind") == "calc" else [rows[x]]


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
    return abs(a - abs(exact)) <= max(0.5 * 10 ** -dec, abs(exact) * 0.01) + 1e-9   # "azalma 7,4%" = düsturun -7,4-ü


def num_in(n, text):
    """Ədəd mətndədirmi; '488 740' ilə '488,740' eyni sayılır (sitat artıq hərfi yoxlanıb)."""
    return V.value_in(n, text) or any(V.canon(n) & V.canon(x) for x in V.raw_numbers(text))


def scales(value, text):
    """Dəyərin mətndəki yerlərində ondan sonra gələn miqyas sözləri ('24,1 млн' -> {'milyon'})."""
    s = V.to_ascii(text)
    return {V.scale_at(s, m.end()) for m in V.NUM_RE.finditer(s) if V.canon(m.group()) & V.canon(value)}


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
    nums = V.raw_numbers(value)
    if not all(num_in(n, quote) for n in nums):   # "11,64%", "-17,6", "13,3–18,8": işarə və vahid müqayisəyə girmir
        return "value_mismatch", "dəyər (%s) sitatın içində yoxdur" % value
    mine = V.scale_at(" " + str(r.get("unit") or ""), 0) or (V.scale_at(value, len(value.rstrip()) - 1) if not nums else next(iter(scales(nums[0], value)), None))
    there = scales(nums[0], quote) if nums else set()
    if mine and there and None not in there and mine not in there:
        return "scale_mismatch", "miqyas fərqlidir: sən %s yazmısan, sitatda %s" % (mine, ", ".join(sorted(there)))
    return "ok", ""


def write_rows(path, rows):
    """Hər sətir bir obyekt: agent Read ilə oxuyanda boşluq və sətir nömrəsi üçün pul getmir. Boş sahələr yazılmır."""
    slim = [{k: v for k, v in r.items() if v not in (None, "", [])} for r in rows]
    path.write_text("[\n" + ",\n".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in slim) + "\n]\n", encoding="utf-8")


def in_table(r):
    """Sitat cədvəl sətrinə oxşayır: içində bir neçə ayrı rəqəm var, cümlə yoxdur."""
    q = str(r.get("quote") or "")
    if r.get("column"):
        return True
    nums = len(set(V.raw_numbers(q)))
    if nums < 3 or '":' in q or len(re.findall(r"[^\W\d_]{2,}", q)) > 3.5 * nums:   # JSON və adi cümlə
        return False
    return not re.search(r"[.!?]\s+\w|\b(?:is|was|were|are|has|had|был[аои]?|составил\w*|olub|olmuşdur|edib|oldu)\b", q)


def warnings(r):
    """Bloklamayan işarələr: faktın mənası sitatdan görünmür."""
    quote, out = str(r.get("quote") or ""), []
    if len(re.findall(r"[^\W\d_]{3,}", quote)) < 2:
        out.append("sitat çox qısadır, kimə və nəyə aid olduğu görünmür")
    extra = [n for n, _ in loose_numbers(str(r.get("claim") or "")) if not num_in(n, "%s %s %s" % (quote, r.get("value"), r.get("period")))]
    if extra:
        out.append("claim-dəki rəqəm sitatda yoxdur: %s (ayrıca fakt kimi yaz)" % ", ".join(extra))
    if in_table(r) and not str(r.get("column") or "").strip():
        out.append("sitat cədvəl sətrinə oxşayır: `fetch_text.py \"<URL>\" --table \"%s\"` ilə sütunu tap və başlığını `column` sahəsinə yaz" % str(r.get("value") or "")[:30])
    py, qy = set(YEAR_RE.findall(str(r.get("period") or ""))), set(YEAR_RE.findall(quote))
    if py and qy and not py & qy:
        out.append("dövr %s, sitatdakı il %s" % ("/".join(sorted(py)), "/".join(sorted(qy))))
    return out


def check_calc(r, rows):
    expr = str(r.get("formula") or "")
    ids = dict.fromkeys(ID_RE.findall(expr))
    miss = [i for i in ids if i not in rows]
    if not expr or miss:
        return "calc_bad", "düstur yoxdur" if not expr else "düsturda naməlum id: " + ", ".join(miss)
    words = [i for i in ids if to_num(rows[i].get("value")) is None]
    if words:
        return "calc_bad", "rəqəm deyil: " + ", ".join(words)
    filled = ID_RE.sub(lambda m: "(%r)" % to_num(rows[m.group()].get("value")), expr)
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
    # JavaScript səhifəsi: dəyər statik mətndə yoxdursa, brauzerlə bir dəfə açılır
    js = [r for r in src if r["status"] == "quote_missing" and pages[r["url"]][0] == 200 and (pages[r["url"]][3] or "").lower().count("<script") >= 3
          and not near(r.get("value"), "", pages[r["url"]][1])]
    for u in list(dict.fromkeys(r["url"] for r in js))[:6]:
        try:
            page = V.fetch_snap(u, render=True)
        except Exception:
            continue
        for r in js:
            if r["url"] == u and page[0] == 200:
                r["status"], r["why"] = check_source(r, page)
                if r["status"] == "ok":
                    r["render"] = True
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
        elif r["status"] == "ok" and warnings(r):
            print("  %s ⚠ %s | %s" % (r["id"], str(r.get("claim"))[:80], "; ".join(warnings(r))))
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


def cmd_context(folder):
    rows, out = load_all(folder), []
    V.SNAP_DIR = V.snap_dir_for(Path(folder).resolve().parent.parent)
    for r in rows.values():
        if r["status"] not in ("ok", "doubt"):
            continue
        text = re.sub(r"\s+", " ", V.norm_text(V.fetch_snap(r["url"], render=bool(r.get("render")))[1]))
        q = V.norm_text(str(r.get("quote")))
        k = text.find(q)
        around = "%s «%s» %s" % (text[max(0, k - 220):k].strip(), q, text[k + len(q):k + len(q) + 120].strip()) if k >= 0 else near(r.get("value"), str(r.get("claim")), text)
        c = dict({f: r.get(f) for f in ("id",) + FIELDS if f != "quote" or k < 0}, sig=sig(r), page_start=text[:100], around=around)   # sitat «» içindədir
        if in_table(r):
            view = re.sub(r" {4,}", "   ", V.table_view(r["url"], r.get("value") or r.get("quote"), bool(r.get("render")))) if r.get("column") else ""
            c.update(column=r.get("column") or "yazılmayıb", table=view[:1800])
        out.append(c)
    write_rows(Path(folder, "check.json"), out)
    print("%s: %d fakt. İndi deepsearch-harness:checker agentini çağır." % (Path(folder, "check.json"), len(out)))
    return 0


SENT_RE = re.compile(r"(?<=[.!?])\s+(?=[^\W\d_a-zəöüçşığа-я]|\*\*)", re.U)
MONTH = (r"(?:yan|fev|mar|apr|may|iyun|iyul|avq|sen|okt|noy|dek|jan|feb|jun|jul|aug|sep|oct|nov|dec|oca|şub|nis|haz|tem|ağu|eyl|eki|kas|ara|"
         r"янв|фев|мар|апр|мая|май|июн|июл|авг|сен|окт|ноя|дек)[^\W\d_]*")
SKIP_NUM = re.compile(r"(?i)(?<!\d)\d{1,2}(?:\s*[–-]\s*\d{1,2})?\s+" + MONTH + r"|\b" + MONTH + r"\s+\d{1,2}(?:,?\s+(?:19|20)\d{2})?(?!\d)|(?<!\d)\d{1,2}\.\d{1,2}\.\d{4}(?!\d)|№\s*[\d-]+|\b(?:ISO|IEC|IEEE|RFC|EN|NIST|SP|HS|CVE|FIPS|ETSI|GOST|ГОСТ)(?:/IEC)?[\s-]*[A-Z]*\s*\d[\w.:/-]*|"
                      r"(?:§+|\b(?:Prop(?:osition)?|MDL|Section|Sec|Rule|Article|Art|Chapter|No|HB|SB|AB|маддə|maddə|статья|madde)\b\.?)\s*\d[\w.()-]*|"
                      r"\]\([^)]*\)|`[^`]*`|https?://\S+|\b\d{4}-\d{2}(?:-\d{2})?\b|\b(?:19|20)\d{2}\s*[–-]\s*(?:19|20)?\d{2}\b")


# shortcut: qadağa və şərt sözləri az, en, ru, tr üçün; başqa dildəki sənəddə heç nə tapmaya bilər
LIMIT_RE = re.compile(r"(?i)\b(?:do not|don['’]t|must|may not|shall|cannot|not (?:be )?(?:allowed|permitted|recommended|eligible|approved)|prohibit\w*|unless|only if|except|"
                      r"qadağan\w*|olmaz|yalnız|icazə verilm\w*|məcburi\w*|запрещ\w*|не допуска\w*|нельзя|только|обязан\w*|yasak\w*|zorunlu\w*|ancak)\b")


def cmd_against(folder, terms):
    """Tövsiyənin açar sözü oxunmuş bütün səhifələrdə qadağa və şərt sözü ilə bir cümlədə keçirsə, göstər."""
    urls = sorted({str(r["url"]) for r in load_all(folder).values() if r.get("url")})
    n = 0
    for u, page in fetch_pages(urls).items():
        text = re.sub(r"\s+", " ", page[1] or "") if page[0] == 200 else ""
        hits = [s for s in dict.fromkeys(re.split(r"(?<=[.!?;•])\s+", text)) if len(s) < 600 and LIMIT_RE.search(s) and any(t.lower() in s.lower() for t in terms)]
        for s in hits[:12]:
            n += 1
            print("%s | %s" % (u, s[:300]))
    print("cəmi %d cümlə, %d səhifə. Tövsiyəyə zidd olanı fakt kimi yaz və hökmü düzəlt" % (n, len(urls)))
    return 0


# "tapılmadı" deyən cümlə: az, en, ru, tr. Tək "yoxdur" sayılmır ("riski yoxdur"), yanında sübut, məlumat, tədqiqat sözü lazımdır
ABSENT_RE = re.compile(
    r"(?i)tap(?:ılma|ma|a bilmə)(?:dı|yıb|mış|dıq|dım|yan)|(?:sına|ölçül|öyrənil|yoxla|açıqla)n?m[əa]y(?:ib|ıb)|(?:sübut|məlumat|tədqiqat|sınaq|rəqəm|mənbə)\w*\s+(?:\w+\s+){0,2}yoxdur|"
    r"\b(?:found no(?:ne|thing)?|no (?:\w+ ){0,3}(?:found|evidence|data|studies|trials|names?|figures?)|not (?:found|find|disclosed|tested|studied|published)|none found|could not (?:find|verify)|never (?:been )?(?:tested|studied))\b|"
    r"не (?:найден|нашл|обнаруж|раскры|изуч)|нет (?:данных|доказательств|исследован)|bulunama|bulamad|kanıt yok|veri yok")
RISK_RE = (
    ("olmaz", re.compile(r"(?i)contraindicat|should not (?:be )?(?:use|take|given|prescri|receive)|do not (?:use|take)|must not|not recommended|reserved for|only (?:in|for|when|if)\b|əks[- ]göstəriş|противопоказан|kontrendike")),
    ("ağır zərər", re.compile(r"(?i)boxed warning|fatal|death|life-threatening|serious (?:adverse|risk|harm|side)|suicidal|hepatotox|hepatitis|(?:hepatic|hepatocellular|liver) (?:injury|failure|damage|insufficiency|disease)|meningioma|thrombo|osteopor|bone (?:loss|mineral)|seizure|overdose|toxicit|irreversib|остеопор|смерт")),
    ("kəsmə", re.compile(r"(?i)discontinu|withdraw|abrupt|taper|gradually reduc|after stopping|отмен[аыу]")),
    ("hamiləlik, yaş", re.compile(r"(?i)pregnan|breast-?feed|lactat|fetal|teratogen|adolescen|children|paediatric|pediatric|elderly|беремен|детям")),
    ("birgə istifadə", re.compile(r"(?i)interact|co-?administ|concomitant|combin(?:ed|ation) with|together with|serotonin syndrome|взаимодейств")))


def saved_pages(folder):
    """(url, mətn): araşdırmanın açdığı bütün səhifələr, sitat gətirilməyənlər də. Şəbəkəyə çıxmır."""
    for p in sorted(V.snap_dir_for(Path(folder).resolve().parent.parent).glob("*.gz")):
        try:
            d = json.loads(gzip.decompress(p.read_bytes()))
        except (OSError, ValueError, EOFError):
            continue
        if isinstance(d, dict) and d.get("text") and not d.get("note"):
            yield str(d.get("url") or p.name), re.sub(r"\s+", " ", str(d["text"]))


def sentences(text):
    return [s for s in dict.fromkeys(re.split(r"(?<=[.!?;•])\s+", text)) if 25 < len(s) < 700]


def cmd_risks(folder, per=6):
    """Hər `agents` adı üçün xəbərdarlıqlar, növ üzrə. Qısaltma və başqa ad: "acetylsalicylic acid|ASA". Adı çəkməyən cümlə yalnız səhifə həmin maddə haqqındadırsa (ad başlıqda və ya çox tez-tez) sayılır.
    Qadağa çox vaxt siyahıdır, ona görə cümlədən sonrakı hissə də göstərilir; eyni etiketin surətləri bir dəfə sayılır."""
    names = list(dict.fromkeys(str(a).strip().lower() for p in load(Path(folder) / "plan.json") for a in p.get("agents") or [] if str(a).strip()))
    pages, out = list(saved_pages(folder)) if names else [], []
    for name in names:
        nx = re.compile(r"(?i)\b(?:%s)" % "|".join(re.escape(a.strip()) + (r"\b" if len(a.strip()) < 5 else "") for a in name.split("|") if a.strip()))
        about = [(u, x, bool(nx.search(x[:400])) or len(nx.findall(x)) * 1500 > len(x)) for u, x in pages if nx.search(x)]
        out.append("# %s (%d səhifədə)" % (name, len(about)))
        for kind, rx in RISK_RE:
            hits = []
            for u, text, own in about:
                for m in rx.finditer(text):
                    a = max([text.rfind(c, 0, m.start()) for c in ".;•!?"]) + 1
                    b = min([k for k in (text.find(c, m.end()) for c in ".;!?") if k > 0] or [len(text)]) + 1
                    s = text[a:b].strip()
                    near = bool(nx.search(text[max(0, a - 250):b + 100]))
                    if not near and not own or len(s) < 20:
                        continue
                    tail = text[b:b + 320].strip() if re.search(r"(?i)contraindicat|əks[- ]göstəriş|противопоказан", s) else ""
                    strong = len(re.findall(r"(?i)contraindicat|warn|risk of|boxed|fatal|should not|do not|avoid|severe|serious", s + tail))
                    hits.append((-(2 * near + own + V.is_official(V.host_of(u)) + min(strong, 4)), u, s[:380] + (" … " + tail if tail else "")))
            seen, got, picked = {}, set(), []
            for _, u, s in sorted(hits):
                key = re.sub(r"\W+", "", s.lower())[:70]
                if key not in got and seen.get(V.host_of(u), 0) < 3 and len(picked) < per:
                    got.add(key)
                    seen[V.host_of(u)] = seen.get(V.host_of(u), 0) + 1
                    picked.append("- %s | %s" % (s, u))
            out.append("## %s\n%s" % (kind, "\n".join(picked) or "- oxunmuş səhifələrdə yoxdur: rəsmi etiketi və ya təlimatı aç"))
    (Path(folder) / "risks.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print("yazıldı: %s, %d ad: %s" % (Path(folder) / "risks.md", len(names), ", ".join(names) or "route-larda `agents` boşdur"))
    return 0


def absences(src):
    return [s.strip("#*-| ") for line in src.split("## Mənbələr")[0].splitlines() for s in re.split(r"(?<=[.!?;])\s+|\s*\|\s*", line) if len(s) > 15 and ABSENT_RE.search(s)]


def absent_open(folder):
    """absent.json-da hökmü olmayan "tapılmadı" cümlələri."""
    src = Path(folder) / "report.src.md"
    f = Path(folder) / "absent.json"
    norm = lambda x: re.sub(r"\W+", " ", REF_RE.sub(" ", str(x))).strip().lower()
    done = [norm(r.get("text")) for r in (load(f) if f.exists() else []) if r.get("verdict") in ("holds", "changed")]
    return [s for s in absences(src.read_text(encoding="utf-8")) if not any(d and d in norm(s) for d in done)] if src.exists() else []


def cmd_absent(folder, per=8):
    """absent.json: [{"text": cümlədən parça, "all": [...], "any": [...]}]. `all`-ın hamısı və `any`-dən biri keçən cümlələri bütün saxlanmış səhifələrdən göstərir."""
    f = Path(folder) / "absent.json"
    rows = load(f) if f.exists() else []
    pages, out = list(saved_pages(folder)) if rows else [], []
    for r in rows:
        need, some = [str(x).lower() for x in r.get("all") or []], [str(x).lower() for x in r.get("any") or []]
        hits = []
        for u, text in pages:
            low = text.lower()
            if (need or some) and all(x in low for x in need):
                for s in sentences(text):
                    l = s.lower()
                    k = sum(x in l for x in some)
                    if all(x in l for x in need) and (k or not some):
                        hits.append((-k, len(s), u, s))
        seen, picked = {}, []
        for h in sorted(hits):
            if seen.get(h[2], 0) < 2 and h[3] not in [x[1] for x in picked] and len(picked) < per:
                seen[h[2]] = seen.get(h[2], 0) + 1
                picked.append((h[2], h[3]))
        out.append("# %s\n(%d uyğunluq)\n%s" % (r.get("text"), len(hits), "\n".join("- %s | %s" % (s[:420], u) for u, s in picked)))
    if rows:
        (Path(folder) / "absent.md").write_text("\n\n".join(out) + "\n", encoding="utf-8")
        print("yazıldı: %s. Oxu, hər sətrə `verdict` yaz: holds və ya changed (hesabatı düzəlt)" % (Path(folder) / "absent.md"))
    left = absent_open(folder)
    print("yoxlanmamış \"tapılmadı\" cümləsi: %d" % len(left))
    for s in left[:40]:
        print(" - " + s[:200])
    return 0


ROUTE_RESULTS = ("works", "weak", "harmful", "unproven")
PLAN_NEED = (("cause", 2), ("risk", 3), ("rival", 2), ("route", 4))   # ən tez-tez unudulan növlər: kök səbəb, risk, rəqib izah və ya seçim
SYNTH_FIELDS = ("conclusion", "cause", "conflict", "verdict", "changes_if")


def cached_text(url):
    """Səhifənin saxlanmış mətni; şəbəkəyə çıxmır."""
    for render in (False, True):
        try:
            return str(json.loads(gzip.decompress(V.snap_path(url, render).read_bytes())).get("text") or "")
        except (OSError, ValueError, AttributeError, TypeError):
            continue
    return ""


def copies(urls, limit=0.6):
    """{url: qrup}: fərqli saytlardakı eyni mətn (press-relizin surətləri) bir qrupdur. Ölçü: 8 sözlük ardıcıllıqların qısa mətndəki payı.
    shortcut: yalnız sözbəsöz surəti tutur; tərcümə və ya sərbəst yenidən yazılmış xəbər tutulmur."""
    sets, group = {}, {u: u for u in urls}
    for u in urls:
        w = re.findall(r"\w+", cached_text(u).lower())[:20000]
        sets[u] = {hash(tuple(w[i:i + 8])) for i in range(len(w) - 7)}
    us = [u for u in urls if len(sets[u]) >= 60]
    for i, a in enumerate(us):
        for b in us[i + 1:]:
            if V.host_of(a) != V.host_of(b) and len(sets[a] & sets[b]) >= limit * min(len(sets[a]), len(sets[b])):
                old, new = group[b], group[a]
                group = {u: new if g == old else g for u, g in group.items()}
    return group


def cmd_recall(folder, terms):
    """Bu iş qovluğundakı əvvəlki araşdırmaların təsdiqlənmiş faktları: yenidən axtarmazdan əvvəl bax."""
    me, hits = Path(folder).resolve(), []
    for d in sorted(p.parent for p in me.parent.glob("*/ev") if p.parent != me):
        try:
            rows = load_all(d)
        except (OSError, ValueError):
            continue
        for r in rows.values():
            text = " ".join(str(r.get(k) or "") for k in ("claim", "quote", "source")).lower()
            n = sum(t.lower() in text for t in terms)
            if n and r["status"] == "ok":
                hits.append((n, d.name, r))
    hits.sort(key=lambda x: -x[0])
    for n, name, r in hits[:40]:
        print("%s/%s | %s %s | %s | %s | %s" % (name, r["id"], r.get("value", ""), r.get("unit", ""), r.get("period", ""), str(r.get("claim"))[:140], r.get("url", "")))
    print("cəmi %d fakt. Köhnələ bilər: işlədəcəyini öz ev/ faylına sitatla yaz və `verify` et" % len(hits))
    return 0


def plan_facts(p, rows):
    """Bəndin faktları: plan.json-dakı siyahı və `plan` sahəsində bu bəndin id-sini daşıyan faktlar."""
    pid = str(p.get("id") or "")
    return [i for i in dict.fromkeys(p.get("facts") or []) if i in rows] + [i for i, r in rows.items() if pid and str(r.get("plan") or "") == pid and i not in (p.get("facts") or [])]


def names_in(claim):
    """İddianın nədən danışdığını fərqləndirən sözlər: xüsusi adlar, model kodları, illər və rəqəmlər."""
    return {w.lower() for w in re.findall(r"[^\W_][\w'’&-]*", str(claim)) if w[0].isupper() or re.search(r"\d", w)}


def clashes(ids, rows, limit=0.05):
    """Fərqli saytlarda eyni şey, eyni vahid və dövr, amma fərqli rəqəm: [(id, id)]. Fərqli şeyi ölçə bilərlər, qərarı insan və ya model verir.
    shortcut: dəqiqlik üçün az tutur (yalnız tək rəqəm, eyni adlar, eyni vahid); qalan ziddiyyəti model `map`-də yan-yana görür."""
    vals = []
    for i in ids:
        r = rows[i]
        nums = V.raw_numbers(str(r.get("value") or ""))
        v = to_num(r.get("value")) if len(nums) == 1 else None
        if v and r.get("kind") != "calc" and str(r.get("unit") or "").strip() and str(r.get("period") or "").strip():
            vals.append((i, v, re.sub(r"\W+", "", str(r["unit"]).lower()), re.sub(r"\W+", "", str(r["period"]).lower()), set(re.findall(r"[^\W\d_]{4,}", str(r.get("claim")).lower()))))
    out = []
    for n, (i, v, u, p, w) in enumerate(vals):
        for j, v2, u2, p2, w2 in vals[n + 1:]:
            same = len(w & w2) >= 0.6 * max(1, min(len(w), len(w2)))   # iddialar eyni şey haqqındadırsa
            same = same and names_in(rows[i].get("claim")) == names_in(rows[j].get("claim")) and V.host_of(str(rows[i].get("url"))) != V.host_of(str(rows[j].get("url")))   # adı fərqlidirsə, başqa şeydir
            if u == u2 and p == p2 and same and abs(v - v2) > limit * max(abs(v), abs(v2)):
                out.append((i, j))
    return out


def cmd_map(folder):
    """Planın hər bəndi üzrə mənbələr yan-yana: neçə müstəqil mənbə var, harada razı deyillər, hansı fakt plana düşmür."""
    folder, rows = Path(folder), load_all(folder)
    V.SNAP_DIR = V.snap_dir_for(folder.resolve().parent.parent)
    group = copies(sorted({str(r["url"]) for r in rows.values() if r.get("url")}))
    seen, plan, out, short = set(), load(folder / "plan.json"), [], []
    show = lambda i: "   %s%s | %s %s | %s | %s | %s" % (i, "" if rows[i]["status"] in GOOD else "°", rows[i].get("value", ""), rows[i].get("unit", ""), rows[i].get("period", ""),
                                                     str(rows[i].get("claim"))[:300], "hesab" if rows[i].get("kind") == "calc" else V.host_of(str(rows[i].get("url") or "")))
    for p in plan:
        ids = plan_facts(p, rows)
        seen |= set(ids)
        src = {V.registrable(V.host_of(group[str(x["url"])])) for x in leaves({"formula": " ".join(ids)}, rows) if x.get("url")}
        mark = "BOŞ" if not ids and not p.get("skip") else "bağlanıb: %s" % p["skip"] if p.get("skip") else "TƏK MƏNBƏ" if len(src) < 2 else "%d müstəqil mənbə" % len(src)
        out.append("## [%s] %s (%s) — %s" % (p.get("id") or "-", p.get("item"), p.get("kind"), mark))
        if mark in ("BOŞ", "TƏK MƏNBƏ"):
            short.append(out[-1][3:])
        out += [show(i) for i in ids]
        for i, j in clashes(ids, rows):
            out.append("   ⚡ RAZI DEYİL: %s (%s) və %s (%s) — tərif, əhatə, yoxsa səhv?" % (i, rows[i].get("value"), j, rows[j].get("value")))
            short.append(out[-1].strip())
    rest = [i for i in rows if i not in seen]
    if rest:
        out.append("## PLANA DÜŞMƏYƏN FAKTLAR: %d — bəndə bağla və ya yeni bənd aç" % len(rest))
        short.append(out[-1][3:])
        out += [show(i) for i in rest]
    (folder / "map.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print("yazıldı: %s (%d bənd, %d fakt, %d sayt). Read ilə bütöv oxu." % (folder / "map.md", len(plan), len(rows), len({V.host_of(str(r["url"])) for r in rows.values() if r.get("url")})))
    print("\n".join(short))
    return 0


EFFECTS = ("overturns", "limits", "supports", "cause")


def used_ids(synth):
    """Sintezin toxunduğu faktlar: dayaqlar və mətn sahələrində adı çəkilən id-lər."""
    text = " ".join(str(s.get(k) or "") for s in synth for k in SYNTH_FIELDS)
    return {i for s in synth for i in s.get("facts") or []} | set(ID_RE.findall(text))


def cmd_challenge(folder):
    """Sintezin toxunmadığı bütün təsdiqlənmiş faktlar, bənd-bənd: hər biri nəticəni yıxır, məhdudlaşdırır, müstəqil gücləndirir, səbəb verir, yoxsa heç nə?"""
    folder, rows = Path(folder), load_all(folder)
    used = used_ids(load(folder / "sintez.json"))
    out, n, done = [], 0, set()
    for p in load(folder / "plan.json") + [{"item": "plana düşməyən"}]:
        ids = plan_facts(p, rows) if p.get("kind") else [i for i in rows if i not in done]
        done |= set(ids)
        left = [i for i in ids if i not in used and rows[i]["status"] in GOOD]
        if left:
            out.append("## %s" % p.get("item"))
            for i in left:
                r = rows[i]
                out.append("- %s | %s %s | %s | %s | %s" % (i, r.get("value", ""), r.get("unit", ""), r.get("period", ""), str(r.get("claim"))[:400], V.host_of(str(r.get("url") or "")) or "hesab"))
            n += len(left)
    (folder / "challenge.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print("yazıldı: %s, %d işlədilməmiş fakt. Bütöv oxu, təsiri olanları challenge.json-a yaz: [{\"id\", \"hits\", \"effect\": %s, \"why\"}]" % (folder / "challenge.md", n, "|".join(EFFECTS)))
    return 0


def challenge_gaps(folder, rows, synth):
    """Sınaq edilməyibsə və ya nəticəyə qarşı fakt sintezdə yoxdursa."""
    p = folder / "challenge.json"
    if not p.exists():
        return ["SINAQ | sintez işlədilməmiş faktlarla sınanmayıb: `evidence.py challenge %s`, sonra challenge.json" % folder]
    out, used = [], used_ids(synth)
    if (folder / "sweep.md").exists() and p.stat().st_mtime < (folder / "sweep.md").stat().st_mtime:
        out.append("SINAQ | challenge.json süpürmədən köhnədir: yeni faktlar sınanmayıb")
    for c in load(p):
        i, e = str(c.get("id") or ""), c.get("effect")
        if i not in rows or e not in EFFECTS:
            out.append("SINAQ | %s | belə fakt yoxdur və ya effect səhvdir (%s)" % (i or "?", "|".join(EFFECTS)))
        elif e in ("overturns", "limits") and i not in used:
            out.append("SINAQ | %s nəticəyə qarşıdır (%s), amma sintez.json-da yoxdur: hökmü dəyiş və ya `conflict`-də id-si ilə izah et" % (i, str(c.get("hits"))[:60]))
    return out


def voice_gaps(synth, rows):
    """Nəticə yalnız maraqlı tərəfin öz sözünə (self) və ya onun təkrarına (repeat) söykənirsə, bunu göstər."""
    out, blank = [], set()
    for s in synth:
        base = [x for x in leaves({"formula": " ".join(set(s.get("facts") or []) & set(rows))}, rows) if x.get("url")]
        blank |= {str(x.get("id")) for x in base if x.get("voice") not in VOICES}
        if base and all(x.get("voice") in ("self", "repeat") for x in base) and not str(s.get("self_reported") or "").strip():
            out.append("SİNTEZ | %s | yalnız tərəfin öz sözünə söykənir: müstəqil mənbə tap; yoxdursa, `self_reported`-də kimin sözü olduğunu yaz və hesabatda da de" % str(s.get("conclusion") or "?")[:90])
    if blank:
        out.append("MƏNBƏ | %d dayaq faktında `voice` yoxdur (%s): %s" % (len(blank), ", ".join(VOICES), ", ".join(sorted(blank)[:12])))
    return out


def gate(folder):
    """plan.json və sintez.json-dakı boşluqlar. Skript yalnız doldurulduğunu görür, düşüncənin düzlüyünü yox: onu checker yoxlayır."""
    folder, rows, out = Path(folder), load_all(folder), []
    good = {i for i, r in rows.items() if r["status"] in GOOD}
    if not (folder / "plan.json").exists():
        return ["plan.json yoxdur"]
    plan = load(folder / "plan.json")
    for p in plan:
        name, facts = str(p.get("item") or "?")[:90], set(p.get("facts") or []) | set(plan_facts(p, rows))
        if facts - set(rows):
            out.append("PLAN | %s | belə fakt yoxdur: %s" % (name, ", ".join(sorted(facts - set(rows)))))
        elif not facts & good and len(set(p.get("searched") or [])) < 2 and not p.get("skip"):
            out.append("PLAN | %s | təsdiqlənmiş fakt yoxdur və 2 fərqli axtarış yazılmayıb" % name)
        if p.get("kind") == "route" and not p.get("skip") and p.get("result") not in ROUTE_RESULTS:
            out.append("PLAN | %s | yol sınanmayıb: result yaz (%s)" % (name, ", ".join(ROUTE_RESULTS)))
        if p.get("kind") == "route" and not p.get("skip") and not isinstance(p.get("agents"), list):
            out.append("PLAN | %s | `agents` yaz: bu yolda işlənən maddə, alət, prosedur adları mənbə dilində (yoxdursa [])" % name)
        if p.get("kind") == "rival" and not p.get("skip"):
            if p.get("result") not in ("kept", "rejected", "open"):
                out.append("PLAN | %s | rival üçün result yoxdur (kept, rejected, open)" % name)
            if not str(p.get("killer") or "").strip() or not p.get("searched"):
                out.append("PLAN | %s | rival sınanmayıb: `killer` (hansı sübut onu yıxardı) və həmin sübut üçün `searched` yaz" % name)
            if p.get("result") in ("kept", "rejected") and not facts & good:
                out.append("PLAN | %s | %s hökmü faktsızdır: təsdiqlənmiş fakt göstər və ya open yaz" % (name, p["result"]))
            elif p.get("result") == "kept" and len({V.registrable(V.host_of(str(x.get("url")))) for x in leaves({"formula": " ".join(facts & good)}, rows)}) < 2:
                out.append("PLAN | %s | kept üçün ən azı 2 müstəqil mənbənin müsbət sübutu lazımdır; əksini tapmamaq sübut deyil: open yaz" % name)
    if len([p for p in plan if p.get("by") in ("insider", "skeptic", "after_findings")]) < 3:
        out.append("PLAN | questioner-in sualları plana düşməyib (\"by\": insider, skeptic, after_findings; ən azı 3)")
    if not any(p.get("by") == "after_findings" for p in plan):
        out.append("PLAN | plan tapıntılardan sonra yenilənməyib: ilk dalğadan doğan yeni bəndi \"by\": \"after_findings\" ilə yaz")
    if (folder.resolve().parent / ".pages" / "found.jsonl").exists() and not (folder / "sweep.md").exists():
        out.append("SÜPÜRMƏ | tapılmış, amma açılmamış mənbələrə baxılmayıb: `sweep.py %s`" % folder)
    fights = [c for p in plan for c in clashes(plan_facts(p, rows), rows)]
    for kind, n in PLAN_NEED:
        have = [p for p in plan if p.get("kind") == kind]
        if len(have) < n and not any(p.get("skip") for p in have):
            out.append("PLAN | %s bəndi %d-dir, ən azı %d lazımdır (mövzuya aid deyilsə, bir bəndə \"skip\": \"səbəb\" yaz)" % (kind, len(have), n))
    if any(p.get("agents") for p in plan) and not (folder / "risks.md").exists():
        out.append("RİSK | xəbərdarlıqlar yığılmayıb: `evidence.py risks %s`, risks.md-ni oxu" % folder)
    if not (folder / "sintez.json").exists():
        return out + ["SİNTEZ | sintez.json yoxdur"]
    synth = load(folder / "sintez.json")
    V.SNAP_DIR = V.snap_dir_for(folder.resolve().parent.parent)
    out += challenge_gaps(folder, rows, synth) + voice_gaps(synth, rows)
    if len(synth) < 3:
        out.append("SİNTEZ | %d nəticə var, ən azı 3 lazımdır" % len(synth))
    for s in synth:
        name, facts = str(s.get("conclusion") or "?")[:90], set(s.get("facts") or [])
        said = str(s.get("conflict") or "") + str(s.get("cause") or "")
        for i, j in fights:
            for x, y in ((i, j), (j, i)):
                if x in facts and y not in facts and not re.search(r"\b%s\b" % re.escape(y), said):
                    out.append("SİNTEZ | %s | %s-ə zidd fakt (%s) nəzərə alınmayıb: `conflict`-də id-si ilə izah et" % (name, x, y))
        empty = [k for k in SYNTH_FIELDS if not str(s.get(k) or "").strip()]
        if empty:
            out.append("SİNTEZ | %s | boşdur: %s" % (name, ", ".join(empty)))
        if len(facts & good) < 2:
            out.append("SİNTEZ | %s | ən azı 2 təsdiqlənmiş fakta söykənməlidir" % name)
        elif len({str(x.get("url")) for x in leaves({"formula": " ".join(facts & good)}, rows)}) < 2:
            out.append("SİNTEZ | %s | bütün faktlar bir səhifədəndir: bu, sintez deyil" % name)
        else:
            urls = sorted({str(x.get("url")) for x in leaves({"formula": " ".join(facts & good)}, rows)})
            if len(set(copies(urls).values())) < 2:
                out.append("SİNTEZ | %s | mənbələr eyni mətnin surətləridir (%s): müstəqil ikinci mənbə tap və ya bir mənbə olduğunu yaz" % (name, ", ".join(V.host_of(u) for u in urls[:4])))
    return out


def idle_sections(src, synth):
    """(başlıq, söz sayı): uzun bölmə, amma istinadlarının heç biri sintez.json-dakı nəticələrin dayağı deyil. Çox vaxt sadalamadır."""
    base, out = {i for s in synth for i in s.get("facts") or []}, []
    for part in re.split(r"(?m)^(?=#{2,3} )", src)[1:]:
        head, _, body = part.partition("\n")
        ids = {x.strip() for m in REF_RE.finditer(body) for x in m.group(1).split(",")} - {"own"}
        words = len(re.sub(r"\[\[.*?\]\]|[|*#-]", " ", body).split())
        if words >= 120 and len(ids) >= 3 and not ids & base:
            out.append((head.lstrip("# ").strip(), words))
    return out


def cmd_gate(folder):
    bad = gate(folder)
    print("\n".join(bad) if bad else "plan və sintez tamdır")
    return 1 if bad else 0


def bare_verdicts(src):
    """(cümlə, bölmənin fakt id-ləri): istinadsız başlıq və hökmlər. Rəqəmi yoxdur deyə heç bir yoxlama onları görmürdü, həddən güclü nəticə isə burada olur."""
    out = []
    for part in re.split(r"(?m)^(?=#{1,4} )", src):
        ids = list(dict.fromkeys(x.strip() for m in REF_RE.finditer(part) for x in m.group(1).split(",") if x.strip() != "own"))
        for line in part.splitlines():
            line = line.strip()
            if not ids or line.startswith("|") or set(line) <= set("-*_ "):
                continue
            for s in re.split(r"(?<=[.!?])(?:\*\*)?\s+(?=[^\W\d_a-z]|\*\*)", line):
                if not REF_RE.search(s) and len(re.findall(r"[^\W\d_]+", s)) >= 5:
                    out.append((s.strip("#*- "), ids))
    return out


def cmd_wording(folder):
    """Hesabatın hər istinadlı sətri öz faktları ilə yanaşı: checker cümlənin faktı təhrif edib-etmədiyinə baxır."""
    rows, out = load_all(folder), []
    for line in (Path(folder) / "report.src.md").read_text(encoding="utf-8").splitlines():
        ids = dict.fromkeys(x.strip() for m in REF_RE.finditer(line) for x in m.group(1).split(","))
        facts = [{k: str(rows[i].get(k) or "")[:300] for k in ("id", "claim", "value", "unit", "period", "quote", "formula")} for i in ids if i in rows]
        if facts:
            out.append({"text": line, "facts": facts})
    for s in load(Path(folder) / "sintez.json") if (Path(folder) / "sintez.json").exists() else []:
        out.append({"text": "NƏTİCƏ: %s | SƏBƏB: %s | ƏKS TƏRƏF: %s | HÖKM: %s" % tuple(str(s.get(k) or "") for k in ("conclusion", "cause", "conflict", "verdict")),
                    "facts": [{k: str(rows[i].get(k) or "")[:300] for k in ("id", "claim", "value", "unit", "period", "quote", "formula")} for i in s.get("facts") or [] if i in rows]})
    for text, ids in bare_verdicts((Path(folder) / "report.src.md").read_text(encoding="utf-8")):
        out.append({"text": "HÖKM: " + text, "section": " ".join(i for i in ids if i in rows), "facts": []})
    p = Path(folder) / "wording.json"
    write_rows(p, [dict(x, facts=[{k: v for k, v in f.items() if v} for f in x["facts"]]) for x in out])
    print("yazıldı: %s, %d sətir" % (p, len(out)))
    return 0


def loose_numbers(seg):
    """Cümlədəki yoxlanmalı ədədlər: illər və ölçü vahidi olmayan kiçik saylar (3 addım) sayılmır."""
    s, out = SKIP_NUM.sub(" ", REF_RE.sub(" ", seg)), []
    s = re.sub(r"^\s*(?:[-*]\s+|\d+[.)]\s+|#+.*$)", " ", s)
    for m in V.NUM_RE.finditer(V.to_ascii(s)):
        raw, rest, scale = m.group(), s[m.end():m.end() + 10], V.scale_at(V.to_ascii(s), m.end())
        if re.search(r"[^\W\d_]$", s[:m.start()]):   # Q3, B2B
            continue
        plain = re.fullmatch(r"\d+", raw)
        if plain and (1900 <= int(raw) <= 2100 and not scale and not V._CUR.match(s, m.end()) or (int(raw) <= 12 and not scale and not re.match(r"\s*(?:%|faiz|percent|процент)", rest))):
            continue
        out.append((raw, scale))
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


def fits(n, scale, pool, text):
    """Cümlədəki ədəd istinad edilən faktlardan birinə uyğundurmu (yuvarlaqlaşdırma və 562 700 = 562,7 min olar, 24,1 mln ≠ 24,1 mlrd)."""
    for r in pool:
        v = to_num(r.get("value"))
        if v is None:
            continue
        theirs = V.scale_at(" " + str(r.get("unit") or ""), 0) or next(iter(scales(V.raw_numbers(str(r["value"]))[0], str(r.get("quote") or "")) - {None}), None)
        if close(n, v):
            if not scale or not theirs or scale == theirs:
                return True
        elif scale or theirs:
            if close(n, v * SCALE.get(theirs, 1) / SCALE.get(scale, 1)):
                return True
    same = [r for r in pool if to_num(r.get("value")) is not None and close(n, to_num(r["value"]))]
    return not same and num_in(n, text)


def audit(src, rows):
    """Bloklamayan xəbərdarlıqlar: linksiz rəqəm, istinadla uyğun gəlməyən rəqəm."""
    nolink, differ = [], []
    for seg, ids in segments(src):
        nums = loose_numbers(seg)
        if not nums or "own" in ids:
            continue
        cited = [rows[i] for i in ids if i in rows]
        if not cited:
            nolink.append(([n for n, _ in nums], seg))
            continue
        pool = cited + [rows[x] for r in cited if r.get("kind") == "calc" for x in ID_RE.findall(str(r.get("formula"))) if x in rows]
        text = " \n ".join(str(r.get(k) or "") for r in pool for k in ("value", "quote", "unit", "period", "formula"))   # claim yoxlanmayıb, ona görə yoxdur
        bad = [n for n, sc in nums if not fits(n, sc, pool, text)]
        years = set(YEAR_RE.findall(SKIP_NUM.sub(" ", REF_RE.sub(" ", seg)))) - {n for n, _ in nums}
        have = set(YEAR_RE.findall(" ".join(str(r.get(k) or "") for r in pool for k in ("period", "quote", "claim"))))
        if years and have and not years & have:
            bad += sorted(years)
        if bad:
            differ.append((bad, seg))
    return nolink, differ


def cmd_render(path, lang):
    path = Path(path)
    src, rows = path.read_text(encoding="utf-8"), load_all(path.parent)
    head, chk, calc_word, line = LABELS[lang]
    order, cited = {}, {}
    if not path.name.endswith(".src.md"):
        raise ValueError("fayl adı .src.md ilə bitməlidir")
    out_path = path.with_name(path.name[:-len(".src.md")] + ".md")
    unknown = sorted({x.strip() for m in REF_RE.finditer(src) for x in m.group(1).split(",")} - set(rows) - {"own"})
    if unknown:
        print("✘ naməlum id: %s. `evidence.py table %s` ilə bax" % (", ".join(unknown), path.parent))
        return 1

    def link(r):
        u = str(r.get("url") or "")
        k = order.setdefault(u, len(order) + 1)
        return "[[%d]](%s)%s" % (k, u.replace(" ", "%20").replace("(", "%28").replace(")", "%29"), "" if r["status"] == "ok" else "°")

    def sub(m):
        out = []
        for i in (x.strip() for x in m.group(1).split(",")):
            if i == "own":
                continue
            r = cited[i] = rows[i]
            if r.get("kind") == "calc":
                src_links = ", ".join(dict.fromkeys(map(link, leaves(r, rows))))
                out.append("(%s%s%s)" % (calc_word, "" if r["status"] == "calc_ok" else "°", ": " + src_links if src_links else ""))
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
    out_path.write_text(body, encoding="utf-8")
    cell = lambda s: str(s or "").replace("|", "/").replace("\n", " ")
    ev = ["| id | № | Claim | Value | Period | Quote / formula | Link | Status |", "|---|---|---|---|---|---|---|---|"]
    for i, r in rows.items():
        u = str(r.get("url") or "")
        ev.append("| %s | %s | %s | %s | %s | %s | %s | %s |" % (i, order.get(u, "") if i in cited else "", cell(r.get("claim")), cell("%s %s" % (r.get("value", ""), r.get("unit", ""))),
                                                              cell(r.get("period")), cell(r.get("formula") or r.get("quote")), u, r["status"]))
    path.with_name("evidence.md").write_text("\n".join(ev) + "\n", encoding="utf-8")
    nolink, differ = audit(src, rows)
    print("yazıldı: %s\n%s" % (out_path, check))
    for title, items in (("LİNKSİZ RƏQƏM (istinad əlavə et və ya öz fərziyyəndirsə [[own]] yaz)", nolink), ("İSTİNADLA UYĞUN GƏLMİR (rəqəmi və ya istinadı düzəlt)", differ)):
        if items:
            print("⚠ %s: %d" % (title, len(items)))
            for nums, seg in items[:20]:
                print("   %s | %s" % (", ".join(nums), seg.strip()[:150]))
    weak = [r for r in cited.values() if WEAK_RE.search(str(r.get("url") or ""))]
    if weak:
        print("ZƏİF MƏNBƏ (ensiklopediya, forum, bloq): %d. İlkin sənədlə əvəz et; yoxdursa, cümlədə mənbənin növünü de və qərarı ona söykəmə" % len(weak))
        for r in weak:
            print("   %s | %s | %s" % (r["id"], V.host_of(str(r["url"])), str(r.get("claim"))[:110]))
    if absent_open(path.parent):
        print("⚠ YOXLANMAMIŞ \"TAPILMADI\": %d cümlə. absent.json yaz, `evidence.py absent %s`" % (len(absent_open(path.parent)), path.parent))
    if (path.parent / "plan.json").exists():
        lost = [str(s.get("conclusion"))[:110] for s in load(path.parent / "sintez.json") if not set(s.get("facts") or []) & set(cited)] if (path.parent / "sintez.json").exists() else []
        for x in gate(path.parent) + ["SİNTEZ | %s | hesabatda yoxdur" % x for x in lost]:
            print("⚠ " + x)
        for r in load(path.parent / "plan.json"):
            ids = set(r.get("facts") or []) | set(plan_facts(r, rows))
            if r.get("kind") == "route" and not r.get("skip") and ids and not ids & set(cited):
                print("⚠ YOL HESABATDA YOXDUR: %s | hökm: %s. Cədvələ yaz, işləmirsə, səbəbi ilə" % (str(r.get("item"))[:110], r.get("result")))
        if (path.parent / "challenge.json").exists():
            for c in load(path.parent / "challenge.json"):
                if c.get("effect") in ("overturns", "limits") and c.get("id") in rows and c["id"] not in cited:
                    print("⚠ ƏKS SÜBUT HESABATDA YOXDUR: %s | %s | %s" % (c["id"], str(rows[c["id"]].get("claim"))[:110], str(c.get("why"))[:90]))
        idle = idle_sections(src, load(path.parent / "sintez.json")) if (path.parent / "sintez.json").exists() else []
        if idle:
            print("NƏTİCƏYƏ BAĞLANMAYAN BÖLMƏ: %d. Hər biri üçün: hansı hökmü dəyişir? Dəyişirsə, nəticəni sintez.json-a yaz və bölmədə de; dəyişmirsə və istifadəçi soruşmayıbsa, 1–2 cümləyə yığ və ya çıxar" % len(idle))
            for h, w in idle:
                print("   %s (%d söz)" % (h[:100], w))
    unused = [r for i, r in rows.items() if i not in cited and r["status"] in GOOD]
    if unused:
        print("HESABATA DÜŞMƏYƏN təsdiqlənmiş fakt: %d / %d. Hər birinə bax: suala aiddirsə, uyğun cümləyə və ya cədvələ əlavə et" % (len(unused), len(rows)))
        for r in unused:
            print("   %s | %s %s | %s" % (r["id"], r.get("value", ""), r.get("unit", ""), str(r.get("claim"))[:110]))
    return 0


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    sp.add_parser("verify").add_argument("path")
    sp.add_parser("table").add_argument("folder")
    sp.add_parser("context").add_argument("folder")
    sp.add_parser("wording").add_argument("folder")
    sp.add_parser("gate").add_argument("folder")
    sp.add_parser("map").add_argument("folder")
    sp.add_parser("challenge").add_argument("folder")
    sp.add_parser("risks").add_argument("folder")
    sp.add_parser("absent").add_argument("folder")
    for c in ("against", "recall"):
        p = sp.add_parser(c)
        p.add_argument("folder")
        p.add_argument("terms", nargs="+")
    p = sp.add_parser("render")
    p.add_argument("path")
    p.add_argument("--lang", default="en", choices=sorted(LABELS))
    a = ap.parse_args()
    try:
        return cmd_risks(a.folder) if a.cmd == "risks" else cmd_absent(a.folder) if a.cmd == "absent" else cmd_verify(a.path) if a.cmd == "verify" else cmd_table(a.folder) if a.cmd == "table" else cmd_context(a.folder) if a.cmd == "context" else cmd_wording(a.folder) if a.cmd == "wording" else cmd_gate(a.folder) if a.cmd == "gate" else cmd_map(a.folder) if a.cmd == "map" else cmd_challenge(a.folder) if a.cmd == "challenge" else cmd_against(a.folder, a.terms) if a.cmd == "against" else cmd_recall(a.folder, a.terms) if a.cmd == "recall" else cmd_render(a.path, a.lang)
    except (OSError, ValueError) as e:
        print("✘ %s" % e)
        return 1


if __name__ == "__main__":
    sys.exit(main())
