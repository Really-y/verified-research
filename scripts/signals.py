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


def cited_ids(src, findings, caveats=True):
    """Oxucunun gördüyü tapıntılar: {{f:}}, {{fu:}}, {{key_table}} və (caveats=True) {{caveats}} ilə açılanlar.
    HTML şərhindəki token sayılmır: oxucu onu görmür."""
    src = V.drop_comments(src)
    ids = set(EC.FINDING_TOKEN_RE.findall(src))
    if V.KT_TOKEN.search(src):
        ids |= {i for i, f in _by_id(findings).items() if f.get("key")}
    if caveats and V.CAV_TOKEN.search(src):
        singles, groups = V.caveat_findings(findings)
        ids |= {str(f.get("id")) for f in singles + [f for g in groups for f in g["findings"]]}
    return ids & set(_by_id(findings))


def record_history(stem, src, findings):
    """Uğurlu renderdən sonra çağırılır. Göstərici və dəyər də saxlanır ki, silinmiş tapıntının adı deyilə bilsin;
    supersedes isə ona görə ki, a -> b -> c zəncirində b silinəndə a itmiş sayılmasın.
    {{caveats}} tarixçəyə yazılmır: ikinci mənbə tapılan rəqəm ordan özü çıxır, bu itki deyil.
    shortcut: eyni id başqa fakta verilsə, köhnə fakt itmiş sayılmır (merge_findings mövcud id-ləri dəyişmir)."""
    hist, by = read_history(stem), _by_id(findings)
    for i in sorted(cited_ids(src, findings, caveats=False)):
        hist[i] = {k: by[i][k] for k in ("indicator", "value", "unit", "period", "country", "supersedes") if by[i].get(k) is not None}
    history_path(stem).write_text(json.dumps({"cited": hist}, ensure_ascii=False, indent=1), encoding="utf-8")


def _period_rest(f):
    """Dövrün ildən başqa hissəsi, ay birinci və vahid yazılışda: "2025-ci il" -> [], "2025-01" və "yanvar 2025" -> ["ay1"],
    "21.01.2025" -> ["ay1", "21"]."""
    years, per = V._period_years(f), _fold(f.get("period"))
    per = re.sub(r"\b(\d{1,2})\.(\d{1,2})\.((?:19|20)\d{2})\b", r"\3-\2-\1", per)
    per = re.sub(r"\b((?:19|20)\d{2})-(0?[1-9]|1[0-2])(?!\d)", lambda m: "%s ay%d" % (m[1], int(m[2])), per)
    per = re.sub(r"\bfy(?=\d)", "", per)
    toks = [_MONTHS.get(t, t) for t in re.findall(r"\w+", per) if t not in years and t not in _PERIOD_FILLER]
    return sorted((t.lstrip("0") or t for t in toks), key=lambda t: not t.startswith("ay"))


def _same_fact(f, g):
    """Yalnız id-si və ya yazılışı dəyişib: "1 234" / "1,234", "2025" / "2025-ci il"."""
    key = lambda x: (V._indicator_tokens(x.get("indicator")), re.findall(r"\d+", str(x.get("indicator") or "")),
                     V._period_years(x), _period_rest(x), V._unit_key_scale(x.get("unit")), V._conflict_country(x))
    return key(f) == key(g) and bool(V.canon(f.get("value") or "") & V.canon(g.get("value") or ""))


def lost_facts(stem, src, findings, coverage=None):
    """[(mətn, səbəb)]. Səbəb coverage.json-da yazılır: "dropped": {"<id>": "niyə çıxarıldı"}."""
    hist, by = read_history(stem), _by_id(findings)
    now = cited_ids(src, findings)
    superseded = V._superseded_ids((findings if isinstance(findings, list) else []) + [dict(f, id=i) for i, f in hist.items()])
    dropped = coverage.get("dropped") if isinstance(coverage, dict) else None
    dropped = dropped if isinstance(dropped, dict) else {}
    out = []
    for i, f in hist.items():
        if i in now or i in superseded or any(_same_fact(f, by[j]) for j in now):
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
    (-1, True, r"(?:rekord|рекордно)[ -](?:dərəcədə )?(?:aşağı|düşük|низк\w*)|(?:record|all[- ]time|historic(?:al)?)[ -]low"),
    (1, True, r"ən yüksə[ky]\w*|en yükse[kğ]\w*|highest|rekord|(?:record|all[- ]time|historic(?:al)?)[ -]high|maksimum\w*|maksimal|maximum|"
              r"сам\w+ высок\w*|наивысш\w*|наибольш\w*|максимальн\w*|максимум\w*|рекордн\w*"),
    (-1, True, r"ən aşağı\w*|en düşü[kğ]\w*|lowest|minimum\w*|minimal|сам\w+ низк\w*|наименьш\w*|минимальн\w*|минимум\w*"),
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
_GENERIC_HEAD = ("göstərici", "dəyər", "rəqəm", "nəticə", "səviyyə", "hədd", "value", "figure", "level", "result",
                 "показател", "значени", "уров", "результат", "gösterge", "değer", "seviye", "rakam", "score", "puan", "балл")
