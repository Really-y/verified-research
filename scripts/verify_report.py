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
import csv
import gzip
import datetime
import html
import io
import json
import os
import logging
logging.getLogger("pypdf").setLevel(logging.ERROR)   # PDF parser xəbərdarlıqları hook çıxışını doldururdu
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
    "leads": ["criteria", "sources_searched", "shortlist", "contacts", "exclusions"],
    "other": [],
}
STATUSES = {"found", "partial", "not_found"}
# Təxmin düsturlarında mənbə tələb etməyən sabitlər (ay, faiz, min, gün, həftə)
EST_CONSTANTS = {"1", "2", "3", "4", "7", "10", "12", "24", "30", "52", "100", "365", "1000", "1000000"}
# Rəsmi dövlət domeni: ABŞ .gov/.mil, və ya ölkə domenində gov/gob/gouv/govt/mil (go yalnız bunu dövlətə ayıran ölkələrdə).
# Hamının qeydiyyatdan keçirə bildiyi ölkə domenləri (cc, io, co, tk, ...) istisnadır (müstəqil tənqiddə "myblog.gov.cc" tier 1 alırdı).
OPEN_CCTLD = {"cc", "io", "co", "me", "tv", "ws", "tk", "ml", "ga", "cf", "gq", "ai", "la", "ly", "to", "nu", "fm", "am",
              "im", "gg", "sh", "ac", "vc", "sc", "mu", "cx", "bz", "pw", "st", "is", "gs", "ms", "nf", "tc", "vg"}
GO_CCTLD = {"jp", "kr", "id", "th", "ke", "tz", "ug", "cr", "ci", "cm", "bj"}   # pw açıq qeydiyyatdır
OFFICIAL_RE = re.compile(r"(^|\.)(?:(gov|mil)|(gob|gouv|govt|gov|mil|gc)\.([a-z]{2})|go\.([a-z]{2}))$")


# gov.xx / gob.xx / gouv.xx / mil.xx yalnız bu zonaların dövlətə ayrıldığı ölkələrdə (gov.nl, gc.de rəsmi deyil)
GOV_CCTLD = set("""ae af ag al ao ar au az ba bb bd bh bm bn bo br bs bt bw by bz cd cl cm cn co cu cy dm do dz ec eg et fj gh ge
gr gt gy hk ie il in iq ir it jm jo kg kh kn kw kz lb lc lk lr ls lt lv ly ma mk mm mn mo mt mu mv mw mx my mz na ng np nz om pa pe pg
ph pk pl pr ps pt py qa ro rs ru rw sa sb sd sg sl sn so ss sy sz tj tl tm tn tr tt tw ua uk uy uz vc ve vn ye za zm zw""".split())
MIL_CCTLD = {"ru", "br", "ar", "co", "pe", "ec", "cl", "za", "tr", "ua", "by", "kz", "pl", "id", "in", "ph", "ng", "az", "ge"}
GOB_CCTLD = {"mx", "ar", "es", "pe", "cl", "bo", "ve", "gt", "hn", "ni", "sv", "pa", "do", "ec", "cu", "uy", "py", "cr"}
GOUV_CCTLD = {"fr", "ci", "sn", "ml", "bf", "ne", "td", "ht", "cm", "bj", "tg", "ga", "cg", "cd", "mg", "dj", "km", "qc", "mr", "gn"}


def is_official(host):
    m = OFFICIAL_RE.search(host or "")
    if not m:
        return False
    if m.group(2):
        return True
    if m.group(5):
        return m.group(5) in GO_CCTLD
    zone, cc = m.group(3), m.group(4)
    if zone == "gc":
        return cc == "ca"
    if zone == "gob":
        return cc in GOB_CCTLD
    if zone == "gouv":
        return cc in GOUV_CCTLD
    if zone == "govt":
        return cc in ("nz",)   # govt.ru, govt.it dövlət zonası deyil
    if zone == "mil":
        return cc in MIL_CCTLD
    return cc in GOV_CCTLD and cc not in OPEN_CCTLD
# İki hərfli ölkə domenlərində ikinci səviyyə sonluqları (com.tr, co.jp, or.jp, ac.uk, gov.au ...)
SECOND_LEVEL = {"co", "com", "gov", "org", "net", "edu", "ac", "gob", "gouv", "go", "or", "ne", "gen", "bel",
                "ltd", "plc", "sch", "mil", "nic", "int", "res", "biz", "info", "gv", "govt", "nom", "web",
                "k12", "police", "med", "mod", "nhs"}
# Paylaşılan hostinq: hər alt domen ayrı sahibdir (a.blogspot.com və b.blogspot.com müstəqildir)
SHARED_HOSTS = ("tilda.ws", "mystrikingly.com", "strikingly.com", "godaddysites.com", "nethouse.ru", "prom.ua", "satu.kz",
                "ukit.me", "yolasite.com", "webnode.page", "webnode.com", "site.pro", "mozello.com", "business.site", "myshopify.com", "webflow.io", "jimdosite.com", "jimdo.com", "ucoz.ru",
                "ucoz.net", "squarespace.com", "site123.me", "carrd.co", "notion.site", "blogspot.com", "github.io", "gitlab.io", "wordpress.com", "substack.com", "medium.com",
                "tumblr.com", "netlify.app", "vercel.app", "pages.dev", "herokuapp.com", "azurewebsites.net",
                "web.app", "firebaseapp.com", "appspot.com", "wixsite.com", "weebly.com", "livejournal.com")
# Sağdan-sola yazı istiqaməti işarələri; sitat və ədəd müqayisəsində atılır
DIR_MARKS = dict.fromkeys(map(ord, "\u200e\u200f\u061c\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069"))


# ---------- mətn və ədəd ----------
SUPERSCRIPT = str.maketrans({"⁰": "^0", "¹": "^1", "²": "^2", "³": "^3", "⁴": "^4", "⁵": "^5", "⁶": "^6",
                             "⁷": "^7", "⁸": "^8", "⁹": "^9", "⁻": "^-"})
INVISIBLE = dict.fromkeys(map(ord, "\u200b\u200c\u200d\u2060\u00ad\ufeff"))


DASHES = str.maketrans({"\u2010": "-", "\u2011": "-", "\u2012": "-", "\u2015": "\u2014"})   # rəqəm tiresi = minus/aralıq


def to_ascii(s):
    """NFKC, istiqamət və görünməz işarələri at (sıfır enli boşluq rəqəmi parçalayırdı), üst indeksləri ^n et
    (NFKC "10⁹"-u "109" edirdi), ərəb/fars/hind rəqəmlərini və ərəb ayırıcılarını ASCII-yə çevir."""
    s = unicodedata.normalize("NFKC", str(s).translate(SUPERSCRIPT)).translate(DIR_MARKS).translate(INVISIBLE).translate(DASHES)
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


def _same_float(a, b):
    try:
        return float(a) == float(b)
    except ValueError:
        return False


def csv_fields(text):
    """Sitat CSV sətridirsə (API/SDMX ixracı: 'A,CP_MEUR,B1GQ,DE,2023,4254930.0,p,'), sahələrini qaytarır, yoxsa None.
    Vergül burada sahə ayırıcısıdır, onluq/minlik deyil: '2023,4254930.0' iki ədəddir. Nəsr ('1,234,567' və ya
    'a, b, c') CSV sayılmır: dırnaqdan kənarda vergüldən sonra boşluq olmamalı, ən azı 4 vergül və 2 hərfli sahə olmalıdır."""
    t = str(text).strip()
    bare = re.sub(r'"[^"]*"', '""', t)
    if bare.count(",") < 4 or re.search(r",\s", bare) or "\n" in bare or re.search(r'"\s*:|[{}]', t):   # JSON CSV deyil
        return None
    fields = next(csv.reader([t]))
    if "\t" in t:
        return None   # TSV sətri (Eurostat): vergül sahə ayırıcısı deyil
    fields = [x.strip() for x in fields]
    for i in range(len(fields) - 1):   # "…,2023,1,234,567": dırnaqsız minlik vergülü, CSV kimi oxumaq qeyri-müəyyəndir
        if re.fullmatch(r"\d{1,3}", fields[i]) and re.fullmatch(r"\d{3}(?:\.\d+)?", fields[i + 1]):
            return None
    if sum(1 for x in fields if re.fullmatch(r"[^\W\d_][\w:().-]*", x)) < 2:
        return None
    return fields


def value_in(value, text):
    """Dəyər mətndə ayrıca ədəd kimi keçirmi. '58 997,7 103,7' iki ədəddir."""
    if not norm_num(value):
        return False
    fields = csv_fields(text)
    if fields is not None and len(raw_numbers(value)) == 1:
        v = str(value).strip()
        v0 = v.lstrip("-−–").strip()   # işarəni check_source/classify_value ayrıca yoxlayır
        for x in fields:
            x0 = x.lstrip("-−–").strip()
            if x0 == v0:
                return True
            # CSV sahəsi maşın formatıdır (nöqtə onluq). Minlik ayırıcılı yazılış ("54,825,411,764.7") birmənalıdırsa və
            # rəqəmləri eynidirsə qəbul olunur; "4" ilə "4.0", "1,234" ilə "1.234" eyni sayılmır
            c = canon(v0)
            if re.fullmatch(r"\d+(?:\.\d+)?", x0) and len(c) == 1 and next(iter(c)) == x0 and re.search(r"[\s,.'’]", v0):
                return True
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
    if len(toks) > 40:
        return False   # çox uzun ədəd sırası: bölünmə yoxlanmır (eksponensial axtarış ilişirdi)
    memo = {}

    def rec(i):
        if i == len(toks):
            return True
        if i in memo:
            return memo[i]
        ok = False
        for j in range(i + 1, len(toks) + 1):
            n = norm_num("".join(toks[i:j]))
            if (n in allowed or trivial(n)) and rec(j):
                ok = True
                break
        memo[i] = ok
        return ok
    return len(toks) > 1 and rec(0)


# Tək rəqəm və il yalnız kəmiyyət kimi işlənməyəndə mənbəsiz qala bilər. Kəmiyyət: ardınca faiz, valyuta, miqyas,
# ölçü vahidi, sayılan isim və ya "dəfə" gəlir (müstəqil tənqiddə "9 trilyon", "8 dəfə", "2040 şirkət", "9 Mio. EUR" keçirdi).
_Q_WORDS = ("%|‰|faiz|percent|per\\s*cent|процент|yüzde|pp|p\\.p\\.|bənd|"
            "trilyon|trillion|trln|trn|tn|milyard|milyar|billion|bln|bn|mlrd|mrd|млрд|milyon|million|mln|mio|млн|"
            "thousand|min|тыс|k|миллиард|миллион|триллион|тысяч|магазин|сотрудник|человек|рубл|доллар|евро|манат|тонн|"
            "usd|eur|azn|gbp|rub|try|gel|kzt|uzs|aed|sar|manat|dollar|dollars|avro|euro|rubl|lira|tl|lari|"
            "ton|tons|tonnes|tonne|kq|kg|qram|gram|litr|liter|litre|km|hektar|ha|m2|m3|kvt|kwh|mw|gw|"
            "şirkət|şirkəti|firma|firm|firms|company|companies|mağaza|store|stores|müştəri|customer|customers|"
            "nəfər|people|persons|işçi|employee|employees|ədəd|unit|units|ölkə|countries|bank|banks|filial|"
            "abunəçi|subscriber|subscribers|istifadəçi|user|users|pasiyent|patient|patients|tələbə|student|students|"
            "mvt|mw|gwh|mwh|kvt|tonluq|qat|fold|kat|"
            "dəfə|times|раз|раза|x")
# shortcut: istənilən ≤12 hərfli şəkilçi (əvvəlki iç-içə ulduz eksponensial donurdu); kəmiyyət sözü daha geniş tanınır = daha sərt
_AZ_SUFFIX = r"[a-zəöüğışçа-я]{0,12}(?![a-zəöüğışçа-я])"
_Q_LONG = "|".join(w for w in _Q_WORDS.split("|") if len(w.replace("\\", "")) > 3)
_Q_SHORT = "|".join(w for w in _Q_WORDS.split("|") if len(w.replace("\\", "")) <= 3)
# uzun sözlərdən sonra şəkilçi ola bilər ("faizlik", "milyardlıq", "nəfərdən"); qısa vahidlər tam söz olmalıdır ("k", "x", "ha")
QUANTITY_AFTER = re.compile(r"(?i)(?:-(?:ü|u|ı|i|sı|si|su|sü|ü)\b"                       # "4-ü" (onlardan dördü)
                            r"|[ \u00a0]*(?:%s)%s|[ \u00a0]*(?:%s)(?![a-zəöüğışçа-я]))" % (_Q_LONG, _AZ_SUFFIX, _Q_SHORT))
QUANTITY_BEFORE = re.compile(r"(?:[%$€£₼₽₺]|\bx)[ \u00a0]*$")


def trivial(n):
    """İllər və tək rəqəmli tam ədədlər mənbə tələb etmir."""
    return bool(re.fullmatch(r"\d", n) or re.fullmatch(r"(19|20)\d{2}", n))


_NUM_WORDS = {}
for _lang in ("zero one two three four five six seven eight nine ten eleven twelve",
              "sıfır bir iki üç dörd beş altı yeddi səkkiz doqquz on on_bir on_iki",
              "ноль один два три четыре пять шесть семь восемь девять десять одиннадцать двенадцать",
              "sıfır bir iki üç dört beş altı yedi sekiz dokuz on on_bir on_iki"):
    for _i, _w in enumerate(_lang.split()):
        _NUM_WORDS[_w.replace("_", " ")] = str(_i)


def word_number(v):
    """Sözlə yazılmış kiçik say ("three", "beş") -> "3"; deyilsə dəyişmir (mənbədə rəqəm sözlə yazıla bilər)."""
    return _NUM_WORDS.get(re.sub(r"\s+", " ", str(v or "")).strip().lower(), v)


UNIT_SCALE = [(r"\b(?:min|thousand|тыс|bin)\b", 1e3), (r"\b(?:mln|million|milyon|млн)\b", 1e6),
              (r"\b(?:mlrd|milyard|billion|bn|млрд|milyar)\b", 1e9), (r"\b(?:trln|trillion|трлн|trilyon)\b", 1e12)]


def unit_scales(unit):
    """Vahiddəki miqyas sözü: "mln lari" -> 1e6 (value 287, value_num 287000000 eyni dəyərdir)."""
    return [k for rx, k in UNIT_SCALE if re.search(rx, str(unit or ""), re.I)]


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


