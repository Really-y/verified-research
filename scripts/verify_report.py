#!/usr/bin/env python3
"""Hesabatı mənbələrlə tutuşdurur və keyfiyyətini ölçür. Modeldən asılı deyil.

Yoxlayır: (1) hər rəqəm mənbə səhifəsində hərfi keçir; (2) mənbə səviyyəsi göstərilib və
əsaslandırılıb; (3) əsas rəqəmlər ilkin mənbəyə və ya müstəqil ikinci mənbəyə söykənir və
mənbələr bir-biri ilə uzlaşır; (4) köhnə data işarələnib; (5) əhatə siyahısı tamdır; (6) tənqid aparılıb və hər etiraza cavab verilib.

İstifadə: verify_report.py reports/<ad>.md [--delay saniyə]
Yanaşı fayllar: <ad>.findings.json, <ad>.coverage.json, <ad>.critique.json. Nəticə: <ad>.quality.md
Çıxış kodu: 0 hamısı keçdi, 1 ən azı bir problem.
"""
import argparse
import datetime
import html
import io
import json
import os
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

UA = "verified-research/0.5 (+report verification)"
SPACES = "\u00a0\u2009\u202f\u2007"
KEY_HEADINGS = ["Əsas rəqəmlər", "Key figures", "Ключевые показатели", "Temel rakamlar"]
EST_MARKS = ["TƏXMİN", "ESTIMATE", "ОЦЕНКА", "TAHMİN"]
# Başqa dillərdə başlıq dil-neytral işarə ilə tanınır: "## Chiffres clés <!-- key-figures -->"
KEY_MARK, CRIT_MARK = "key-figures", "critique"
CRIT_HEADINGS = ["Tənqid və əks mövqe", "Critique and counter-case", "Критика и контраргументы", "Eleştiri ve karşı görüş"]
SEVERITIES = {"high", "medium", "low"}
RESPONSES = {"accepted", "partially", "rejected"}
MIN_OBJECTIONS = 3
MIN_CRIT_WORDS = 40  # tənqid bölməsinin minimum söz sayı
PLACEHOLDER_RE = (r"\bTODO\b|\bTBD\b|\bXXX\b|(?i:nəticəsi gözlənilir|to be added|coming soon|əlavə olunacaq|"
                  r"sonra yazılacaq|hələ yazılmayıb|placeholder|lorem ipsum)")
MIN_NOTE = 15  # cavab izahının minimum uzunluğu (simvol)
AGREE_TOLERANCE = 0.10   # iki mənbə arasında icazəli nisbi fərq
STALE_YEARS = 2          # bundan köhnə data işarələnməlidir
MARKET_DIMENSIONS = ["market_size", "growth", "segments", "customers", "competitors", "pricing",
                     "channels", "regulation", "trade", "entry_barriers", "trends", "risks"]
# Hər araşdırma növünün məcburi əhatə bölmələri (skills/research-types). Qarışıq sual: "type": ["market", "legal"]
TYPE_DIMENSIONS = {
    "market": MARKET_DIMENSIONS,
    "business": ["market_size", "competition", "pricing", "costs", "unit_economics", "break_even",
                 "scenarios", "risks"],
    "target_markets": ["candidates", "criteria_weights", "comparable_data", "scoring",
                       "shortlist_deep_dive", "sensitivity"],
    "company": ["identity", "ownership", "financials", "business_model", "market_position",
                "management", "legal_issues", "risks"],
    "academic": ["search_strategy", "evidence_base", "main_findings", "study_quality",
                 "conflicting_evidence", "gaps"],
    "legal": ["applicable_law", "requirements", "current_version", "authority", "procedure",
              "penalties", "upcoming_changes"],
    "technical": ["versions", "specifications", "standards", "alternatives", "known_issues",
                  "performance", "cost_licensing"],
    "policy": ["definitions", "data_trend", "comparison", "methodology", "stakeholders",
               "evidence_of_effects", "limitations"],
    "due_diligence": ["registration", "ownership", "financials", "litigation", "sanctions",
                      "licenses", "media", "claims_vs_evidence"],
    "global_market": ["scope_definition", "global_size", "regional_breakdown", "growth", "top_countries", "trade_flows",
                      "key_players", "pricing", "regulation_trade_policy", "trends_drivers", "risks", "opportunity"],
    "marketing": ["audience", "needs_behavior", "search_demand", "competitors_messaging", "competitors_channels",
                  "channels", "cost_benchmarks", "positioning", "pricing_perception", "regulation", "measurement"],
    "tech_recommendation": ["requirements", "candidates", "versions_support", "fit_comparison", "security", "performance",
                            "ecosystem_maturity", "cost_tco", "licensing_lockin", "risks", "decision"],
    "other": [],
}
STATUSES = {"found", "partial", "not_found"}
# Təxmin düsturlarında mənbə tələb etməyən sabitlər (ay, faiz, min, gün, həftə)
EST_CONSTANTS = {"1", "2", "3", "4", "7", "10", "12", "24", "30", "52", "100", "365", "1000", "1000000"}
# Rəsmi dövlət domeni: ABŞ .gov/.mil, və ya ölkə domenində gov/gob/gouv/govt/mil (go yalnız bunu dövlətə ayıran ölkələrdə).
# Hamının qeydiyyatdan keçirə bildiyi ölkə domenləri (cc, io, co, tk, ...) istisnadır (müstəqil tənqiddə "myblog.gov.cc" tier 1 alırdı).
OPEN_CCTLD = {"cc", "io", "co", "me", "tv", "ws", "tk", "ml", "ga", "cf", "gq", "ai", "la", "ly", "to", "nu", "fm", "am",
              "im", "gg", "sh", "ac", "vc", "sc", "mu", "cx", "bz", "pw", "st", "is", "gs", "ms", "nf", "tc", "vg"}
GO_CCTLD = {"jp", "kr", "id", "th", "ke", "tz", "ug", "cr", "ci", "cm", "bj", "pw"}
OFFICIAL_RE = re.compile(r"(^|\.)(?:(gov|mil)|(gob|gouv|govt|gov|mil|gc)\.([a-z]{2})|go\.([a-z]{2}))$")


def is_official(host):
    m = OFFICIAL_RE.search(host or "")
    if not m:
        return False
    if m.group(2):
        return True
    cc = m.group(4) or m.group(5)
    if m.group(5):
        return cc in GO_CCTLD
    return cc not in OPEN_CCTLD
# İki hərfli ölkə domenlərində ikinci səviyyə sonluqları (com.tr, co.jp, or.jp, ac.uk, gov.au ...)
SECOND_LEVEL = {"co", "com", "gov", "org", "net", "edu", "ac", "gob", "gouv", "go", "or", "ne", "gen", "bel",
                "ltd", "plc", "sch", "mil", "nic", "int", "res", "biz", "info", "gv", "govt", "nom", "web",
                "k12", "police", "med", "mod", "nhs"}
# Paylaşılan hostinq: hər alt domen ayrı sahibdir (a.blogspot.com və b.blogspot.com müstəqildir)
SHARED_HOSTS = ("blogspot.com", "github.io", "gitlab.io", "wordpress.com", "substack.com", "medium.com",
                "tumblr.com", "netlify.app", "vercel.app", "pages.dev", "herokuapp.com", "azurewebsites.net",
                "web.app", "firebaseapp.com", "appspot.com", "wixsite.com", "weebly.com", "livejournal.com")
# Sağdan-sola yazı istiqaməti işarələri; sitat və ədəd müqayisəsində atılır
DIR_MARKS = dict.fromkeys(map(ord, "\u200e\u200f\u061c\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069"))


# ---------- mətn və ədəd ----------
SUPERSCRIPT = str.maketrans({"⁰": "^0", "¹": "^1", "²": "^2", "³": "^3", "⁴": "^4", "⁵": "^5", "⁶": "^6",
                             "⁷": "^7", "⁸": "^8", "⁹": "^9", "⁻": "^-"})
INVISIBLE = dict.fromkeys(map(ord, "\u200b\u200c\u200d\u2060\u00ad\ufeff"))


def to_ascii(s):
    """NFKC, istiqamət və görünməz işarələri at (sıfır enli boşluq rəqəmi parçalayırdı), üst indeksləri ^n et
    (NFKC "10⁹"-u "109" edirdi), ərəb/fars/hind rəqəmlərini və ərəb ayırıcılarını ASCII-yə çevir."""
    s = unicodedata.normalize("NFKC", str(s).translate(SUPERSCRIPT)).translate(DIR_MARKS).translate(INVISIBLE)
    if s.isascii():
        return s
    out = []
    for ch in s:
        if ch == "\u066b":      # ərəb onluq ayırıcısı
            out.append(".")
        elif ch == "\u066c":    # ərəb minlik ayırıcısı
            out.append(",")
        elif not ch.isascii() and unicodedata.decimal(ch, None) is not None:
            out.append(str(unicodedata.decimal(ch)))
        else:
            out.append(ch)
    return "".join(out)


def norm_text(s):
    s = to_ascii(s)
    for q in "“”„«»":
        s = s.replace(q, '"')
    s = s.replace("’", "'").replace("‘", "'")
    return re.sub(r"\s+", " ", s).strip().lower()


def norm_num(s):
    s = to_ascii(s)
    for ch in SPACES + " ":
        s = s.replace(ch, "")
    return s.replace(",", ".").strip(".")


SP = "[ %s]" % SPACES
NUM_RE = re.compile(r"\d{1,3}(?:%s\d{3})+(?:[.,]\d+)?|\d+(?:[.,]\d+)*" % SP)


def raw_numbers(text):
    """Ədədləri yazıldığı kimi qaytarır. Boşluq yalnız minlik ayırıcı kimi qəbul olunur."""
    return [m.group() for m in NUM_RE.finditer(to_ascii(text))]


def numbers_in(text):
    return [norm_num(n) for n in raw_numbers(text)]