# "rəqəmsal kredit": "rəqəm" ilə başlayır, amma məhdudiyyətdir
_generic = lambda w: w.startswith(_GENERIC_HEAD) and not w.startswith(("rəqəmsal", "rəqəmli", "результативн"))
_MINMAX = re.compile(r"minim|maksim|maxim|миним|максим")
_RANK_WORDS = {"rank", "ranking", "yer", "yeri", "sıra", "sırası", "mövqe", "mövqeyi", "место", "позиция"}   # kiçik ədəd yaxşıdır
_ALL_TIME = re.compile(r"\b(?:tarix(?:də|ində|inin)|bütün (?:dövr|zaman)\w*|indiyədək|ever|all[- ]time|in history|on record|"
                       r"tarixi (?:maksimum|minimum)\w*|historic(?:al)?[ -](?:high|low)|историческ\w+ (?:максимум|минимум)\w*|"
                       r"за вс[юеё] (?:историю|время)|в истории|tüm zaman\w*|tarih(?:te|in)\w*|rekord|record[ -](?:high|low)|рекорд\w*)\b")
_SINCE = re.compile(r"\bsince\b|\bbəri\b|\bberi\b|\bс (?:19|20)\d{2} год")
_WORLD = re.compile(r"\bworld['’]s\b|\bdünyada\b|\bdünya üzrə\b|\bin the world\b|\bworldwide\b|\bglobally\b|\bв мире\b|\bdünyanın\b")
_COUNTRIES = ("ölkələr", "countries", "стран", "ülkeler")
# Açıq il aralığı "2019–2024" şəklinə salınır; "in 2019 and 2024" aralıq deyil, iki ildir
_Y, _SFX = r"((?:19|20)\d{2})", r"(?:[-'’]?[^\W\d_]{1,4})?"
_YEAR_RANGES = [re.compile(p % {"y": _Y, "s": _SFX}) for p in (
    r"\bbetween %(y)s and %(y)s", r"\bfrom %(y)s (?:to|through|until) %(y)s", r"\bс %(y)s(?: года?)? (?:по|до) %(y)s",
    r"\b%(y)s%(s)s ildən %(y)s%(s)s il(?:ədək|ə (?:qədər|kimi|dək))\b",
    r"\b%(y)s%(s)s ill?[əe] %(y)s%(s)s (?:il|yılları )?arasında\b")]
# İldən kiçik dövr: cümlədə, abzasda və ya başlıqda varsa, yalnız eyni ayın / rübün tapıntıları müqayisə olunur
# (ingiliscə "may" həm də modal feildir: yalnız ay kimi işlənəndə sayılır)
_SUBYEAR = re.compile(r"\b(?:%s|may(?:da|ın\w*| ay\w*| (?:19|20)\d\d)|(?:in|of|since) may)\b|\b(?:%s)\w*|\b(?:rüb|kvartal|quarter|квартал|çeyrek|yarımil|yarıyıl|полугод)\w*|"
                      r"\b(?:q[1-4]|[1-4]q|h[12]|[12]h)(?:\d\d)?\b|\b(?:19|20)\d{2}-(?:0[1-9]|1[0-2])(?:-\d\d)?\b|\b\d{1,2}\.\d{1,2}\.(?:19|20)\d{2}\b"
                      % ("|".join(m for m in V._MON.split("|") if m != "may"), "|".join(m for m in V._MON.split("|") if len(m) > 3 and m.isalpha())))
