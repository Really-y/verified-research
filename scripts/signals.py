"""Bloklamayan siqnallar: hesabatı heç vaxt rədd etmir, quality.md-də insana və çıxışda agentə göstərilir.

1. İtmiş faktlar: əvvəlki renderdə istinad edilən, indi src.md-də və ya findings.json-da olmayan tapıntılar.
2. Üstünlük dərəcəsi ("ən yüksək ..."): cümlədəki dəyərlə hesabatın öz tapıntılarının ziddiyyəti.
3. Yekun sətri: nə yoxlanıb, nə yoxlanmayıb.

Real auditlərdə qalan səhvlər rəqəmdə yox, ifadədə və buraxılmış faktdadır; bunların hökmünü insan verir.
"""
import json
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_report as V  # noqa: E402
import extract_claims as EC  # noqa: E402

SUMMARY_HEAD = "NƏ YOXLANIB, NƏ YOXLANMAYIB:"


def _by_id(findings):
    return {str(f["id"]): f for f in (findings if isinstance(findings, list) else [])
            if isinstance(f, dict) and f.get("id") not in (None, "")}


# ---------- 1. itmiş faktlar ----------
def history_path(stem):
    """reports/.<ad>.history.json. Nöqtə ilə başladığı üçün hook-un hash-ına və yan fayl axtarışına düşmür.
    shortcut: hesabatın adı dəyişəndə tarixçə köçmür (siqnal itir, yanlış xəbərdarlıq yaranmır)."""
    stem = Path(stem)
    return stem.with_name("." + stem.name + ".history.json")


def read_history(stem):
    try:
        d = json.loads(history_path(stem).read_text(encoding="utf-8"))
        cited = d.get("cited") if isinstance(d, dict) else None
    except (OSError, ValueError):
        return {}
    return {k: v for k, v in cited.items() if isinstance(v, dict)} if isinstance(cited, dict) else {}


def cited_ids(src, findings):
    """Oxucunun gördüyü tapıntılar: {{f:}}, {{fu:}}, {{key_table}} və {{caveats}} ilə açılanlar.
    HTML şərhindəki token sayılmır: oxucu onu görmür."""
    src = V.drop_comments(src)
    ids = set(EC.FINDING_TOKEN_RE.findall(src))
    if V.KT_TOKEN.search(src):
        ids |= {i for i, f in _by_id(findings).items() if f.get("key")}
    if V.CAV_TOKEN.search(src):
        singles, groups = V.caveat_findings(findings)
        ids |= {str(f.get("id")) for f in singles + [f for g in groups for f in g["findings"]]}
    return ids & set(_by_id(findings))


def record_history(stem, src, findings):
    """Uğurlu renderdən sonra çağırılır. Göstərici və dəyər də saxlanır ki, silinmiş tapıntının adı deyilə bilsin.
    shortcut: eyni id başqa fakta verilsə, köhnə fakt itmiş sayılmır (merge_findings mövcud id-ləri dəyişmir)."""
    hist, by = read_history(stem), _by_id(findings)
    for i in sorted(cited_ids(src, findings)):
        hist[i] = {k: by[i].get(k) for k in ("indicator", "value", "unit", "period")}
    history_path(stem).write_text(json.dumps({"cited": hist}, ensure_ascii=False, indent=1), encoding="utf-8")


def _identity(f):
    ind = str(f.get("indicator") or "")
    return V._indicator_tokens(ind), re.findall(r"\d+", ind), V.norm_num(str(f.get("value") or "")), str(f.get("period") or "").strip()


def lost_facts(stem, src, findings, coverage=None):
    """[(mətn, səbəb)]. Səbəb coverage.json-da yazılır: "dropped": {"<id>": "niyə çıxarıldı"}."""
    hist, by = read_history(stem), _by_id(findings)
    now = cited_ids(src, findings)
    superseded = V._superseded_ids((findings if isinstance(findings, list) else []) + [{"id": i} for i in hist])
    shown = [_identity(by[i]) for i in now]
    dropped = coverage.get("dropped") if isinstance(coverage, dict) else None
    dropped = dropped if isinstance(dropped, dict) else {}
    out = []
    for i, f in hist.items():
        if i in now or i in superseded or _identity(f) in shown:   # sonuncu: yalnız id-si dəyişib
            continue
        reason = re.sub(r"\s+", " ", str(dropped.get(i) or "")).strip()
        out.append(("%s%s, %s" % (V._conflict_part(dict(f, id=i)), " (%s)" % f["period"] if f.get("period") else "",
                                  "hesabatda istinad edilmir" if i in by else "findings.json-dan da silinib"),
                    reason if len(reason) >= V.MIN_NOTE else ""))
    return out