def canon(raw):
    """Ədədin mümkün mənaları (onluq nöqtə ilə, minlik ayırıcısız).

    '1,234,567.89' və '1.234.567,89' -> {'1234567.89'}; '58 997,7' -> {'58997.7'};
    '1,234' birmənalı deyil (ingilis 1234, alman 1,234) -> iki məna.
    """
    s = to_ascii(raw)
    for ch in SPACES + " ":
        s = s.replace(ch, "")
    s = s.strip(".,")
    seps = [c for c in s if c in ".,"]
    if not s or not seps:
        return {s} if s else set()
    if "," in s and "." in s:
        k = max(s.rfind(","), s.rfind("."))
        d, ip = s[k], s[:k]
        g = "," if d == "." else "."
        if d in ip or not re.fullmatch(r"\d{1,3}(?:\%s\d{3})*" % g, ip):
            return {norm_num(raw)}
        return {ip.replace(g, "") + "." + s[k + 1:]}
    c = seps[0]
    if len(seps) > 1:
        return {s.replace(c, "")} if re.fullmatch(r"\d{1,3}(?:\%s\d{3})+" % c, s) else {norm_num(raw)}
    ip, fr = s.split(c)
    if len(fr) == 3 and 1 <= len(ip) <= 3 and ip != "0":
        return {ip + fr, ip + "." + fr}
    return {ip + "." + fr}


def same_number(a, b):
    """Eyni yazılış və ya hər ikisi birmənalıdır və eyni ədəddir. '1234567.89' = '1,234,567.89',
    amma '1234' != '1,234' (sonuncu 1,234 də ola bilər)."""
    if to_ascii(a).replace(" ", "") == to_ascii(b).replace(" ", ""):
        return True
    ca, cb = canon(a), canon(b)
    return len(ca) == 1 and ca == cb   # "1,234" (1234 və ya 1,234) ilə "1.234" birmənalı deyil: eyni sayılmır


def _sub_runs(raw):
    """'30 439 102' kimi ardıcıl tam ədədlərin alt hissələri."""
    toks = re.split(SP, raw)
    if len(toks) > 2 and not re.search(r"[.,]", raw):
        for i in range(len(toks)):
            for j in range(i + 1, len(toks) + 1):
                if (i, j) != (0, len(toks)):
                    yield "".join(toks[i:j])


def value_in(value, text):
    """Dəyər mətndə ayrıca ədəd kimi keçirmi. '58 997,7 103,7' iki ədəddir."""
    if not norm_num(value):
        return False
    if len(raw_numbers(value)) > 1:
        # bir neçə ədəddən ibarət dəyər (tarix: "November 8, 2029", "2032-04-30", "8 noyabr 2029"; versiya "8.4 LTS"):
        # mətndə bütöv halda, kənarlarında rəqəm olmadan keçməlidir
        v = re.escape(norm_text(value))
        if re.search(r"(?<![\d.,])%s(?![\d]|[.,]\d)" % v, norm_text(text)):
            return True
    for raw in raw_numbers(text):
        if same_number(value, raw):
            return True
        if any(norm_num(t) == norm_num(value) for t in _sub_runs(raw)):
            return True
    return False


def ambiguous_match(value, text):
    """Dəyər mətndə yalnız '30 439 102' kimi ardıcıl tam ədədlərin bir hissəsi kimi keçir.
    Bu, '30 439' və '102' iki ayrı ədəd də ola bilər, '30 439 102' bir ədəd də; insan baxmalıdır."""
    sub = False
    for raw in raw_numbers(text):
        if same_number(value, raw):
            return False
        sub = sub or any(norm_num(t) == norm_num(value) for t in _sub_runs(raw))
    return sub


def copied_quote(a, b):
    """İki sitat eyni mətndir (köçürmə əlaməti): durğu işarələri və registr nəzərə alınmır."""
    x, y = (re.sub(r"[\W_]+", "", norm_text(q)) for q in (a, b))
    if not x or not y:
        return False
    short, long_ = sorted((x, y), key=len)
    return short == long_ or (len(short) >= 30 and short in long_)


def splits_into(raw, allowed):
    toks = re.split(SP, raw)

    def rec(i):
        if i == len(toks):
            return True
        for j in range(i + 1, len(toks) + 1):
            n = norm_num("".join(toks[i:j]))
            if (n in allowed or trivial(n)) and rec(j):
                return True
        return False
    return len(toks) > 1 and rec(0)


# Tək rəqəm və il yalnız kəmiyyət kimi işlənməyəndə mənbəsiz qala bilər. Kəmiyyət: ardınca faiz, valyuta, miqyas,
# ölçü vahidi, sayılan isim və ya "dəfə" gəlir (müstəqil tənqiddə "9 trilyon", "8 dəfə", "2040 şirkət", "9 Mio. EUR" keçirdi).
_Q_WORDS = ("%|‰|faiz|percent|per\\s*cent|процент|yüzde|pp|p\\.p\\.|bənd|"
            "trilyon|trillion|trln|trn|tn|milyard|milyar|billion|bln|bn|mlrd|mrd|млрд|milyon|million|mln|mio|млн|"
            "thousand|min|тыс|k|"
            "usd|eur|azn|gbp|rub|try|gel|kzt|uzs|aed|sar|manat|dollar|dollars|avro|euro|rubl|lira|tl|lari|"
            "ton|tons|tonnes|tonne|kq|kg|qram|gram|litr|liter|litre|km|hektar|ha|m2|m3|kvt|kwh|mw|gw|"
            "şirkət|şirkəti|firma|firm|firms|company|companies|mağaza|store|stores|müştəri|customer|customers|"
            "nəfər|people|persons|işçi|employee|employees|ədəd|unit|units|ölkə|countries|bank|banks|filial|"
            "dəfə|times|раз|раза|kat|x")
_Q_LONG = "|".join(w for w in _Q_WORDS.split("|") if len(w.replace("\\", "")) > 3)
_Q_SHORT = "|".join(w for w in _Q_WORDS.split("|") if len(w.replace("\\", "")) <= 3)
# uzun sözlərdən sonra şəkilçi ola bilər ("faizlik", "milyardlıq", "nəfərdən"); qısa vahidlər tam söz olmalıdır ("k", "x", "ha")
QUANTITY_AFTER = re.compile(r"(?i)(?:-(?:ü|u|ı|i|sı|si|su|sü|ü)\b"                       # "4-ü" (onlardan dördü)
                            r"|[ \u00a0]*(?:%s)|[ \u00a0]*(?:%s)(?![a-zəöüğışçа-я]))" % (_Q_LONG, _Q_SHORT))
QUANTITY_BEFORE = re.compile(r"(?:[%$€£₼₽₺]|\bx)[ \u00a0]*$")


def trivial(n):
    """İllər və tək rəqəmli tam ədədlər mənbə tələb etmir."""
    return bool(re.fullmatch(r"\d", n) or re.fullmatch(r"(19|20)\d{2}", n))


def sig_digits(x):
    """Əhəmiyyətli rəqəmlər: '58 997,7' və 58997700000 eyni nəticəni verir."""
    if isinstance(x, float):
        # repr ən qısa dəqiq yazılışdır: "%.10f" 2195294.36-nı 2195294.3599999999 edirdi (real sınaqda yanlış rədd)
        import decimal
        x = format(decimal.Decimal(repr(x)), "f")
        if "." in x:
            x = x.rstrip("0").rstrip(".")
    return re.sub(r"\D", "", str(x)).strip("0")


# ---------- şəbəkə ----------
CELL = "\u2063"   # görünməz ayırıcı: cədvəl xanaları arasında (12 | 345 "12 345" kimi oxunmasın)


def html_to_text(raw):
    raw = re.sub(r"(?is)<(script|style|noscript|template)\b.*?</\1>", " ", raw)
    # gizli elementlər (display:none, visibility:hidden, hidden atributu): oxucu görmür, sitat oradan götürülə bilməz
    raw = re.sub(r"(?is)<(\w+)\b[^>]*(?:display\s*:\s*none|visibility\s*:\s*hidden|\shidden(?:[\s>=]|$)|aria-hidden=[\"']true)[^>]*>.*?</\1>", " ", raw)
    raw = re.sub(r"(?is)</?(td|th)\b[^>]*>", " %s " % CELL, raw)
    raw = re.sub(r"(?s)<[A-Za-z/!?][^>]*>", " ", raw)   # "< 5 və > 3" kimi mətn teq sayılmır
    return html.unescape(raw)


def _glue_letters(s):
    """Hərflər arasındakı boşluqları atır, rəqəmlərin ətrafındakıları saxlayır."""
    return re.sub(r"(?<=[^\W\d_])\s+(?=[^\W\d_])", "", s)


def _cell_split_number(q, t):
    """Sitatdakı ədəd səhifədə iki cədvəl xanasından yığılıbsa (12 | 345 -> "12 345") True."""
    if CELL not in t:
        return False
    pat = "".join(("(?:\\s|%s)+" % CELL) if ch == " " else re.escape(ch) for ch in q)
    for m in re.finditer(pat, t):
        if re.search(r"\d(?:\s|%s)*%s(?:\s|%s)*\d" % (CELL, CELL, CELL), m.group()):
            return True
    return False


def quote_in_text(quote, text):
    """Sitat mətndə keçirmi. PDF mətnində sözlərin içinə boşluq düşə bilər ('real ifad ədə',
    'pə rakəndə'); ona görə hərflər arasındakı boşluqlar nəzərə alınmadan da müqayisə edilir.
    Rəqəmlərin ətrafındakı boşluqlar saxlanır ki, '3,7' ilə '13,7' qarışmasın."""
    q, t_cells = norm_text(quote), norm_text(text)
    t = re.sub(r"\s*%s\s*" % CELL, " ", t_cells)
    t = re.sub(r" {2,}", " ", t)
    if _bounded_in(q, t):
        return not _cell_split_number(q, t_cells)
    return _bounded_in(_glue_letters(q), _glue_letters(t))


def _bounded_in(q, t):
    """q t-nin içindədir və rəqəmlə başlayıb-bitirsə, böyük ədədin parçası deyil ('3.7% artdı' '13.7% artdı'-da keçmir)."""
    if not q:
        return False
    # ədədin sərhədi: əvvəlində/sonunda rəqəm, ayırıcı+rəqəm və ya minlik qrupu ("10 180,8" -> "180,8" və "10" keçmir)
    starts_num = q[0].isdigit() or re.match(r"[.,]\d", q)
    ends_num = q[-1].isdigit() or re.search(r"\d[.,]$", q)
    pre = r"(?<![\d])(?<![\d][.,])(?<!\d[ \u00a0])" if starts_num else ""
    post = r"(?![\d])(?![.,][\d])(?![ \u00a0]\d{3}(?!\d))" if ends_num else ""
    return re.search(pre + re.escape(q) + post, t) is not None