# İddianın əhatəsini dəyişməyən sözlər. Siyahı bilərəkdən icazə siyahısıdır: burada və tapıntıda olmayan hər söz
# ("dövlət sektorunda", "in EU countries", "olan kafe") məhdudiyyət ola bilər və siqnalı susdurur.
_NEUTRAL = V._CONFLICT_STOPWORDS | set(
    # az
    "isə da də ki bu bütün hər arasında sırasında içində idi olub olmuş olmuşdur oldu olur çatıb çatmışdır çatdı edib edir təşkil "
    "yeniləmə yeniləməsi yeniləməsində update bülleten bülletenində qeydə alınıb müşahidə olunub bəri qədər dövr dövrdə dövründə dövrün tarixdə tarixində tarixinin tarixi indiyədək dünya dünyada "
    "dünyanın ölkə ölkədə illər illərdə illərin illəri ildən ilə ilədək dərəcədə "
    # en
    "is are was were be been being has have had it its this that these those there all any ever from during between since through "
    "until up out at among hit reached stood stands came recorded seen observed registered history time historic historical record "
    "world worldwide globally years period also "
    # ru
    "это был была было были составил составила составило составили составляет составляют исторический исторического достиг достигла достигло достигли равен "
    "равна среди всех этих всё все всю историю истории время мире года году годах годы лет период самый "
    # tr
    "oldu olmuş olmuştur tüm yılında yılları yıllarında tarihinde tarihte tarihin ulaştı gerçekleşti kaydedildi arasında içinde "
    "beri dünyada".split()) | set(_COUNTRIES)
_CLAUSE = re.compile(r"[;,]|\b(?:və|amma|lakin|isə|and|but|while|whereas|и|а|но|ve|ama|ise)\b")
# İlli kod (CVE-2025-30693) ayrıca obyektin nömrəsidir: il kodun özündədir, tapıntının dövrü isə yalnız dərc tarixidir
_YEAR_CODE = re.compile(r"\b([^\W\d_]{2,})-((?:19|20)\d{2})-\d{3,}\b")
_FULL_DATE = re.compile(r"\b(?:19|20)\d{2}-\d\d-\d\d\b|\b\d{1,2}\.\d{1,2}\.(?:19|20)\d{2}\b")
_MONTHS = {w: "ay%d" % n for n, ws in enumerate((
    "yanvar january jan январь января ocak", "fevral february feb февраль февраля şubat", "mart march mar март марта",
    "aprel april apr апрель апреля nisan", "may май мая mayıs", "iyun june jun июнь июня haziran", "iyul july jul июль июля temmuz",
    "avqust august aug август августа ağustos", "sentyabr september sep sept сентябрь сентября eylül",
    "oktyabr october oct октябрь октября ekim", "noyabr november nov ноябрь ноября kasım",
    "dekabr december dec декабрь декабря aralık"), 1) for w in ws.split()}
_PERIOD_FILLER = {"il", "ili", "ildə", "ilin", "cü", "ci", "cı", "cu", "year", "fy", "г", "год", "yıl", "yılı"}
_NEUTRAL |= _PERIOD_FILLER
_SUFFIX = re.compile(r"(?:l[əea]r)?(?:(?:[nsy]?[ıiuü])?(?:n?[ıiuü]n)?|[nsy]?[aəe]|(?:s?[ıiuü]n?)?d[aəe]n?|(?:s?[ıiuü])?[dt][ıiuü]r)|e?s|[а-яё]{1,2}")
_SUP_ROUND = 0.005   # yuvarlaqlaşdırma fərqi (57,4 mlrd və 57 432 mln) ziddiyyət deyil


def _fold(s):
    return unicodedata.normalize("NFC", str(s or "")).casefold().replace("i\u0307", "i")


def _same_word(w, t):
    """Şəkilçili eyni söz: "qiyməti" / "qiymət", "boşluğu" / "boşluq"; "interest" / "international" isə fərqli sözlərdir."""
    t, w = sorted((w, t), key=len)
    n = len(t)
    if n < 5:   # qısa sözdə qalan hissə yalnız şəkilçi ola bilər: "bal" / "balı" hə, "bal" / "balıq", "eur" / "european" yox
        return n >= 3 and w.startswith(t) and bool(_SUFFIX.fullmatch(w[n:]))
    return w.startswith(t[:n - 1 - (n > 6)])   # kökün sonu dəyişə bilər