# ---------- 2. üstünlük dərəcəsi ----------
# (istiqamət, səviyyə sifətidirmi, ifadə). "Səviyyə" sifəti (yüksək, highest) rəqəmin özünə aiddir; "böyük" / "largest"
# isə çox vaxt başqa şeyə aid olur ("ən böyük bankda faiz 12%"), ona görə yalnız göstəricinin adından əvvəl sayılır.
_SUP = [(s, lvl, re.compile(r"(?<![\w-])(?:%s)(?![\w-])" % p)) for s, lvl, p in (
    (-1, True, r"(?:rekord|рекордно)[ -](?:dərəcədə )?(?:aşağı|düşük|низк\w*)|record[ -]low"),
    (1, True, r"ən yüksə[ky]\w*|en yükse[kğ]\w*|highest|rekord|record[ -]high|maksimum|maksimal|maximum|"
              r"сам\w+ высок\w*|наивысш\w*|наибольш\w*|максимальн\w*|максимум|рекордн\w*"),
    (-1, True, r"ən aşağı\w*|en düşü[kğ]\w*|lowest|minimum|minimal|сам\w+ низк\w*|наименьш\w*|минимальн\w*|минимум"),
    (1, False, r"ən (?:böyük|çox|iri|bahalı)|en (?:büyük|çok|pahalı)|largest|biggest|greatest|the most|"
               r"сам\w+ (?:больш|крупн|дорог)\w*|крупнейш\w*"),
    (-1, False, r"ən (?:az|kiçik|ucuz)|en (?:az|küçük|ucuz)|smallest|fewest|cheapest|сам\w+ (?:маленьк|дешев|дешёв)\w*"))]
# Cümlə birincilik iddiası deyil və ya şərtlidir: "ən böyüklərdən biri", "ikinci ən yüksək", "ən azı", inkar, ehtimal
_SUP_SKIP = re.compile(
    r"\bbiri(?:dir|si)?\b|\bone of\b|\bamong the (?:most|largest|biggest|highest|lowest|smallest|greatest)\b|"
    r"\bод(?:ин|на|но|ним|ной|ного) из\b|\bв числе\b|\btop\b|\bən az(?:ı|ından)\b|\ben azından\b|\bat (?:least|most)\b|"
    r"\b(?:second|third|fourth|fifth|ikinci|üçüncü|dördüncü|beşinci|втор\w+|треть\w+)\b|\d(?:nd|rd|th)\b|"
    r"\bdeyil\w*|\bdeğil\w*|\bnot\b|n['’]t\b|\bне\b|\bнет\b|\b(?:əvvəlki|previous|former|önceki|прежн\w+|предыдущ\w+)\b|"
    r"\b(?:almost|nearly|почти|neredeyse|could|might|может|olabilir)\b|\bdemək olar\b|\bola bil\w+")
_GENERIC_HEAD = ("göstərici", "dəyər", "rəqəm", "nəticə", "səviyyə", "hədd", "value", "figure", "level", "result", "high",
                 "показател", "значени", "уров", "результат", "gösterge", "değer", "seviye", "rakam")
_RANK_WORDS = {"rank", "ranking", "yer", "yeri", "sıra", "sırası", "mövqe", "mövqeyi", "место", "позиция"}   # kiçik ədəd yaxşıdır
_ALL_TIME = re.compile(r"\b(?:tarix(?:də|ində|inin)|bütün (?:dövr|zaman)\w*|indiyədək|ever|all[- ]time|in history|on record|"
                       r"за вс[юеё] (?:историю|время)|в истории|tüm zaman\w*|tarih(?:te|in)\w*|rekord|record[ -](?:high|low)|рекорд\w*)\b")
_SINCE = re.compile(r"\bsince\b|\bbəri\b|\bberi\b")
_WORLD = re.compile(r"\bdünyada\b|\bdünya üzrə\b|\bin the world\b|\bworldwide\b|\bglobally\b|\bв мире\b|\bdünyanın\b")
_COUNTRIES = ("ölkələr", "countries", "стран", "ülkeler")
_AMONG_BEFORE = re.compile(r"([^,;:()\x00]*)\b(?:arasında|sırasında|içində|içinde)\b")
_AMONG_AFTER = re.compile(r"\b(?:among|среди|out of|из всех|of all)\b([^,;:()\x00]*)")
_AMONG_OK = {"bütün", "tüm", "bu", "all", "the", "these", "всех", "этих", "is", "are",
             "illər", "years", "ci", "cı", "cu", "cü"}