def looks_js_only(raw, text):
    """Səhifənin məzmunu JavaScript ilə yüklənir: görünən mətn azdır, skript və ya tətbiq konteyneri var."""
    words = len(text.split())
    # adi <script> teqi yetərli deyil: kiçik statik səhifələrdə də olur
    marks = re.search(r'(?i)id=["\'](__next|__nuxt|root|app)["\']|enable javascript|javascript (is )?required', raw or "")
    return words < 80 and bool(marks)


def quote_in_scripts(quote, raw):
    """Sitat səhifənin skript datasında (məsələn, Next.js __NEXT_DATA__ JSON-u) keçirmi."""
    blobs = re.findall(r"(?is)<script\b[^>]*>(.*?)</script>", raw or "")
    if not blobs:
        return False
    s = " ".join(blobs)
    s = re.sub(r"\\u([0-9a-fA-F]{4})", lambda m: chr(int(m.group(1), 16)), s)
    s = html.unescape(s.replace('\\"', '"').replace("\\n", " ").replace("\\/", "/"))
    return _bounded_in(norm_text(quote), norm_text(s))


RETRY_STATUS = {429, 500, 502, 503, 504}
RETRIES = int(os.environ.get("VERIFY_RETRIES", "3"))


def fetch(url, timeout=25):
    """(status, text, qeyd, xam_html) qaytarır. Müvəqqəti xətalarda (429, 5xx, bağlantı qırılması)
    gözləyib yenidən cəhd edir: real sınaqda UN Comtrade API-nin 429 cavabı ölü link kimi rədd edilirdi."""
    for attempt in range(RETRIES + 1):
        r = _fetch_once(url, timeout)
        status, note = r[0], r[2]
        transient = status in RETRY_STATUS or (status == 0 and re.search(
            r"(?i)reset|timed? ?out|temporar|refused|remote end closed|incomplete", note or ""))
        if not transient or attempt == RETRIES:
            if transient and attempt:
                r = (r[0], r[1], "%s, %d təkrar cəhddən sonra (müvəqqəti xəta ola bilər)" % (note, attempt), r[3])
            return r
        wait = min(2 ** attempt * 3, 30)
        time.sleep(wait)
    return r


def _fetch_once(url, timeout=25):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "*"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            status = r.status
            ctype = (r.headers.get("Content-Type") or "").lower()
            body = r.read(15_000_000)
            final = r.geturl()
        if final and host_of(final) and registrable(host_of(final)) != registrable(host_of(url)):
            FINAL_URL[url] = final
    except urllib.error.HTTPError as e:
        return e.code, "", "HTTP %s" % e.code, ""
    except Exception as e:
        return 0, "", "%s: %s" % (type(e).__name__, e), ""
    if "pdf" in ctype or url.lower().split("?")[0].endswith(".pdf"):
        try:
            from pypdf import PdfReader
        except ImportError:
            return status, "", "PDF oxunmadı (pip install pypdf)", ""
        try:
            pages = PdfReader(io.BytesIO(body)).pages
            return status, " ".join((p.extract_text() or "") for p in pages), "", ""
        except Exception as e:
            return status, "", "PDF oxunmadı: %s" % e, ""
    m = re.search(r"charset=([\w-]+)", ctype) or re.search(rb"(?i)<meta[^>]+charset=[\"']?([\w-]+)", body[:4096])
    if m and isinstance(m.group(1), bytes):
        m = type("M", (), {"group": lambda self, i, v=m.group(1).decode("ascii", "ignore"): v})()
    try:
        text = body.decode(m.group(1) if m else "utf-8", errors="replace")
    except LookupError:
        text = body.decode("utf-8", errors="replace")
    return status, (text if "json" in ctype else html_to_text(text)), "", text


FINAL_URL = {}   # yönləndirmə: ilkin URL -> son URL (başqa domenə gedəndə)


# ---------- mənbə keyfiyyəti ----------
def host_of(url):
    return (urllib.parse.urlsplit(url).hostname or "").lower()


ARCHIVE_HOSTS = ("archive.ph", "archive.today", "archive.is", "archive.li", "archive.vn", "archive.md", "archive.fo",
                 "ghostarchive.org", "cachedview.nl")


def origin_host(url):
    """Müstəqillik üçün orijinal sayt: arxiv nüsxəsi, Google keşi və tərcümə proksisi orijinalın surətidir.
    Orijinalı URL-dən bilinməyən arxiv (archive.ph) üçün "arxiv:" qaytarır: belə surət heç vaxt müstəqil deyil."""
    url = url or ""
    m = re.match(r"(?i)https?://(?:www\.)?(?:web\.)?archive\.org/web/[^/]+/(?:https?://)?([^/?#]+)", url)
    if m:
        return m.group(1).lower()
    m = re.match(r"(?i)https?://webcache\.googleusercontent\.com/.*?cache:(?:https?://)?([^/?#&+]+)", url)
    if m:
        return m.group(1).lower()
    h = host_of(url)
    if h.endswith(".translate.goog"):
        return h[: -len(".translate.goog")].replace("--", "\x00").replace("-", ".").replace("\x00", "-")
    if any(h == a or h.endswith("." + a) for a in ARCHIVE_HOSTS):
        return "arxiv:" + h
    return h


def registrable(host):
    """Müstəqillik müqayisəsi üçün əsas domen (Public Suffix List-in sadələşdirilmiş forması)."""
    if not host or re.fullmatch(r"[\d.]+", host) or "." not in host:
        return host
    for sh in SHARED_HOSTS:
        if host.endswith("." + sh):
            return host[: -len(sh) - 1].split(".")[-1] + "." + sh
    p = host.split(".")
    if len(p) >= 3 and len(p[-1]) == 2 and p[-2] in SECOND_LEVEL:
        return ".".join(p[-3:])
    return ".".join(p[-2:])


def load_trusted():
    out = {}
    f = Path(__file__).with_name("trusted_domains.txt")
    if f.exists():
        for line in f.read_text(encoding="utf-8").splitlines():
            line = line.split("#")[0].split()
            if len(line) >= 2 and line[1].isdigit():
                out[line[0].lower()] = int(line[1])
    return out


def known_tier(host, trusted):
    """Domenin siyahıdakı səviyyəsi; rəsmi dövlət domeni üçün 1; tanınmırsa None."""
    best = None
    for dom, tier in trusted.items():
        if host == dom or host.endswith("." + dom):
            best = tier if best is None else min(best, tier)
    if best is None and is_official(host):
        best = 1
    return best


MONTHS = ("january|february|march|april|may|june|july|august|september|october|november|december|"
          "jan|feb|mar|apr|jun|jul|aug|sep|sept|oct|nov|dec|"
          "yanvar|fevral|mart|aprel|may|iyun|iyul|avqust|sentyabr|oktyabr|noyabr|dekabr|"
          "ocak|şubat|mart|nisan|mayıs|haziran|temmuz|ağustos|eylül|ekim|kasım|aralık|"
          "января|февраля|марта|апреля|мая|июня|июля|августа|сентября|октября|ноября|декабря")
_DAY = r"(?:[1-9]|[12]\d|3[01])"
_YEAR = r"(?:19|20)\d{2}"
WORD_DATE_RE = re.compile(r"(?i)\b(?:%s\.?\s+(?:%s)\.?(?:\s*,?\s*%s)?|(?:%s)\.?\s+%s(?:\s*,\s*%s)?)(?![\w%%])"
                          % (_DAY, MONTHS, _YEAR, MONTHS, _DAY, _YEAR))
ID_RE = re.compile(r"(?i)(?:\b(?:19|20)\d{2}/\d{1,5}\b(?!/)|\b(?:ISO|IEC|EN|GOST|ГОСТ|DIN|ASTM|RFC|HS|CN|NACE|ISIC|ICD|SKU|ID|CVE|PEP|ECE)[\s-]*\d[\d.\-/:]*"
                   r"|(?<=[A-Za-zƏəÖöÜüĞğİıŞşÇçА-Яа-я])-?\d+(?:\.\d+)*"   # G20, COVID-19, B2B, 5G
                   r"|\b24/7\b|\b(?:industry|sənaye|web|индустрия)\s+\d\.0\b"
                   r"|\b(?:constant|sabit)\s+(?:19|20)\d{2}\b|\b(?:19|20)\d{2}\s+(?:prices|qiymətləri|qiymətlərində|ценах)\b)")


SCALES = [("trilyon", r"trilyon|trillion|trln|trn|tn|трлн"), ("milyard", r"milyard|milyar|billion|bln|bn|mlrd|mrd|млрд"),
          ("milyon", r"milyon|million|mln|mio|млн"), ("min", r"min|thousand|тыс|bin")]
_SCALE_RE = re.compile(r"(?i)[ \u00a0]*(?:%s)(?![a-zа-я])" % "|".join("(?P<%s>%s)" % (k, v) for k, v in SCALES))


def scale_at(text, pos):
    """Ədədin ardınca gələn miqyas sözü (normallaşdırılmış) və ya None."""
    m = _SCALE_RE.match(text, pos)
    return next((k for k, _ in SCALES if m and m.group(k)), None)


def strip_for_scan(md):
    """Hesabat mətnindən mənbə tələb etməyən rəqəmləri çıxarır. Kod blokları SKAN EDİLİR (rəqəm gizlətmək olmasın)."""
    md = md.replace("`", " ")
    # mənbələr bölməsindəki tək linkdən ibarət sətirlər (identifikatorlar: "Fərman № 1200"), yalnız növbəti ## başlığa qədər
    m = re.search(r"(?mi)^##+\s*(mənbələr|sources|references|источники|kaynaklar|kaynakça)\b.*$", md)
    if m:
        rest = md[m.end():]
        nxt = re.search(r"(?m)^##\s", rest)
        sect, tail = (rest[:nxt.start()], rest[nxt.start():]) if nxt else (rest, "")
        sect = re.sub(r"(?m)^\s*(?:[-*+]|\d+[.)])\s*\[[^\]\n]*\]\([^)\n]*\)\s*$", " ", sect)
        md = md[:m.end()] + sect + tail
    md = re.sub(r"(?m)^\s*\[[^\]\n]+\]:\s*\S+.*$", " ", md)          # istinad tərifləri [1]: http...
    md = re.sub(r"\[\^?\d+\](?!\()", " ", md)                          # izah işarələri [12], [^3]
    md = re.sub(r"(?m)^(#+)\s*\d+(?:\.\d+)*\.?\s", r"\1 ", md)            # nömrəli başlıqlar "## 10. Nəticə"
    md = re.sub(r"(?:№|\bNo\.?|\bNr\.?)\s*\d[\w/-]*", " ", md)            # sənəd nömrəsi
    md = re.sub(r"(?:[×x]\s*)?10\s*(?:\^-?\d+|[⁰¹²³⁴⁵⁶⁷⁸⁹⁻]+)", " ", md)     # 10⁹, ×10^6
    md = ID_RE.sub(" ", md)
    md = WORD_DATE_RE.sub(" ", md)
    md = re.sub(r"\]\([^)]*\)", "]", md)
    md = re.sub(r"https?://\S+", " ", md)
    md = re.sub(r"(?m)^((?:Tarix|Date|Дата|Tarih):\s*)\d{4}-\d{2}-\d{2}", r"\1", md)   # yalnız tarixin özü
    md = re.sub(r"\b\d{4}-\d{2}-\d{2}\b", " ", md)
    md = re.sub(r"(?m)^\s*\d+[.)]\s", " ", md)
    return md