def _sup_card(f):
    """Müqayisə kartı; müqayisəsi birmənalı olmayan tapıntı üçün None."""
    val = V.to_ascii(f.get("value") or "")
    # "57,4 milyard" / "$900 million": dəyərin içindəki miqyas və valyuta vahidin hissəsidir
    extra = V.NUM_RE.sub(" ", val)
    if V.unit_scales(extra) and V.unit_scales(f.get("unit")):
        return None   # "2,1 mlrd" + "mln manat": hansı miqyas doğrudur, bilinmir
    f = dict(f, unit="%s %s" % (extra, f.get("unit") or ""))
    base, bad = V._angle_base_value(f)
    unit, scale = V._unit_key_scale(f["unit"])
    # "90,500" iki cür oxunur (90 500 / 90,5): hər iki oxunuş saxlanır, ziddiyyət hamısında olmalıdır
    reads = [base] if base is not None else sorted(v * scale for v in V._angle_value_interps(f))
    # mənfidə "ən böyük azalma" istiqaməti dəyişir
    # ">10 000", "10,000+": sərhəddir, dəqiq rəqəm deyil
    if not reads or bad or re.match(r"\s*-", val) or re.search(r"[<>≤≥]|\d\s*\+", val) or min(reads) < 0 or V._angle_range_bounds(f) is not None:
        return None
    ind = _fold(f.get("indicator"))
    codes = {m.group(): m.group(2) for m in _YEAR_CODE.finditer(ind)}
    ind = _YEAR_CODE.sub(r"\1", ind)
    bare = ind
    for _s, _l, rx in _SUP:
        bare = rx.sub(" ", bare)
    country = V._conflict_country(f)
    toks = {t for t in V._indicator_tokens(bare)
            if not any(c == country and t.startswith(a) for a, c in V._CONFLICT_COUNTRY_ALIASES.items())}
    if (toks | set(unit.split())) & _RANK_WORDS:
        return None
    # cümlədə bu tapıntıya aid sayılan sözlər
    names = toks | set(V._unit_tokens(f["unit"])) | set(unit.split()) | set(_fold(f.get("country")).split())
    names |= {w for a, c in V._CONFLICT_COUNTRY_ALIASES.items() if c == country for w in a.split()}
    # rəqəmlər də mənanı dəyişir: "15–24 yaş" və "25–64 yaş", "CVSS 3.1" və "CVSS 4.0"
    return {"reads": reads, "sep": re.findall(r"[.,]", val), "unit": unit, "toks": toks, "names": names,
            "digits": sorted(re.findall(r"\d+", bare)), "sup": bare != ind, "minmax": bool(_MINMAX.search(ind)), "country": country, "years": {int(y) for y in V._period_years(f) or codes.values()},
            "rest": _period_rest(f), "code": set(codes), "estimate": f.get("type") == "estimate"}


def _worse(a, b, sign):
    """b iddianı təkzib edir: a-dan sign istiqamətində hər oxunuşda kənardadır."""
    if len(a["reads"]) == len(b["reads"]) and a["sep"] == b["sep"]:
        pairs = list(zip(a["reads"], b["reads"]))   # "90,500" / "201,300": hesabat bir yazı qaydasından istifadə edir
    else:
        pairs = [(x, y) for x in a["reads"] for y in b["reads"]]
    if not all((y - x) * sign > _SUP_ROUND * abs(x) for x, y in pairs):
        return False
    # Eyni göstərici, ölkə və dövr üçün yaxın rəqəm rəqib yox, ikinci mənbənin ölçməsidir (corroboration ilə eyni hədd).
    # Ölkəsi yazılmayan tapıntılar ayrı obyektlər ola bilər (iki CVE balı, iki bankın faizi), ona görə onlarda xəbərdarlıq qalır
    same = a["country"] and all(a[k] == b[k] for k in ("toks", "digits", "code", "country", "years", "rest"))
    return not (same and all(max(p) <= min(p) * (1 + V.AGREE_TOLERANCE) for p in pairs))


def _comparable(a, b, sent, scope_years, span, subyear):
    """b tapıntısı a haqqındakı iddianın əhatə etdiyi dəstdədirmi. Şübhə varsa: xeyr."""
    if a["unit"] != b["unit"] or a["digits"] != b["digits"] or a["estimate"] != b["estimate"]:
        return False
    if not V._indicator_similar(a["toks"], b["toks"]):
        return False
    if a["country"] != b["country"]:
        both = all(re.fullmatch(r"[A-Z]{2}", c["country"]) and c["country"] != "EU" for c in (a, b))
        if not both or not (_WORLD.search(sent) or any(w in _COUNTRIES for w in re.findall(r"\w+", sent))):
            return False
    if subyear:   # ay və ya rüb yazılıb: yalnız eyni ayın / rübün tapıntısı; dəqiq gün yazılıbsa, yalnız həmin günün
        # (gün atılır, aylar bütöv qalır: "yanvar-mart" və "yanvar-iyun" fərqli dövrdür)
        ra, rb = ([t for t in c["rest"] if _FULL_DATE.search(sent) or not c["rest"][0].startswith("ay") or not t.isdigit()] for c in (a, b))
        if not ra or a["years"] != b["years"] or ra != rb:
            return False
    if b["code"] and (a["code"] or a["sup"]):
        if scope_years:
            return bool(b["years"]) and b["years"] <= scope_years and a["years"] <= scope_years
        return a["code"] or b["years"] <= a["years"]
    if a["code"] or b["code"]:
        return False
    if subyear or (a["years"], a["rest"]) == (b["years"], b["rest"]):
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
    start = (sent_years - a_years) or sent_years   # "2019-dan bəri ən yüksək ... 2023-cü ildə": ikinci il rəqəmin özününküdür
    if len(start) == 1 and _SINCE.search(sent) and a_years:
        return min(start), max(a_years)
    return None