_CLAUSE = re.compile(r"[;,]|\b(?:və|amma|lakin|isə|and|but|while|whereas|и|а|но|ve|ama|ise)\b")
# İlli kod (CVE-2025-30693) ayrıca obyektin nömrəsidir: il kodun özündədir, tapıntının dövrü isə yalnız dərc tarixidir
_YEAR_CODE = re.compile(r"\b([^\W\d_]{2,})-((?:19|20)\d{2})-\d{3,}\b")
_PERIOD_FILLER = {"il", "ili", "ildə", "ilin", "cü", "ci", "cı", "cu", "year", "fy", "г", "год", "yıl", "yılı"}
_SUP_ROUND = 0.005   # yuvarlaqlaşdırma fərqi (57,4 mlrd və 57 432 mln) ziddiyyət deyil


def _fold(s):
    return unicodedata.normalize("NFC", str(s or "")).casefold().replace("i\u0307", "i")


def _same_word(w, t):
    """Şəkilçili eyni söz: "qiyməti" / "qiymət", "importer" / "imports"."""
    n = min(5, len(w), len(t))
    return n >= 3 and w[:n] == t[:n]


def _sup_card(f):
    """Müqayisə kartı; müqayisəsi birmənalı olmayan tapıntı üçün None."""
    val, bad = V._angle_base_value(f)
    unit = V._unit_key_scale(f.get("unit"))[0]
    if val is None or bad or val < 0 or V._angle_range_bounds(f) is not None:   # mənfidə "ən böyük azalma" istiqaməti dəyişir
        return None
    ind = _fold(f.get("indicator"))
    codes = [m.group(2) for m in _YEAR_CODE.finditer(ind)]
    ind = _YEAR_CODE.sub(r"\1", ind)
    bare = ind
    for _s, _l, rx in _SUP:
        bare = rx.sub(" ", bare)
    country = V._conflict_country(f)
    toks = {t for t in V._indicator_tokens(bare)
            if not any(c == country and t.startswith(a) for a, c in V._CONFLICT_COUNTRY_ALIASES.items())}
    if (toks | set(unit.split())) & _RANK_WORDS:
        return None
    years = V._period_years(f)
    rest = [t for t in re.findall(r"\w+", _fold(f.get("period"))) if t not in years and t not in _PERIOD_FILLER]
    # rəqəmlər də mənanı dəyişir: "15–24 yaş" və "25–64 yaş", "CVSS 3.1" və "CVSS 4.0"
    return {"value": val, "unit": unit, "toks": toks, "digits": sorted(re.findall(r"\d+", bare)), "sup": bare != ind,
            "country": country, "years": {int(y) for y in years or codes}, "rest": rest, "code": bool(codes),
            "text": ind, "estimate": f.get("type") == "estimate"}


def _comparable(a, b, sent, scope_years, span):
    """b tapıntısı a haqqındakı iddianın əhatə etdiyi dəstdədirmi. Şübhə varsa: xeyr."""
    if a["unit"] != b["unit"] or a["digits"] != b["digits"] or a["estimate"] != b["estimate"]:
        return False
    if not V._indicator_similar(a["toks"], b["toks"]):
        return False
    if a["country"] != b["country"]:
        both = all(re.fullmatch(r"[A-Z]{2}", c["country"]) and c["country"] != "EU" for c in (a, b))
        if not both or not (_WORLD.search(sent) or any(w in _COUNTRIES for w in re.findall(r"\w+", sent))):
            return False
    if b["code"] and (a["code"] or a["sup"]):
        if scope_years:
            return bool(b["years"]) and b["years"] <= scope_years and a["years"] <= scope_years
        return a["code"] or b["years"] <= a["years"]
    if a["code"] or b["code"]:
        return False
    if (a["years"], a["rest"]) == (b["years"], b["rest"]):
        return bool(a["years"] or a["rest"])
    if a["rest"] or b["rest"] or len(a["years"]) != 1 or len(b["years"]) != 1:
        return False   # rüb, ay və çoxillik dövr illik rəqəmlə müqayisə olunmur
    ya, yb = next(iter(a["years"])), next(iter(b["years"]))
    if span:
        return span[0] <= yb <= span[1] and span[0] <= ya <= span[1]
    return bool(_ALL_TIME.search(sent)) and yb <= ya   # rekord öz ilinə qədər olanlarla müqayisə olunur