def heading_re(names, mark):
    return r"^##\s*(?:(?:%s)(?![\w])[^\n]*|[^\n]*<!--\s*%s\s*-->\s*)$" % ("|".join(map(re.escape, names)), mark)


def has_crit_heading(md):
    return bool(re.search("(?m)" + heading_re(CRIT_HEADINGS, CRIT_MARK), md))


def key_table_rows(md):
    pat = "(?ms)" + heading_re(KEY_HEADINGS, KEY_MARK) + r"(.*?)(?=^##\s|\Z)"
    m = re.search(pat, md)
    if not m:
        return None
    rows = [l for l in m.group(1).splitlines() if l.strip().startswith("|")]
    return [r for r in rows[2:] if r.strip("| -")]


SIGNED_RE = re.compile(r"(?i)[?&](expires|signature|x-amz-expires|x-amz-signature|se|sig|token|exp)=")


def signed_url(url):
    """Müddəti bitən imzalı link (S3, CDN, saytın öz imzalı yükləmə linkləri)."""
    return bool(SIGNED_RE.search(url or ""))


def refresh_signed(url, landing):
    """Sabit səhifədə eyni fayla (sorğu hissəsi olmadan eyni yol) gedən təzə linki tapır."""
    st, text, note, raw = fetch(landing)
    if st != 200 or not raw:
        return None
    want = urllib.parse.unquote(urllib.parse.urlsplit(url).path)
    for href in re.findall(r'(?i)href=["\']([^"\']+)["\']', raw):
        full = urllib.parse.urljoin(landing, html.unescape(href))
        if urllib.parse.unquote(urllib.parse.urlsplit(full).path) == want:
            return full
    return None


def today():
    return datetime.date.fromisoformat(os.environ.get("VERIFY_TODAY", datetime.date.today().isoformat()))


class Run:
    def __init__(self, delay):
        self.delay, self.cache, self.problems, self.lines = delay, {}, [], []
        self.landing, self.refreshed = {}, []  # imzalı link -> sabit səhifə (source_page)
        self.trusted = load_trusted()

    def bad(self, msg):
        self.problems.append(msg)
        self.lines.append("  ✘ " + msg)

    def ok(self, msg):
        self.lines.append("  ✔ " + msg)

    def page(self, url):
        if url not in self.cache:
            if self.cache:
                time.sleep(self.delay)
            r = fetch(url)
            if r[0] in (401, 403, 410) and signed_url(url) and self.landing.get(url):
                fresh = refresh_signed(url, self.landing[url])
                if fresh:
                    time.sleep(self.delay)
                    r2 = fetch(fresh)
                    if r2[0] == 200:
                        self.refreshed.append("%s -> %s səhifəsindən təzə link" % (url.split("?")[0], self.landing[url]))
                        r = r2
                if r[0] != 200:
                    r = (r[0], r[1], "%s; imzalı linkin müddəti bitib, source_page-də eyni fayl tapılmadı" % r[2], r[3])
            elif r[0] in (401, 403, 410) and signed_url(url):
                r = (r[0], r[1], "%s; link imzalıdır və müddəti bitə bilər: tapıntıya sənədin göründüyü sabit səhifəni "
                     "source_page kimi yaz" % r[2], r[3])
            self.cache[url] = r
        return self.cache[url]

    def classify_value(self, label, value, quote):
        """Dəyər sitatda yalnız aralığın ucu, mənfi ədəd, tarix və ya səhifə nömrəsi kimi keçirsə, problem mətnini qaytarır."""
        nums = raw_numbers(str(value))
        if len(nums) != 1:
            return None
        v = nums[0]
        signed = bool(re.match(r"\s*[-−–]\s*\d", to_ascii(str(value))))
        qa = to_ascii(quote)
        kinds = []
        for m in NUM_RE.finditer(qa):
            if not same_number(v, m.group()):
                continue
            pre, post = qa[max(0, m.start() - 20):m.start()], qa[m.end():m.end() + 20]
            if re.search(r"\d\s*[-–—]\s*$", pre) or re.match(r"\s*[-–—]\s*\d", post):
                kinds.append("aralığın ucu")
            elif re.search(r"(?:^|[^\w\d])[-−]\s*$", pre) and not signed:
                kinds.append("mənfi ədəd (dəyərdə işarə yoxdur)")
            elif any(d.start() <= m.start() < d.end() for d in WORD_DATE_RE.finditer(qa)) or \
                    re.search(r"\d{4}-\d{2}-$", pre) or re.match(r"-\d{2}-\d{2}", post) or re.search(r"\d{1,2}[./]$", pre) and re.match(r"[./]\d", post):
                kinds.append("tarixin hissəsi")
            elif re.search(r"(?i)(page|səhifə|səh\.|стр\.?|страница|sayfa)\s*(\d+\s*(of|из|/)\s*)?$", pre):
                kinds.append("səhifə nömrəsi")
            else:
                return None
        if kinds:
            return "DƏYƏR SİTATDA YALNIZ %s KİMİ KEÇİR: %s = %s, sitat: \"%s\"" % (kinds[0].upper(), label, value, quote[:120])
        return None

    def check_source(self, label, value, url, quote):
        """Rəqəm sitatda, sitat səhifədə. True/False."""
        if not url or not quote:
            self.bad("MƏNBƏSİZ (source_url və quote lazımdır): %s" % label)
            return False
        if not re.search(r"[^\W\d_]{3,}", str(quote)):
            self.bad("SİTAT KONTEKSTSİZDİR: %s. Sitatda rəqəmin nəyə aid olduğunu göstərən ən azı bir söz olmalıdır "
                     "(cədvəl sətrində sətrin adı ilə birlikdə), sitat: \"%s\"" % (label, str(quote)[:80]))
            return False
        if str(value).strip() and (not raw_numbers(str(value)) or
                                   (re.search(r"[^\W\d_]{3,}", str(value)) and norm_text(value) in norm_text(quote))):
            # mətn faktı (sahib, qurum adı, vəd: "1 saat ərzində", "8 Mart və Bilik Günü"): dəyər sitatda hərfi keçməlidir
            if norm_text(value) not in norm_text(quote):
                self.bad("DƏYƏR SİTATDA YOXDUR: %s = %s, sitat: \"%s\"" % (label, value, quote[:120]))
                return False
        else:
            nums = raw_numbers(str(value))
            core = nums[0] if len(nums) == 1 and not re.search(r"[^\W\d_]{3,}", str(value)) else value   # "12,5%" -> 12,5
            if not value_in(core, quote):
                self.bad("RƏQƏM SİTATDA YOXDUR: %s = %s, sitat: \"%s\"" % (label, value, quote[:120]))
                return False
            why = self.classify_value(label, value, quote)
            if why:
                self.bad(why)
                return False
        status, text, note, raw = self.page(url)
        if status != 200:
            self.bad("LİNK İŞLƏMİR (%s): %s" % (note or status, url))
            return False
        if note:
            self.bad("%s: %s" % (note, url))
            return False
        if not quote_in_text(quote, text):
            if quote_in_scripts(quote, raw):
                if len(re.findall(r"[^\W\d_]{3,}", text)) >= 8:   # səhifədə görünən mətn var: köhnə skript datası ola bilər
                    self.bad("SİTAT YALNIZ SKRİPT DATASINDADIR, görünən mətndə yoxdur: %s \"%s\". Görünən mətndəki rəqəmi işlət "
                             "(skript datası köhnə və ya ləğv edilmiş ola bilər)" % (url, quote[:100]))
                    return False
                self.lines.append("  · qeyd: sitat səhifənin skript datasında tapıldı (JavaScript səhifəsi)")
                return True
            if looks_js_only(raw, text):
                self.bad("SƏHİFƏ JAVASCRIPT İLƏ YÜKLƏNİR, sitat yoxlanıla bilmir: %s. Eyni datanın statik "
                         "səhifəsini, PDF-ini və ya API-sini tap" % url)
                return False
            self.bad("SİTAT TAPILMADI mənbə səhifəsində: %s \"%s\"" % (url, quote[:120]))
            return False
        return True

    def check_tier(self, label, item):
        """Səviyyəni yoxlayır; (səviyyə, 'siyahı'|'əsaslandırma') və ya (None, None)."""
        t = item.get("source_tier")
        if not isinstance(t, int) or not 1 <= t <= 6:
            self.bad("MƏNBƏ SƏVİYYƏSİ YOXDUR (source_tier 1–6 lazımdır): %s" % label)
            return None, None
        url = item.get("source_url", "")
        host = host_of(url)
        final = FINAL_URL.get(url)
        if final:
            self.bad("MƏNBƏ BAŞQA SAYTA YÖNLƏNDİRİR: %s, %s -> %s. Son ünvanı mənbə kimi yaz və səviyyəsini ona görə ver"
                     % (label, host, host_of(final)))
            return None, None
        k = known_tier(host, self.trusted)
        if k is not None:
            if t < k:
                self.bad("SƏVİYYƏ ŞİŞİRDİLİB: %s, %s siyahıda %d səviyyədir, %d yazılıb" % (label, host, k, t))
                return None, None
            return t, "siyahı"
        if t <= 3 and len(re.findall(r"[^\W\d_]{3,}", str(item.get("tier_reason", "")))) < 2:
            self.bad("SƏVİYYƏ ƏSASLANDIRILMAYIB: %s, %s tanınmış siyahıda yoxdur; tier_reason yaz (ən azı bir cümlə: "
                     "kimdir, niyə rəsmi və ya ilkin mənbədir) və ya səviyyəni 4–6 et" % (label, host))
            return None, None
        return t, ("əsaslandırma" if t <= 3 else "siyahı")