def _words(s):
    return re.findall(r"[^\W\d_][\w-]*", re.sub(r"(?<=[\x00\d])-?[^\W\d_]{1,5}\b|['’][^\W\d_]{1,5}\b", " ", s))   # "2025-ci", "\x000\x00-dir", "Türkiye'de"


def _known(w, a):
    """Söz tapıntının özündədir: göstərici, vahid, ölkə. Defisli sözün hər hissəsi yoxlanır ("CVE-ləri" hə, "import-dependent" yox)."""
    hit = lambda x: x in a["names"] or any(_same_word(x, t) for t in a["names"])
    first, *rest = w.split("-")
    return hit(first) and all(hit(x) or _SUFFIX.fullmatch(x) for x in rest)


def _neutral(w, a):
    cur = V._shared_currency(w)
    return (w in _NEUTRAL or V._shared_token_scale(w) is not None or ("-" not in w and _generic(w))
            or (cur in a["names"] and not w.startswith("europ")))   # köməkçi "european"-ı da avro sayır


def _restricted(region, a, holders):
    """İddianın əhatəsində tapıntıda görünməyən söz, rəqəm və ya kod var: müqayisə dəsti bilinmir, susmaq lazımdır."""
    if any(m.group() not in a["code"] for m in _YEAR_CODE.finditer(region)):
        return True
    region = _SUBYEAR.sub(" ", _YEAR_CODE.sub(r"\1", region))
    for _s, _l, rx in _SUP:
        region = rx.sub(" ", region)
    nums = re.findall(r"\d+", V.REPORT_YEAR_RE.sub(" ", re.sub(r"\x00\d+\x00", " ", region)))
    after = region.rfind("\x00")
    ok = lambda w, late: _neutral(w, a) or _known(w, a) or (late and w in holders)
    return (not set(nums) <= set(a["digits"]) or not all(ok(w, False) for w in _words(region[:after + 1]))
            or not all(ok(w, True) for w in _words("\x00" + region[after + 1:])))


def _claims_top(clause, a):
    """Cümlə hissəsindəki üstünlük dərəcəsi məhz bu tapıntının göstəricisinə aiddirsə +1 / -1, deyilsə 0."""
    hits = [(m, s, lvl) for s, lvl, rx in _SUP for m in rx.finditer(clause)]
    hits = [h for h in hits if not any(o is not h and o[0].start() <= h[0].start() and h[0].end() < o[0].end() for o in hits)]
    if a["minmax"]:   # "minimum əməkhaqqı" göstəricinin adıdır, birincilik iddiası deyil
        hits = [h for h in hits if not _MINMAX.match(h[0].group())]
    if len(hits) != 1:
        return 0
    m, sign, level = hits[0]
    head = re.match(r"[\s\"'«“”(]*([^\W\d_][\w-]*)", clause[m.end():])
    word = head.group(1) if head else ""
    turkic = m.group().startswith(("ən ", "en "))
    if word and _known(word, a):
        # "ən böyük bankda / bankın ...": üstünlük sahibə aiddir, rəqəm isə başqa göstəricidir
        oblique = turkic and word not in a["names"] and re.search(r"(?:d[əae]|[ıiuü]n)$", word)
        return 0 if oblique else sign
    # "ən yüksəkdir", "the highest is ...", "a record high of ..."; "maksimum 8,8" isə "ən çoxu" deməkdir, sayılmır
    predicate = bool(re.search(r"(?:dır|dir|dur|dür|tır|tir|yi|ği)$", m.group())) or (
        not word and ("\x00" not in clause[m.end():] or _ALL_TIME.search(clause)))
    if level and (predicate or word in _NEUTRAL or _generic(word)) and any(_known(w, a) for w in _words(clause)):
        return sign
    return 0