class _TextExtractor(__import__("html.parser").parser.HTMLParser):
    """Görünən mətn: şərhlər, skript/stil, gizli (display:none, hidden, aria-hidden) və pozulmuş (<del>) alt ağaclar atılır;
    blok və sətir-içi teq sərhədləri CELL olur ("<span>12</span> <span>345</span>" 12345 kimi yapışmasın). Bir keçid, xətti."""
    VOID = {"br", "img", "hr", "input", "meta", "link", "area", "base", "col", "embed", "source", "track", "wbr"}
    SKIP = {"script", "style", "noscript", "template", "del", "s", "strike", "canvas"}
    BREAK = {"td", "th", "div", "p", "li", "dd", "dt", "h1", "h2", "h3", "h4", "h5", "h6", "section", "article", "tr", "br",
             "blockquote", "label", "button", "option", "dialog", "canvas"}   # sətir-içi teqlər (span, b) boşluq olur: "38<span>,50</span>"
    IMPLIED = {"li", "p", "tr", "td", "th", "dt", "dd", "option"}      # bağlanmadan yenisi başlayanda köhnəsi bağlanır
    CONTAINERS = {"ul", "ol", "table", "tbody", "thead", "dl", "select", "div", "section", "article", "body", "html"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.stack = [], []

    def handle_starttag(self, tag, attrs):
        a = dict((k, v or "") for k, v in attrs)
        hidden = tag in self.SKIP or "hidden" in a or a.get("aria-hidden", "").lower() == "true" or \
            re.search(r"display\s*:\s*none|visibility\s*:\s*hidden", a.get("style", ""), re.I)
        if tag in self.VOID:
            if not self.stack and tag == "br":
                self.out.append(" %s " % CELL)
            return
        if len(self.stack) == 1 and tag == self.stack[0] and tag in self.IMPLIED:
            self.stack.pop()   # <li hidden>A<li>B: ikinci <li> birincini bağlayır
        if self.stack or hidden:
            self.stack.append(tag)
            return
        self.out.append(" %s " % CELL if tag in self.BREAK else (" " if tag in ("sup", "sub") else ""))   # "38<span>,50</span>" = 38,50

    def handle_endtag(self, tag):
        if self.stack:
            if tag in self.stack:
                while self.stack and self.stack.pop() != tag:
                    pass
            elif tag in self.CONTAINERS and self.stack[0] in self.IMPLIED:
                self.stack = []   # </ul> bağlanmamış gizli <li>-ni də bağlayır
            return
        self.out.append(" %s " % CELL if tag in self.BREAK else (" " if tag in ("sup", "sub") else ""))

    def handle_data(self, d):
        if not self.stack:
            self.out.append(d)


XML_TAG_ATTRS = re.compile(r"<([A-Za-z_][\w:.-]*)((?:\s+[\w:.-]+\s*=\s*(?:\"[^\"]*\"|'[^']*'))+)\s*(/?)>")


def xml_attrs_to_text(raw):
    """XML-də atributları görünən mətnə çevirir: <Valute ISOCode="USD"><Value>87,45</Value> ->
    "ISOCode: USD 87,45"; <Obs TIME_PERIOD="2023" OBS_VALUE="1.2"/> -> "TIME_PERIOD: 2023 OBS_VALUE: 1.2".
    Atributsuz oxunuşda valyuta kodu, dövr və dəyər itirdi (NBKR, NBP, INSEE/ECB SDMX-ML)."""
    def rep(m):
        attrs = [(k, v[1:-1]) for k, v in re.findall(r'([\w:.-]+)\s*=\s*("[^"]*"|\'[^\']*\')', m.group(2))
                 if not k.startswith(("xmlns", "xsi:", "xml:"))]
        body = " ".join("%s: %s" % (k.split(":")[-1], v) for k, v in attrs)
        return "<%s%s>\n%s\n" % (m.group(1), m.group(3), body) if body else m.group()
    # elementlər arasında ayırıcı: <Value>82,3692</Value><VunitRate>82,3692</VunitRate> bir ədəd kimi yapışırdı
    return re.sub(r"(</[A-Za-z_][\w:.-]*\s*>)", "\\1\n", XML_TAG_ATTRS.sub(rep, raw))


def html_to_text(raw):
    try:
        p = _TextExtractor()
        p.feed(raw)
        p.close()
        return "".join(p.out)
    except Exception:   # pozuq HTML: köhnə regex yolu (yalnız tam bağlanmış konstruksiyalar)
        raw = re.sub(r"(?s)<!--.*?-->", " ", raw[:3_000_000])
        raw = re.sub(r"(?is)</?(td|th|div|p|li|dd|dt|h[1-6]|section|article|tr|br|blockquote)\b[^>]{0,2000}>", " %s " % CELL, raw)
        raw = re.sub(r"(?s)<[A-Za-z/!?][^>]{0,2000}>", " ", raw)
        return html.unescape(raw)




def _glue_letters(s):
    """Hərflər arasındakı boşluqları atır, rəqəmlərin ətrafındakıları saxlayır."""
    return re.sub(r"(?<=[^\W\d_])\s+(?=[^\W\d_])", "", s)


def _cell_split_number(q, t):
    """Sitatdakı ədəd səhifədə iki cədvəl xanasından yığılıbsa (12 | 345 -> "12 345") True."""
    if CELL not in t:
        return False
    for num in NUM_RE.finditer(q):
        raw = num.group()
        if not re.search(SP, raw):
            continue   # boşluqsuz ədəd xanadan xanaya keçə bilməz
        pat = "".join(("(?:\\s|%s)+" % CELL) if re.match(SP, ch) else re.escape(ch) for ch in raw)
        plain = "".join(r"[ \u00a0]" if re.match(SP, ch) else re.escape(ch) for ch in raw)
        split = any(CELL in m.group() for m in re.finditer(r"(?<![\d.,])" + pat + r"(?![\d])", t))
        whole = re.search(r"(?<![\d.,])" + plain + r"(?![\d])", t) is not None
        if split and not whole:
            return True   # "12 345" səhifədə yalnız "12 | 345" kimi iki xanadadır
    return False


def _cells(text):
    """norm_text + ardıcıl CELL/boşluq qaçışları bir CELL-ə (xətti; regex boş xana şəbəkəsində kvadratik idi)."""
    parts = (x.strip() for x in norm_text(text).split(CELL))
    t = CELL.join(x for x in parts if x)
    return re.sub(r"[ \u00a0]*%s?[ \u00a0]*:" % CELL, ":", t)   # "employees : 120" = "employees: 120"


def _quote_norm(quote):
    """Sitatın normal forması. fetch_text çıxışındakı xana ayırıcıları (⁣) sitata köçürülə bilər (real ge_market sessiyası:
    8 düzgün sitat rədd edildi): ayırıcı ətrafındakı boşluqlar bir ayırıcıya yığılır."""
    q = re.sub(r"\s+:", ":", norm_text(quote))
    return re.sub(r"\s*\u2063[\s\u2063]*", CELL, q).strip(CELL + " ") if CELL in q else q


def quote_in_text(quote, text, glue=True, value=None):
    """Sitat mətndə keçirmi. PDF mətnində sözlərin içinə boşluq düşə bilər ('real ifad ədə',
    'pə rakəndə'); ona görə hərflər arasındakı boşluqlar nəzərə alınmadan da müqayisə edilir.
    Rəqəmlərin ətrafındakı boşluqlar saxlanır ki, '3,7' ilə '13,7' qarışmasın."""
    qc, t_cells = _quote_norm(quote), _cells(text)
    q = re.sub(r" {2,}", " ", qc.replace(CELL, " "))
    t = re.sub(r" {2,}", " ", t_cells.replace(CELL, " "))
    split_of = norm_text(value) if value not in (None, "") else q
    if _bounded_in(q, t):
        # dəyər verilibsə yalnız dəyərin ədədi yoxlanır: cədvəl sətrində "850 | 912 | 934" ayrı xanalardır, 934 tam xanadır
        return not _cell_split_number(split_of, t_cells)
    # cədvəl sətri "sayı 850 912" səhifədə "sayı | 850 | 912 | 934": növbəti xana minlik qrupu deyil (eyni sərhəd qoruyucuları ilə)
    if CELL in t_cells and _bounded_in(qc.replace(CELL, "\x1f") if CELL in qc else q, t_cells.replace(CELL, "\x1f"), cellsep=True):
        return not _cell_split_number(split_of, t_cells)
    # PDF: sözlərin içinə boşluq düşə bilər ("pə rakəndə"); hərflər birləşəndə söz sərhədi yoxdur, ona görə yalnız PDF/mətn üçün
    return glue and _bounded_in(_glue_letters(q), _glue_letters(t), words=False)


def quote_cells(quote, text):
    """Sitatın səhifədəki yeri, xanalara bölünmüş: ["sayı", "850", "912"] və ya None."""
    q, t_cells = _quote_norm(quote), _cells(text)
    m = _bounded_in(q.replace(CELL, "\x1f") if CELL in q else q, t_cells.replace(CELL, "\x1f"), cellsep=True, ret=True)
    return [x.strip() for x in m.group().split("\x1f")] if m else None


def _bounded_in(q, t, words=True, cellsep=False, ret=False):
    """q t-nin içindədir və rəqəmlə başlayıb-bitirsə, böyük ədədin parçası deyil ('3.7% artdı' '13.7% artdı'-da keçmir)."""
    if not q:
        return False
    # ədədin sərhədi: əvvəlində/sonunda rəqəm, ayırıcı+rəqəm və ya minlik qrupu ("10 180,8" -> "180,8" və "10" keçmir)
    starts_num = q[0].isdigit() or re.match(r"[.,]\d", q)
    ends_num = q[-1].isdigit() or re.search(r"\d[.,]$", q)
    lead = re.match(r"[.,]?(\d+)", q)
    trail = re.search(r"(\d+)[.,]?$", q)
    if starts_num:
        # minlik qrupu yalnız sitatın ilk tokeni 3 rəqəmli və ayırıcısızdırsa qonşu ilə bir ədəd ola bilər ("10 180,8" -> "180,8")
        grp = r"(?<!\d[ \u00a0])" if lead and len(lead.group(1)) == 3 else ""
        pre = r"(?<![\d])(?<![\d][.,'’])(?<![-−–])" + grp
    elif q[0].isalpha() and words:
        pre = r"(?<![^\W\d_])"   # söz ortasından başlamır ("employment" "unemployment"-də keçmir)
    else:
        pre = ""
    if ends_num:
        grp = r"(?![ \u00a0]\d{3}(?![\d]))" if trail and len(trail.group(1)) <= 3 and not re.search(r"[.,]\d+$", q) else ""
        # sitat miqyas sözündən əvvəl kəsilə bilməz ("57,4" mənbədə "57,4 milyard")
        post = r"(?![\d])(?![.,'’][\d])(?!%s)(?![ \u00a0]*(?:%%|faiz|percent|процент))" % _SCALE_RE.pattern.replace("(?i)", "") + grp
    elif q[-1].isalpha() and words:
        post = r"(?![^\W\d_])"
    else:
        post = ""
    flags = re.I if ends_num else 0
    body = re.escape(q)
    if cellsep:   # sitatdakı boşluq səhifədə xana sərhədi (\x1f) ola bilər
        body = body.replace("\\ ", "(?:[ \u00a0]|\x1f)")
    m = re.search(pre + body + post, t, flags)
    return m if ret else m is not None


def looks_js_only(raw, text):
    """Səhifənin məzmunu JavaScript ilə yüklənir: görünən mətn azdır, skript və ya tətbiq konteyneri var."""
    words = len(text.split())
    # adi <script> teqi yetərli deyil: kiçik statik səhifələrdə də olur
    marks = re.search(r'(?i)id=["\'](__next|__nuxt|root|app)["\']|enable javascript|javascript (is )?required', raw or "")
    return words < 80 and bool(marks)


def quote_in_scripts(quote, raw):
    """Sitat səhifənin skript datasında (məsələn, Next.js __NEXT_DATA__ JSON-u) keçirmi."""
    blobs = re.findall(r"(?is)<script\b[^>]{0,2000}>(.*?)</script>", raw or "") if "</script" in (raw or "").lower() else []
    if not blobs:
        return False
    s = " ".join(blobs)
    s = re.sub(r"\\u([0-9a-fA-F]{4})", lambda m: chr(int(m.group(1), 16)), s)
    s = html.unescape(s.replace('\\"', '"').replace("\\n", " ").replace("\\/", "/"))
    return _bounded_in(norm_text(quote), norm_text(s))


RETRY_STATUS = {202, 429, 500, 502, 503, 504}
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


def safe_url(url):
    """Qeyri-ASCII URL (kiril/gürcü yol, IDN domen) urllib-də UnicodeEncodeError verirdi: yol və sorğu kodlanır, domen IDNA olur."""
    p = urllib.parse.urlsplit(url)
    try:
        host = p.hostname.encode("idna").decode("ascii") if p.hostname else ""
    except UnicodeError:
        return url
    netloc = (p.netloc.rsplit("@", 1)[0] + "@" if "@" in p.netloc else "") + host + (":%d" % p.port if p.port else "")
    q = lambda x, safe: urllib.parse.quote(x, safe=safe + "%")
    return urllib.parse.urlunsplit((p.scheme, netloc, q(p.path, "/:@!$&'()*+,;=~"), q(p.query, "=&:/?@!$'()*+,;~"), p.fragment))


def xlsx_text(body):
    """XLSX -> mətn (stdlib): hər vərəq "## ad", hər sətir bir xətt, xanalar CELL ilə (HTML cədvəli kimi).
    Ədədlər Excel-in saxladığı kimi (2325.9), görünüş formatı (2 325,9) tətbiq olunmur."""
    import zipfile
    import xml.etree.ElementTree as ET
    ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    rel_ns = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
    z = zipfile.ZipFile(io.BytesIO(body))
    names = set(z.namelist())
    shared = []
    if "xl/sharedStrings.xml" in names:
        for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si", ns):
            shared.append("".join(t.text or "" for t in si.iter("{%s}t" % ns["m"])))
    # görünüş formatı: Excel 309.805008 saxlayır, "0.0" formatı ilə 309.8 göstərir; sitat ekrandakı kimi olsun
    fmt_code = {1: "0", 2: "0.00", 3: "#,##0", 4: "#,##0.00", 9: "0%", 10: "0.00%"}
    xf_fmt = []
    if "xl/styles.xml" in names:
        st = ET.fromstring(z.read("xl/styles.xml"))
        nf = st.find("m:numFmts", ns)
        for f in (nf if nf is not None else []):
            fmt_code[int(f.get("numFmtId"))] = f.get("formatCode") or ""
        xfs = st.find("m:cellXfs", ns)
        xf_fmt = [fmt_code.get(int(x.get("numFmtId") or 0), "") for x in (xfs if xfs is not None else [])]

    def show(v, style):
        code = re.sub(r'"[^"]*"|\\.|\[[^\]]*\]', "", (xf_fmt[int(style)] if style and int(style) < len(xf_fmt) else "").split(";")[0])
        if not re.search(r"[0#]", code):
            return "%.15g" % float(v)
        x = float(v) * (100 if "%" in code else 1)
        dec = len(re.search(r"\.([0#]*)", code).group(1)) if "." in code else 0
        return ("%.*f" % (dec, x)) + ("%" if "%" in code else "")
    rels = {}
    if "xl/_rels/workbook.xml.rels" in names:
        for r in ET.fromstring(z.read("xl/_rels/workbook.xml.rels")):
            rels[r.get("Id")] = "xl/" + r.get("Target").lstrip("/").replace("xl/", "", 1)
    out = []
    for sh in ET.fromstring(z.read("xl/workbook.xml")).find("m:sheets", ns):
        target = rels.get(sh.get(rel_ns))
        if target not in names:
            continue
        out.append("## " + (sh.get("name") or ""))
        for row in ET.fromstring(z.read(target)).iter("{%s}row" % ns["m"]):
            cells = []
            for c in row.findall("m:c", ns):
                t, v = c.get("t"), c.find("m:v", ns)
                if t == "s" and v is not None:
                    val = shared[int(v.text)]
                elif t == "inlineStr":
                    val = "".join(x.text or "" for x in c.iter("{%s}t" % ns["m"]))
                elif v is not None and v.text is not None:
                    val = v.text
                    if t in (None, "n") and re.fullmatch(r"-?\d+(?:\.\d+)?(?:E-?\d+)?", val):
                        try:
                            val = show(val, c.get("s"))
                        except (ValueError, AttributeError):
                            val = "%.15g" % float(val)
                else:
                    continue
                cells.append(val.strip())
            if any(cells):
                out.append(CELL.join(cells))
    return "\n".join(out)


def _fetch_once(url, timeout=25):
    try:
        req = urllib.request.Request(safe_url(url), headers={"User-Agent": UA, "Accept-Language": "*"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            status = r.status
            ctype = (r.headers.get("Content-Type") or "").lower()
            body = r.read(80_000_000)   # 15 MB həddi böyük PDF-ləri kəsirdi ("Stream has ended unexpectedly")
            final = r.geturl()
        if final and host_of(final) and registrable(host_of(final)) != registrable(host_of(url)):
            FINAL_URL[url] = final
    except urllib.error.HTTPError as e:
        return e.code, "", "HTTP %s" % e.code, ""
    except Exception as e:
        return 0, "", "%s: %s" % (type(e).__name__, e), ""
    path = urllib.parse.urlsplit(url).path.lower()
    if body[:2] == b"PK" and ("spreadsheetml" in ctype or path.endswith((".xlsx", ".xlsm")) or b"xl/workbook" in body[:4000]):
        try:
            return status, xlsx_text(body), "", ""
        except Exception as e:
            return status, "", "XLSX oxunmadı: %s" % e, ""
    if body[:8] == b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" or path.endswith(".xls"):
        # real sessiyalarda 83 xls faylı zibil mətn kimi oxunub boş axtarışla bitirdi; köhnə BIFF formatı stdlib ilə oxunmur
        return status, "", "XLS (köhnə Excel formatı) oxunmur: eyni cədvəlin XLSX, CSV, PDF və ya API versiyasını axtar", ""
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
    if ("xml" in ctype and "html" not in ctype) or (text.lstrip()[:5] == "<?xml" and not re.search(r"(?i)<html", text[:2000])):
        text_v = html_to_text(xml_attrs_to_text(text))   # XML (mərkəzi bank, SDMX): dəyər çox vaxt atributdadır
    else:
        text_v = text if "json" in ctype else html_to_text(text)
    return status, text_v, "", text


FINAL_URL = {}   # yönləndirmə: ilkin URL -> son URL (başqa domenə gedəndə)

# Səhifə arxivi (müstəqil Fable tənqidi, memarlıq): hər yoxlama canlı internetə gedirdi; bu gün keçən hesabat
# bir aydan sonra 403 ilə düşür və keçmiş yoxlama audit oluna bilmirdi. Çıxarılmış mətn research-data/pages-də saxlanır.
# shortcut: arxiv faylı imzalanmır (təhdid modeli səliqəsiz agentdir, saxtakar yox); lazım olsa HMAC əlavə et.
SNAP_DIR = None   # verify() və fetch_text.py təyin edir


def snap_dir_for(path):
    """İş qovluğu: `reports` adlı ən yaxın üst qovluğun valideyni; yoxdursa yuxarıda `reports/` olan ilk qovluq; yoxdursa özü.
    fetch_text (cwd) və verify (hesabat yolu) eyni arxivi tapsın (Fable: alt qovluqda ayrılırdılar)."""
    p = Path(path).resolve()
    for d in [p] + list(p.parents):
        if d.name.lower() == "reports":
            return d.parent / "research-data" / "pages"
    for d in ([p] if p.is_dir() else []) + list(p.parents):
        if (d / "reports").is_dir():
            return d / "research-data" / "pages"
    return (p if p.is_dir() else p.parent) / "research-data" / "pages"
LIVE = False      # True: arxivə baxmadan yenidən yüklə (təhvildən əvvəlki son yoxlama, --live)
SNAP_MAX_DAYS = 14   # köhnə arxiv canlı yoxlanır
SNAP_USED = {}    # url -> arxiv tarixi (bu yoxlamada arxivdən oxunanlar)


def snap_path(url):
    import hashlib
    return SNAP_DIR / (hashlib.sha256(str(url).encode("utf-8")).hexdigest()[:24] + ".json.gz")


def fetch_snap(url):
    """fetch() kimi, amma əvvəlcə arxivə baxır; uğurlu (200) cavabı arxivə yazır."""
    if SNAP_DIR is not None and not LIVE:
        try:
            d = json.loads(gzip.decompress(snap_path(url).read_bytes()))
            if (today() - datetime.date.fromisoformat(d["fetched"])).days <= SNAP_MAX_DAYS:
                if d.get("final"):
                    FINAL_URL[url] = d["final"]   # yönləndirmə yoxlaması arxivdə də işləsin (Fable: arxiv onu söndürürdü)
                SNAP_USED[url] = d["fetched"]
                return d["status"], d["text"], d["note"], d["raw"]
        except Exception:   # pozuq və ya obyekt olmayan arxiv faylı: canlı yüklə
            pass
    r = fetch(url)
    if SNAP_DIR is not None and r[0] == 200 and not r[2]:
        try:
            SNAP_DIR.mkdir(parents=True, exist_ok=True)
            snap_path(url).write_bytes(gzip.compress(json.dumps(
                {"url": url, "fetched": today().isoformat(), "status": r[0], "note": r[2], "text": r[1], "raw": r[3],
                 "final": FINAL_URL.get(url)}).encode("utf-8")))
        except OSError:
            pass
    return r


# ---------- mənbə keyfiyyəti ----------
def host_of(url):
    try:
        return (urllib.parse.urlsplit(str(url or "")).hostname or "").lower()
    except ValueError:
        return ""   # pozuq URL (məs. "http://[::1/") çökdürməsin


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
          "yanvarın|fevralın|martın|aprelin|mayın|iyunun|iyulun|avqustun|sentyabrın|oktyabrın|noyabrın|dekabrın|"
          "января|февраля|марта|апреля|мая|июня|июля|августа|сентября|октября|ноября|декабря")
_DAY = r"(?:0?[1-9]|[12]\d|3[01])(?:st|nd|rd|th|-?(?:ci|cı|cu|cü|də|da|i|ı|u|ü|si|sı))?"
_YEAR = r"(?:19|20)\d{2}"
WORD_DATE_RE = re.compile(r"(?i)\b(?:%s\.?\s+(?:%s)\.?(?:\s*,?\s*%s)?|(?:%s)\.?\s+%s(?:\s*,\s*%s)?)(?![\w%%])"
                          % (_DAY, MONTHS, _YEAR, MONTHS, _DAY, _YEAR))
ID_RE = re.compile(r"(?:\b(?:19[5-9]\d|20\d{2})/\d{1,4}(?:/(?:EC|EU|EEC|EÜ|AT|Aİ|ЕС))?\b(?![/\d])"    # akt nömrəsi 2021/405, 2001/110/EC
                   r"|\b(?:ISO|IEC|GOST|ГОСТ|DIN|ASTM|RFC|NACE|ISIC|ICD|CVE|PEP|ECE)[ -]?\d[\d.\-/:]*"          # standartlar (böyük hərflə)
                   r"|\b(?:HS|CN|GTİP|ТН ВЭД)\s*(?:kodu?|kodları|code)?\s*\d{4,10}(?:\s*(?:və|and|,)\s*\d{4,10}(?![\d.,]|[ \u00a0]*(?i:ton|kg|kq|t\b|usd|manat|\$)))*\b(?![.,]\d)"  # HS kodları
                   r"|(?<![^\W\d_])0\d{3,9}(?![\d.,])"                                                   # 080221 (aparıcı sıfır)
                   r"|(?<![\w])(?!(?:AZN|USD|EUR|GBP|RUB|TRY|GEL|KZT|UZS|AED|SAR|TL)\d)(?!(?i:min|max|mln|bn|mlrd|ton|kg)\b)[A-Za-z]{1,3}-?\d{1,3}(?:-\d{1,3})?(?![\d%]|[.,]\d)(?=\W|$)"   # G20, B2B, x86-64
                   r"|(?<![\w])[a-z]{2,5}\d{1,4}(?![\d%]|[.,]\d)(?=\W|$)|\b(?:[2-6]G|[48]K|[1-4]Q\d{2}|[12]H\d{2}|[234]D)\b"   # cp1251; 5G, 4K, 1Q25, 2H26
                   r"|\b[A-Z]{3,6}-\d{1,2}\b"                                                                # COVID-19
                   r"|\b24/7\b|\b(?:[Ii]ndustry|[Ss]ənaye|[Ww]eb|[Ии]ндустрия)\s+\d\.0\b"
                   r"|\b(?:[Mm]addə|[Mm]adde|[Aa]rticle|[Aa]rt\.|§|[Aa]nnex|[Əə]lavə(?=\s*(?:№|\d+(?:[.\-]\d+)*\s*(?:[,.;:)]|$)))|[Ff]əsil|[Cc]hapter|[Ss]ection|"
                   r"[Ss]tatya|[Сс]тать[яиюейё]|[Пп]ункт[а-я]?|HTTP|IAS|IFRS|MHBS|TMS|ISA|[Dd]irektiv|[Dd]irective|[Rr]egulation|[Rr]eqlament|"
                   r"[Bb]ölmə|[Cc]ədvəl|[Tt]able|[Nn]ote|[Ff]igure|[Şş]əkil|[Qq]rafik|[Tt]ablo|[Тт]аблица)"
                   r"\s*(?:№\s*)?\d+(?:[.\-]\d+)*(?:\(\d+\))*(?:-(?:ci|cı|cu|cü)\b)?"                              # maddə 56(1)
                   r"|\b\d+(?:[.\-]\d+)*(?:-(?:ci|cı|cu|cü))?\s+(?:maddə|fəsil|article|annex)"   # "62 bənd" faiz bəndi ola bilər
                   r"|\b(?:constant|sabit)\s+(?:19|20)\d{2}\b|\b(?:19|20)\d{2}\s+(?:prices|qiymətləri|qiymətlərində|ценах)\b)")


SCALES = [("kvadrilyon", r"kvadrilyon|quadrillion|квадриллион"), ("yuzmilyard", r"yüz[ \u00a0]+milyard|hundred[ \u00a0]+billion|сто[ \u00a0]+миллиард"),
          ("trilyon", r"trilyon|trillion|trln|trn|tn|трлн|триллион"), ("milyard", r"milyard|milyar|billion|bln|bn|mlrd|mrd|млрд|миллиард"),
          ("milyon", r"milyon|million|mln|mio|млн|миллион"), ("min", r"min|thousand|тыс|тысяч|bin")]
_SCALE_RE = re.compile(r"(?i)[ \u00a0]*(?:%s)(?:(?<=[a-zа-я]{4})[a-zəöüğışçа-я]*|(?![a-zа-я]))" % "|".join("(?P<%s>%s)" % (k, v) for k, v in SCALES))


_PCT = re.compile(r"[ \u00a0]*(?:%|faiz|percent|процент)", re.I)
_CUR = re.compile(r"(?i)[ \u00a0]*(?:(?:trilyon|trillion|milyard|billion|mlrd|bn|milyon|million|mln|min|thousand|тыс|млрд|млн)\w*[ \u00a0]*)?"
                  r"(?:manat|azn|usd|eur|dollar|avro|euro|rubl|rub|lira|try|gel|lari|\$|€|₼|₽)")


def unit_kind(text, pos):
    if _PCT.match(text, pos):
        return "faiz"
    if _CUR.match(text, pos):
        return "valyuta"
    return None


def scale_at(text, pos):
    """Ədədin ardınca gələn miqyas sözü (normallaşdırılmış) və ya None."""
    m = _SCALE_RE.match(text, pos)
    return next((k for k, _ in SCALES if m and m.group(k)), None)


NUMERIC_DATE_RE = re.compile(r"(?<![\d.,/])(?:(?:0?[1-9]|[12]\d|3[01])[./-](?:0?[1-9]|1[0-2])[./-](?:19|20)\d{2}"
                             r"|(?:19|20)\d{2}-(?:0[1-9]|1[0-2])(?:-(?:0[1-9]|[12]\d|3[01]))?)(?![\d%])")
NONQUANT_RE = re.compile(r"(?i)(?:\b(?:[01]?\d|2[0-3]):[0-5]\d\b"                                # 14:30
                         r"|\b(?:19|20)\d{2}\s*[–/-]\s*\d{2}\b(?![\d.,%])"                          # 2023–24, 2023/24
                         r"|\(\s*(?:19|20)\d{2}\s*=\s*100\s*\)"                                     # (2015=100)
                         r"|\b(?:per|hər|на|for\s+every)\s+(?:1[ \u00a0,.]?000[ \u00a0,.]?000|100[ \u00a0,.]?000|10[ \u00a0,.]?000|1[ \u00a0,.]?000|100|10|1)(?![\d]|[.,]\d)"  # hər 100 000 nəfərə
                         r"|\b(?:50/50|16:9|4:3|21:9|(?:[1-9]|10)[/:](?:[1-9]|10))\b(?![\d/:])"             # 50/50, 1:1 (62/100 pay iddiasıdır)
                         r"|(?:\bsəh\.|\bs\.|\bp\.|\bpp\.|\bpage|\bsəhifə|\bстр\.|\bsayfa)\s*\d+(?:\s*[–-]\s*\d+)?"  # səh. 45
                         r"|\b(?:windows|ios|android|macos|office|fortune|top|web|industry|sənaye|php|python|java|node|"
                         r"tls|ssl|http|https|ipv|usb|wi-?fi|pcie|ddr|lte|ieee|iso|s&p|ftse|dax|nasdaq|msci|"
                         r"postgresql|mysql|mariadb|oracle|redis|kafka|rabbitmq|kubernetes|docker|ubuntu|debian|centos|"
                         r"rhel|net|\.net|c\+\+|ecmascript|es|html|css|unicode|utf|oauth|sha|aes|rsa|md|h|node\.js|"
                         r"ipv|bluetooth|wpa|pci|usb-c)[\s/.-]*v?\d+(?:\.\d+)*(?:\s*[–-]\s*\d+(?:\.\d+)*)?"
                         r"|\b\d+-(?:ci|cı|cu|cü)\s+(?:əsr|əsrdə|il\b|illər)"                          # 21-ci əsr
                         r"|\b\d+(?:st|nd|rd|th)\s+century"
                         r"|(?<![\d.,])\d{1,2}\.\d{1,2}\.\d{1,3}(?:\.\d+)?(?![\d,])"                     # 8.4.12 versiyalar (1.234.567 deyil)
                         r"|\b(?:v|version|versiya|версия)\s*\d+(?:\.\d+)*"
                         r"|(?<![\d.,])\b(?:[1-9]|1\d|20|25|30|50)\s+(?:ay|aylıq|ayda|aydan|month|months|месяц\w*|il|ildə|ildən|illik|year|years|"
                         r"год\w*|лет|həftə\w*|week\w*)\b|\b24\s+(?:saat|hour|hours|час\w*)\b"
                         r"|\b(?:7|30|31|365)\s+(?:gün|günlük|day|days|дн\w*)\b"
                         r"|\b(?:constant|sabit|в\s+ценах)\s+(?:19|20)\d{2}\b|\b(?:19|20)\d{2}\s+(?:prices|qiymətləri|qiymətlərində|ценах|fiyatları)\b)")


def _not_quantity(fn):
    """Əvəzləmə yalnız ardınca kəmiyyət sözü gəlmirsə (gizlətmə yolu olmasın: "№ 62 faiz", "## 62.1 mlrd")."""
    def sub(m):
        if QUANTITY_AFTER.match(m.string, m.end()) or _SCALE_RE.match(m.string, m.end()):
            return m.group()
        return fn(m) if callable(fn) else fn
    return sub


# uzun sözlər şəkilçi ala bilər ("milyardlıq", "faizlik", "млрд рублей"); sayılan isimlər yoxdur ("top 10 customers" sıralamadır)
_STRONG_Q = re.compile(r"(?i)[ \u00a0]*(?:%|‰|(?:faiz|percent|процент|yüzde|trilyon|trillion|milyard|milyar|billion|milyon|million|"
                       r"thousand|тысяч|миллиард|миллион|триллион|dollar|manat|euro|avro|rubl|рубл|доллар)[a-zəöüğışçа-я]{0,8}(?![a-zəöüğışçа-я])"
                       r"|(?:trln|bln|bn|mlrd|mrd|mln|mio|млрд|млн|трлн|тыс|min|bin|usd|eur|azn|gbp|rub|try|lira|ton|tons|tonnes|kq|kg)(?![a-zа-я])|[$€£₼₽₺])")


def _not_strong_quantity(fn):
    def sub(m):
        if _STRONG_Q.match(m.string, m.end()):
            return m.group()
        return fn
    return sub


_URL_BODY = r"[^()\s]*(?:\([^()\s]*\)[^()\s]*)*"   # URL-də bir səviyyə mötərizə: wiki/X_(Y)


def _lst(x):
    """JSON-dan gələn siyahı sahəsi: siyahı deyilsə boş (yanlış tip çökmə yaratmasın, problem kimi sayılsın)."""
    return x if isinstance(x, list) else []


def _str(x):
    return x if isinstance(x, str) else None


def est_marked_lines(md):
    """Hər sətir üçün TƏXMİN işarəsi: sətrin özündə, onun başlığında, ya da cədvəl sətridirsə cədvəlin başlıq sətrində/yazısında."""
    out, head, tab = [], "", None
    lines = md.splitlines()
    for i, ln in enumerate(lines):
        s = ln.lstrip()
        if s.startswith("#"):
            head, tab = ln, None
        elif s.startswith("|"):
            if tab is None:   # cədvəlin başlıq sətri + üstündəki yazı (arada bir boş sətir ola bilər)
                cap = next((lines[j] for j in (i - 1, i - 2) if j >= 0 and lines[j].strip()), "")
                tab = cap if not cap.lstrip().startswith(("|", "#")) else ""   # başlıq sətri yox: "| Fakt | TƏXMİN |" sütun adıdır
        else:
            tab = None
        txt = ln + " " + head + " " + (tab or "")
        out.append((ln, any(k in txt for k in EST_MARKS)))
    return out


def drop_comments(md):
    """<!-- ... --> şərhlərini atır (başlıq işarələri qalır); bağlanmamış şərh sona qədər gizlidir. Xətti (regex kvadratik donurdu)."""
    out, i = [], 0
    while True:
        j = md.find("<!--", i)
        if j < 0:
            return "".join(out) + md[i:]
        k = md.find("-->", j + 4)
        end = len(md) if k < 0 else k + 3
        keep = re.fullmatch(r"<!--\s*(?:key-figures|critique)\s*-->", md[j:end])
        out.append(md[i:j] + (md[j:end] if keep else " "))
        i = end


def normalize_report(md):
    """HTML obyektləri (&nbsp;), tab, rəqəmlə vahid arasındakı sətir keçidi və rəqəmə bitişik birləşdirici işarələr
    vahid/miqyas yoxlamalarını yan keçirdi (müstəqil tənqid, 4-cü dövrə)."""
    md = html.unescape(unicodedata.normalize("NFC", md)).replace("\t", " ")
    md = "".join(ch for i, ch in enumerate(md) if not (unicodedata.category(ch) in ("Mn", "Me") and i and not md[i - 1].isalpha()))
    return re.sub(r"(?<=\d)[ \u00a0]*\n[ \u00a0]*(?=[^\W\d_])", " ", md)


def _pow10(e, named, mult=True):
    if e in named and mult:   # "3 × 10^9" -> "3 milyard"; çılpaq "10^9 manat" ədəd qalır
        return named[e]
    return " %d " % 10 ** int(e) if re.fullmatch(r"\d{1,2}", e or "") else " "   # 10^5 -> 100000 (rəqəm gizlənmir)


def _list_start(m):
    """Siyahı nömrəsi yalnız əvvəlki sətir boşdursa və ya o da siyahı bəndidirsə (bükülmüş "62. Onlardan" iddiadır)."""
    prev = m.string[:m.start()].rstrip("\n").rsplit("\n", 1)[-1] if m.start() else ""
    if not prev.strip() or re.match(r"\s*(?:[-*+]|\d{1,2}[.)])\s", prev) is not None or prev.lstrip().startswith(("#", "|")):
        return True
    # davam sətirli nömrəli siyahı: əvvəlki bənd n-1 nömrəlidir
    n = int(re.match(r"\s*(\d+)", m.group()).group(1))
    for ln in reversed(m.string[:m.start()].split("\n")[-30:]):
        k = re.match(r"\s*(\d{1,2})[.)]\s", ln)
        if k:
            return int(k.group(1)) == n - 1
    return False


def strip_for_scan(md):
    """Hesabat mətnindən mənbə tələb etməyən rəqəmləri çıxarır. Kod blokları SKAN EDİLİR (rəqəm gizlətmək olmasın).
    Hər istisna dar və kəmiyyət sözü ilə gələndə tətbiq olunmur (müstəqil tənqiddə geniş istisnalar real rəqəmləri gizlədirdi)."""
    md = "".join(ch for ch in md if unicodedata.category(ch) != "Cf")          # görünməz simvollar (U+2061 və s.)
    md = drop_comments(md)   # HTML şərhləri (başlıq işarələrindən başqa)
    md = re.sub(r"</?(?:b|i|u|em|strong|span|sup|sub|br|a|p|div|small|mark|code|s|del|ins|font|abbr|kbd|q)\b[^<>\n]{0,300}>", "", md, flags=re.I)                                  # "6<b></b>2" -> "62"
    md = re.sub(r"(?<=\d)[*_~]+(?=\d)|(?<=\d)[*_]+(?=[ \u00a0]*[^\W\d_])|(?<=[ \u00a0])[*_]+(?=[^\W\d_])", "", md)  # 6**2**, 57,4 **trilyon**
    md = md.replace("`", " ")
    # mənbələr bölməsindəki tək linkdən ibarət sətirlər, istənilən növbəti başlığa qədər
    m = re.search(r"(?mi)^#+\s*(mənbələr|sources|references|источники|kaynaklar|kaynakça)\b.*$", md)
    if m:
        rest = md[m.end():]
        nxt = re.search(r"(?m)^#", rest)
        sect, tail = (rest[:nxt.start()], rest[nxt.start():]) if nxt else (rest, "")
        sect = re.sub(r"(?m)^\s*(?:[-*+]|\d+[.)])\s*\[[^\]\n]*\]\((?:https?://|www\.)" + _URL_BODY + r"\)\s*$",
                      lambda m: m.group() if re.search(r"\d" + _STRONG_Q.pattern.replace("(?i)", "(?i:") + ")", m.group()) else " ", sect)   # link mətnində iddia qalır
        md = md[:m.end()] + sect + tail
    md = re.sub(r"(?m)^\s*\[[^\]\n]+\]:\s*(?:https?://|www\.)\S+\s*(?:\"[^\"\n]*\")?\s*$", " ", md)   # yalnız əsl istinad tərifi
    # link ünvanları tarix/ID əvəzetmələrindən ƏVVƏL silinir (əks halda URL-in içi pozulur və rəqəmləri skan olunurdu)
    md = re.sub(r"\]\((?:https?://|www\.|/|#|\./|\.\./)" + _URL_BODY + r"\)", "]", md)
    md = re.sub(r"https?://\S+|\bwww\.\S+", " ", md)
    md = re.sub(r"(?i)\b(?:per|hər|на|for\s+every)\s+(?:1[ \u00a0,.]?000[ \u00a0,.]?000|100[ \u00a0,.]?000|10[ \u00a0,.]?000|1[ \u00a0,.]?000|100|10|1)(?![\d]|[.,]\d)"
                r"|\b(?:constant|sabit)\s+(?:19|20)\d{2}\b|\(\s*(?:19|20)\d{2}\s*=\s*100\s*\)"
                r"|\+\d{1,3}[ \u00a0-]?\(?\d{2,3}\)?[ \u00a0-]?\d{3}[ \u00a0-]?\d{2}[ \u00a0-]?\d{2}\b"      # telefon
                r"|\b\d{1,2}(?:[ \u00a0]*[–-][ \u00a0]*\d{1,2})?[ \u00a0]+(?:yaş\w*|years?[ \u00a0]+old|лет)", " ", md)   # 15–64 yaş
    md = NUMERIC_DATE_RE.sub(_not_strong_quantity(" "), md)
    md = NONQUANT_RE.sub(_not_strong_quantity(" "), md)   # "Oracle 62 mlrd", "2024 – 62 mlrd" gizlənməsin
    md = re.sub(r"\[\^?\d{1,3}\](?!\()", _not_quantity(" "), md)                                # izah işarələri [12], [^3]
    md = re.sub(r"(?m)^(#+)\s*\d{1,2}(?:\.\d{1,2})*\.?\s+(?=[^\W\d_])", _not_quantity(lambda m: m.group(1) + " "), md)
    md = re.sub(r"(?:№|\bNo\.|\bNr\.)\s*\d[\w/-]*", _not_quantity(" "), md)    # sənəd nömrəsi
    _exp = {"3": " min ", "6": " milyon ", "9": " milyard ", "12": " trilyon "}
    md = re.sub(r"(?:[×x]\s*)?10\s*(?:\^(-?\d+)|([⁰¹²³⁴⁵⁶⁷⁸⁹⁻]+))",
                lambda m: _pow10(m.group(1) or (m.group(2) or "").translate(str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻", "0123456789-")), _exp, m.group()[0] in "×x"), md)  # 10⁹ -> milyard
    md = ID_RE.sub(_not_strong_quantity(" "), md)   # "G20 ölkələri" ID-dir; "HS 0802, 45000 ton" vahidlə qalır
    md = WORD_DATE_RE.sub(_not_quantity(" "), md)
    md = re.sub(r"(?m)^((?:Tarix|Date|Дата|Tarih):\s*)\d{4}-\d{2}-\d{2}", r"\1", md)
    md = re.sub(r"\b\d{4}-\d{2}-\d{2}\b", " ", md)
    md = re.sub(r"(?m)^\s*\d{1,2}[.)]\s+(?=[^\W\d_])", _not_quantity(lambda m: " " if _list_start(m) else m.group()), md)   # siyahı nömrəsi "3. Bazar"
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


DISC_TYPES = ("definition", "period", "unit", "method", "outdated", "error")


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
            archived = SNAP_DIR is not None and not LIVE and snap_path(url).exists()
            if self.cache and not archived:
                time.sleep(self.delay)
            r = fetch_snap(url)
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

    # "с 139 до 263 увеличила", "rose from 5 to 7": sözlə bağlanmış cüt dəyişmə fe'li ilə zaman dəyişməsidir, aralıq deyil
    # yalnız keçmiş zaman: "рост от 3 до 5%" / "expected to grow from 3 to 5" proqnoz aralığıdır və rədd olunmalıdır
    CHANGE_RE = re.compile(r"(?i)увеличил|увеличен|вырос|сократил|сокращен|снизил|снижен|повышен|понижен|упал|"
                           r"\b(?:increased|grew|rose|fell|declined|decreased|dropped|climbed)\b|"
                           r"\b(?:art|azal|yüksəl|düş|en|qalx|çat|art)(?:ıb|ib|ub|üb|mışdır|mişdir|muşdur|müşdür|mış|miş|dı|di)\b|"
                           r"arttı|azaldı|yükseldi|düştü|geriledi")

    def classify_value(self, label, value, quote):
        """Dəyər sitatda yalnız aralığın ucu, mənfi ədəd, tarix və ya səhifə nömrəsi kimi keçirsə, problem mətnini qaytarır."""
        nums = raw_numbers(str(value))
        if len(nums) != 1:
            return None
        v = nums[0]
        signed = bool(re.match(r"\s*[-−–]\s*\d", to_ascii(str(value))))
        decline = bool(re.search(r"(?i)azal|düşüş|decline|decrease|fall|drop|снижен|сокращ|spad|geriləmə|minus", str(label)))
        is_year = bool(re.fullmatch(r"(?:19|20)\d{2}", norm_num(v)))
        qa = to_ascii(quote)
        kinds = []
        for m in NUM_RE.finditer(qa):
            if not same_number(v, m.group()):
                continue
            pre, post = qa[max(0, m.start() - 20):m.start()], qa[m.end():m.end() + 20]
            U_ = r"(?:\s*(?:%|faiz|percent|‰))?"
            # "və/and" yalnız "between X and Y" / "X və Y arasında" aralıqdır; "müvafiq olaraq 26,6 və 21,1" iki göstəricidir
            wide_pre, wide_post = qa[max(0, m.start() - 40):m.start()], qa[m.end():m.end() + 40]
            between = re.search(r"(?i)\b(?:between|arasında|aralığında|от|from)\b", wide_pre + " " + wide_post)
            AND_ = r"|\band|\bvə|\bи" if between else ""
            left = re.search(r"(\d[\d.,]*)" + U_ + r"(?:\s*(?:[-–—÷~…]|\bto|-?d[əa]n|\bilə|\bila|\bile|до|bis" + AND_ + r")|−)\s*$", pre)
            AND_R = r"|and\b|və\b|и\b" if between else ""
            right = re.match(U_ + r"(?:\s*(?:[-–—÷~…]|to\b|-?(?:d[əa]n|ədək|dək|qədər)\b|ilə\b|ila\b|ile\b|до\b|bis\b" + AND_R + r")|−)\s*%?\s*(\d[\d.,]*)", post)
            if signed and re.search(r"(?:^|\s)[-−]$", pre):
                left = None   # "7 811,2 -1 204,6": boşluqdan sonra rəqəmə bitişik tire işarədir, aralıq deyil
            yearish = lambda x: bool(re.fullmatch(r"(?:19|20)\d{2}", x.strip(".,")))
            iso = re.search(r"\d{4}-\d{2}-$", pre) or re.match(r"-\d{2}-\d{2}", post) or re.match(r"-\d{2}\b", post) and is_year \
                or re.match(r"[./]\d{1,2}[./]\d{2,4}", post) or re.search(r"\d{1,2}[./]\d{1,2}[./]$", pre)
            if iso:
                if is_year:
                    return None   # il tam tarixdən götürülüb: qanunidir
                kinds.append("tarixin hissəsi")
            elif ((left and not (yearish(left.group(1)) and not is_year)) or (right and not (yearish(right.group(1)) and not is_year))) \
                    and not (not between and self.CHANGE_RE.search(wide_pre + qa[m.start():m.end()] + wide_post) and not re.search(r"(?i)(?<!\w)от\s*\d", qa) and not re.search(r"[-–—]\s*$", pre) and not re.match(r"\s*[-–—]", post)):
                kinds.append("aralığın ucu")   # "5–7%"; amma "2024 – 54,2" zaman sırasıdır, aralıq deyil
            elif (re.search(r"(?:^|[\s(:;,=])[-−–]$", pre) or re.search(r"(?:^|[\s(:;,=])−\s$", pre)) and not signed and not decline:
                kinds.append("mənfi ədəd (dəyərdə işarə yoxdur)")   # yalnız işarə rəqəmə bitişikdirsə: "−3,1"; "X - 5,4%" ayırıcıdır
            elif not is_year and any(d.start() <= m.start() < d.end() for d in WORD_DATE_RE.finditer(qa)) or \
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
        cell_only = False
        if not url or not quote:
            self.bad("MƏNBƏSİZ (source_url və quote lazımdır): %s" % label)
            return False
        if not re.search(r"[^\W\d_]{3,}", str(quote)):
            self.bad("SİTAT KONTEKSTSİZDİR: %s. Sitatda rəqəmin nəyə aid olduğunu göstərən ən azı bir söz olmalıdır "
                     "(cədvəl sətrində sətrin adı ilə birlikdə), sitat: \"%s\"" % (label, str(quote)[:80]))
            return False
        if str(value).strip() and (not raw_numbers(str(value)) or
                                   (re.search(r"[^\W\d_]{3,}", str(value)) and _bounded_in(norm_text(value), norm_text(quote)))):
            # mətn faktı (sahib, qurum adı, vəd: "1 saat ərzində", "8 Mart və Bilik Günü"): dəyər sitatda hərfi keçməlidir
            if norm_text(value) not in norm_text(quote):
                self.bad("DƏYƏR SİTATDA YOXDUR: %s = %s, sitat: \"%s\"" % (label, value, quote[:120]))
                return False
            nums_t = raw_numbers(str(value))
            if len(nums_t) == 1:
                why = self.classify_value(label, nums_t[0] if not re.match(r"\s*[-−–]", str(value)) else "-" + nums_t[0], quote)
                if why:
                    self.bad(why)
                    return False
        else:
            nums = raw_numbers(str(value))
            core = nums[0] if len(nums) == 1 and not re.search(r"[^\W\d_]{3,}", str(value)) else value   # "12,5%" -> 12,5
            if not value_in(core, quote):
                # cədvəl sətri "850 912 934": 912 ayrı xanadırsa (səhifədə yoxlanır) qəbul olunur
                if re.search(r"(?<![\d.,])(?:\d{1,3}[ \u00a0])?" + re.escape(str(core).strip()) + r"(?:[ \u00a0]\d{3})*(?![\d.,])", quote) \
                        and re.fullmatch(r"\d{1,3}", str(core).strip()):
                    cell_only = True
                else:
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
        if cell_only and norm_text(str(core).strip()) not in (quote_cells(quote, text) or []):   # dəyər sitatın öz xanasıdır
            self.bad("RƏQƏM SİTATDA YOXDUR: %s = %s, sitat: \"%s\" (səhifədə ayrıca cədvəl xanası deyil)" % (label, value, quote[:120]))
            return False
        if not quote_in_text(quote, text, glue=not raw, value=value):   # raw boşdursa mənbə PDF-dir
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

    def check_period(self, label, f):
        """Dövrün ili sitatda, `context`-də və ya səhifədə sitatın yaxınlığında görünməlidir (müstəqil Fable tənqidi:
        "2024, USD" yazılmış tapıntı 2023-cü ilin sətrini sitat gətirəndə keçirdi)."""
        per = str(f.get("period", ""))
        years = set(re.findall(r"(?:19|20)\d{2}", per)) | {y[:2] + z for y, z in re.findall(r"((?:19|20)\d{2})/(\d{2})\b", per)}
        years = sorted(y for y in years if int(y) < today().year)   # yalnız keçmiş illər; "2022 (2026 baxış)" 2022-ni yoxlayır (Fable)
        if not raw_numbers(str(f.get("value", ""))) or not years or \
                re.search(r"(?i)qüvvə|in force|действ|redaksiya|consolidated version|edition", per):
            return   # qanunun qüvvədə olan redaksiyası: səhifə ili rəqəmin yanında yazmır
        status, text, note, raw = self.page(f.get("source_url", ""))
        if status != 200 or note:
            return
        q = to_ascii(str(f.get("quote", "")))
        ctx = _str(f.get("context"))
        if ctx:
            if not quote_in_text(ctx, text, glue=not raw):
                self.bad("KONTEKST SƏHİFƏDƏ TAPILMADI: %s, context: \"%s\" (səhifədən hərfi köçür)" % (label, ctx[:100]))
                return
            q += " " + to_ascii(ctx)
        tn = re.sub(r"\s+", " ", to_ascii(text).replace(CELL, " "))
        qn = re.sub(r"\s+", " ", q.replace(CELL, " ")).strip()
        pos = -1
        for n in (60, 30, 15):
            pos = tn.find(qn[:n]) if len(qn) >= 12 else -1
            if pos >= 0:
                break
        near = tn[max(0, pos - 1200):pos + len(qn) + 1200] if pos >= 0 else tn + " " + to_ascii(raw or "")   # sitat tapılmasa bütün səhifə və skript datası
        near = re.sub(r"(?i)(?:©|\(c\)|copyright)\s*(?:(?:19|20)\d{2}\s*[-\u2013]\s*)?(?:19|20)\d{2}", " ", near)   # altlıqdakı © ili dövr deyil

        def shown(y, s):
            # 2022; qısa formalar: FY22, 3Q22, Q3'22, 1H22, '22, 31.12.22, 12/22, Dec-22 (şirkət hesabatları, Fable p5–p7)
            return re.search(r"(?<!\d)%s(?!\d)" % y, s) or re.search(
                r"(?i)(?<![\w.,])(?:'|’|FY\s?|[1-4]Q\s?|[12]H\s?|I{1,3}\s|IV\s|Q[1-4]\s?'?|H[12]\s?|\d{1,2}[./]\d{1,2}[./]|\d{1,2}/|"
                r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)\w*[-\s'’]?)%s(?!\d)" % y[2:], s)
        rel = re.search(r"(?i)əvvəlki il|ötən il|keçən il|previous year|prior year|a year earlier|year before|last year|годом ранее|"
                        r"прошл\w* год|предыдущ\w* год|geçen yıl|önceki yıl|bir önceki", q)   # nisbi ifadə sitatın özündə olmalıdır
        if rel and any(shown(str(int(y) + 1), q) or shown(str(int(y) + 1), near) for y in years):
            return   # "2025-ci ildə ... (əvvəlki il 5,6)": il nisbi ifadə ilə verilib
        if re.search(r"(?i)\bbu il\b|cari il|this year|в этом году|bu yıl", q) and any(shown(y, to_ascii(raw or "") + " " + tn) for y in years):
            return   # "Bu il ... 57,4": il məqalənin tarixindədir (meta published_time)
        if not any(shown(y, q) or shown(y, near) for y in years):
            self.bad("DÖVR MƏNBƏDƏ GÖRÜNMÜR: %s, dövr \"%s\". Sitatda və səhifədə sitatın yaxınlığında bu il yoxdur. "
                     "Rəqəm başqa ilə aid ola bilər; ili göstərən mətni (cədvəl başlığı) səhifədən hərfi `context` sahəsinə yaz"
                     % (label, f.get("period")))

    def check_tier(self, label, item):
        """Səviyyəni yoxlayır; (səviyyə, 'siyahı'|'əsaslandırma') və ya (None, None)."""
        t = item.get("source_tier")
        if isinstance(t, bool) or not isinstance(t, int) or not 1 <= t <= 6:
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


def additive_literals(expr, known=()):
    """calc-da toplanan/çıxılan birbaşa ədədlər: "57.4 + 2" -> [2.0]."""
    import ast
    try:
        tree = ast.parse(str(expr).replace("^", "**").replace("×", "*").replace("÷", "/"), mode="eval")
    except Exception:
        return []
    out = []
    for n in ast.walk(tree):
        if isinstance(n, ast.BinOp) and isinstance(n.op, (ast.Add, ast.Sub)):
            for side in (n.left, n.right):
                side = side.operand if isinstance(side, ast.UnaryOp) else side
                if isinstance(side, ast.Constant) and isinstance(side.value, (int, float)):
                    out.append(abs(float(side.value)))
                elif isinstance(side, ast.BinOp):   # "+ 2*2 + 7/10": yalnız sabitlərdən ibarət toplanan
                    lits = [abs(float(c.value)) for c in ast.walk(side) if isinstance(c, ast.Constant)]
                    names = [c for c in ast.walk(side) if not isinstance(c, (ast.Constant, ast.BinOp, ast.UnaryOp, ast.operator, ast.unaryop))]
                    if lits and not names and not any(_scaled_eq(l, k) for l in lits for k in known):   # içində fakt yoxdur
                        out.extend(lits)
    return out


def safe_calc(expr):
    """Yalnız ədədlər, + - * / ** və mötərizə. (nəticə, [literallar]) və ya xəta mətni."""
    import ast
    expr = str(expr)
    if len(expr) > 500:
        return None, None, "ifadə çox uzundur"
    try:
        tree = ast.parse(expr.replace("^", "**").replace("×", "*").replace("÷", "/"), mode="eval")
    except (SyntaxError, RecursionError, ValueError, MemoryError) as e:
        return None, None, "sintaksis xətası: %s" % getattr(e, "msg", type(e).__name__)
    lits = []
    ops = {ast.Add: lambda a, b: a + b, ast.Sub: lambda a, b: a - b, ast.Mult: lambda a, b: a * b,
           ast.Div: lambda a, b: a / b, ast.Pow: lambda a, b: (a ** b) if abs(b) <= 64 else float("inf")}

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
        v = ev(tree)
    except (ValueError, ZeroDivisionError, OverflowError, RecursionError, TypeError, MemoryError) as e:
        return None, None, "%s: %s" % (type(e).__name__, str(e)[:80])
    import math
    if isinstance(v, complex) or not isinstance(v, float) or not math.isfinite(v):
        return None, None, "nəticə sonlu həqiqi ədəd deyil: %r" % (v,)
    if any(not math.isfinite(x) for x in lits):
        return None, None, "sonsuz literal"
    return v, lits, None


def depends_on_facts(calc, facts):
    """calc-dakı fakt literallarını 10% dəyişəndə nəticə dəyişirmi ("(57.4 - 57.4) + 62.1" kimi oyunlar)."""
    import ast
    try:
        tree = ast.parse(str(calc).replace("^", "**").replace("×", "*").replace("÷", "/"), mode="eval")
    except Exception:
        return True

    consts = [n for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, (int, float))
              and any(_scaled_eq(float(n.value), x) for x in facts)]
    a, _, e1 = safe_calc(calc)
    if e1 or a is None or not consts:
        return True
    groups = {}
    for n in consts:   # eyni dəyərin bütün yerləri birlikdə: "(57.4 - 57.4)" öz-özünü silir
        groups.setdefault(float(n.value), []).append(n)
    for val, nodes in groups.items():   # fərqli faktlar ayrıca: nisbətdə (57.4 / 54.2) hər biri nəticəni dəyişir
        for n in nodes:
            n.value = val * 1.1
        try:
            b, _, e2 = safe_calc(ast.unparse(tree))
        except Exception:
            b, e2 = None, "x"
        for n in nodes:
            n.value = val
        if not e2 and b is not None and abs(a - b) > 1e-9 * max(1.0, abs(a)):
            return True
    return False


def check_estimate(R, name, f, md, findings, st):
    """Təxmin: calc hesablanır və dəyərlə tutuşdurulur; hər ədəd mənbəli fakt, açıq fərziyyə və ya sabitdir;
    ən azı biri mənbəli faktdır. (Müstəqil tənqiddə: düstursuz, səhv hesablanmış və ya mənbəsiz təxminlər keçirdi.)"""
    if not any(k in md for k in EST_MARKS):
        R.bad("TƏXMİN İŞARƏLƏNMƏYİB (hesabatda %s sözlərindən biri yoxdur): %s" % (" / ".join(EST_MARKS), name))
    else:
        # təxmin dəyəri hesabatda keçən hər sətirdə (cədvəl sətri və ya cümlə) TƏXMİN işarəsi olmalıdır
        vraw = raw_numbers(str(f.get("value", "")))
        # eyni rəqəm mənbəli faktın dəyəridirsə, sətir həmin fakta aid ola bilər
        fact_same = len(vraw) == 1 and any(same_number(vraw[0], r) for x in findings if isinstance(x, dict)
                                           and x.get("type") != "estimate" for r in raw_numbers(str(x.get("value", ""))))
        if len(vraw) == 1 and not fact_same:
            bare = [ln for ln, marked in est_marked_lines(strip_for_scan(md)) if not ln.lstrip().startswith("<!--") and
                    any(same_number(vraw[0], r) for r in raw_numbers(ln)) and not marked]
            if bare:
                R.bad("TƏXMİN İŞARƏSİZ İŞLƏNİB: %s = %s hesabatda TƏXMİN işarəsi olmayan sətirdə keçir: \"%s\""
                      % (name, f.get("value"), bare[0].strip()[:100]))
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
    vn0 = f.get("value_num")
    if isinstance(vn0, (int, float)) and not isinstance(vn0, bool):
        nv = raw_numbers(str(word_number(f.get("value", ""))))
        cv = [float(c) for c in canon(nv[0])] if len(nv) == 1 else []
        if re.match(r"^\s*[≈~∼]?\s*[-−–]\s*\d", str(f.get("value", ""))):
            cv = [-x for x in cv]   # "-0,6" -> -0.6 (işarə itirdi)
        dec0 = re.search(r"[.,](\d+)$", to_ascii(nv[0])) if len(nv) == 1 else None
        half0 = 0.5 * 10 ** -(len(dec0.group(1)) if dec0 else 0)
        # value_num daha dəqiq ola bilər: "174,8" və 174.8252 -> yazılışın yarım vahidi daxilində
        if cv and not any(abs(float(vn0) - x * s_) <= max(half0 * abs(s_), 1e-6 * abs(x * s_)) + 1e-9
                          for x in cv for s_ in [1.0, 100.0, 0.01] + unit_scales(f.get("unit"))):
            R.bad("value_num DƏYƏRLƏ UYĞUN DEYİL: %s (%s və %s)" % (name, f.get("value"), vn0))
    def all_nums(v):
        out = []
        parts = raw_numbers(str(v)) if re.search(r"[^\W\d_]{2,}", str(v)) else [str(v)]   # "57,4 milyard" -> 57,4
        for part in parts[:1] if len(parts) > 1 and re.search(r"[^\W\d_]{2,}", str(v)) else parts:
            for c in canon(part):
                try:
                    out.append(float(c))
                except ValueError:
                    pass
        return out
    facts = [y for x in findings if isinstance(x, dict) and x.get("type") != "estimate" for y in all_nums(x.get("value"))]
    others = [y for x in findings if isinstance(x, dict) and x.get("type") == "estimate" and x is not f
              for y in all_nums(x.get("value"))]
    assum_list = f.get("assumptions") if isinstance(f.get("assumptions"), list) else []
    assum = [_num(r) for a in assum_list for r in raw_numbers(str(a))]
    assum = [x for x in assum if x is not None]
    years = sorted({int(y) for x in findings if isinstance(x, dict)
                    if re.fullmatch(r"\s*(?:19|20)\d{2}\s*", str(x.get("period", "")))   # aralıq dövr ("1963–2025") sabit yaratmır
                    for y in re.findall(r"(?:19|20)\d{2}", str(x.get("period", "")))})   # yalnız sırf il olan dövrlər
    spans = {float(b - a) for a in years for b in years if b > a}   # CAGR dövr sayı: 2022 -> 2025 = 3
    addends = additive_literals(calc, facts + others + assum)
    from_fact, loose, n_const = 0, [], 0
    for v in lits:
        if any(_scaled_eq(v, x) for x in facts):
            from_fact += 1
        elif any(_scaled_eq(v, x) for x in others + assum):
            continue
        elif (_is_constant(v) or v in spans or (v and 1.0 / v in spans)) and not (v in addends and v not in (1.0, 100.0)):
            # sabit yalnız vurma/bölmədə; "57.4 + 2 + 2" kimi toplanan sabit istənilən dəyəri qurur.
            # 10ⁿ və 100-dən başqa ən çox iki sabit: "57.4 / 7 * 24 / 30 * 52" zənciri istənilən ədədə çatır
            if not (abs(v) in (1.0, 100.0) or (v > 0 and abs(round(__import__("math").log10(v)) - __import__("math").log10(v)) < 1e-9)):
                n_const += 1
                if n_const > 2:
                    loose.append("%g" % v)
            continue
        elif any(_scaled_eq(v * 100, x) or _scaled_eq(v / 100, x) for x in facts):
            from_fact += 1   # 12,5% calc-da 0.125 kimi
        else:
            loose.append(("%g" % v))
    if loose:
        R.bad("TƏXMİN GİRİŞİ MƏNBƏSİZDİR: %s; calc-dakı %s nə mənbəli faktın, nə \"assumptions\"-dakı fərziyyənin, "
              "nə də sabitin dəyəridir" % (name, ", ".join(loose[:6])))
    if not from_fact:
        R.bad("TƏXMİN HEÇ BİR MƏNBƏLİ FAKTA SÖYKƏNMİR: %s. Hesablamada ən azı bir mənbəli fakt tapıntısının dəyəri olmalıdır" % name)
    elif not depends_on_facts(calc, facts):
        R.bad("TƏXMİN MƏNBƏLİ FAKTDAN ASILI DEYİL: %s. calc-dakı fakt dəyərləri dəyişəndə nəticə dəyişmir (%s); "
              "nəticə sabitlərdən və ya fərziyyələrdən yığılıb" % (name, calc))
    vtxt = re.sub(r"^[\s≈~∼]*|(?i:təxminən|approx\.?|около|yaklaşık)", "", str(f.get("value", "")))
    vnums = raw_numbers(vtxt)
    val = _num(vnums[0]) if len(vnums) == 1 else _num(vtxt)
    vn = f.get("value_num")
    # dəqiqlik dəyərin yazılışından: "1,9" -> ±0,05; ən azı 1%
    dec = re.search(r"[.,](\d+)$", to_ascii(vnums[0])) if len(vnums) == 1 and len(canon(vnums[0])) == 1 else None
    half = 0.5 * 10 ** -(len(dec.group(1)) if dec else 0) if val is not None else 0
    ok_val = val is not None and any(abs(result - val * s_) <= max(0.01 * abs(result), half * abs(s_)) + 1e-9
                                     for s_ in [1000.0 ** k for k in range(-4, 5)] + [0.01, 100.0])
    if isinstance(vn, (int, float)) and abs(result - vn) <= 0.01 * abs(result) + 1e-9:
        ok_val = True
    if not ok_val and len(vnums) == 1:   # "385,600": minlik və ya onluq, hər iki oxunuş yoxlanır
        ok_val = any(abs(result - float(c) * s_) <= 0.01 * abs(result) + 1e-9 for c in canon(vnums[0])
                     for s_ in [1000.0 ** k for k in range(-4, 5)] + [0.01, 100.0])
    if not ok_val:
        R.bad("TƏXMİN HESABLAMAYA UYĞUN DEYİL: %s = %s, amma calc (%s) = %s" % (name, f.get("value"), calc, "%g" % result))
    for inp in [str(x) for x in (f.get("inputs") if isinstance(f.get("inputs"), list) else [])]:
        for raw in raw_numbers(inp):
            xs = all_nums(raw)
            if not xs or trivial(norm_num(raw)) or any(_is_constant(x) or any(_scaled_eq(x, y) for y in facts + others) for x in xs):
                continue
            R.bad("TƏXMİN GİRİŞİ MƏNBƏSİZDİR: %s; inputs-dakı %s heç bir fakt tapıntısının dəyəri deyil "
                  "(öz fərziyyəndirsə \"assumptions\"-a yaz)" % (name, raw))
    assumptions = [str(x) for x in (f.get("assumptions") if isinstance(f.get("assumptions"), list) else [])]
    if assumptions:
        st["assumptions"].append("%s: %s" % (name, "; ".join(assumptions)))


SIDECARS = (".findings.json", ".coverage.json", ".critique.json", ".brief.json", ".src.md", ".factcheck.json")
OPTIONAL_SIDECARS = (".leads.json",)

# ---------- token rejimi: hesabat <ad>.src.md-dən yaradılır, rəqəmlər tapıntılardan gəlir ----------
# Regex istisnaları ilə mətn skanı beş müstəqil tənqid dövrəsində hər dəfə yeni boşluq verdi. Token rejimində
# qayda sadədir: mənbə mətnində token xaricində rəqəm olmur (il, ISO tarix, siyahı nömrəsi istisna).
F_TOKEN = re.compile(r"\{\{\s*f\s*:\s*([\w.-]+)\s*\}\}")
N_TOKEN = re.compile(r"\{\{\s*n\s*:\s*([^{}\n]{1,80}?)\s*\}\}")
FU_TOKEN = re.compile(r"\{\{\s*fu\s*:\s*([\w.-]+)\s*\}\}")          # dəyər + vahid tapıntıdan
Y_TOKEN = re.compile(r"\{\{\s*y\s*:\s*([^{}\n]{1,40}?)\s*\}\}")       # il, dövr, tarix
LT_TOKEN = re.compile(r"\{\{\s*lead_table(?:\s*:\s*(\w+))?\s*\}\}")   # lead/tərəfdaş cədvəli leads.json-dan
def _leads_mod():
    if str(Path(__file__).resolve().parent) not in sys.path:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
    import leads
    return leads


LEADS_DOC = None   # render_src üçün: render_report.py və verify() leads.json-u buraya yükləyir
KT_TOKEN = re.compile(r"\{\{\s*key_table(?:\s*:\s*(\w+))?\s*\}\}")   # əsas rəqəmlər cədvəli tapıntılardan
_MON = (r"yanvar|fevral|mart|aprel|may|iyun|iyul|avqust|sentyabr|oktyabr|noyabr|dekabr|january|february|march|april|june|july|"
        r"august|september|october|november|december|jan|feb|mar|apr|jun|jul|aug|sep|sept|oct|nov|dec|январ\w*|феврал\w*|"
        r"март\w*|апрел\w*|ма[йя]|июн\w*|июл\w*|август\w*|сентябр\w*|октябр\w*|ноябр\w*|декабр\w*|ocak|şubat|nisan|mayıs|"
        r"haziran|temmuz|ağustos|eylül|ekim|kasım|aralık")
DATE_OK = re.compile(r"(?i)(?:(?:Q[1-4]|H[12]|IV|I{1,3})\s+|\d{1,2}\.?\s*(?:%s)\w*\s+|(?:%s)\w*\s+(?:\d{1,2},?\s+)?|\d{1,2}[./]\d{1,2}[./])?"
                     r"(?:19|20)\d{2}(?:\s*[/–-]\s*(?:19|20)?\d{2}|-\d{2}(?:-\d{2})?)?" % (_MON, _MON))
YEAR_COUNT_BEFORE = re.compile(r"(?i)\b(?:cəmi|təxminən|about|around|over|approximately|total|около|всего|более|yaklaşık|toplam)\s*$|~\s*$")
KT_HEAD = {"az": ("Göstərici", "Dəyər", "Dövr", "Mənbə", "hesablama"), "en": ("Indicator", "Value", "Period", "Source", "calculation"),
           "ru": ("Показатель", "Значение", "Период", "Источник", "расчёт"), "tr": ("Gösterge", "Değer", "Dönem", "Kaynak", "hesaplama")}


_NW = (r"(?:bir|iki|üç|dörd|beş|altı|yeddi|səkkiz|doqquz|on|iyirmi|otuz|qırx|əlli|altmış|yetmiş|səksən|doxsan|yüz|min"
       r"|dört|yedi|sekiz|dokuz|yirmi|kırk|elli|seksen|doksan|bin"
       r"|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen"
       r"|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|thousand"
       r"|два|три|пять|десять|двадцать|тридцать|сорок|пятьдесят|шестьдесят|семьдесят|восемьдесят|девяносто|сто)")
SPELLED_Q = re.compile(r"(?i)(?<![\w-])%s(?:[\s-]+(?:and\s+)?%s)*\s+(?:faiz|percent|per cent|процент\w*|yüzde|milyon\w*|milyard\w*|million\w*|billion\w*|trillion\w*|mln|mlrd"
                       r"|миллион\w*|миллиард\w*|manat|dollar\w*|lari|tenge|euro|avro|rubl\w*|lira)(?![\w])" % (_NW, _NW))


FC_CHECKS = ("indicator", "period", "unit", "country")


# hökm yoxlanan tapıntının bütün mənasına bağlıdır: sitat eyni qalıb dəyər/göstərici dəyişsə hökm köhnədir (Fable k4)
FC_BIND = ("quote", "value", "unit", "period", "indicator", "country", "source_url")


# Qəbz: hook factcheck.json-u yalnız fact-checker subagenti (hook girişində agent_type) yazanda məzmunun HMAC-ını saxlayır.
# Əsas agentin hökmləri özü köçürməsi (real ge_market sessiyası) belə rədd edilir.
# shortcut: açar eyni istifadəçinin evindədir; agent onu Bash ilə qəsdən oxuyub qəbz saxtalaşdıra bilər, bunu yalnız ayrı istifadəçi/sandbox bağlayar.
def _receipt_key():
    p = Path.home() / ".claude" / "verified-research" / "receipt.key"
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(os.urandom(32))
        os.chmod(p, 0o600)
    return p.read_bytes()


def receipt_path(fc):
    fc = Path(fc)
    return fc.with_name("." + fc.name + ".receipt")


def _mac(fc):
    import hmac
    return hmac.new(_receipt_key(), Path(fc).read_bytes(), "sha256").hexdigest()


def factcheck_receipt(fc):
    receipt_path(fc).write_text(_mac(fc), encoding="utf-8")


def receipt_ok(fc):
    import hmac
    try:
        return hmac.compare_digest(receipt_path(fc).read_text(encoding="utf-8").strip(), _mac(fc))
    except OSError:
        return False


def check_factcheck(R, stem, findings):
    """Müstəqil Fable tənqidi (memarlıq #1): mənanı (göstərici, dövr, vahid, ölkə) yalnız fact-checker yoxlayır, amma
    o heç bir iz qoymurdu və skript onun işlədiyini bilmirdi. İndi hər əsas fakt üçün <ad>.factcheck.json-da hökm tələb olunur.
    Sitat da müqayisə olunur: sitat yoxlamadan sonra dəyişibsə hökm köhnədir. Qaytarır: (təsdiqlənən, cəmi)."""
    keyf = [f for f in findings if isinstance(f, dict) and f.get("key") and f.get("type") != "estimate"]
    if not keyf:
        return 0, 0
    R.lines.append("[fakt yoxlaması]")
    path = Path(str(stem) + ".factcheck.json")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        R.bad("FAKT YOXLAMASI FAYLI YOXDUR: %s. Əsas rəqəmləri verified-research:fact-checker subagentinə yoxlat; "
              "o hər tapıntı üçün hökmü bu fayla yazır" % path.name)
        return 0, len(keyf)
    except ValueError as e:
        R.bad("factcheck.json oxunmadı: %s" % e)
        return 0, len(keyf)
    if not receipt_ok(path):
        R.bad("FAKT YOXLAMASI FACT-CHECKER-DƏN DEYİL: %s fact-checker subagentinin Write aləti ilə yazılmayıb və ya sonra dəyişib. "
              "Faylı özün yazma və dəyişmə; verified-research:fact-checker-i yenidən çağır" % path.name)
        return 0, len(keyf)
    items = data.get("checked") if isinstance(data, dict) else data
    by = {str(x.get("id")): x for x in _lst(items) if isinstance(x, dict) and x.get("id") not in (None, "")}
    ok = 0
    for f in keyf:
        fid, lab = str(f.get("id") or ""), f.get("indicator", "?")
        x = by.get(fid) if fid else None
        if not fid:
            R.bad("ƏSAS TAPINTININ id-si YOXDUR: %s (fakt yoxlaması id ilə bağlanır)" % lab)
        elif x is None:
            R.bad("FAKT YOXLANMAYIB: %s (id \"%s\" factcheck.json-da yoxdur)" % (lab, fid))
        elif [k for k in FC_BIND if norm_text(str(x.get(k) or "")) != norm_text(str(f.get(k) or ""))]:
            diff = [k for k in FC_BIND if norm_text(str(x.get(k) or "")) != norm_text(str(f.get(k) or ""))]
            R.bad("FAKT YOXLAMASI KÖHNƏDİR: %s. Yoxlanandan sonra dəyişib və ya hökmdə köçürülməyib: %s; fact-checker-ə yenidən yoxlat"
                  % (lab, ", ".join(diff)))
        elif _str(x.get("verdict")) != "confirmed":
            R.bad("FAKT TƏSDİQLƏNMƏYİB: %s, hökm \"%s\": %s" % (lab, x.get("verdict"), str(x.get("note") or "")[:150]))
        else:
            checks = x.get("checks") if isinstance(x.get("checks"), dict) else {}
            miss = [k for k in FC_CHECKS if checks.get(k) not in ((True,) if k in ("indicator", "period") else (True, "n/a"))]
            if miss:
                R.bad("FAKT YOXLAMASI NATAMAMDIR: %s, təsdiqlənməyən: %s" % (lab, ", ".join(miss)))
            else:
                ok += 1
    if ok == len(keyf):
        R.ok("%d əsas rəqəmin mənası (göstərici, dövr, vahid, ölkə) fact-checker tərəfindən təsdiqlənib" % ok)
    return ok, len(keyf)


KT_EST = {"az": "TƏXMİN", "en": "ESTIMATE", "ru": "ОЦЕНКА", "tr": "TAHMİN"}


def stray_field_digits(text):
    """Tapıntının mətn sahəsində (unit, indicator, period) il/tarix/hərfə yapışıq koddan (CO2, Q3, I56) başqa rəqəm.
    Fable (#2): {{fu:}} və {{key_table}} bu sahələri hesabata yoxlanmadan köçürürdü ("mlrd manat (rəqibdə 31,9 mlrd)")."""
    t = re.sub(r"\^\d+", " ", to_ascii(str(text or "")))   # m², km³
    t = re.sub(r"\b\d{1,2}[./]\d{1,2}[./](?:19|20)?\d{2}\b|\b(?:19|20)\d{2}-\d{2}-\d{2}\b", " ", t)
    t = re.sub(r"(?<![\d.,])(?:19|20)\d{2}(?:\s*[/\u2013-]\s*(?:19|20)?\d{2})?(?![\d.,])", " ", t)
    t = re.sub(r"[A-Za-z\u00c0-\u024f\u0400-\u04ff]+\d+(?:\.\d+)?|\d+[A-Za-z]\b", " ", t)
    return re.findall(r"\d+(?:[.,]\d+)?", t)


CODE_BEFORE = re.compile(r"(?:\b(?:m|maddə|madde|art|article|статья|ст|HS|NACE|ISIC|KVED|OKVED|SITC|CN|TN VED|ТН ВЭД|bənd|§)\.?\s*)$", re.I)


REPRINT_HOSTS = ("api.worldbank.org", "data.worldbank.org", "tradingeconomics.com", "ceicdata.com", "knoema.com",
                 "theglobaleconomy.com", "countryeconomy.com", "macrotrends.net", "statista.com", "data.imf.org")


def is_reprint(url):
    """Ölkənin öz statistikasını yenidən yayan mənbə. Comtrade yalnız partner=dünya (0) və ya partner yoxdursa:
    güzgü datası (başqa ölkənin hesabatı, partner=bu ölkə) müstəqil ölçmədir."""
    u = str(url or "")
    h = host_of(u).lower()
    if "comtrade" in h:
        m = re.search(r"(?i)[?&]partnerCode=([^&]*)", u)
        return not m or m.group(1) in ("", "0")
    return any(h == x or h.endswith("." + x) for x in REPRINT_HOSTS)


def field_digit_ok(d, text, f):
    """Sahədəki rəqəm iddia deyil: maddə/kod nömrəsidir ("m. 98", "HS 0901") və ya tapıntının öz sitatında var ("1 iş günü")."""
    t = str(text or "")
    for m in re.finditer(r"(?<![\d.,])" + re.escape(d) + r"(?![\d])", t):
        if CODE_BEFORE.search(t[:m.start()]):
            return True
    src = " ".join(str(f.get(k) or "") for k in ("quote", "context"))
    return bool(re.search(r"(?<![\d.,])" + re.escape(d) + r"(?![\d]|[.,]\d)", src))


PERIOD_PART = re.compile(r"(?i)^\.?(?:-?(?:ci|cı|cu|cü|inci|ıncı|üncü|uncu|th|st|nd|rd|й|ой))?\s*(?:ay\w*|month\w*|месяц\w*|мес\.?|rüb\w*|quarter\w*|квартал\w*|çeyre[kğ]\w*|yarı\w*|half|полугоди\w*)\b|^M\b")
PERIOD_PRE = re.compile(r"(?i)(?:^|[\s(])(?:Q|H|K|R)$")


def period_part_ok(d, text):
    """Dövr sahəsində ay/rüb/yarımil sayı ("ilin 9 ayı", "Q3", "2-ci rüb", "first 6 months") iddia deyil, dövrün adıdır."""
    t = str(text or "")
    try:
        n = int(d)
    except ValueError:
        return False
    for m in re.finditer(r"(?<![\d.,])" + re.escape(d) + r"(?![\d]|[.,]\d)", t):
        after, before = t[m.end():], t[:m.start()]
        if PERIOD_PRE.search(before) and n <= 4:
            return True
        if PERIOD_PART.match(after) and n <= 12:
            return True
    return False


def key_table(findings, lang="az"):
    """Əsas tapıntılardan cədvəl: göstərici, dəyər+vahid, dövr, mənbə linki (təxmin üçün TƏXMİN işarəsi)."""
    h = KT_HEAD.get(lang, KT_HEAD["en"])
    rows = ["| %s |" % " | ".join(h[:4]), "|---|---|---|---|"]
    cell = lambda x: re.sub(r"\s+", " ", str(x or "")).replace("|", "/").strip()
    for f in findings:
        if not (isinstance(f, dict) and f.get("key")):
            continue
        u = (_str(f.get("unit")) or "").strip()
        val = cell(f.get("value")) + ("" if not u else ("%" if u == "%" else " " + cell(u)))
        if f.get("type") == "estimate":
            val += " (%s)" % KT_EST.get(lang, "ESTIMATE")
        url = _str(f.get("source_url")) or ""
        src = "[%s](%s)" % (host_of(url) or url, url) if url else (h[4] if f.get("type") == "estimate" else "—")
        rows.append("| %s | %s | %s | %s |" % (cell(f.get("indicator")), val, cell(f.get("period")), src))
    return "\n".join(rows)


def render_src(src, findings):
    """{{f:id}} -> tapıntının dəyəri (təxmindirsə sətrə TƏXMİN işarəsi), {{n:mətn}} -> mətn. (mətn, [xətalar])."""
    by_id, errs, out = {}, [], []
    for f in findings:
        if isinstance(f, dict) and f.get("id") not in (None, ""):
            if str(f.get("id")) in by_id:
                errs.append("TAPINTI ID-Sİ TƏKRARLANIR: \"%s\" (token hansı tapıntıya aid olduğunu bilmir; merge_findings.py ilə birləşdir)" % f.get("id"))
            by_id[str(f.get("id"))] = f
    for ln in src.split("\n"):
        est = []
        def sub_f(m):
            f = by_id.get(m.group(1))
            if f is None:
                errs.append("TOKEN TAPINTISI YOXDUR: {{f:%s}} (findings.json-da bu \"id\" yoxdur)" % m.group(1))
                return m.group()
            if f.get("type") == "estimate":
                est.append(1)
            return str(f.get("value", ""))
        lt = LT_TOKEN.search(ln)
        if lt:
            LEADS = _leads_mod()
            if LT_TOKEN.sub("", ln).strip():
                errs.append("{{lead_table}} AYRICA SƏTİRDƏ OLMALIDIR: \"%s\"" % ln.strip()[:80])
            if not isinstance(LEADS_DOC, dict):
                errs.append("{{lead_table}} VAR, AMMA <ad>.leads.json YOXDUR VƏ YA OXUNMADI")
                out.append(ln)
            else:
                out.append(LEADS.lead_table(LEADS_DOC, lt.group(1) or "az"))
            continue
        kt = KT_TOKEN.search(ln)
        if kt:   # müstəqil Fable tənqidi (#2): əsas rəqəmlər cədvəli əl ilə yox, tapıntılardan yaranır
            if KT_TOKEN.sub("", ln).strip():
                errs.append("{{key_table}} AYRICA SƏTİRDƏ OLMALIDIR (sətrin qalan mətni silinərdi): \"%s\"" % ln.strip()[:80])
            for f in findings:
                if isinstance(f, dict) and f.get("key"):
                    for k in ("indicator", "unit", "period"):
                        bad = [d for d in stray_field_digits(f.get(k)) if not field_digit_ok(d, f.get(k), f)
                               and not (k == "period" and period_part_ok(d, f.get(k)))]
                        if bad:
                            errs.append("TAPINTI SAHƏSİNDƏ MƏNBƏSİZ RƏQƏM: %s \"%s\" (%s). Sahədə yalnız söz, il və tarix olsun; "
                                        "rəqəm ayrıca tapıntıdır (maddə/kod nömrəsi və tapıntının öz sitatındakı rəqəm qəbul olunur)" % (k, f.get(k), ", ".join(bad)))
            out.append(key_table(findings, kt.group(1) or "az"))
            continue
        def sub_fu(m):
            v = sub_f(m)
            f = by_id.get(m.group(1))
            u = (_str(f.get("unit")) or "").strip() if f else ""
            if f and [d for d in stray_field_digits(u) if not field_digit_ok(d, u, f)]:
                errs.append("TAPINTI SAHƏSİNDƏ MƏNBƏSİZ RƏQƏM: unit \"%s\" ({{fu:%s}}). Vahiddə yalnız söz olsun" % (u, m.group(1)))
            return v + ("" if not u else ("%" if u == "%" else " " + u))
        ln2 = FU_TOKEN.sub(sub_fu, ln)
        ln2 = F_TOKEN.sub(sub_f, ln2)
        ln2 = N_TOKEN.sub(lambda m: m.group(1), ln2)
        ln2 = Y_TOKEN.sub(lambda m: m.group(1), ln2)
        if est and not any(k in ln2 for k in EST_MARKS):
            ln2 = ln2.rstrip() + " (TƏXMİN)" if not ln2.rstrip().endswith("|") else re.sub(r"\s*\|\s*$", " (TƏXMİN) |", ln2)
        out.append(ln2)
    return "\n".join(out), errs


# {{n:}} içində sitatsız işlənə bilən rəqəmli adlar: standart kodları və bir neçə ümumi ad
N_NAME_OK = re.compile(r"(?i)(?:ISO(?:/IEC)?|IEC|EN|RFC|IEEE|ASTM|DIN|GOST|ГОСТ|NACE|ISIC|HS|ICD|COICOP|IFRS|IAS|PCI DSS|AZS|TS|GB|UN|EC|EU)"
                       r"[\s-]?(?:Rev\.?\s?)?[A-Z]?\d+(?:[.:/-]\d+)*(?:[.:-][A-Z]\d*)?"
                       r"|(?:maddə|madde|article|art\.|bənd|clause|section|statya|статья|ст\.|§)\s?\d+(?:[.\-]\d+)*(?:\s?\(\d+\))?"
                       r"|\d{1,2}-(?:ci|cı|cu|cü|ci)\s+(?:səviyyə|dərəcə|nəsil|mərhələ)\w*|24/7"
                       r"|G7|G8|G20|COVID-19|SARS-CoV-2|[2-6]G|B2B|B2C|C2C|D2C|P2P|Web\s?[23](?:\.0)?|Industry 4\.0|Sənaye 4\.0|Q[1-4]|H[12]")


YEAR_SUFFIX = re.compile(r"(?i)\s*(?:-?(?:c[iıuü]|ci|cı|cu|cü)\b|-?(?:ildə|ilin|ili|il)\b|\s*(?:year|il|г\.|года?|году|yılında|yılı)\b)")
# {{y:}}-dən əvvəl/sonra say mənası verən sözlər (Fable #8: "has {{y:2025}} outlets", "AZN {{y:1999}}", "{{y:2030}} tona")
Y_BAD_BEFORE = re.compile(r"(?i)(?:[$€£₼₽₺]|\b(?:AZN|USD|EUR|GEL|RUB|TRY|manat|lari|has|have|had|reached|reach|totall?(?:ed|s)?|count|number(?: of)?|"
                          r"sayı|çatıb|çatdı|çatır|qiyməti?|price[sd]?|stood at|amounted to|equals?|составил[аио]?|достиг\w*)|[:=])\s*$")
Y_BAD_AFTER = re.compile(r"(?i)[\s-]*(?:(?:dır|dir|dur|dür|tır|tir|tur|tür)\b|tona?\b|tons?\b|branches|outlets|nəfər|filial|ədəd|dollar|manat|lari|euro|bal\b|xal\b|points?\b|баллов|балла?\b|puan)")   # "In 2025 customers..." il ola bilər


# ---------- Sintez xəbərdarlıqları (yalnız quality.md; hesabatı rədd etmir) ----------
# Rəqəmlər tapıntıdan gəlir, amma onların ətrafındakı sözlər ("artıb", "ən böyük", "yarısı", "bu il") yoxlanmırdı.
# Bunlar semantik heuristikalardır: yanlış rədd riski olduğu üçün xəbərdarlıqdır, insan və critic baxır.
SYN_UP = re.compile(r"(?i)\b(?:art(?:ıb|dı|mışdır)|artır(?:ıb|dı|mışdır)|yüksəl(?:ib|di|mişdir)|böyü(?:yüb|dü)|qalx(?:ıb|dı)|qaldır(?:ıb|dı|mışdır)|increased|grew|grown|rose|risen|raised|"
                    r"climbed|went up|saw (?:an? )?(?:rise|increase|jump)|yükseltti|yükseltmiş|artırdı|повысил\w*|up from|up(?= [+]?\d)|выросл?[аио]?|увеличил\w*|вырос|arttı|yükseldi)\b")
SYN_DOWN = re.compile(r"(?i)\b(?:azal(?:ıb|dı|mışdır)|azalt(?:ıb|dı|mışdır)|düş(?:üb|dü)|en(?:ib|di)|endir(?:ib|di|mişdir)|decreased|declined|fell|fallen|dropped|shrank|shrunk|lowered|"
                      r"down from|saw (?:an? )?(?:drop|decline|fall)|düşürdü|indirdi|azalttı|понизил\w*|down(?= [-−]?\d)|снизил\w*|упал[аио]?|сократил\w*|azaldı|düştü|geriledi)\b")
# sürət/temp cümlələri ("artım tempi azalıb", "growth slowed"): istiqamət dəyərin özünə yox, tempə aiddir
SYN_RATE = re.compile(r"(?i)temp|sürət|yavaş|zəiflə|sürətlən|slow|decelerat|accelerat|rate of|growth rate|hızı|hız|замедл|ускор|темп")
# temp istiqaməti: "sürətlənib" vs "yavaşlayıb" — dəyər yox, tempin özü müqayisə olunur
SYN_ACC = re.compile(r"(?i)\b(?:sürətlən\w*|accelerat\w*|picked up|sped up|ускорил\w*|hızlandı\w*)")
SYN_DEC = re.compile(r"(?i)\b(?:yavaşla\w*|zəiflə\w*|slow(?:ed|s|ing|down)\b|decelerat\w*|замедлил\w*|yavaşladı\w*)")
# müqayisə: "A ({{f:a}}) B-dən ({{f:b}}) daha böyükdür" / "A is larger than B"
SYN_MORE = re.compile(r"(?i)\bdaha (?:böyük|çox|yüksək|iri)\w*|\b(?:more|larger|bigger|higher|greater)(?: [^\W\d_]+){0,2} than\b|\bçox(?:dur|dir|du| ?olub| idi)\b|\bexceed(?:s|ed|ing)?\b|\bsurpass(?:es|ed)?\b|\boutnumber(?:s|ed)?\b|\büstələ(?:yir|yib|di)\w*|\b(?:больше|выше|превышает|превысил\w*)\b|\bdaha fazla\b|\baş(?:ıyor|tı)\b")
SYN_LESS = re.compile(r"(?i)\bdaha (?:kiçik|az|aşağı)\w*|\b(?:less|fewer|smaller|lower)(?: [^\W\d_]+){0,2} than\b|\baz(?:dır|dir|dı| ?olub| idi)\b|\bgeri qalır\w*|\b(?:меньше|ниже)\b")
_ABL = re.compile(r"(?i)(?:\w+(?:dan|dən|tan|tən)|\b(?:than|чем)(?:\W+[^\W\d_]+){0,3})\W{0,4}$")
_NOT_FREQ = r"(?<!ildə )(?<!ayda )(?<!həftədə )(?<!hər )(?<!yılda )"   # "ildə iki dəfə" tezlikdir, nisbət deyil
SYN_TIMES = [(re.compile(_NOT_FREQ + r"\b(?:iki dəfə (?:art|azal|çox|az|böyü|yüksəl)\w*|ikiqat|doubled|two-fold|twice (?:as|the|that|their|its)|two times|2 times|вдвое|в два раза|в 2 раза|iki kat|2 kat)(?! (?:a|per|in a) (?:year|month))"), 2.0),
             (re.compile(_NOT_FREQ + r"\b(?:üç dəfə (?:art|azal|çox|az|böyü|yüksəl)\w*|üçqat|tripled|three-fold|three times|3 times|втрое|в три раза|в 3 раза|üç kat|3 kat)(?! (?:a|per|in a) (?:year|month))"), 3.0)]
# 4..10 dəfə: "five times as many", "в десять раз", "beş dəfə çox", "on kat"
for _k, (_en, _az, _ru, _tr) in {4: ("four", "dörd", "четыре", "dört"), 5: ("five", "beş", "пять", "beş"), 6: ("six", "altı", "шесть", "altı"),
                                 7: ("seven", "yeddi", "семь", "yedi"), 8: ("eight", "səkkiz", "восемь", "sekiz"), 9: ("nine", "doqquz", "девять", "dokuz"),
                                 10: ("ten", "on", "десять", "on")}.items():
    SYN_TIMES.append((re.compile(r"(?i)" + _NOT_FREQ + r"\b(?:(?:%s|%d)[- ](?:times|fold)(?! (?:a|per|in a) (?:day|week|year|month))|%s dəfə (?:art|azal|çox|az|böyü|yüksəl|üstə)\w*|в %s раз\b|в %d раз\b|%s kat\w*|%d kat\w*)"
                                 % (_en, _k, _az, _ru, _k, _tr, _k)), float(_k)))
SYN_SUPER = re.compile(r"(?i)(?<!ikinci )(?<!üçüncü )(?<!second )(?<!third )(?<!second-)(?<!third-)(?<!one of the )(?<!biri )(?<!одним из )(?<!одной из )(?<!одна из )(?<!один из )"
                       r"(?:\bən (?:böyük|çox|yüksək|iri)\b(?!\s*(?:\d|\{\{|üç|beş|on\b|özəl|dövlət|xarici|yerli|regional|onlayn))|\b(?:largest|biggest|highest)\b(?!\s*(?:\d|\{\{|three|five|ten|private|state|foreign|local|regional|domestic|online|independent))|"
                       r"\bmarket leader\b|\bpazar lideri\w*|\bлидер(?:ом)? рынка\b|\blideridir\b|\blider (?:şirkət|oyunçu)dur\b|крупнейш\w*|en büyük(?:tür|üdür)?\b(?!\s*\d))")
SYN_SHARE = re.compile(r"(?i)(?<!ilin )(?<!birinci )(?<!ikinci )(?<!first )(?<!second )(?<!первой )(?<!второй )(?<!the )"
                       r"(?:\byarı(?:sı\w*|dan çox)\b|\b(?:üçdə|dörddə) (?:biri|ikisi|üçü)\b|\b(?:half of|two[- ]thirds|one[- ]third of|"
                       r"three[- ]quarters|the majority of|a majority of)\b|\bполовин[аы] (?!года)\w*|\bдве трети\b|\bбольшинств[оа]\b|\bəksəriyyəti\b|\bçoğunluğu\b)")
SYN_RECENT = re.compile(r"(?i)\b(?:bu il|ən son|hazırda|cari il|this year|latest|currently|as of today|в этом году|сейчас|bu yıl|şu anda)\b")


SYN_SCALE = {"min": r"min|thousand|thsd|тыс\w*|bin", "milyon": r"mln|milyon\w*|million\w*|mio|млн|миллион\w*",
             "milyard": r"mlrd|milyard\w*|milyar\w*|billion\w*|bn|млрд|миллиард\w*", "trilyon": r"trln|trilyon\w*|trillion\w*|трлн"}
SYN_CUR = {"manat": r"manat|azn|₼", "dollar": r"dollar\w*|usd|\$|доллар\w*", "avro": r"avro|euro\w*|eur|€|евро",
           "lari": r"lari|gel", "rubl": r"rubl\w*|rub|руб\w*|₽", "lira": r"lira|try|tl|₺", "tenge": r"tenge|kzt|тенге"}


# göstəricinin adında mənbə: "Net profit (Central Bank)" / "(Statistics Agency)" — eyni göstəricidir
SRC_PAREN = re.compile(r"(?i)\s*\((?=[^)]*(?:bank|agency|agentlik|komitə|committee|ministry|nazirlik|statist|службa|служб|агентств|банк|комитет|минист|imf|world bank|fitch|moody|s&p|oecd|eurostat|dsk|survey|sorğu|estimate|təxmin|report|hesabat|data|məlumat|kurumu|bakanlığ))[^)]*\)\s*$")


def _cls(table, t, first):
    """Mətndə (first=True: yalnız əvvəlində) hansı miqyas/valyuta sinfi var."""
    for k, rx in table.items():
        if re.search((r"^\W{0,3}(?:%s)(?!\w)" if first else r"(?<!\w)(?:%s)(?!\w)") % rx, t):
            return k
    return None


def _fnum(f):
    v = str(f.get("value", "")).strip()
    nums = raw_numbers(v)
    if len(nums) != 1 or re.search(r"[^\W\d_]{3,}", v):
        return None
    c = canon(nums[0])
    if len(c) != 1:
        return None
    try:
        x = float(next(iter(c)))
    except ValueError:
        return None
    return -x if re.match(r"\s*[-−–]", v) else x


def _year(p):
    m = re.search(r"(?:19|20)\d{2}", str(p or ""))
    return int(m.group()) if m else None


def _entity_rest(t):
    """"Bravo mağaza sayı" -> "mağaza sayı": eyni göstərici, fərqli müəssisə."""
    w = norm_text(t or "").split()
    return " ".join(w[1:]) if len(w) >= 2 else ""


def _same_but_entity(a, b):
    """"Bravo mağaza sayı" ~ "Araz mağaza sayı", "Market share, Kapitalbank" ~ "Market share, Ipoteka Bank":
    ortaq ön və ya son hissə (≥2 söz) eyni göstəricidir, qalan qısa hissə müəssisənin adıdır."""
    wa, wb = norm_text(a or "").split(), norm_text(b or "").split()
    if len(wa) < 2 or len(wb) < 2 or wa == wb:
        return False
    if len(wa) == len(wb) and sum(x != y for x, y in zip(wa, wb)) == 1:
        return True
    cp = 0
    while cp < min(len(wa), len(wb)) and wa[cp] == wb[cp]:
        cp += 1
    cs = 0
    while cs < min(len(wa), len(wb)) - cp and wa[-1 - cs] == wb[-1 - cs]:
        cs += 1
    ra, rb = len(wa) - cp - cs, len(wb) - cp - cs
    return (cp >= 2 or cs >= 2) and 1 <= ra <= 4 and 1 <= rb <= 4 and (cp == 0 or cs == 0)


def _words(t):
    return {w for w in re.findall(r"[^\W\d_]{4,}", norm_text(t or ""))}


def synthesis_warnings(src, findings):
    by_id = {str(f.get("id")): f for f in findings if isinstance(f, dict) and f.get("id") not in (None, "")}
    warn = []
    text = re.sub(r"\{\{\s*key_table[^}]*\}\}", " ", src)
    for sent in re.split(r"(?<=[.!?])\s+|\n", text):
        toks = [by_id[m.group(1)] for m in re.finditer(r"\{\{\s*fu?\s*:\s*([\w.-]+)\s*\}\}", sent) if m.group(1) in by_id]
        plain = re.sub(r"\{\{[^}]*\}\}", " ", sent)
        short = re.sub(r"\s+", " ", sent).strip()[:140]
        nums = [(f, _fnum(f)) for f in toks if _fnum(f) is not None]
        # 1) istiqamət: iki eyni vahidli dəyər, dövrə görə sıralanır (dövr yoxdursa mətndəki sıra)
        ys = [_year(m.group(1)) for m in re.finditer(r"\{\{\s*y\s*:\s*([^}]*)\}\}", sent)]
        if len(nums) == 1 and (SYN_UP.search(plain) or SYN_DOWN.search(plain) or any(rx.search(plain) for rx, _ in SYN_TIMES)):
            f0 = nums[0][0]
            for y in ys:
                if y and y != _year(f0.get("period")):
                    base = [g for g in findings if isinstance(g, dict) and g is not f0 and _year(g.get("period")) == y and _fnum(g) is not None
                            and norm_text(g.get("indicator")) == norm_text(f0.get("indicator"))
                            and norm_text(g.get("unit") or "") == norm_text(f0.get("unit") or "")
                            and norm_text(g.get("country") or "") == norm_text(f0.get("country") or "")]
                    if base:
                        nums = [(base[0], _fnum(base[0]))] + nums
                        break
        key0 = lambda f: (norm_text(f.get("indicator")), norm_text(f.get("unit") or ""), norm_text(f.get("country") or ""))
        implicit = False
        if len(nums) == 1 and (SYN_UP.search(plain) or SYN_DOWN.search(plain) or SYN_ACC.search(plain) or SYN_DEC.search(plain)) \
                and not any(rx.search(plain) for rx, _ in SYN_TIMES) and not re.search(r"(?i)bəri|since|с \d|начиная", plain):
            f0 = nums[0][0]
            y0 = _year(f0.get("period"))
            prev = [g for g in findings if isinstance(g, dict) and g is not f0 and _fnum(g) is not None and y0 and _year(g.get("period"))
                    and _year(g.get("period")) < y0 and key0(g) == key0(f0) and g.get("type") != "estimate"]
            if prev and all(y in (None, y0) for y in ys):   # "declined to {{f:x}} in {{y:2025}}": əvvəlki dövr ən yaxın ildir
                yp = max(_year(g.get("period")) for g in prev)
                cand = [g for g in prev if _year(g.get("period")) == yp]
                if len({_fnum(g) for g in cand}) == 1:
                    nums = [(cand[0], _fnum(cand[0]))] + nums
                    implicit = True
        pair = [(f, x) for f, x in nums if key0(f) == key0(nums[0][0])] if nums else []
        rate = SYN_RATE.search(plain)
        if len(pair) >= 2:
            a, b = pair[0], pair[-1]
            ya, yb = _year(a[0].get("period")), _year(b[0].get("period"))
            if ya and yb and ya > yb:
                a, b = b, a
            up, down = SYN_UP.search(plain), SYN_DOWN.search(plain)
            if rate:
                up = down = None
            if up and not down and b[1] < a[1]:
                warn.append("\"%s\" deyilir, amma %s → %s azalmadır: \"%s\"" % (up.group(), a[0].get("value"), b[0].get("value"), short))
            if down and not up and b[1] > a[1]:
                warn.append("\"%s\" deyilir, amma %s → %s artımdır: \"%s\"" % (down.group(), a[0].get("value"), b[0].get("value"), short))
            if rate:
                acc, dec = SYN_ACC.search(plain), SYN_DEC.search(plain)
                if acc and not dec and b[1] < a[1]:
                    warn.append("\"%s\" deyilir, amma temp %s → %s yavaşlayıb: \"%s\"" % (acc.group(), a[0].get("value"), b[0].get("value"), short))
                if dec and not acc and b[1] > a[1]:
                    warn.append("\"%s\" deyilir, amma temp %s → %s sürətlənib: \"%s\"" % (dec.group(), a[0].get("value"), b[0].get("value"), short))
            for rx, k in SYN_TIMES:
                m = rx.search(plain)
                if m and not implicit and a[1] and not (0.85 * k <= abs(b[1] / a[1]) <= 1.15 * k) and not (0.85 * k <= abs(a[1] / b[1] if b[1] else 0) <= 1.15 * k):
                    warn.append("\"%s\" deyilir, amma nisbət %.2f-dir (%s / %s): \"%s\"" % (m.group(), abs(b[1] / a[1]), b[0].get("value"), a[0].get("value"), short))
        elif len(nums) == 1:
            f, x = nums[0]
            q = _str(f.get("quote")) or ""
            pu, pd, qu, qd = SYN_UP.search(plain), SYN_DOWN.search(plain), SYN_UP.search(q), SYN_DOWN.search(q)
            if rate or SYN_RATE.search(_str(f.get("indicator")) or ""):
                pu = pd = None
            if pu and not pd and qd and not qu:
                warn.append("mətndə \"%s\", mənbə sitatında \"%s\" ({{f:%s}}): \"%s\"" % (pu.group(), qd.group(), f.get("id"), short))
            elif pd and not pu and qu and not qd:
                warn.append("mətndə \"%s\", mənbə sitatında \"%s\" ({{f:%s}}): \"%s\"" % (pd.group(), qu.group(), f.get("id"), short))
            pa, pz, qa, qz = SYN_ACC.search(plain), SYN_DEC.search(plain), SYN_ACC.search(q), SYN_DEC.search(q)
            if pa and not pz and qz and not qa:
                warn.append("mətndə \"%s\", mənbə sitatında \"%s\" ({{f:%s}}): \"%s\"" % (pa.group(), qz.group(), f.get("id"), short))
            elif pz and not pa and qa and not qz:
                warn.append("mətndə \"%s\", mənbə sitatında \"%s\" ({{f:%s}}): \"%s\"" % (pz.group(), qa.group(), f.get("id"), short))
            tmx = next(((m, k) for rx, k in SYN_TIMES for m in [rx.search(plain)] if m), None)
            if tmx and not ys and not rate and not any(rx.search(q) for rx, _ in SYN_TIMES) and x:
                yf = _year(f.get("period"))
                earlier = [g for g in findings if isinstance(g, dict) and g is not f and _fnum(g) and yf and _year(g.get("period"))
                           and _year(g.get("period")) < yf and key0(g) == key0(f)]
                k = tmx[1]
                if not earlier:
                    warn.append("nisbət iddiası (\"%s\") yoxlana bilmir: {{f:%s}} üçün əvvəlki dövr tapıntısı yoxdur, sitatda da nisbət yoxdur: \"%s\""
                                % (tmx[0].group(), f.get("id"), short))
                elif not any(0.85 * k <= abs(x / _fnum(g)) <= 1.15 * k or 0.85 * k <= abs(_fnum(g) / x) <= 1.15 * k for g in earlier):
                    warn.append("\"%s\" deyilir, amma {{f:%s}} əvvəlki dövrlərlə (%s) belə nisbət vermir: \"%s\""
                                % (tmx[0].group(), f.get("id"), ", ".join("%s=%s" % (g.get("period"), g.get("value")) for g in earlier), short))
            unit = (_str(f.get("unit")) or "").lower()
            ind = (_str(f.get("indicator")) or "").lower()
            if not rate and not (qu or qd) and ("%" in unit or "faiz" in unit or "percent" in unit) and re.search(r"(?i)artım|dəyişmə|growth|change|прирост|рост|artış|değişim", ind):
                if SYN_UP.search(plain) and not SYN_DOWN.search(plain) and x < 0:
                    warn.append("artım deyilir, amma dəyişmə mənfidir (%s): \"%s\"" % (f.get("value"), short))
                if SYN_DOWN.search(plain) and not SYN_UP.search(plain) and x > 0:
                    warn.append("azalma deyilir, amma dəyişmə müsbətdir (%s): \"%s\"" % (f.get("value"), short))
        # 2) üstünlük: eyni vahid və dövrdə, oxşar göstəricidə daha böyük dəyər varmı
        sm = SYN_SUPER.search(plain)
        if sm:   # üstünlük yalnız eyni cümlə hissəsindəki (vergül/nöqtəli vergülə qədər) tokenə aiddir
            pm = SYN_SUPER.search(sent)
            mask = re.sub(r"\{\{[^}]*\}\}", lambda m: "#" * len(m.group()), sent)   # tokendəki ":" ayırıcı deyil
            lo = max(mask.rfind(c, 0, pm.start()) for c in ",;") + 1 if pm else 0
            hi = min([k for k in (mask.find(c, pm.end()) for c in ",;") if k >= 0] or [len(sent)]) if pm else len(sent)
            clause_ids = set(re.findall(r"\{\{\s*fu?\s*:\s*([\w.-]+)\s*\}\}", sent[lo:hi]))
            nums_sm = [(f, x) for f, x in nums if str(f.get("id")) in clause_ids]
            if not nums_sm and len(nums) == 1 and ";" not in mask \
                    and not re.search(r"(?i)\bisə\b|\bwhile\b|\bwhereas\b|\bhowever\b|\bbut\b|\bamma\b|\bа\b|\bно\b|\bise\b|\bancak\b", plain):
                # "SQB, with {{fu:x}}, was the largest": cümlədə tək token və təzad yoxdur
                nums_sm = nums
        if sm and nums and nums_sm:
            nums = nums_sm
            pos = {}
            for m in re.finditer(r"\{\{\s*fu?\s*:\s*([\w.-]+)\s*\}\}", sent):
                pos.setdefault(m.group(1), abs(m.start() - sm.start()))
            # plain-dəki mövqe sent-dəki mövqeyə yaxındır (tokenlər eyni uzunluqda boşluqla əvəz olunmayıb, təxmini kifayətdir)
            f, x = min(nums, key=lambda t: pos.get(str(t[0].get("id")), 10 ** 6))
            # "in the region / among the cities covered": ölkələrarası; əks halda yalnız eyni ölkə ("largest airline in Kazakhstan")
            cross = bool(re.search(r"(?i)\bin the region\b|\bregionda\b|\bbölgede\b|\bв регионе\b|\bamong (?:the )?\w+ covered\b|\bcovered\b|\bсреди рассмотренных\b|\bnəzərdən keçirilən\b|\bincelenen\b", plain))
            rivals = [g for g in findings if isinstance(g, dict) and g is not f and g.get("type") != "estimate"
                      and (cross or norm_text(g.get("country") or "") == norm_text(f.get("country") or ""))
                      and _fnum(g) is not None and _fnum(g) > x
                      and (_str(g.get("unit")) or "").strip().lower() == (_str(f.get("unit")) or "").strip().lower()
                      and _year(g.get("period")) == _year(f.get("period"))
                      and (_entity_rest(g.get("indicator")) == _entity_rest(f.get("indicator")) != ""
                           or _same_but_entity(g.get("indicator"), f.get("indicator")))
                      and norm_text(g.get("indicator")) != norm_text(f.get("indicator"))]
            if rivals:
                g = max(rivals, key=_fnum)
                warn.append("\"%s\" deyilir, amma \"%s\" = %s daha böyükdür: \"%s\"" % (sm.group(), g.get("indicator"), g.get("value"), short))

        # 2b) müqayisə: iki müqayisə oluna bilən tokendən biri "-dan/-dən/than" ilə işarələnib (kiçik tərəf "daha böyük"-də)
        if len(nums) == 2 and len(pair) < 2 and not rate:   # "loans were three times deposits": fərqli göstəricilər, eyni vahid/il
            (f1, x1), (f2, x2) = nums
            tmy = next(((m, k) for rx, k in SYN_TIMES for m in [rx.search(plain)] if m), None)
            if tmy and x1 and x2 and (_str(f1.get("unit")) or "").strip().lower() == (_str(f2.get("unit")) or "").strip().lower() != "" \
                    and _year(f1.get("period")) == _year(f2.get("period")):
                r, k = max(abs(x1 / x2), abs(x2 / x1)), tmy[1]
                if not 0.85 * k <= r <= 1.15 * k:
                    warn.append("\"%s\" deyilir, amma nisbət %.2f-dir (%s / %s): \"%s\"" % (tmy[0].group(), r, f1.get("value"), f2.get("value"), short))
        mo, le = SYN_MORE.search(plain), SYN_LESS.search(plain)
        if len(nums) == 2 and bool(mo) != bool(le) and not rate:
            (f1, x1), (f2, x2) = nums
            same = ((_str(f1.get("unit")) or "").strip().lower() == (_str(f2.get("unit")) or "").strip().lower()
                    and (_str(f1.get("unit")) or "").strip() != ""
                    and _year(f1.get("period")) == _year(f2.get("period")))
            spans = [m for m in re.finditer(r"\{\{\s*fu?\s*:\s*([\w.-]+)\s*\}\}", sent) if m.group(1) in (str(f1.get("id")), str(f2.get("id")))]
            if same and len(spans) == 2:
                prev = [re.sub(r"\{\{[^}]*\}\}", " ", sent[(spans[0].end() if i else max(0, spans[0].start() - 40)):sp.start()]) for i, sp in enumerate(spans)]
                # "Arazdan ({{f:cb}})" — ablativ tokendən əvvəldir; "than {{f:b}}" da həmçinin
                marked = [bool(_ABL.search(p)) for p in prev]
                if re.search(r"(?i)\bvs\.?(?!\w)|\bversus\b|\bagainst\b|\bqarşı\b|\bпротив\b|\bkarşı\b|\bнаряду\b", sent[spans[0].end():spans[1].start()]):
                    marked = [False, True]
                if marked.count(True) == 0 and re.search(r"(?i)\bexceed(?:s|ed|ing)?\b|\bsurpass(?:es|ed)?\b|\büstələ(?:yir|yib|di)\w*|\b(?:больше|выше|превышает|превысил\w*|ниже|меньше)\b|\baş(?:ıyor|tı)\b|\b(?:outnumbers?|outpaces?|trails?|lags? behind)\b", (mo or le).group() + " " + sent[spans[0].end():spans[1].start()]):
                    marked = [False, True]   # "A exceeds B", "доля A выше доли B": ikinci tərəf müqayisə əsasıdır
                if marked.count(True) == 1:
                    ids = [m.group(1) for m in spans]
                    xs = {str(f1.get("id")): (f1, x1), str(f2.get("id")): (f2, x2)}
                    ref = xs[ids[marked.index(True)]]
                    oth = xs[ids[1 - marked.index(True)]]
                    word = (mo or le).group()
                    if mo and oth[1] < ref[1] or le and oth[1] > ref[1]:
                        warn.append("\"%s\" deyilir, amma %s (%s) ilə %s (%s) müqayisəsi əksini göstərir: \"%s\""
                                    % (word, oth[0].get("id"), oth[0].get("value"), ref[0].get("id"), ref[0].get("value"), short))
        fg = re.search(r"(?i)\bfastest[- ]growing\b|\bən sürətli (?:böyüyən|artan)\b|\ben hızlı büyüyen\b|\bбыстрее всего растущ\w*|\bсамый быстрорастущ\w*", plain)
        if fg and not toks:
            warn.append("üstünlük iddiası (\"%s\") heç bir tapıntıya bağlanmayıb: \"%s\"" % (fg.group(), short))
        if sm and not toks and re.search(r"(?i)retailer|company|bank|operator|player|brand|exporter|producer|şirkət|pərakəndəçi|operator|brend|ixracatçı|istehsalçı|şəbəkə|perakendeci|şirket|üretici|ритейлер|компани|банк|оператор|производител", plain):
            warn.append("üstünlük iddiası (\"%s\") heç bir tapıntıya bağlanmayıb: \"%s\"" % (sm.group(), short))
        # 3) pay iddiası (yarısı, üçdə biri) tapıntısız
        sh = SYN_SHARE.search(plain)
        if sh and not toks:
            warn.append("pay iddiası (\"%s\") heç bir tapıntıya bağlanmayıb: \"%s\"" % (sh.group(), short))
        tm = next((m for rx, _ in SYN_TIMES for m in [rx.search(plain)] if m), None)
        if tm and not toks:
            warn.append("nisbət iddiası (\"%s\") heç bir tapıntıya bağlanmayıb: \"%s\"" % (tm.group(), short))
        if len(toks) == 1 and len(ys) == 1 and ys[0] and _year(toks[0].get("period")) and ys[0] != _year(toks[0].get("period")) \
                and not (SYN_UP.search(plain) or SYN_DOWN.search(plain) or re.search(r"(?i)bəri|since|il+[əa] müqayis|müqayis|compared|nisbətən|level|than|ildəki|ilinə|qəbul|adopted|по сравнению|göre|from|qədər|until|by\b|-dək|-dan|-dən|ötən|previous", plain)):
            warn.append("{{y:%d}} yazılıb, amma {{f:%s}} dövrü %s-dir: \"%s\"" % (ys[0], toks[0].get("id"), toks[0].get("period"), short))
        # vahid: tokendən sonra gələn miqyas/valyuta sözü tapıntının vahidi ilə ziddiyyətdə ("{{f:x}} billion", vahid "mln")
        for m in re.finditer(r"\{\{\s*f\s*:\s*([\w.-]+)\s*\}\}", sent):
            f = by_id.get(m.group(1))
            if not f:
                continue
            after = norm_text(re.sub(r"\{\{[^}]*\}\}", " ", sent[m.end():m.end() + 25]))
            unit = norm_text(_str(f.get("unit")) or "")
            for cls in (SYN_SCALE, SYN_CUR):
                a = _cls(cls, after, True) if cls is SYN_SCALE else _cls(cls, " ".join(after.split()[:2]), False)
                u = _cls(cls, unit, False)
                if a and u and a != u:
                    warn.append("{{f:%s}} vahidi \"%s\", mətndə \"%s\" kimi yazılıb: \"%s\"" % (f.get("id"), f.get("unit"), a, short))
        # 4) "bu il / ən son" köhnə dövrlə
        rc = SYN_RECENT.search(plain)
        if rc:
            for f in toks:
                y = _year(f.get("period"))
                if y and y < today().year - 1 and y not in ys:   # il açıq yazılıbsa ("ən son, 2023") oxucu görür
                    warn.append("\"%s\" deyilir, amma {{f:%s}} dövrü %s-dir: \"%s\"" % (rc.group(), f.get("id"), f.get("period"), short))
    # 5) mənbələr arası ziddiyyət: eyni göstərici/dövr/ölkə/vahid, >10% fərq, hesabatda yalnız biri
    used = set(re.findall(r"\{\{\s*fu?\s*:\s*([\w.-]+)\s*\}\}", src))
    groups = {}
    for f in findings:
        if isinstance(f, dict) and f.get("type") != "estimate" and _fnum(f) is not None and f.get("indicator"):
            ind = str(f.get("indicator"))
            ind = SRC_PAREN.sub("", ind) if SRC_PAREN.search(ind) else ind
            k = (norm_text(ind), _year(f.get("period")), norm_text(f.get("country") or ""), norm_text(f.get("unit") or ""))
            groups.setdefault(k, []).append(f)
    for k, fs in groups.items():
        vals = [_fnum(f) for f in fs]
        hi, lo = max(vals), min(vals)
        hosts = {host_of(_str(f.get("source_url")) or "") for f in fs}
        if any(SRC_PAREN.search(str(f.get("indicator"))) for f in fs) and len({norm_text(str(f.get("indicator"))) for f in fs}) > 1 \
                and "" not in hosts and len(hosts) < len(fs):
            continue   # mötərizədəki ad mənbə deyil, eyni mənbədəki müxtəlif müəssisələrdir
        if len(fs) > 1 and hi and abs(hi - lo) / max(abs(hi), abs(lo)) > 0.10:
            shown = [f for f in fs if str(f.get("id")) in used]
            if shown and len(shown) < len(fs) and not any(f.get("discrepancy_note") for f in fs):
                warn.append("ZİDDİYYƏTLİ MƏNBƏLƏR: \"%s\" %s: %s; hesabatda yalnız %s göstərilir, fərq izah edilməyib"
                            % (fs[0].get("indicator"), fs[0].get("period"), "; ".join("%s=%s" % (f.get("id"), f.get("value")) for f in fs),
                               ", ".join(str(f.get("id")) for f in shown)))
    return list(dict.fromkeys(warn))


def check_src(R, src, findings, md):
    """Token rejimi: hesabat mənbədən yaradılıbmı, mənbədə tokensiz rəqəm varmı, {{n:}} içində kəmiyyət varmı."""
    rendered, errs = render_src(src, findings)
    for e in errs:
        R.bad(e)
    if normalize_report(rendered).strip() != md.strip():
        R.bad("HESABAT MƏNBƏDƏN YARADILMAYIB: <ad>.md <ad>.src.md-nin render nəticəsi ilə eyni deyil. "
              "Hesabatı əl ilə dəyişmə; src.md-ni düzəlt və render_report.py-ni işə sal")
    nonq = []
    plain = FU_TOKEN.sub("\x00", F_TOKEN.sub("\x00", src))   # {{f:}} yerinə işarə: {{n:}}/{{y:}}-in qonşusu tokendirsə görünsün
    # {{y:}}: yalnız il/dövr/tarix; arxasında vahid, qabağında say sözü və ya başqa rəqəmə yapışıq ola bilməz
    for m in Y_TOKEN.finditer(plain):
        body = m.group(1).strip()
        before = to_ascii(Y_TOKEN.sub("\x01", N_TOKEN.sub("\x00", plain[max(0, m.start() - 30):m.start()])))
        before = re.split(r"[.!?]\s|\n", before)[-1]   # say sözü əvvəlki cümlədə ola bilər ("Cəmi X edir.\n- {{y:2026}}-cı il")
        after = to_ascii(Y_TOKEN.sub("\x01", N_TOKEN.sub("\x00", plain[m.end():m.end() + 40])))
        why = None
        # "Dövr: {{y:2025}}", "Data as of: {{y:2025}}." (cümlənin sonu): iki nöqtə özü say sözü deyil
        colon_ok = bool(re.search(r"(?i)\b(?:dövr|dovr|dövr \(illər\)|il|ili|illər|tarix|tarixi|period|years?|dates?|as of|сроки|data as of|reference period|dönem|yıl|tarih|"
                                  r"период|год|дата|срок|по состоянию на|vəziyyət|veziyyet|hesabat dövrü|hesabat dovru)\s*[:=]\s*$", before)) \
            and re.match(r"\s*(?:[.;,)]|\x01|$|\n|[\-\u2013\u2014]\s*\x01)", after) is not None
        if not DATE_OK.fullmatch(body):
            why = "İL VƏ YA TARİX DEYİL"
        elif QUANTITY_AFTER.match(after) or _SCALE_RE.match(after):
            why = "ARXASINDA VAHİD (il kimi yazılmış say)"
        elif QUANTITY_BEFORE.search(before[-4:]) or YEAR_COUNT_BEFORE.search(before) or Y_BAD_AFTER.match(after) or \
                (Y_BAD_BEFORE.search(before) and not YEAR_SUFFIX.match(after) and not colon_ok):   # "...dövriyyəsidir: {{y:2025}}-ci ildə" ildir
            why = "QABAĞINDA SAY SÖZÜ VƏ YA VAHİD"
        elif re.search(r"(?:\x00|\d)[\s\-\u2013\u2014]{0,2}$", before) or re.match(r"[\s\-\u2013\u2014]{0,2}(?:\x00|\d)", after):
            why = "BAŞQA RƏQƏMƏ YAPIŞIQ"
        if why:
            R.bad("{{y:}} %s: \"%s\". {{y:}} yalnız il, dövr və tarix üçündür; kəmiyyət {{f:id}} ilə yazılır" % (why, body))
    quotes_norm = " | ".join(norm_text(str(x.get("quote") or "")) for f in findings if isinstance(f, dict)
                             for x in [f] + [c for c in _lst(f.get("corroboration")) if isinstance(c, dict)])
    for m in N_TOKEN.finditer(plain):
        raw = m.group(1)
        body = to_ascii(raw)
        nonq.append(raw)
        before = to_ascii(N_TOKEN.sub("\x00", plain[max(0, m.start() - 30):m.start()]))
        after = to_ascii(N_TOKEN.sub("\x00", plain[m.end():m.end() + 40]))
        why = None
        for k in NUM_RE.finditer(body):
            if QUANTITY_AFTER.match(body, k.end()) or _SCALE_RE.match(body, k.end()) or QUANTITY_BEFORE.search(body[:k.start()]):
                why = "İÇİNDƏ KƏMİYYƏT"
        # müstəqil tənqid (Fable, token dövrəsi): vahid tokendən kənarda ola bilər ("{{n:62}} faiz", "${{n:300}}")
        if why is None and re.search(r"\d$", body) and (QUANTITY_AFTER.match(after) or _SCALE_RE.match(after)):
            why = "ARXASINDA VAHİD"
        if why is None and re.match(r"\d", body) and QUANTITY_BEFORE.search(before[-4:]):
            why = "QABAĞINDA VAHİD"
        if why is None and ((re.match(r"\d", body) and re.search(r"(?:\x00[\s\-\u2013\u2014]{0,2}|\d[\-\u2013\u2014]?)$", before))
                            or (re.search(r"\d$", body) and re.match(r"(?:[\s\-\u2013\u2014]{0,2}\x00|[\-\u2013\u2014]?\d)", after))):
            why = "BAŞQA RƏQƏMƏ YAPIŞIQ"
        if why is None and re.fullmatch(r"[\d\s.,:/\u2013-]+", body) and not re.fullmatch(
                r"\d{1,2}[./]\d{1,2}[./](?:19|20)\d{2}|(?:19|20)\d{2}\s*[/\u2013-]\s*(?:19|20)?\d{2}|\d{1,2}:\d{2}|24/7", body.strip()):
            why = "YALNIZ RƏQƏMDİR (sözsüz rəqəm kəmiyyət kimi oxunur)"
        # Fable (#1): söz siyahısı ilə kəmiyyəti ayırmaq bitməyən yarışdır ("{{n:62 outlets}}", "{{n:NPS 62}}").
        # Rəqəmli ad ya tanınmış standart/ad formasıdır, ya da hansısa tapıntının (yoxlanmış) sitatında hərfi keçir.
        if why is None and re.search(r"\d", body) and not N_NAME_OK.fullmatch(body.strip()) and norm_text(raw) not in quotes_norm:
            why = "MƏNBƏSİZ RƏQƏMLİ AD (tanınmış standart deyil və heç bir tapıntının sitatında yoxdur)"
        if why:
            R.bad("{{n:}} %s: \"%s\". Kəmiyyət yalnız {{f:id}} ilə (mənbəli tapıntı) yazılır" % (why, raw))
    # müstəqil tənqid (Fable, token dövrəsi): mənbəli dəyər başqa vahidlə ("12,5 milyon alıcı" faiz tapıntısından)
    by_id = {str(f.get("id")): f for f in findings if isinstance(f, dict) and f.get("id") not in (None, "")}
    PCT_AFTER = re.compile(r"(?i)\s*(?:%|faiz|percent|per cent|процент|yüzde|p\.?p\b|bənd)")
    for m in F_TOKEN.finditer(src):
        f = by_id.get(m.group(1))
        if not f:
            continue
        unit = (_str(f.get("unit")) or "").lower()
        is_pct = "%" in unit or bool(re.search(r"(?i)(?<!\w)(?:percent\w*|per cent|faiz\w*|процент\w*|yüzde\w*|p\.\s?p\.?|pp|bənd\w*)(?!\w)", unit)) or str(f.get("value", "")).strip().endswith("%")
        after = to_ascii(F_TOKEN.sub(" ", N_TOKEN.sub(" ", src[m.end():m.end() + 30])))
        if is_pct and _SCALE_RE.match(after):
            R.bad("VAHİD UYĞUN DEYİL: {{f:%s}} faiz tapıntısıdır, hesabatda miqyas sözü ilə yazılıb" % m.group(1))
        elif unit and not is_pct and PCT_AFTER.match(after):
            R.bad("VAHİD UYĞUN DEYİL: {{f:%s}} vahidi \"%s\", hesabatda faiz kimi yazılıb" % (m.group(1), unit))
    t = normalize_report(src)
    t = drop_comments(t)
    t = KT_TOKEN.sub(" ", FU_TOKEN.sub(" ", F_TOKEN.sub(" ", t)))
    t = N_TOKEN.sub(lambda m: re.sub(r"\d", " ", m.group(1)), t)
    t = Y_TOKEN.sub(" ", t)
    if isinstance(LEADS_DOC, dict):   # lead hesabatı: meyar id-ləri (c1) və şirkət adları ("42 Coffee Roasters") leads.json-da yoxlanır
        for nm in sorted({str(x.get("name") or "") for k in ("leads", "excluded") for x in LEADS_DOC.get(k) or [] if isinstance(x, dict)}
                         | {str(c.get("id") or "") for c in LEADS_DOC.get("criteria") or [] if isinstance(c, dict)}, key=len, reverse=True):
            if re.search(r"\d", nm) and len(nm) >= 2:
                t = re.sub(r"(?<![\w])%s(?![\w])" % re.escape(nm), lambda m: re.sub(r"\d", " ", m.group()), t)
    t = re.sub(r"\]\((?:[^()\s]*(?:\([^()\s]*\)[^()\s]*)*)\)", "]", t)   # link ünvanları
    t = re.sub(r"https?://\S+|\bwww\.\S+", " ", t)
    t = re.sub(r"\b(?:19|20)\d{2}-\d{2}-\d{2}\b", " ", t)                     # ISO tarix
    t = re.sub(r"(?m)^\[\^?\d{1,3}\]:|\[\^?\d{1,3}\](?!\()", " ", t)                  # [1] istinadları
    t = re.sub(r"[\u00b2\u00b3\u00b9\u2070-\u209f]", " ", t)                                  # m², CO₂
    t = re.sub(r"\b(?:B2[BCG]|C2C|D2C|P2P|G7|G8|G20|[2-6]G|COVID-19|Web ?3|CO2|H2O|PM2\.5)\b", " ", t)   # ümumi adlar: kəmiyyət deyil (real sessiya: "B2B")
    t = re.sub(r"(?m)^(#+[ \t]*)\d{1,2}(?:\.\d{1,2})+\.?(?=\s)|^(#+[ \t]*)\d{1,2}[.)](?=\s)", r"\1\2 ", t)  # başlıq nömrəsi: "1." və ya "2.1"
    lines, prev = [], 0
    for ln in t.split("\n"):   # siyahı nömrəsi yalnız ardıcıldırsa (1, sonra n+1): "62) regionlarda" kəmiyyətdir
        mm = re.match(r"(\s*)(\d{1,2})([.)])(?=\s)", ln)
        if mm and int(mm.group(2)) in (1, prev + 1):
            prev = int(mm.group(2))
            ln = mm.group(1) + " " + ln[mm.end():]
        elif ln.strip() and not mm:
            prev = prev if re.match(r"\s{2,}\S|\s*[-*+]\s", ln) else 0
        lines.append(ln)
    t = "\n".join(lines)
    t = re.sub(r"(?m)^\s*\|?[\s:|-]+\|?\s*$", " ", t)                         # cədvəl ayırıcısı
    ta = to_ascii(t)
    bad = []
    # müstəqil Fable tənqidi (#3): il heuristikaları özü regex yarışı idi ("the 2025 rush" yanlış rədd, "2000-dən çox" keçid);
    # indi tokensiz heç bir rəqəm qalmır: il/tarix {{y:}}, ad/versiya {{n:}}, kəmiyyət {{f:}}
    for m in re.finditer(r"\d+(?:[.,]\d+|[\u00a0 ]\d{3}(?!\d))*", ta):
        bad.append(m.group().strip())
    # yazı ilə rəqəm + faiz/miqyas/valyuta: "altmış iki faiz", "sixty-two percent", "on beş milyon manat"
    quotes = " ".join((_str(f.get("quote")) or "").lower() for f in findings if isinstance(f, dict))
    for m in SPELLED_Q.finditer(t):
        g = m.group().strip()
        if re.fullmatch(r"(?i)(?:bir|one|один)\s+\w+", g) and not _SCALE_RE.match(" " + g.split()[-1]):
            continue   # "bir manat = ... lari": məzənnə vahidi
        if re.fullmatch(r"(?i)on\s+\w+", g) and not _SCALE_RE.match(" " + g.split()[-1]):   # "on million" heç vaxt istisna deyil
            sent = max(t.rfind(c, 0, m.start()) for c in ".!?\n") + 1   # yalnız eyni cümlə
            pre, win = t[max(sent, m.start() - 25):m.start()], t[max(sent, m.start() - 60):m.end()]
            en_verb = re.search(r"(?i)\b(?:depend\w*|rel(?:y|ies|ied|iant)|based|focus\w*|pegged|bet\w*|spen[dt]\w*|impact|effects?|"
                                r"exposure|levied|tax\w*|pressure|weigh\w*|lean\w*|[a-z]+(?:ing|ed|ence|ance))\s*$", pre)
            en_text = not re.search(r"[əğıöüşçƏĞİÖÜŞÇ]", win) and len(re.findall(
                r"(?i)\b(?:the|and|of|is|are|to|with|from|than|its|on|in|depends?)\b", t[max(sent, m.start() - 60):m.start()])) >= 2
            if en_verb or en_text:
                continue   # "depends on euro": ingilis sözönü, rəqəm deyil
        if g.lower() in quotes:
            continue   # mənbənin öz sözləri ("eight to nine million tenge")
        R.bad("YAZI İLƏ RƏQƏM src.md-də: \"%s\". Kəmiyyəti sözlə təkrarlama; yalnız {{f:id}} işlət" % g)
    for r in sorted(set(bad))[:30]:
        R.bad("TOKENSİZ RƏQƏM src.md-də: %s. Kəmiyyəti {{f:id}} və ya {{fu:id}}, ili/tarixi {{y:...}}, ad/versiya/maddəni {{n:...}} ilə yaz" % r)
    return nonq


def report_hash(report_path):
    """Hesabat və yanındakı faylların məzmun hash-ı. Hook vaxt damğasına yox, buna baxır
    (müstəqil tənqiddə: Bash ilə hesabat yazıb quality.md-ni "touch" etmək yoxlamadan yayınırdı)."""
    import hashlib
    rp = Path(report_path)
    h = hashlib.sha256()
    for f in [rp] + [rp.with_name(rp.name[:-len(rp.suffix)] + s) for s in SIDECARS]:
        try:
            b = f.read_bytes()
            h.update(b"%s:%d:" % (f.name.encode(), len(b)) + b)   # ad və uzunluq: baytları fayllar arasında sürüşdürmək hash-ı saxlamasın
        except OSError:
            h.update(b"%s:-:" % f.name.encode())
    for s in OPTIONAL_SIDECARS:   # yalnız varsa: köhnə hesabatların hash-ı dəyişməsin
        f = rp.with_name(rp.name[:-len(rp.suffix)] + s)
        if f.exists():
            b = f.read_bytes()
            h.update(b"%s:%d:" % (f.name.encode(), len(b)) + b)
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
    methods = [m for m in _lst(ms.get("methods")) if isinstance(m, dict)]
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
    if len(methods) >= 2 and len({norm_num(str(m.get("value", ""))) for m in methods}) < 2:
        R.bad("BAZAR HƏCMİ ÜSULLARI EYNİ TAPINTIYA SÖYKƏNİR: iki üsulun dəyəri eynidir; hər üsul ayrıca hesablanmış ayrı tapıntı olmalıdır")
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
    if not [c for c in _lst(b.get("criteria")) if str(c).strip()]:
        R.bad("QƏRAR MEYARLARI YOXDUR: brief.json-da \"criteria\" siyahısı")
    unk = [u for u in _lst(b.get("critical_unknowns")) if isinstance(u, dict) and str(u.get("question", "")).strip()]
    if not unk:
        R.bad("KRİTİK MƏCHULLAR YOXDUR: brief.json-da \"critical_unknowns\": qərarı dəyişə biləcək ən azı bir sual")
    for u in unk:
        sec = _str(u.get("section"))
        st_ = (items.get(sec) or {}).get("status") if isinstance(items, dict) and isinstance(items.get(sec), dict) else None
        resolved = st_ == "found" or len(re.findall(r"[^\W\d_]{2,}", str(u.get("answer", "")))) >= 2   # "?" cavab deyil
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
    md = normalize_report(report_path.read_text(encoding="utf-8"))
    if not findings_path.exists():
        print("✘ TAPINTI FAYLI YOXDUR: %s\nƏvvəlcə findings.json, sonra hesabatı yaz." % findings_path, file=out)
        return 1
    try:
        findings = json.loads(findings_path.read_text(encoding="utf-8"))
        assert isinstance(findings, list)
    except Exception as e:
        print("✘ findings.json oxunmadı: %s" % e, file=out)
        return 1

    global SNAP_DIR
    SNAP_DIR = snap_dir_for(report_path)
    SNAP_USED.clear()
    R = Run(delay)
    src_path = Path(str(stem) + ".src.md")
    token_mode = src_path.exists()
    global LEADS_DOC
    leads_path = Path(str(stem) + ".leads.json")
    LEADS_DOC, leads_err = None, None
    if leads_path.exists():
        try:
            LEADS_DOC = json.loads(leads_path.read_text(encoding="utf-8"))
        except Exception as e:
            leads_err = str(e)
    # müstəqil tənqid (#4): iki yol (token və köhnə mətn skanı) agentə tokensiz yazmağa imkan verirdi; token rejimi məcburidir.
    # VERIFY_LEGACY_MD=1 yalnız köhnə mətn yoxlamalarının regressiya sınaqları üçündür: belə nəticə "ok" sayılmır (marker "test").
    legacy = not token_mode and os.environ.get("VERIFY_LEGACY_MD") == "1"
    if not token_mode and not legacy:
        R.bad("HESABAT MƏNBƏSİ YOXDUR: %s tapılmadı. Hesabatı token rejimində yaz (report-template): rəqəmlər {{f:id}}, "
              "illər {{y:...}}, sonra render_report.py ilə <ad>.md-ni yarat" % src_path.name)
    for f in findings:
        dt = f.get("discrepancy_type") if isinstance(f, dict) else None
        if dt is not None and str(dt) not in DISC_TYPES:
            R.bad("discrepancy_type TANINMIR: \"%s\" (%s). Mümkün dəyərlər: %s" % (dt, f.get("id") or f.get("indicator"), ", ".join(DISC_TYPES)))
    ids_seen, dup_ids = set(), set()
    for f in findings:
        i = str(f.get("id")) if isinstance(f, dict) and f.get("id") not in (None, "") else None
        if i is not None:
            (dup_ids if i in ids_seen else ids_seen).add(i)
    for i in sorted(dup_ids):   # {{f:id}} və fact-checker hökmü hansı tapıntıya aid olduğu bilinmir (birləşdirmə səssizcə birini seçirdi)
        R.bad("TAPINTI ID-Sİ TƏKRARLANIR: \"%s\". Hər tapıntının id-si unikal olmalıdır; tapıntıları merge_findings.py ilə "
              "birləşdir (təkrarlanan id-ləri dəyişir) və tokenləri yoxla" % i)
    scan = strip_for_scan(md)
    allowed, period_years, raw_vals = set(), set(), []
    st = {"reprint": [], "key_single": [], "assumptions": [], "ambiguous": [], "facts": 0, "verified": 0, "estimates": 0, "tiers": {}, "manual_tier": [], "key": 0,
          "key_primary": 0, "key_corroborated": 0, "stale": [], "discrepancies": []}

    # Tip normallaşdırması: mətn sahələri mətn olmalıdır (siyahı və ya rəqəm skripti çökdürürdü)
    type_errors = []
    for i, f in enumerate(findings, 1):
        if not isinstance(f, dict):
            continue
        for src in [f] + [c for c in (f.get("corroboration") if isinstance(f.get("corroboration"), list) else []) if isinstance(c, dict)]:
            for k in ("source_url", "quote", "value", "indicator", "period", "source_page", "tier_reason"):
                v = src.get(k)
                if v is not None and not isinstance(v, str):
                    if isinstance(v, (int, float)) and not isinstance(v, bool) and k in ("value", "period"):
                        src[k] = str(v)
                    else:
                        type_errors.append("#%d %s: %s" % (i, k, type(v).__name__))
                        src[k] = ""
    for f in findings:
        if isinstance(f, dict):
            for src in [f] + [c for c in (f.get("corroboration") if isinstance(f.get("corroboration"), list) else []) if isinstance(c, dict)]:
                if src.get("source_page") and src.get("source_url"):
                    R.landing[src["source_url"]] = src["source_page"]
    for te in type_errors:
        R.bad("SAHƏNİN TİPİ YANLIŞDIR (mətn olmalıdır): %s" % te)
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
        if f.get("type") == "estimate" and len(raw_numbers(re.sub(r"^[\s≈~∼]+", "", str(f.get("value", ""))))) != 1:
            R.bad("TƏXMİN DƏYƏRİ TƏK RƏQƏM OLMALIDIR: %s = %s (hər hesablanmış rəqəm ayrıca tapıntıdır)" % (name, f.get("value")))
            continue
        allowed.add(val)
        allowed.update(numbers_in(str(f.get("value", ""))))   # "5–7", "12,5%", "57,4 milyard", "8.4 LTS"
        period_years.update(re.findall(r"(?:19|20)\d{2}", str(f.get("period", ""))))   # dövrdən illər: yalnız il kimi işlənəndə
        raw_vals.append(str(f.get("value", "")))

        if f.get("type") == "estimate":
            st["estimates"] += 1
            check_estimate(R, name, f, md if not token_mode else "TƏXMİN", findings, st)   # token rejimində işarəni render qoyur
            lst = lambda v: v if isinstance(v, list) else ([] if v in (None, "") else [v])
            _, lits_used, _ = safe_calc(f.get("calc", "")) if f.get("calc") else (None, [], None)
            used_assum = [str(x) for x in lst(f.get("assumptions"))
                          if any(any(_scaled_eq(L, float(c)) for c in canon(r) if re.fullmatch(r"-?\d+(?:\.\d+)?", c))
                                 for r in raw_numbers(str(x)) for L in (lits_used or []))]
            # inputs ağ siyahıya düşmür: mənbəli girişlər onsuz da fakt dəyəridir, qalanları mənbəsizdir (müstəqil tənqid z54/z55)
            for part in used_assum:
                allowed.update(numbers_in(part))
            continue

        st["facts"] += 1
        if not value_in(val, scan):
            R.lines.append("  · qeyd: bu dəyər hesabat mətnində istifadə olunmayıb")
        n0 = len(R.problems)
        src_ok = R.check_source(name, f.get("value"), f.get("source_url", ""), f.get("quote", ""))
        if src_ok:
            R.check_period(name, f)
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
        in_force = re.search(r"qüvvədə|in force|действу|yürürlükte|en vigor|in kraft", per, re.I)   # qüvvədəki qanunun qəbul tarixi köhnə data deyil
        if years and max(years) < today().year - STALE_YEARS and in_force:
            st["stale"].append("%s (%s): qüvvədə olan sənəd, qəbul tarixi köhnədir" % (name, f.get("period")))
        elif years and max(years) < today().year - STALE_YEARS:
            if not str(f.get("stale_note", "")).strip():
                R.bad("KÖHNƏ DATA İŞARƏLƏNMƏYİB: %s, dövr %s. Daha yenisini axtar; yoxdursa stale_note yaz "
                      "(harada axtardın və niyə yenisi yoxdur)" % (name, f.get("period")))
            else:
                st["stale"].append("%s (%s): %s" % (name, f.get("period"), f.get("stale_note")))

        # çarpaz təsdiq
        good_corr, corr_tiers, reprint_n, reprint_tiers = 0, [], 0, []
        base = registrable(origin_host(f.get("source_url", "")))
        corr = f.get("corroboration") or []
        if not isinstance(corr, list):
            R.bad("TƏSDİQ SİYAHI DEYİL: %s (corroboration [{...}] olmalıdır)" % name)
            corr = []
        for j, c in enumerate(corr, 1):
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
            m_page = R.page(f.get("source_url", "")) if f.get("source_url") else (0, "", "", "")
            if (c_page[0] == 200 and len(str(f.get("quote", ""))) >= 10 and quote_in_text(f.get("quote", ""), c_page[1])) or \
                    (m_page[0] == 200 and len(str(c.get("quote", ""))) >= 8 and quote_in_text(c.get("quote", ""), m_page[1])):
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
            txt = lambda v: re.sub(r"\W+", " ", str(word_number(v) or "")).strip().casefold()
            if not re.search(r"\d", txt(f.get("value"))) and not re.search(r"\d", txt(c.get("value"))) and txt(f.get("value")):
                # mətn faktı ("Axis Towers", "Sarda Group"): ədəd yoxdur, dəyərlər eyni olmalıdır
                if txt(f.get("value")) != txt(c.get("value")):
                    R.bad("TƏSDİQ DƏYƏRİ FƏRQLİDİR: %s (%s və %s)" % (lab, f.get("value"), c.get("value")))
                    continue
                good_corr += 1
                corr_tiers.append(c_tier)
                continue
            if not isinstance(a, (int, float)) or not isinstance(b, (int, float)):
                R.bad("MÜQAYİSƏ MÜMKÜN DEYİL: %s, hər iki mənbədə value_num (eyni vahiddə ədəd) lazımdır" % lab)
                continue
            if sig_digits(b) != sig_digits(word_number(c.get("value"))):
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
            if is_reprint(c.get("source_url", "")):
                # ölkənin öz rəqəmini təkrar dərc edən baza (Comtrade reporter=ölkə, partner=dünya; WB/IMF/agregatorlar):
                # transkripsiyanı təsdiqləyir, müstəqil ölçmə deyil. Rədd yox, yalnız sayılmır və quality.md-də göstərilir.
                st["reprint"].append("%s: %s (%s)" % (name, host_of(c.get("source_url", "")), c.get("value")))
                reprint_n += 1
                reprint_tiers.append(c_tier)
                continue
            good_corr += 1
            corr_tiers.append(c_tier)
        if isinstance(f.get("value_num"), (int, float)) and sig_digits(f["value_num"]) != sig_digits(word_number(f.get("value"))):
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
            elif tier and (good_corr or reprint_n) and (tier <= 4 or min(corr_tiers + reprint_tiers) <= 3):
                if good_corr:   # təkrar nəşr qəbul üçün kifayətdir (əvvəlki kimi), amma "müstəqil təsdiq" sayılmır
                    st["key_corroborated"] += 1
            elif tier and tier >= 5 and (good_corr or reprint_n):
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

    st["fc_ok"], st["fc_total"] = check_factcheck(R, stem, findings)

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
    allowed_canon = {c for a in allowed for c in canon(a)} | {c for v in raw_vals for r in raw_numbers(v) if len(canon(r)) == 1 for c in canon(r)}   # "4,812.6" -> "4 812,6"
    stray = set()
    scan_a = to_ascii(scan)
    for m in NUM_RE.finditer(scan_a):
        r = m.group()
        n = norm_num(r)
        # tək rəqəm və il yalnız kəmiyyət kimi işlənməyəndə mənbəsiz qala bilər: "9%", "2040 million USD" kəmiyyətdir
        quantity = QUANTITY_AFTER.match(scan_a, m.end()) is not None or \
            QUANTITY_BEFORE.search(scan_a[max(0, m.start() - 4):m.start()]) is not None
        if quantity and re.fullmatch(r"(?:19|20)\d{2}", n):
            after = scan_a[m.end():m.end() + 25]
            before = scan_a[max(0, m.start() - 12):m.start()]
            strong = re.match(r"(?i)[ \u00a0]*(?:%|(?:faiz|percent|процент|yüzde|trilyon|trillion|milyard|billion|mlrd|bn|milyon|million|mln|"
                              r"usd|eur|azn|manat|dollar)(?![a-zəöüğışçа-я])|\$|€|₼)", after)
            if not strong and (re.match(r"[ \u00a0]*[A-ZƏÖÜĞİŞÇА-Я]", after) or
                               re.search(r"(?i)\b(?:in|since|until|by|from|to|of|il|ildən|ilədək|в|с|до|yılında|year)\s*$", before)):
                quantity = False   # "In 2019 companies", "2018 Bank of England": il, kəmiyyət deyil
        if n in allowed or ((trivial(n) or n in period_years) and not quantity) or splits_into(r, allowed) \
                or (len(canon(r)) == 1 and canon(r) <= allowed_canon):
            continue
        stray.add(n)
    stray = sorted(stray) if not token_mode else []   # token rejimində mətn skanı əvəzinə check_src
    nonq = []
    if token_mode:
        R.lines.append("[token rejimi: %s]" % src_path.name)
        nonq = check_src(R, src_path.read_text(encoding="utf-8"), findings, md)
        try:
            st["synthesis"] = synthesis_warnings(src_path.read_text(encoding="utf-8"), [f for f in findings if isinstance(f, dict)])
        except Exception as e:   # xəbərdarlıq yoxlaması heç vaxt yoxlamanı sındırmamalıdır
            st["synthesis"] = ["sintez yoxlaması işləmədi: %s" % e]
        for w in st["synthesis"]:
            R.lines.append("⚠ SİNTEZ (rədd deyil, yoxla): " + w)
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
    quote_kind = {}
    for f in findings:
        if isinstance(f, dict) and f.get("type") != "estimate" and f.get("quote"):
            qa_ = to_ascii(f["quote"])
            for m in NUM_RE.finditer(qa_):
                quote_kind.setdefault(norm_num(m.group()), set()).add(unit_kind(qa_, m.end()))
    for m in NUM_RE.finditer(scan_a):
        n = norm_num(m.group())
        sc = scale_at(scan_a, m.end())
        if sc and n in quote_scale and sc not in quote_scale[n]:
            R.bad("MİQYAS UYĞUN DEYİL: hesabatda %s %s, mənbə sitatında %s" % (m.group(), sc, "/".join(sorted(quote_scale[n]))))
        elif n in quote_scale and not sc and unit_kind(scan_a, m.end()) == "valyuta":
            R.bad("MİQYAS DÜŞÜB: hesabatda %s (miqyassız), mənbə sitatında %s" % (m.group(), "/".join(sorted(quote_scale[n]))))
        k = unit_kind(scan_a, m.end())
        if k in ("faiz", "valyuta") and n in quote_kind and quote_kind[n] - {None} and k not in quote_kind[n]:
            R.bad("VAHİD UYĞUN DEYİL: hesabatda %s %s, mənbə sitatında %s" % (m.group(), k, "/".join(sorted(x for x in quote_kind[n] if x))))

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
        types = cv.get("type", "other")
        if types in ([], "", None, {}):
            R.bad("ARAŞDIRMA NÖVÜ YOXDUR: coverage.json-da \"type\" boşdur (market, company, ... və ya other)")
            types = "other"
        types = [types] if isinstance(types, str) else (list(types) if isinstance(types, list) else [str(types)])
        types = [t if isinstance(t, str) else json.dumps(t, ensure_ascii=False) for t in types]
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
            s = _str(v.get("status"))
            if s not in STATUSES:
                R.bad("ƏHATƏ STATUSU YANLIŞDIR: %s (found / partial / not_found olmalıdır)" % k)
                continue
            cov[s] += 1
            if s != "found":
                searched = [x for x in _lst(v.get("searched")) if str(x).strip()]
                if len(searched) < 2:
                    R.bad("AXTARIŞ YERİ GÖSTƏRİLMƏYİB: %s tapılmayıb və ya natamamdır; ən azı 2 axtarış yeri yaz (searched)" % k)
                else:
                    cov["gaps"].append("%s (%s): axtarılıb: %s" % (k, s, "; ".join(map(str, searched))))
        if items and not any("ƏHATƏ" in p or "AXTARIŞ" in p for p in R.problems):
            R.ok("əhatə siyahısı tamdır: %d tapıldı, %d qismən, %d tapılmadı" % (cov["found"], cov["partial"], cov["not_found"]))
        check_sizing(R, types, items, findings)
        check_brief(R, stem, types, items, cov)
        if "leads" in types and not leads_path.exists():
            R.bad("LEAD FAYLI YOXDUR: %s. Tərəfdaş/lead araşdırmasında şirkətlər, sübutlar və e-poçtlar leads.json-da olmalıdır"
                  % leads_path.name)
    lead_st = None
    if leads_err:
        R.bad("leads.json oxunmadı: %s" % leads_err)
    elif LEADS_DOC is not None:
        LEADS = _leads_mod()
        lead_st = LEADS.check_leads(R, sys.modules[__name__], LEADS_DOC, Path(str(stem) + ".leads.csv"))
        if not any(str(p).startswith(("LEAD", "SÜBUT", "E-POÇT", "MƏCBURİ", "ŞƏXSƏ")) for p in R.problems):
            R.ok("lead siyahısı: %d şirkət, %d-də e-poçt (%d ünvan), hamısı mənbədə hərfi tapıldı"
                 % (lead_st["leads"], lead_st["with_email"], lead_st["emails"]))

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
        hyps = cr.get("hypotheses")
        crit["hypotheses"] = []
        if hyps is not None:   # istəyə bağlı; verilibsə ehtimallar tam olmalıdır (cəmi 100)
            hs = [h for h in hyps if isinstance(h, dict)] if isinstance(hyps, list) else []
            try:
                ps = [float(str(h.get("probability")).replace(",", ".").rstrip("%")) for h in hs]
                tot = sum(ps) if all(0 <= p <= 100 for p in ps) else None   # nan, mənfi, >100: etibarsız
            except (TypeError, ValueError):
                tot = None
            if len(hs) < 3 or tot is None or abs(tot - 100) > 1:
                R.bad("RƏQABƏTLİ İZAHLAR NATAMAM: \"hypotheses\"-də ən azı 3 izah və cəmi 100 olan \"probability\" lazımdır "
                      "(%d izah, cəm %s)" % (len(hs), "oxunmadı" if tot is None else "%g" % tot))
            crit["hypotheses"] = ["%s%% %s" % (h.get("probability"), _str(h.get("text")) or "") for h in hs]
        objs = [o for o in (cr.get("objections") if isinstance(cr.get("objections"), list) else []) if isinstance(o, dict)]
        if len(objs) < MIN_OBJECTIONS:
            R.bad("TƏNQİD NATAMAM: ən azı %d etiraz lazımdır, %d var" % (MIN_OBJECTIONS, len(objs)))
        for k, o in enumerate(objs, 1):
            text = str(o.get("text", "")).strip()
            lab = "etiraz %d (%s)" % (k, text[:60])
            if len(text) < MIN_NOTE:
                R.bad("ETİRAZ BOŞDUR: etiraz %d" % k)
                continue
            if _str(o.get("severity")) not in SEVERITIES:
                R.bad("ETİRAZIN CİDDİLİYİ YANLIŞDIR: %s (high / medium / low olmalıdır)" % lab)
                continue
            if _str(o.get("response")) not in RESPONSES:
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
        weak = [a for a in (cr.get("assumptions") if isinstance(cr.get("assumptions"), list) else []) if isinstance(a, dict) and a.get("weakest") and str(a.get("text", "")).strip()]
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
            body = drop_comments(body)   # şərhdəki mətn oxucuya görünmür
            cj = " ".join([str(cr.get("counter_case", ""))] + [str(o.get("text", "")) for o in objs] +
                          [str(a.get("text", "")) for a in (cr.get("assumptions") if isinstance(cr.get("assumptions"), list) else [])
                           if isinstance(a, dict)])
            stems = lambda t: {w[:5] for w in re.findall(r"[^\W\d_]{5,}", norm_text(t))}
            overlap = len(stems(body) & stems(cj))
            need = max(3, min(8, len(stems(cj)) // 4))   # tənqidin məzmunundan kifayət qədər (3 sözlə doldurma keçməsin)
            if len(re.findall(r"\w+", body)) < MIN_CRIT_WORDS or re.search(PLACEHOLDER_RE, body) or overlap < need:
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
         "- Yoxlama: %s (%d problem)" % (("KEÇDİ (SINAQ REJİMİ, etibarlı deyil)" if legacy else "KEÇDİ (arxivdən; canlı yoxlama lazımdır)" if SNAP_USED else "KEÇDİ")
                                          if not R.problems else "UĞURSUZ", len(R.problems)),
         "- Fakt tapıntıları: %d, mənbədə təsdiqləndi: %d; təxminlər: %d" % (st["facts"], st["verified"], st["estimates"]),
         "- Mənbə səviyyələri (1 ən yaxşı): " + (", ".join("%d-ci: %d" % (t, n) for t, n in sorted(st["tiers"].items())) or "yoxdur"),
         "- Əsas rəqəmlər: %d; ilkin və ya beynəlxalq rəsmi mənbədən: %d; müstəqil mənbə ilə təsdiqlənib: %d" % (st["key"], st["key_primary"], st["key_corroborated"]),
         "- Araşdırma növü: %s" % " + ".join(cov.get("types") or ["?"]),
         "- Əhatə: %d tapıldı, %d qismən, %d tapılmadı%s" % (cov["found"], cov["partial"], cov["not_found"],
             "  **ZƏİF ƏHATƏ: bölmələrin yarıdan çoxu cavabsız və ya qismən qalıb; nəticələri ehtiyatla oxu**"
             if (cov["partial"] + cov["not_found"]) > cov["found"] else ""),
         "- Tənqid: %d etiraz; %d qəbul, %d qismən, %d rədd" % (crit["n"], crit["accepted"], crit["partially"], crit["rejected"]), ""]
    if lead_st:
        q.insert(len(q) - 1, "- Lead/tərəfdaş: %d şirkət; e-poçtu olan: %d (%d ünvan, %d-i şirkətin öz domenində); kənarlaşdırılan: %d; "
                 "CSV: %s.leads.csv" % (lead_st["leads"], lead_st["with_email"], lead_st["emails"], lead_st["own_domain"],
                                         lead_st["excluded"], stem.name))
        q.insert(len(q) - 1, "- Lead əlaqələri: şöbə ünvanı (sales@, b2b@...) olan: %d; adlı əlaqə şəxsi olan: %d (e-poçtu ilə: %d); "
                 "yalnız ümumi ünvan (info@, office@): %d" % (lead_st["department"], lead_st["contacts"], lead_st["contact_email"],
                                                              len(lead_st["generic_only"])))
        if lead_st["generic_only"]:
            q += ["## Yalnız ümumi ünvanı olan şirkətlər (qərar verən şəxsə çatmaya bilər; şöbə ünvanı və ya əlaqə şəxsi tapılmayıb)"] + \
                 ["- " + x for x in lead_st["generic_only"][:60]] + [""]
        if lead_st["flags"]:
            q += ["## İnsan baxmalıdır: e-poçt qeydləri"] + ["- " + x for x in lead_st["flags"][:60]] + [""]
    if crit["weakest"]:
        q += ["## Ən zəif fərziyyə", crit["weakest"], ""]
    if crit["counter"]:
        q += ["## Əks mövqe", crit["counter"], ""]
    if crit.get("hypotheses"):
        q += ["## Rəqabətli izahlar (critic-in ehtimalları)"] + ["- " + h for h in crit["hypotheses"]] + [""]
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
    if st.get("fc_total"):
        q += ["## Fakt yoxlaması", "- %d/%d əsas rəqəmin göstəricisi, dövrü, vahidi və ölkəsi fact-checker subagenti tərəfindən "
              "yoxlanıb (<ad>.factcheck.json). Bu, modelin hökmüdür, skriptin sübutu deyil." % (st["fc_ok"], st["fc_total"]), ""]
    if SNAP_USED:
        dates = sorted(set(SNAP_USED.values()))
        q += ["## Səhifə arxivi", "- %d mənbə səhifəsi arxivdən yoxlandı (research-data/pages, tarix: %s). "
              "Təhvildən əvvəl `verify_report.py --live` ilə canlı yoxla." % (len(SNAP_USED), ", ".join(dates)), ""]
    if R.refreshed:
        q += ["## İmzalı linklər sabit səhifədən yeniləndi"] + ["- " + x for x in R.refreshed] + [""]
    for title, arr in (("İnsan baxmalıdır: səviyyəsi siyahı ilə yox, əsaslandırma ilə qəbul edilən mənbələr", st["manual_tier"]),
                       ("İnsan baxmalıdır: Rədd edilmiş ciddi etirazlar", crit["rejected_high"]),
                       ("İnsan baxmalıdır: dəyər ardıcıl tam ədədlərin bir hissəsidir (məs. '30 439 102'), "
                        "sərhəd qeyri-müəyyəndir", st["ambiguous"]),
                       ("Cavabsız kritik məchullar və onları bağlamaq üçün ilkin araşdırma planı", cov.get("plans", [])),
                       ("İnsan baxmalıdır: təxminlərdəki mənbəsiz fərziyyələr", st["assumptions"]),
                       ("İnsan baxmalıdır: tək (rəsmi) mənbəyə söykənən, ikinci mənbə ilə təsdiqlənməmiş əsas rəqəmlər", st["key_single"][:40]),
                       ("Təkrar nəşr, müstəqil təsdiq sayılmadı (ölkənin öz rəqəmini yayan baza: Comtrade reporter datası, WB, agregatorlar)", st["reprint"][:40]),
                       ("İnsan baxmalıdır: {{n:}} ilə kəmiyyət olmayan kimi işarələnmiş rəqəmlər", nonq[:60]),
                       ("İnsan baxmalıdır: sintez xəbərdarlıqları (mətnin sözləri tapıntılarla uyğun gəlməyə bilər; "
                        "critic və fact-checker bunları yoxlasın)", st.get("synthesis", [])[:40]),
                       ("Köhnə data", st["stale"]), ("Mənbələr arası fərqlər", st["discrepancies"]),
                       ("Boşluqlar", cov["gaps"]), ("Problemlər", R.problems)):
        if arr:
            q += ["## " + title] + ["- " + a for a in arr] + [""]
    q += ["## Skript nəyi yoxlamır",
          "- Mənbənin özünün düzgünlüyünü", "- Sitatın həqiqətən həmin göstəriciyə, ölkəyə və tərifə aid olduğunu (bunu fact-checker modeli yoxlayır; skript yalnız hökmün mövcudluğunu və dövrün ilini yoxlayır)",
          "- Daha yaxşı mənbənin mövcud olub-olmadığını", "- Təhlil və tövsiyələrin əsaslılığını",
          "- Etirazların və onlara verilən cavabların haqlı olub-olmadığını (yalnız mövcudluğunu yoxlayır)", ""]
    try:
        q.insert(0, "<!-- verified-research: %s %s -->" % ("fail" if R.problems else ("test" if legacy else ("ok-archive" if SNAP_USED else "ok")), report_hash(report_path)))
        Path(str(stem) + ".quality.md").write_text("\n".join(q), encoding="utf-8")
    except OSError:
        pass

    print("\n".join(R.lines), file=out)
    print("\nNəticə: %d/%d fakt təsdiqləndi, %d problem. Keyfiyyət xülasəsi: %s.quality.md"
          % (st["verified"], st["facts"], len(R.problems), stem.name), file=out)
    print(("YOXLAMA KEÇDİ" + (" (SINAQ REJİMİ: VERIFY_LEGACY_MD=1, etibarlı yoxlama deyil)" if legacy else "")) if not R.problems else "YOXLAMA UĞURSUZ", file=out)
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
    ap.add_argument("--live", action="store_true", help="arxivə baxmadan bütün səhifələri yenidən yüklə (son yoxlama)")
    a = ap.parse_args()
    global LIVE
    LIVE = a.live
    sys.exit(verify(a.report, a.delay))


if __name__ == "__main__":
    main()