# Təxmin hesablamasında mənbə tələb etməyən sabitlər: vahid çevirmə (10^n), faiz və vaxt çevirmələri
EST_CALC_CONSTANTS = {1.0, 2.0, 7.0, 12.0, 24.0, 30.0, 52.0, 100.0, 365.0}


def _num(x):
    c = canon(str(x))
    if len(c) != 1:
        return None
    try:
        return float(next(iter(c)))
    except ValueError:
        return None


def _scaled_eq(a, b, rel=1e-6):
    """a = b × 1000^k (vahid miqyası: min, mln, mlrd)."""
    if a == 0 or b == 0:
        return a == b
    return any(abs(a - b * 1000.0 ** k) <= rel * abs(a) for k in range(-4, 5))


def _is_constant(x):
    if x in EST_CALC_CONSTANTS:
        return True
    if x > 0:
        e = round(__import__("math").log10(x))
        return abs(x - 10.0 ** e) <= 1e-9 * x   # 10, 1000, 1e6, 0.01 ...
    return False


def safe_calc(expr):
    """Yalnız ədədlər, + - * / ** və mötərizə. (nəticə, [literallar]) və ya xəta mətni."""
    import ast
    try:
        tree = ast.parse(str(expr).replace("^", "**").replace("×", "*").replace("÷", "/"), mode="eval")
    except SyntaxError as e:
        return None, None, "sintaksis xətası: %s" % e.msg
    lits = []
    ops = {ast.Add: lambda a, b: a + b, ast.Sub: lambda a, b: a - b, ast.Mult: lambda a, b: a * b,
           ast.Div: lambda a, b: a / b, ast.Pow: lambda a, b: a ** b}

    def ev(n):
        if isinstance(n, ast.Expression):
            return ev(n.body)
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)) and not isinstance(n.value, bool):
            lits.append(float(n.value))
            return float(n.value)
        if isinstance(n, ast.BinOp) and type(n.op) in ops:
            return ops[type(n.op)](ev(n.left), ev(n.right))
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.USub, ast.UAdd)):
            v = ev(n.operand)
            return -v if isinstance(n.op, ast.USub) else v
        raise ValueError("icazəsiz ifadə: %s" % type(n).__name__)
    try:
        return ev(tree), lits, None
    except (ValueError, ZeroDivisionError, OverflowError) as e:
        return None, None, str(e)


def check_estimate(R, name, f, md, findings, st):
    """Təxmin: calc hesablanır və dəyərlə tutuşdurulur; hər ədəd mənbəli fakt, açıq fərziyyə və ya sabitdir;
    ən azı biri mənbəli faktdır. (Müstəqil tənqiddə: düstursuz, səhv hesablanmış və ya mənbəsiz təxminlər keçirdi.)"""
    if not any(k in md for k in EST_MARKS):
        R.bad("TƏXMİN İŞARƏLƏNMƏYİB (hesabatda %s sözlərindən biri yoxdur): %s" % (" / ".join(EST_MARKS), name))
    if not f.get("formula"):
        R.bad("TƏXMİN ƏSASSIZDIR (formula lazımdır: hesablamanın sözlə izahı): %s" % name)
    calc = f.get("calc")
    if not calc:
        R.bad("TƏXMİNİN HESABLAMASI YOXDUR: %s. \"calc\" sahəsinə hesablanan ifadə yaz, məs. \"57.4e9 / 10180.8e3\" "
              "(yalnız ədədlər və + - * / ** ())" % name)
        return
    result, lits, err = safe_calc(calc)
    if err:
        R.bad("TƏXMİNİN HESABLAMASI OXUNMUR: %s (%s): %s" % (name, calc, err))
        return
    def all_nums(v):
        out = []
        for c in canon(str(v)):
            try:
                out.append(float(c))
            except ValueError:
                pass
        return out
    facts = [y for x in findings if isinstance(x, dict) and x.get("type") != "estimate" for y in all_nums(x.get("value"))]
    others = [y for x in findings if isinstance(x, dict) and x.get("type") == "estimate" and x is not f
              for y in all_nums(x.get("value"))]
    assum = [_num(r) for a in (f.get("assumptions") or []) for r in raw_numbers(str(a))]
    assum = [x for x in assum if x is not None]
    from_fact, loose = 0, []
    for v in lits:
        if any(_scaled_eq(v, x) for x in facts):
            from_fact += 1
        elif any(_scaled_eq(v, x) for x in others + assum) or _is_constant(v):
            continue
        else:
            loose.append(("%g" % v))
    if loose:
        R.bad("TƏXMİN GİRİŞİ MƏNBƏSİZDİR: %s; calc-dakı %s nə mənbəli faktın, nə \"assumptions\"-dakı fərziyyənin, "
              "nə də sabitin dəyəridir" % (name, ", ".join(loose[:6])))
    if not from_fact:
        R.bad("TƏXMİN HEÇ BİR MƏNBƏLİ FAKTA SÖYKƏNMİR: %s. Hesablamada ən azı bir mənbəli fakt tapıntısının dəyəri olmalıdır" % name)
    val = _num(f.get("value"))
    vn = f.get("value_num")
    ok_val = val is not None and any(abs(result - val * 1000.0 ** k) <= 0.01 * abs(result) + 1e-9 for k in range(-4, 5))
    if isinstance(vn, (int, float)) and abs(result - vn) <= 0.01 * abs(result) + 1e-9:
        ok_val = True
    if not ok_val:
        R.bad("TƏXMİN HESABLAMAYA UYĞUN DEYİL: %s = %s, amma calc (%s) = %s" % (name, f.get("value"), calc, "%g" % result))
    for inp in [str(x) for x in (f.get("inputs") or [])]:
        for raw in raw_numbers(inp):
            xs = all_nums(raw)
            if not xs or trivial(norm_num(raw)) or any(_is_constant(x) or any(_scaled_eq(x, y) for y in facts + others) for x in xs):
                continue
            R.bad("TƏXMİN GİRİŞİ MƏNBƏSİZDİR: %s; inputs-dakı %s heç bir fakt tapıntısının dəyəri deyil "
                  "(öz fərziyyəndirsə \"assumptions\"-a yaz)" % (name, raw))
    assumptions = [str(x) for x in (f.get("assumptions") or [])]
    if assumptions:
        st["assumptions"].append("%s: %s" % (name, "; ".join(assumptions)))


SIDECARS = (".findings.json", ".coverage.json", ".critique.json", ".brief.json")


def report_hash(report_path):
    """Hesabat və yanındakı faylların məzmun hash-ı. Hook vaxt damğasına yox, buna baxır
    (müstəqil tənqiddə: Bash ilə hesabat yazıb quality.md-ni "touch" etmək yoxlamadan yayınırdı)."""
    import hashlib
    rp = Path(report_path)
    h = hashlib.sha256()
    for f in [rp] + [rp.with_name(rp.name[:-len(rp.suffix)] + s) for s in SIDECARS]:
        try:
            h.update(f.read_bytes())
        except OSError:
            h.update(b"-")
    return h.hexdigest()[:16]


# Bazar həcmi üsulları (peşəkar praktika: ən azı iki müstəqil üsul və uzlaşdırma)
SIZING_METHODS = {"top_down", "bottom_up", "apparent_consumption", "per_capita_analogue", "leader_share", "supply_side",
                  "official_statistic"}
SIZING_TYPES = {"market", "business", "global_market"}
# Qərar yönümlü növlər: araşdırma bir qərar üçündür, brief.json məcburidir
DECISION_TYPES = {"market", "business", "target_markets", "marketing", "tech_recommendation", "global_market",
                  "company", "due_diligence"}


def check_sizing(R, types, items, findings):
    """market_size "found" isə: ən azı iki fərqli üsul, hər birinin dəyəri tapıntılarda, və uzlaşdırma izahı."""
    if not (set(types) & SIZING_TYPES):
        return
    ms = items.get("market_size") if isinstance(items, dict) else None
    if not isinstance(ms, dict) or ms.get("status") != "found":
        return
    methods = [m for m in (ms.get("methods") or []) if isinstance(m, dict)]
    names = {str(m.get("method")) for m in methods}
    bad = names - SIZING_METHODS
    if bad:
        R.bad("BAZAR HƏCMİ ÜSULU TANINMIR: %s (bunlardan biri: %s)" % (", ".join(sorted(bad)), ", ".join(sorted(SIZING_METHODS))))
    if len(names & SIZING_METHODS) < 2:
        R.bad("BAZAR HƏCMİ BİR ÜSULLA: market_size \"found\" üçün coverage.json-da ən azı iki fərqli üsul lazımdır "
              "(methods: [{\"method\": \"top_down\", \"value\": \"...\"}, {\"method\": \"bottom_up\", ...}]); "
              "ikinci üsul mümkün deyilsə status \"partial\" yaz və səbəbini göstər")
    values = {norm_num(str(f.get("value"))) for f in findings if isinstance(f, dict) and f.get("value") not in (None, "")}
    for m in methods:
        if norm_num(str(m.get("value", ""))) not in values:
            R.bad("BAZAR HƏCMİ ÜSULUNUN DƏYƏRİ TAPINTILARDA YOXDUR: %s = %s (hər üsulun nəticəsi fakt və ya təxmin tapıntısı olmalıdır)"
                  % (m.get("method"), m.get("value")))
    if len(str(ms.get("reconciliation", "")).strip()) < 30:
        R.bad("BAZAR HƏCMİ UZLAŞDIRILMAYIB: market_size-da \"reconciliation\" yaz: üsullar arasındakı fərq, səbəbi və hansına niyə daha çox etibar edirsən")