def _year_span(sent, sent_years, a_years):
    """Cümlənin əhatə etdiyi illər: "{{y:2019–2024}}", "{{y:2019}}–{{y:2024}}", "{{y:2019}}-dan bəri"."""
    m = re.search(r"\b((?:19|20)\d{2})\s*[–—-]\s*((?:19|20)\d{2})\b", _YEAR_CODE.sub(" ", sent))
    if m:
        return int(m.group(1)), int(m.group(2))
    if len(sent_years) == 1 and _SINCE.search(sent) and a_years:
        return min(sent_years), max(a_years)
    return None


def _claims_top(clause, sent, a):
    """Cümlə hissəsindəki üstünlük dərəcəsi məhz bu tapıntının göstəricisinə aiddirsə +1 / -1, deyilsə 0."""
    hits = [(m, s, lvl) for s, lvl, rx in _SUP for m in rx.finditer(clause)]
    hits = [h for h in hits if not any(o is not h and o[0].start() <= h[0].start() and h[0].end() < o[0].end() for o in hits)]
    if len(hits) != 1:
        return 0
    m, sign, level = hits[0]
    names = a["toks"] | set(a["unit"].split())
    known = lambda w: any(_same_word(w, t) for t in names)
    # "istismar olunan boşluqlar arasında ən yüksək": tapıntıda görünməyən məhdudiyyət, müqayisə dəsti bilinmir
    for g in [x.group(1) for x in _AMONG_BEFORE.finditer(sent)] + [x.group(1) for x in _AMONG_AFTER.finditer(sent)]:
        for _s, _l, rx in _SUP:
            g = rx.sub(" ", g)
        if any(not known(w) and w not in _AMONG_OK and w not in _COUNTRIES for w in re.findall(r"[^\W\d_][\w-]*", g)):
            return 0
    head = re.match(r"[\s\"'«“”(]*([^\W\d_][\w-]*)", clause[m.end():])
    word = head.group(1) if head else ""
    turkic = m.group().startswith(("ən ", "en "))
    if word and known(word):
        # "ən böyük bankda / bankın ...": üstünlük sahibə aiddir, rəqəm isə başqa göstəricidir
        oblique = turkic and word not in names and re.search(r"(?:d[əae]|[ıiuü]n)$", word)
        return 0 if oblique else sign
    predicate = bool(re.search(r"(?:dır|dir|dur|dür|tır|tir|yi|ği)$", m.group())) or (not word and "\x00" not in clause[m.end():])
    if level and (predicate or word.startswith(_GENERIC_HEAD)) and any(known(w) for w in re.findall(r"[^\W\d_][\w-]*", clause)):
        return sign
    return 0


def _scoped_sentences(src):
    """(cümlə, abzasın və ən yaxın başlığın illəri). Cədvəl sətirləri buraxılır: "ən yüksək" sütun adı hər sətrə aiddir."""
    src = re.sub(r"(?m)^\s*\|.*$", "", V.drop_comments(src))
    head = ""
    for part in re.split(r"(?m)^(#+ .*)$", src):
        if part.startswith("#"):
            head = part
        for block in EC.body_blocks(part):
            years = {int(y) for y in V.REPORT_YEAR_RE.findall(_YEAR_CODE.sub(" ", head + " " + block))}
            for s in EC.split_sentences(block):
                yield s, years