def _scoped_sentences(src):
    """(cümlə, abzasın və ən yaxın başlığın illəri, orada ay və ya rüb varmı).
    Cədvəl sətirləri buraxılır: "ən yüksək" sütun adı hər sətrə aiddir."""
    src = re.sub(r"(?m)^\s*\|.*$", "", V.drop_comments(src))
    head = ""
    for part in re.split(r"(?m)^(#+ .*)$", src):
        if part.startswith("#"):
            head = part
        for block in EC.body_blocks(part):
            scope = _YEAR_CODE.sub(" ", EC.FINDING_TOKEN_RE.sub(" ", head + " " + block))
            years, subyear = {int(y) for y in V.REPORT_YEAR_RE.findall(scope)}, bool(_SUBYEAR.search(_fold(scope)))
            for s in EC.split_sentences(block):
                yield s, years, subyear


def superlative_warnings(src, findings):
    """"Ən yüksək CVE balı 8,8-dir", amma tapıntılarda 9,1 var. Dəqiqlik əhatədən vacibdir: şübhəli müqayisədə susur.
    shortcut: adları fərqli obyektlər ("A bankının aktivləri" / "B bankının aktivləri") müqayisə olunmur, çünki ad fərqini
    məna fərqindən ("aktiv subyektlər" / "qeydiyyatda olan subyektlər") ayıran etibarlı əlamət yoxdur. Məhdudiyyət yalnız
    cümlənin özündə axtarılır: başlıqda və ya əvvəlki cümlədə yazılan ("Dövlət sektoru") görünmür. "NVD-yə görə" və
    "son beş ilin" kimi əhatələr də tanınmayan söz sayılır və siqnal susur."""
    by = _by_id(findings)
    gone = V._superseded_ids(findings)
    cards = {i: c for i, f in by.items() if i not in gone and (c := _sup_card(f))}
    out = []
    for raw, block_years, subyear in _scoped_sentences(src):
        ids = list(dict.fromkeys(EC.FINDING_TOKEN_RE.findall(raw)))
        if not ids:
            continue
        text = V.N_TOKEN.sub(lambda m: m.group(1), raw)
        sent_years = {int(y) for y in V.REPORT_YEAR_RE.findall(" ".join(V.Y_TOKEN.findall(raw)))}
        text = V.Y_TOKEN.sub(lambda m: m.group(1), text)
        text = EC.FINDING_TOKEN_RE.sub(lambda m: "\x00%d\x00" % ids.index(m.group(1)), text)
        # rəqəmdən sonrakı link mənbə istinadıdır, cümlənin məhdudiyyəti deyil; əvvəlkinin mətni qalır
        last = text.rfind("\x00") + 1
        text = text[:last] + re.sub(r"\[[^\]]*\]\(%s\)" % V._URL_BODY, " ", text[last:])
        text = re.sub(r"[*_`]+|\]\(%s\)|\[" % V._URL_BODY, "", text)
        holders = {_fold(w) for w in _words(text) if w[0].isupper()}
        sent = _fold(text)
        if _SUP_SKIP.search(sent):
            continue
        for rx in _YEAR_RANGES:
            sent = rx.sub(r"\1–\2", sent)
        clauses = _CLAUSE.split(sent)
        for n, clause in enumerate(clauses):
            toks = set(re.findall(r"\x00(\d+)\x00", clause))
            fid = ids[int(next(iter(toks)))] if len(toks) == 1 else None
            a = cards.get(fid)
            sign = _claims_top(clause, a) if a else 0
            if not sign:
                continue
            # öz rəqəmi olan sonrakı hissə ("..., orta bal {{f:q}}") ayrı iddiadır. Dünya üzrə iddiada rəqəmdən sonrakı
            # xüsusi ad ("... ilə Almaniyadadır") məhdudiyyət yox, birincinin adıdır
            region = " ".join([*clauses[:n], clause, *(c for c in clauses[n + 1:] if "\x00" not in c)])
            if _restricted(region, a, holders if a["country"] and _WORLD.search(sent) else ()):
                continue
            span = _year_span(sent, sent_years, a["years"])
            scope = set(range(span[0], span[1] + 1)) if span else (sent_years or block_years)
            worse = [(c["reads"][-1] * sign, i) for i, c in cards.items()
                     if i not in ids and _worse(a, c, sign)
                     and _comparable(a, c, sent, scope, span, subyear or _SUBYEAR.search(sent)) and not V._corr_linked(by[fid], by[i])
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