def check_brief(R, stem, types, items, cov):
    """Qərar yönümlü araşdırmada brief.json: hansı qərar, meyarlar, kritik məchullar; cavabsız kritik məchul üçün
    ilkin araşdırma planı (müstəqil Opus tənqidi: hesabatlar qərar sualı olmadan yoxlama siyahısı doldururdu)."""
    if not (set(types) & DECISION_TYPES):
        return
    bp = Path(str(stem) + ".brief.json")
    if not bp.exists():
        R.bad("QƏRAR ÇƏRÇİVƏSİ YOXDUR: %s. Araşdırmadan əvvəl yaz: {\"decision\": \"hansı qərar verilir\", "
              "\"criteria\": [\"qərarı nə müəyyən edir\"], \"critical_unknowns\": [{\"question\": \"...\", \"section\": \"<coverage açarı>\"}]}" % bp.name)
        return
    try:
        b = json.loads(bp.read_text(encoding="utf-8"))
        assert isinstance(b, dict)
    except Exception as e:
        R.bad("brief.json oxunmadı: %s" % e)
        return
    if len(re.findall(r"[^\W\d_]{3,}", str(b.get("decision", "")))) < 4:
        R.bad("QƏRAR YAZILMAYIB: brief.json-da \"decision\" bir cümlə olmalıdır (kim, nəyi seçir və ya edir)")
    if not [c for c in (b.get("criteria") or []) if str(c).strip()]:
        R.bad("QƏRAR MEYARLARI YOXDUR: brief.json-da \"criteria\" siyahısı")
    unk = [u for u in (b.get("critical_unknowns") or []) if isinstance(u, dict) and str(u.get("question", "")).strip()]
    if not unk:
        R.bad("KRİTİK MƏCHULLAR YOXDUR: brief.json-da \"critical_unknowns\": qərarı dəyişə biləcək ən azı bir sual")
    for u in unk:
        sec = u.get("section")
        st_ = (items.get(sec) or {}).get("status") if isinstance(items, dict) and isinstance(items.get(sec), dict) else None
        resolved = st_ == "found" or str(u.get("answer", "")).strip()
        if not resolved:
            plan = u.get("primary_research") or {}
            if not (isinstance(plan, dict) and str(plan.get("method", "")).strip() and str(plan.get("sample", "")).strip()):
                R.bad("CAVABSIZ KRİTİK MƏCHUL ÜÇÜN İLKİN ARAŞDIRMA PLANI YOXDUR: \"%s\". primary_research: {\"method\": "
                      "\"sorğu / müsahibə / sahə yoxlaması / sınaq satışı\", \"sample\": \"kimlərdən, neçə\", \"cost_time\": \"...\"}"
                      % str(u.get("question"))[:80])
            else:
                cov.setdefault("plans", []).append("%s -> %s (%s)" % (u.get("question"), plan.get("method"), plan.get("sample")))