def superlative_warnings(src, findings):
    """"Ən yüksək CVE balı 8,8-dir", amma tapıntılarda 9,1 var. Dəqiqlik əhatədən vacibdir: şübhəli müqayisədə susur.
    shortcut: adları fərqli obyektlər ("A bankının aktivləri" / "B bankının aktivləri") müqayisə olunmur, çünki ad fərqini
    məna fərqindən ("aktiv subyektlər" / "qeydiyyatda olan subyektlər") ayıran etibarlı əlamət yoxdur."""
    by = _by_id(findings)
    gone = V._superseded_ids(findings)
    cards = {i: c for i, f in by.items() if i not in gone and (c := _sup_card(f))}
    out = []
    for raw, block_years in _scoped_sentences(src):
        ids = list(dict.fromkeys(EC.FINDING_TOKEN_RE.findall(raw)))
        if not ids:
            continue
        names = [n.strip() for n in V.N_TOKEN.findall(raw)]
        text = V.N_TOKEN.sub(lambda m: m.group(1), raw)
        sent_years = {int(y) for y in V.REPORT_YEAR_RE.findall(" ".join(V.Y_TOKEN.findall(raw)))}
        text = V.Y_TOKEN.sub(lambda m: m.group(1), text)
        text = EC.FINDING_TOKEN_RE.sub(lambda m: "\x00%d\x00" % ids.index(m.group(1)), text)
        sent = _fold(re.sub(r"[*_`]+|\]\([^)]*\)|\[", "", text))
        if _SUP_SKIP.search(sent):
            continue
        for clause in _CLAUSE.split(sent):
            toks = set(re.findall(r"\x00(\d+)\x00", clause))
            fid = ids[int(next(iter(toks)))] if len(toks) == 1 else None
            a = cards.get(fid)
            sign = _claims_top(clause, sent, a) if a else 0
            if not sign:
                continue
            # {{n:8.4}} kimi rəqəmli ad tapıntının adında yoxdursa, iddianın məhdudiyyəti ola bilər
            if any(re.search(r"\d", n) and not _YEAR_CODE.search(n) and _fold(n) not in a["text"] for n in names):
                continue
            span = _year_span(sent, sent_years, a["years"])
            scope = set(range(span[0], span[1] + 1)) if span else (sent_years or block_years)
            worse = [(c["value"] * sign, i) for i, c in cards.items()
                     if i not in ids and (c["value"] - a["value"]) * sign > _SUP_ROUND * abs(a["value"])
                     and _comparable(a, c, sent, scope, span) and not V._corr_linked(by[fid], by[i])
                     and not (V._discrepancy_note_ok(by[fid]) and V._discrepancy_note_ok(by[i]))]
            if worse:
                g = by[max(worse)[1]]
                out.append("\"%s\": istinad %s, amma öz tapıntılarında %s dəyər var: %s%s. İddianı düzəlt və ya əhatəsini "
                           "(dövr, ölkə, dəst) cümlədə yaz" % (EC.render_sentence(raw, by)[:200], V._conflict_part(by[fid]),
                                                               "daha böyük" if sign > 0 else "daha kiçik",
                                                               V._conflict_part(g), V._caveat_meta(g)))
    return list(dict.fromkeys(out))


# ---------- 3. yekun sətri ----------
def summary_line(st, cov, findings, attr=None, lost=(), superlatives=(), archived=(), problems=0):
    """Bir sətirlik sadə yekun: yoxlayıcının artıq bildiyi saylar. Sıfır olan bəndlər yazılmır; hesabatın bütövlükdə
    doğru olduğu deyilmir."""
    attr = attr or {}
    archived = set(archived) | {V.strip_text_fragment(f["source_url"]) for f in findings if isinstance(f, dict)
                                and f.get("source_url") and V.origin_host(f["source_url"]) != V.host_of(f["source_url"])}
    silent = sum(1 for _t, reason in lost if not reason)
    items = [
        (problems, "həll olunmamış yoxlama problemi: %d" % problems),
        (st.get("facts"), "öz mənbəsində tapılan fakt: %d/%d" % (st.get("on_source", 0), st.get("facts", 0))),
        (st.get("fc_total"), "mənasını fact-checker agentinin təsdiqlədiyi əsas rəqəm: %d/%d" % (st.get("fc_ok", 0), st.get("fc_total", 0))),
        (attr.get("weak"), "sitatın tam dəstəkləmədiyi cümlə: %d" % attr.get("weak", 0)),
        (attr.get("unjudged"), "sitatla tutuşdurulmamış cümlə: %d" % attr.get("unjudged", 0)),
        (st.get("estimates"), "təxmin (mənbədən yox, hesablamadan): %d" % st.get("estimates", 0)),
        (cov["partial"] + cov["not_found"], "cavabsız və ya yarımçıq qalan bölmə: %d" % (cov["partial"] + cov["not_found"])),
        (len(lost), "əvvəlki versiyada olub indi olmayan fakt: %d%s" % (len(lost), " (səbəbi yazılmayıb: %d)" % silent if silent else "")),
        (len(superlatives), "öz tapıntıları ilə ziddiyyətli \"ən ...\" iddiası: %d" % len(superlatives)),
        (len(archived), "canlı yox, arxiv nüsxəsindən oxunan səhifə: %d" % len(archived))]
    return "%s %s. Nəticə və tövsiyələr mühakimədir, skript onları yoxlamır." % (
        SUMMARY_HEAD, "; ".join(t for n, t in items if n) or "yoxlanmış fakt yoxdur")