def verify(report_path, delay=1.0, out=sys.stdout):
    report_path = Path(report_path)
    stem = report_path.with_suffix("")
    findings_path = Path(str(stem) + ".findings.json")
    coverage_path = Path(str(stem) + ".coverage.json")
    if not report_path.exists():
        print("Hesabat tapılmadı: %s" % report_path, file=out)
        return 1
    md = report_path.read_text(encoding="utf-8")
    if not findings_path.exists():
        print("✘ TAPINTI FAYLI YOXDUR: %s\nƏvvəlcə findings.json, sonra hesabatı yaz." % findings_path, file=out)
        return 1
    try:
        findings = json.loads(findings_path.read_text(encoding="utf-8"))
        assert isinstance(findings, list)
    except Exception as e:
        print("✘ findings.json oxunmadı: %s" % e, file=out)
        return 1

    R = Run(delay)
    scan = strip_for_scan(md)
    allowed = set()
    st = {"key_single": [], "assumptions": [], "ambiguous": [], "facts": 0, "verified": 0, "estimates": 0, "tiers": {}, "manual_tier": [], "key": 0,
          "key_primary": 0, "key_corroborated": 0, "stale": [], "discrepancies": []}

    for f in findings:
        if isinstance(f, dict):
            for src in [f] + [c for c in (f.get("corroboration") or []) if isinstance(c, dict)]:
                if src.get("source_page") and src.get("source_url"):
                    R.landing[src["source_url"]] = src["source_page"]
    all_values = [str(f.get("value")) for f in findings if isinstance(f, dict) and f.get("value") not in (None, "")]
    for i, f in enumerate(findings, 1):
        if not isinstance(f, dict):
            R.lines.append("[%d]" % i)
            R.bad("TAPINTI OBYEKT DEYİL: #%d" % i)
            continue
        name = f.get("indicator", "#%d" % i)
        val = norm_num(f.get("value", ""))
        R.lines.append("[%d] %s = %s%s" % (i, name, f.get("value", "?"), "  (əsas)" if f.get("key") else ""))
        if not val:
            R.bad("DƏYƏR YOXDUR: %s" % name)
            continue
        allowed.add(val)
        allowed.update(numbers_in(str(f.get("value", ""))))   # "5–7", "12,5%", "57,4 milyard", "8.4 LTS"
        allowed.update(re.findall(r"(?:19|20)\d{2}", str(f.get("period", ""))))   # dövrdən yalnız illər

        if f.get("type") == "estimate":
            st["estimates"] += 1
            check_estimate(R, name, f, md, findings, st)
            for part in [str(x) for x in (f.get("inputs") or [])] + [str(x) for x in (f.get("assumptions") or [])]:
                allowed.update(numbers_in(part))   # hər giriş ayrıca: "9 800", "73", "640" birləşib "73 640" olmasın
            continue

        st["facts"] += 1
        if not value_in(val, scan):
            R.lines.append("  · qeyd: bu dəyər hesabat mətnində istifadə olunmayıb")
        n0 = len(R.problems)
        src_ok = R.check_source(name, f.get("value"), f.get("source_url", ""), f.get("quote", ""))
        tier, how = R.check_tier(name, f)
        if tier:
            st["tiers"][tier] = st["tiers"].get(tier, 0) + 1
            if how == "əsaslandırma":
                st["manual_tier"].append("%s: %s (%s)" % (name, host_of(f["source_url"]), f.get("tier_reason")))

        # köhnəlik
        per = str(f.get("period", ""))
        if not per.strip():
            R.bad("DÖVR YOXDUR: %s. Hər fakt üçün period yaz (il, rüb, tarix)" % name)
        years = [int(y) for y in re.findall(r"(?:19|20)\d{2}", per)]
        years += [int(y[:2] + z) for y, z in re.findall(r"((?:19|20)\d{2})/(\d{2})\b", per)]   # maliyyə ili 2023/24
        if years and max(years) < today().year - STALE_YEARS:
            if not str(f.get("stale_note", "")).strip():
                R.bad("KÖHNƏ DATA İŞARƏLƏNMƏYİB: %s, dövr %s. Daha yenisini axtar; yoxdursa stale_note yaz "
                      "(harada axtardın və niyə yenisi yoxdur)" % (name, f.get("period")))
            else:
                st["stale"].append("%s (%s): %s" % (name, f.get("period"), f.get("stale_note")))

        # çarpaz təsdiq
        good_corr, corr_tiers = 0, []
        base = registrable(origin_host(f.get("source_url", "")))
        corr = f.get("corroboration") or []
        for j, c in enumerate(corr if isinstance(corr, list) else [], 1):
            lab = "%s, təsdiq mənbəyi %d" % (name, j)
            if not isinstance(c, dict):
                R.bad("TƏSDİQ MƏNBƏYİ OBYEKT DEYİL: %s" % lab)
                continue
            allowed.add(norm_num(c.get("value", "")))
            c_origin = origin_host(c.get("source_url", ""))
            if c_origin.startswith("arxiv:"):
                R.bad("MÜSTƏQİL DEYİL: %s arxiv nüsxəsidir (%s); arxiv müstəqil təsdiq ola bilməz" % (lab, c_origin[6:]))
                continue
            if registrable(c_origin) == base:
                R.bad("MÜSTƏQİL DEYİL: %s əsas mənbə ilə eyni domendədir (%s)" % (lab, base))
                continue
            c_page = R.page(c.get("source_url", "")) if c.get("source_url") else (0, "", "", "")
            if c_page[0] == 200 and len(str(f.get("quote", ""))) >= 10 and quote_in_text(f.get("quote", ""), c_page[1]):
                R.bad("MÜSTƏQİL DEYİL: %s, təsdiq səhifəsində əsas mənbənin sitatı hərfi keçir (eyni mətnin surəti). "
                      "Rəqəmi özü ölçən başqa qurum tap" % lab)
                continue
            if copied_quote(f.get("quote", ""), c.get("quote", "")):
                R.bad("MÜSTƏQİL DEYİL: %s, sitat əsas mənbədəki sitatla eynidir (köçürmə əlaməti). "
                      "Rəqəmi özü ölçən başqa qurum tap" % lab)
                continue
            c_ok = R.check_source(lab, c.get("value"), c.get("source_url", ""), c.get("quote", ""))
            c_tier, c_how = R.check_tier(lab, c)
            if c_tier and c_how == "əsaslandırma":
                st["manual_tier"].append("%s: %s (%s)" % (lab, host_of(c.get("source_url", "")), c.get("tier_reason")))
            if not (c_ok and c_tier):
                continue
            a, b = f.get("value_num"), c.get("value_num")
            if not isinstance(a, (int, float)) or not isinstance(b, (int, float)):
                R.bad("MÜQAYİSƏ MÜMKÜN DEYİL: %s, hər iki mənbədə value_num (eyni vahiddə ədəd) lazımdır" % lab)
                continue
            if sig_digits(b) != sig_digits(c.get("value")):
                R.bad("value_num DƏYƏRLƏ UYĞUN DEYİL: %s (%s və %s)" % (lab, c.get("value"), b))
                continue
            diff = abs(a - b) / abs(a) if a else (0.0 if b == 0 else 1.0)
            if diff > AGREE_TOLERANCE:
                note = str(f.get("discrepancy_note", "")).strip()
                if not note:
                    R.bad("ZİDDİYYƏT: %s, mənbələr %.0f%% fərqlənir (%s və %s). Səbəbi araşdır və "
                          "discrepancy_note yaz, hesabatda hər iki rəqəmi göstər" % (lab, diff * 100, f.get("value"), c.get("value")))
                else:
                    st["discrepancies"].append("%s: %s və %s (%.0f%%). %s" % (name, f.get("value"), c.get("value"), diff * 100, note))
                continue
            good_corr += 1
            corr_tiers.append(c_tier)
        if isinstance(f.get("value_num"), (int, float)) and sig_digits(f["value_num"]) != sig_digits(f.get("value")):
            R.bad("value_num DƏYƏRLƏ UYĞUN DEYİL: %s (%s və %s)" % (name, f.get("value"), f["value_num"]))

        # əsas rəqəm qaydası
        if f.get("key"):
            st["key"] += 1
            if tier and tier <= 2:
                st["key_primary"] += 1
                if good_corr:
                    st["key_corroborated"] += 1
                else:
                    st["key_single"].append("%s = %s (%s)" % (name, f.get("value"), host_of(f.get("source_url", ""))))
            elif tier and good_corr and (tier <= 4 or min(corr_tiers) <= 3):
                st["key_corroborated"] += 1
            elif tier and tier >= 5 and good_corr:
                R.bad("ƏSAS RƏQƏM ZƏİF MƏNBƏLƏRƏ SÖYKƏNİR: %s, %d səviyyəli mənbə yalnız 1–3 səviyyəli "
                      "mənbə ilə təsdiqlənə bilər" % (name, tier))
            elif tier:
                R.bad("ƏSAS RƏQƏM TƏK MƏNBƏYƏ SÖYKƏNİR: %s (%d səviyyə). İlkin rəsmi mənbə tap və ya "
                      "müstəqil ikinci mənbə ilə təsdiqlə (corroboration)" % (name, tier))
        if src_ok and ambiguous_match(f.get("value"), f.get("quote", "")):
            st["ambiguous"].append("%s = %s, sitat: \"%s\"" % (name, f.get("value"), f.get("quote", "")[:120]))
        if src_ok and len(R.problems) == n0:
            st["verified"] += 1
            R.ok("TƏSDİQLƏNDİ" + (" (+%d müstəqil mənbə)" % good_corr if good_corr else ""))

    # ölkə mənbə xəritəsi: plugin-də və ya iş qovluğunda olmalıdır (source-map)
    countries = sorted({str(f.get("country", "")).strip().upper() for f in findings if isinstance(f, dict)
                        and re.fullmatch(r"[A-Za-z]{2}", str(f.get("country", "")).strip())})
    plugin_maps = Path(__file__).resolve().parent.parent / "skills" / "source-map" / "references" / "countries"
    work_maps = report_path.resolve().parent.parent / "research-data" / "sources"
    for cc in countries:
        if not (plugin_maps / ("%s.md" % cc)).exists() and not (work_maps / ("%s.md" % cc)).exists():
            R.bad("ÖLKƏ MƏNBƏ FAYLI YOXDUR: %s. Bu ölkənin xəritəsi yoxdur; source-map skill-inə görə əvvəlcə "
                  "research-data/sources/%s.md yarat (statistika qurumu, mərkəzi bank, gömrük, reyestr, "
                  "qanunvericilik bazası və s., hər biri URL və data formatı ilə)" % (cc, cc))

    # hesabat mətni
    R.lines.append("[hesabat mətni]")
    allowed_canon = {next(iter(canon(a))) for a in allowed if len(canon(a)) == 1}
    stray = set()
    scan_a = to_ascii(scan)
    for m in NUM_RE.finditer(scan_a):
        r = m.group()
        n = norm_num(r)
        # tək rəqəm və il yalnız kəmiyyət kimi işlənməyəndə mənbəsiz qala bilər: "9%", "2040 million USD" kəmiyyətdir
        quantity = QUANTITY_AFTER.match(scan_a, m.end()) is not None or \
            QUANTITY_BEFORE.search(scan_a[max(0, m.start() - 4):m.start()]) is not None
        if n in allowed or (trivial(n) and not quantity) or splits_into(r, allowed) \
                or (len(canon(r)) == 1 and canon(r) <= allowed_canon):
            continue
        stray.add(n)
    stray = sorted(stray)
    for n in stray:
        R.bad("MƏNBƏSİZ RƏQƏM hesabatda (findings.json-da yoxdur): %s" % n)
    # Miqyas: mənbədə "57,4 milyard", hesabatda "57,4 trilyon" (müstəqil tənqid a01)
    quote_scale = {}
    for f in findings:
        if isinstance(f, dict) and f.get("type") != "estimate" and f.get("quote"):
            for m in NUM_RE.finditer(to_ascii(f["quote"])):
                sc = scale_at(to_ascii(f["quote"]), m.end())
                if sc:
                    quote_scale.setdefault(norm_num(m.group()), set()).add(sc)
    for m in NUM_RE.finditer(scan_a):
        n = norm_num(m.group())
        sc = scale_at(scan_a, m.end())
        if sc and n in quote_scale and sc not in quote_scale[n]:
            R.bad("MİQYAS UYĞUN DEYİL: hesabatda %s %s, mənbə sitatında %s" % (m.group(), sc, "/".join(sorted(quote_scale[n]))))

    rows = key_table_rows(md)
    if rows is None:
        R.bad("Əsas rəqəmlər bölməsi yoxdur (başlıq bunlardan biri olmalıdır: %s; başqa dildə başlığın sonuna "
              "<!-- %s --> yaz)" % (", ".join("## " + h for h in KEY_HEADINGS), KEY_MARK))
    else:
        refs = dict(re.findall(r"(?m)^\s*\[([^\]\n]+)\]:\s*(\S+)", md))
        srcs = set()
        for f in findings:
            if isinstance(f, dict):
                for src in [f] + [c for c in (f.get("corroboration") or []) if isinstance(c, dict)]:
                    for k in ("source_url", "source_page"):
                        if src.get(k):
                            srcs.add(str(src[k]).split("#")[0].rstrip("/"))
        for r in rows:
            if any(k in r for k in EST_MARKS):
                continue
            links = re.findall(r"\]\((https?://[^)\s]+)\)", r) + [refs[x] for x in re.findall(r"\]\[([^\]]+)\]", r) if x in refs]
            if not links:
                R.bad("CƏDVƏL SƏTRİNDƏ MƏNBƏ LİNKİ YOXDUR: %s" % r.strip()[:100])
            elif not any(l.split("#")[0].rstrip("/") in srcs for l in links):
                R.bad("CƏDVƏL SƏTRİNDƏKİ LİNK HEÇ BİR TAPINTININ MƏNBƏYİ DEYİL: %s" % r.strip()[:100])
    if st["facts"] and not st["key"]:
        R.bad("ƏSAS RƏQƏM SEÇİLMƏYİB: nəticənin söykəndiyi tapıntılara \"key\": true yaz")
    if not stray and rows:
        R.ok("mənbəsiz rəqəm yoxdur, cədvəl sətirlərində link var")

    # əhatə
    R.lines.append("[əhatə]")
    cov = {"found": 0, "partial": 0, "not_found": 0, "gaps": []}
    if not coverage_path.exists():
        R.bad("ƏHATƏ FAYLI YOXDUR: %s. Araşdırmadan əvvəl yoxlama siyahısını yaz" % coverage_path.name)
    else:
        try:
            cv = json.loads(coverage_path.read_text(encoding="utf-8"))
            items = cv["items"]
            assert isinstance(items, dict)
        except Exception as e:
            R.bad("coverage.json oxunmadı: %s" % e)
            items, cv = {}, {}
        types = cv.get("type") or "other"
        types = [types] if isinstance(types, str) else (list(types) if isinstance(types, list) else [str(types)])
        unknown = [t for t in types if t not in TYPE_DIMENSIONS]
        if unknown:
            R.bad("ARAŞDIRMA NÖVÜ TANINMIR: %s (bunlardan biri və ya siyahısı: %s)"
                  % (", ".join(map(str, unknown)), ", ".join(TYPE_DIMENSIONS)))
        required = []
        for t in types:
            for d in TYPE_DIMENSIONS.get(t, []):
                if d not in required:
                    required.append(d)
        missing = [d for d in required if d not in items]
        if missing:
            R.bad("ƏHATƏ NATAMAM: %s araşdırmasında bu bölmələr yoxdur: %s" % ("+".join(types), ", ".join(missing)))
        if not required and len(items) < 3:
            R.bad("ƏHATƏ NATAMAM: ən azı 3 alt sual lazımdır")
        cov["types"] = types
        for k, v in items.items():
            if not isinstance(v, dict):
                R.bad("ƏHATƏ BÖLMƏSİ OBYEKT DEYİL: %s ({\"status\": ...} olmalıdır)" % k)
                continue
            s = v.get("status")
            if s not in STATUSES:
                R.bad("ƏHATƏ STATUSU YANLIŞDIR: %s (found / partial / not_found olmalıdır)" % k)
                continue
            cov[s] += 1
            if s != "found":
                searched = [x for x in (v.get("searched") or []) if str(x).strip()]
                if len(searched) < 2:
                    R.bad("AXTARIŞ YERİ GÖSTƏRİLMƏYİB: %s tapılmayıb və ya natamamdır; ən azı 2 axtarış yeri yaz (searched)" % k)
                else:
                    cov["gaps"].append("%s (%s): axtarılıb: %s" % (k, s, "; ".join(map(str, searched))))
        if items and not any("ƏHATƏ" in p or "AXTARIŞ" in p for p in R.problems):
            R.ok("əhatə siyahısı tamdır: %d tapıldı, %d qismən, %d tapılmadı" % (cov["found"], cov["partial"], cov["not_found"]))
        check_sizing(R, types, items, findings)
        check_brief(R, stem, types, items, cov)

    # tənqid
    R.lines.append("[tənqid]")
    critique_path = Path(str(stem) + ".critique.json")
    crit = {"author": "", "n": 0, "accepted": 0, "partially": 0, "rejected": 0, "rejected_high": [], "weakest": "", "counter": ""}
    if not critique_path.exists():
        R.bad("TƏNQİD FAYLI YOXDUR: %s. Hesabatı critic subagentinə ver" % critique_path.name)
    else:
        n0 = len(R.problems)
        try:
            cr = json.loads(critique_path.read_text(encoding="utf-8"))
            assert isinstance(cr, dict)
        except Exception as e:
            R.bad("critique.json oxunmadı: %s" % e)
            cr = {}
        author = str(cr.get("author", "")).strip().lower()
        crit["author"] = author
        if author != "critic":
            R.bad("TƏNQİD MÜSTƏQİL DEYİL: critique.json-u hesabatın müəllifi yazıb (author: %s). "
                  "verified-research:critic subagentini işə sal" % author)
        objs = [o for o in (cr.get("objections") or []) if isinstance(o, dict)]
        if len(objs) < MIN_OBJECTIONS:
            R.bad("TƏNQİD NATAMAM: ən azı %d etiraz lazımdır, %d var" % (MIN_OBJECTIONS, len(objs)))
        for k, o in enumerate(objs, 1):
            text = str(o.get("text", "")).strip()
            lab = "etiraz %d (%s)" % (k, text[:60])
            if len(text) < MIN_NOTE:
                R.bad("ETİRAZ BOŞDUR: etiraz %d" % k)
                continue
            if o.get("severity") not in SEVERITIES:
                R.bad("ETİRAZIN CİDDİLİYİ YANLIŞDIR: %s (high / medium / low olmalıdır)" % lab)
                continue
            if o.get("response") not in RESPONSES:
                R.bad("ETİRAZ CAVABSIZDIR: %s (response: accepted / partially / rejected)" % lab)
                continue
            note = str(o.get("response_note", "")).strip()
            if len(note) < MIN_NOTE:
                R.bad("ETİRAZIN CAVABI İZAHSIZDIR: %s. response_note yaz: hesabatda nə dəyişdi və ya niyə dəyişmədi" % lab)
                continue
            crit["n"] += 1
            crit[o["response"]] += 1
            if o["response"] == "rejected" and o["severity"] == "high":
                crit["rejected_high"].append("%s. Rədd səbəbi: %s" % (text, note))
        crit["counter"] = str(cr.get("counter_case", "")).strip()
        if len(crit["counter"]) < MIN_NOTE:
            R.bad("ƏKS MÖVQE YOXDUR: counter_case yaz (nəticənin əksini müdafiə edən ən güclü arqument)")
        weak = [a for a in (cr.get("assumptions") or []) if isinstance(a, dict) and a.get("weakest") and str(a.get("text", "")).strip()]
        if not weak:
            R.bad("ƏN ZƏİF FƏRZİYYƏ GÖSTƏRİLMƏYİB: assumptions siyahısında birinə \"weakest\": true yaz")
        else:
            crit["weakest"] = str(weak[0]["text"]).strip()
        if not has_crit_heading(md):
            R.bad("Tənqid bölməsi yoxdur (başlıq bunlardan biri olmalıdır: %s; başqa dildə başlığın sonuna "
                  "<!-- %s --> yaz)" % (", ".join("## " + h for h in CRIT_HEADINGS), CRIT_MARK))
        else:
            # Real sınaqda tapıldı (due diligence): bölmə yer tutucu qalmışdı, qəbul edilmiş ciddi etiraz hesabata düşməmişdi
            m = re.search("(?m)" + heading_re(CRIT_HEADINGS, CRIT_MARK), md)
            body = md[m.end():]
            nxt = re.search(r"(?m)^##\s", body)
            body = body[:nxt.start()] if nxt else body
            cj = " ".join([str(cr.get("counter_case", ""))] + [str(o.get("text", "")) for o in objs] +
                          [str(a.get("text", "")) for a in (cr.get("assumptions") or []) if isinstance(a, dict)])
            stems = lambda t: {w[:5] for w in re.findall(r"[^\W\d_]{5,}", norm_text(t))}
            overlap = len(stems(body) & stems(cj))
            if len(re.findall(r"\w+", body)) < MIN_CRIT_WORDS or re.search(PLACEHOLDER_RE, body) or overlap < 3:
                R.bad("TƏNQİD BÖLMƏSİ BOŞDUR və ya yer tutucudur: ən zəif fərziyyəni, əks mövqeyi, etirazları "
                      "və cavabları hesabata yaz")
            try:
                if critique_path.stat().st_mtime > Path(report_path).stat().st_mtime + 1:
                    R.bad("HESABAT TƏNQİDDƏN SONRA YENİLƏNMƏYİB: critique.json hesabatdan yenidir; qəbul edilmiş "
                          "etirazları nəticə və tövsiyələrə daxil et və hesabatı yenidən yaz")
            except OSError:
                pass
        if len(R.problems) == n0:
            R.ok("tənqid: %d etiraz (%d qəbul, %d qismən, %d rədd), əks mövqe və ən zəif fərziyyə var"
                 % (crit["n"], crit["accepted"], crit["partially"], crit["rejected"]))

    # keyfiyyət xülasəsi
    q = ["# Keyfiyyət xülasəsi: %s" % report_path.name, "",
         "Bu fayl yoxlama skripti tərəfindən yaradılıb, model tərəfindən yox.", "",
         "- Yoxlama: %s (%d problem)" % ("KEÇDİ" if not R.problems else "UĞURSUZ", len(R.problems)),
         "- Fakt tapıntıları: %d, mənbədə təsdiqləndi: %d; təxminlər: %d" % (st["facts"], st["verified"], st["estimates"]),
         "- Mənbə səviyyələri (1 ən yaxşı): " + (", ".join("%d-ci: %d" % (t, n) for t, n in sorted(st["tiers"].items())) or "yoxdur"),
         "- Əsas rəqəmlər: %d; ilkin və ya beynəlxalq rəsmi mənbədən: %d; müstəqil mənbə ilə təsdiqlənib: %d" % (st["key"], st["key_primary"], st["key_corroborated"]),
         "- Araşdırma növü: %s" % " + ".join(cov.get("types") or ["?"]),
         "- Əhatə: %d tapıldı, %d qismən, %d tapılmadı%s" % (cov["found"], cov["partial"], cov["not_found"],
             "  **ZƏİF ƏHATƏ: bölmələrin yarıdan çoxu cavabsız və ya qismən qalıb; nəticələri ehtiyatla oxu**"
             if (cov["partial"] + cov["not_found"]) > cov["found"] else ""),
         "- Tənqid: %d etiraz; %d qəbul, %d qismən, %d rədd" % (crit["n"], crit["accepted"], crit["partially"], crit["rejected"]), ""]
    if crit["weakest"]:
        q += ["## Ən zəif fərziyyə", crit["weakest"], ""]
    if crit["counter"]:
        q += ["## Əks mövqe", crit["counter"], ""]
    corpus = Path(report_path).resolve().parent.parent / "research-data" / "corpus.db"
    if corpus.exists():
        try:
            import sqlite3
            cdb = sqlite3.connect(str(corpus))
            scanned = cdb.execute("select count(*) from docs").fetchone()[0]
            okd, doms = cdb.execute("select count(*), count(distinct domain) from docs where status = 200 and text_len > 200 and kind != 'off-topic'").fetchone()
            nq = cdb.execute("select count(*) from queries").fetchone()[0]
            cited = {f.get("source_url") for f in findings if isinstance(f, dict) and f.get("source_url")}
            q.insert(len(q) - 1,
                     "- Korpus (dərin araşdırma): %d sənəd tarandı, %d oxuna bildi, %d domen, %d sorğu; hesabatda %d mənbə URL-i istinad edilib"
                     % (scanned, okd, doms, nq, len(cited)))
        except Exception:
            pass
    if R.refreshed:
        q += ["## İmzalı linklər sabit səhifədən yeniləndi"] + ["- " + x for x in R.refreshed] + [""]
    for title, arr in (("İnsan baxmalıdır: səviyyəsi siyahı ilə yox, əsaslandırma ilə qəbul edilən mənbələr", st["manual_tier"]),
                       ("İnsan baxmalıdır: Rədd edilmiş ciddi etirazlar", crit["rejected_high"]),
                       ("İnsan baxmalıdır: dəyər ardıcıl tam ədədlərin bir hissəsidir (məs. '30 439 102'), "
                        "sərhəd qeyri-müəyyəndir", st["ambiguous"]),
                       ("Cavabsız kritik məchullar və onları bağlamaq üçün ilkin araşdırma planı", cov.get("plans", [])),
                       ("İnsan baxmalıdır: təxminlərdəki mənbəsiz fərziyyələr", st["assumptions"]),
                       ("İnsan baxmalıdır: tək (rəsmi) mənbəyə söykənən, ikinci mənbə ilə təsdiqlənməmiş əsas rəqəmlər", st["key_single"][:40]),
                       ("Köhnə data", st["stale"]), ("Mənbələr arası fərqlər", st["discrepancies"]),
                       ("Boşluqlar", cov["gaps"]), ("Problemlər", R.problems)):
        if arr:
            q += ["## " + title] + ["- " + a for a in arr] + [""]
    q += ["## Skript nəyi yoxlamır",
          "- Mənbənin özünün düzgünlüyünü", "- Sitatın həqiqətən həmin göstəriciyə, ölkəyə və tərifə aid olduğunu",
          "- Daha yaxşı mənbənin mövcud olub-olmadığını", "- Təhlil və tövsiyələrin əsaslılığını",
          "- Etirazların və onlara verilən cavabların haqlı olub-olmadığını (yalnız mövcudluğunu yoxlayır)", ""]
    try:
        q.insert(0, "<!-- verified-research: %s %s -->" % ("ok" if not R.problems else "fail", report_hash(report_path)))
        Path(str(stem) + ".quality.md").write_text("\n".join(q), encoding="utf-8")
    except OSError:
        pass

    print("\n".join(R.lines), file=out)
    print("\nNəticə: %d/%d fakt təsdiqləndi, %d problem. Keyfiyyət xülasəsi: %s.quality.md"
          % (st["verified"], st["facts"], len(R.problems), stem.name), file=out)
    print("YOXLAMA KEÇDİ" if not R.problems else "YOXLAMA UĞURSUZ", file=out)
    LAST_PROBLEMS[:] = R.problems
    return 0 if not R.problems else 1


# Sonuncu yoxlamanın problemləri (hook mərhələ problemlərini rəqəm problemlərindən ayırmaq üçün oxuyur)
LAST_PROBLEMS = []
# Qaralama mərhələsində gözlənilən problemlər: tənqid hesabat yazıldıqdan SONRA aparılır
STAGE_PREFIXES = ("TƏNQİD FAYLI YOXDUR", "Tənqid bölməsi yoxdur")


def stage_only(problems):
    """Bütün problemlər yalnız tənqid mərhələsinin hələ aparılmamasından irəli gəlir."""
    return bool(problems) and all(str(x).startswith(STAGE_PREFIXES) for x in problems)


def main():
    ap = argparse.ArgumentParser(description="Hesabatı mənbələrlə tutuşdurur və keyfiyyətini ölçür.")
    ap.add_argument("report")
    ap.add_argument("--delay", type=float, default=1.0, help="sorğular arası fasilə (san.)")
    a = ap.parse_args()
    sys.exit(verify(a.report, a.delay))


if __name__ == "__main__":
    main()
