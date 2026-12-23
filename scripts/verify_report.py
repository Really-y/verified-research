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
import gzip
import datetime
import html
import inspect
import io
import json
import os
import logging
import math
logging.getLogger("pypdf").setLevel(logging.ERROR)   # PDF parser xəbərdarlıqları hook çıxışını doldururdu
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import search_log as SL  # noqa: E402
import readings as RD  # noqa: E402

UA = "verified-research/0.5 (+report verification)"
SPACES = "\u00a0\u2009\u202f\u2007"
KEY_HEADINGS = ["Əsas rəqəmlər", "Key figures", "Ключевые показатели", "Temel rakamlar"]
EST_MARKS = ["TƏXMİN", "ESTIMATE", "ОЦЕНКА", "TAHMİN"]
# Başqa dillərdə başlıq dil-neytral işarə ilə tanınır: "## Chiffres clés <!-- key-figures -->"
KEY_MARK, CRIT_MARK, HYP_MARK = "key-figures", "critique", "hypotheses"
CRIT_HEADINGS = ["Tənqid və əks mövqe", "Critique and counter-case", "Критика и контраргументы", "Eleştiri ve karşı görüş"]
HYP_HEADINGS = ["Hipotezlər və sınaqlar", "Hypotheses and tests", "Гипотезы и проверки", "Hipotezler ve testler"]
ANGLES_HEADINGS = ["Fərqli yanaşmalar", "Alternative approaches", "Разные подходы", "Farklı yaklaşımlar"]
ANGLE_MARK = "angles"
ANGLE_APPROACHES = {"top_down", "bottom_up", "analogue", "historical", "stakeholder", "mechanism",
                    "inverse", "definitional", "extreme", "supply_side", "demand_side"}
ANGLE_STATUSES = {"answered", "partial", "not_found"}
ANGLE_TRIGGERS = {"divergence", "gap", "surprise"}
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
SHARED_HOSTS = ("blogspot.com", "github.io", "gitlab.io", "wordpress.com", "substack.com", "medium.com",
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


# ---------- təsdiq müstəqilliyi: ətribusiya, origin, surət ----------
_SOURCE_ORG_MAP = None


def load_source_org_map():
    """source-map xəritələrindən registrable domen -> qurum adı(ları) xəritəsi."""
    global _SOURCE_ORG_MAP
    if _SOURCE_ORG_MAP is not None:
        return _SOURCE_ORG_MAP
    out = {}
    base = Path(__file__).resolve().parent.parent / "skills" / "source-map" / "references"
    files = sorted((base / "countries").glob("*.md")) if (base / "countries").is_dir() else []
    g = base / "global.md"
    if g.exists():
        files.append(g)
    for fp in files:
        try:
            text = fp.read_text(encoding="utf-8")
        except Exception:
            continue
        for line in text.splitlines():
            line = line.strip()
            if not line.startswith("|"):
                continue
            cells = [c.strip() for c in line.strip("|").split("|")]
            for idx, cell in enumerate(cells):
                if idx > 2:
                    break
                urls = re.findall(r"https?://[^\s,|)`<>]+", cell)
                if not urls:
                    continue
                name = None
                for k in range(idx - 1, -1, -1):
                    c = cells[k].strip()
                    if c and not re.fullmatch(r"[-:]+", c) and not re.search(r"https?://", c) and c.lower() != "url":
                        name = c
                        break
                if not name:
                    continue
                for u in urls:
                    try:
                        h = (urllib.parse.urlsplit(u).hostname or "").lower()
                    except ValueError:
                        continue
                    if not h:
                        continue
                    reg = registrable(h)
                    out.setdefault(reg, [])
                    if name not in out[reg]:
                        out[reg].append(name)
    _SOURCE_ORG_MAP = out
    return out


def _name_list(v):
    if isinstance(v, str):
        v = [v]
    if not isinstance(v, (list, tuple)):
        return []
    return [str(x).strip() for x in v if isinstance(x, (str, int, float)) and str(x).strip()]


_ORG_WORD_RE = re.compile(r"[^\W_]+", re.UNICODE)
_ORG_STOP = {"of", "and", "the", "for", "ve", "və", "и", "в", "на", "по", "da", "də", "de", "la", "el", "api", "data", "sdmx", "bazası", "nəşrləri", "portal", "portalı"}   # xəritədə adın yanındakı texniki sözlər
_ORG_COUNTRY = {"azərbaycan", "azərbaycanın", "respublikası", "respublikasının", "republic", "республики", "республика"}
_ORG_ABBR_SKIP = {"api", "url", "pdf", "html", "json", "xml", "csv", "http", "https"}


def _org_words(s):
    return [w for w in _ORG_WORD_RE.findall(unicodedata.normalize("NFC", str(s or "")).lower()) if len(w) >= 2]


def _org_significant(name):
    s = re.sub(r"\([^)]*\)", " ", str(name or ""))
    words = _org_words(s)
    sig = [w for w in words if w not in _ORG_STOP and w not in _ORG_COUNTRY and len(w) >= 3]
    return sig or words


def _org_abbrevs(name):
    s = re.sub(r"\([^)]*\)", " ", str(name or ""))
    words = re.findall(r"[^\W\d_]+", s, re.UNICODE)
    out = set()
    for w in words:
        if len(w) >= 3 and w.isupper() and w.lower() not in _ORG_ABBR_SKIP:
            out.add(w.lower())
    initials = "".join(w[0] for w in words if w and w[0].isupper())
    if len(words) >= 2 and len(initials) >= 3:
        out.add(initials.lower())
    return out


def _org_matches_name(name, text):
    low = unicodedata.normalize("NFC", str(text or "")).lower()
    tokens = _org_words(low)
    if not tokens:
        return False
    for ab in _org_abbrevs(name):
        if ab in tokens:
            return True
    stems = [w[:6] for w in _org_significant(name)]
    if not stems:
        return False
    matched = 0
    used = set()
    for st in stems:
        for idx, t in enumerate(tokens):
            if idx in used:
                continue
            if t == st or (len(st) >= 3 and t.startswith(st)):
                used.add(idx)
                matched += 1
                break
    # "Dövlət Gömrük Komitəsi" "Dövlət Statistika Komitəsi" deyil: ümumi sözlər (dövlət, komitə) üst-üstə düşür,
    # fərqləndirən söz yox. Ona görə adın bütün mənalı sözləri tapılmalıdır (uzun adda biri əskik ola bilər).
    need = len(stems) if len(stems) <= 3 else len(stems) - 1
    return matched >= need


def _main_org_identities(f):
    names = _name_list(f.get("source_org"))
    host = origin_host(f.get("source_url", ""))
    reg = registrable(host)
    for n in load_source_org_map().get(reg, []):
        if n not in names:
            names.append(n)
    domains = set()
    if reg:
        domains.add(reg)
    if host and not re.fullmatch(r"[\d.]+", host):
        domains.add(host)
        if host.startswith("www."):
            domains.add(host[4:])
    return names, domains


def match_main_org(text, f):
    names, domains = _main_org_identities(f)
    low = unicodedata.normalize("NFC", str(text or "")).lower()
    for n in names:
        if _org_matches_name(n, text):
            return n
    for d in domains:
        if d and re.search(r"(?<![\w.-])%s(?![\w.-])" % re.escape(d), low):
            return d
    return None


ATTR_RES = [re.compile(p, re.I) for p in (
    r"(?:məlumat|rəqəm|hesabat|açıqlama)[a-zəöüğışç]*\s+(?:görə|əsasən)",
    r"hesablamalar(?:ına)?\s+(?:görə|əsasən)",
    r"verdiyi\s+məlumata\s+(?:görə|əsasən)",
    r"açıqlayıb\w*", r"bildirib\w*", r"xəbər\s+verib\w*",
    r"mənbə\s*:",
    r"according\s+to", r"\bciting\b", r"\bdata\s+from\b", r"\bfigures\s+from\b", r"\bsource\s*:",
    r"\b(?:reported|reports|said|says)\b",
    r"по\s+данным", r"согласно\s+данным", r"\bсообщ(?:ает|ил\w*|ают)\b", r"\bисточник\s*:",
    r"verilerine\s+göre", r"açıklamasına\s+göre", r"\baçıkladı\w*", r"\bkaynak\s*:",
)]


def _page_plain(text):
    return re.sub(r"\s+", " ", norm_text(text).replace(CELL, " ")).strip()


def _occ_windows(text, quote, value, radius=300):
    t = _page_plain(text)
    windows = []
    q = re.sub(r"\s+", " ", norm_text(quote or "").replace(CELL, " ")).strip()
    if q:
        pos = t.find(q)
        while pos >= 0 and len(windows) < 20:
            windows.append(t[max(0, pos - radius):min(len(t), pos + len(q) + radius)])
            pos = t.find(q, pos + 1)
    v = str(value or "")
    if raw_numbers(v):
        for m in NUM_RE.finditer(t):
            if same_number(v, m.group()):
                windows.append(t[max(0, m.start() - radius):min(len(t), m.end() + radius)])
                if len(windows) >= 40:
                    break
    return windows


_ATTR_AFTER_RE = re.compile(r"(?i)(?:according\s+to|\bdata\s+from\b|\bfigures\s+from\b|\bsource\s*:|mənbə\s*:|по\s+данным|согласно\s+данным|\bисточник\s*:|\bkaynak\s*:|\bciting\b)")


def _main_org_spans(text, f):
    """Əsas qurum adının mətn parçasındakı keçid aralıqları (match_main_org-un spans variantı)."""
    names, domains = _main_org_identities(f)
    spans = []
    low = unicodedata.normalize("NFC", str(text or "")).lower()
    for d in domains:
        if d:
            for m in re.finditer(r"(?<![\w.-])%s(?![\w.-])" % re.escape(d), low):
                spans.append((m.start(), m.end(), d))
    toks = [(m.group().lower(), m.start(), m.end()) for m in _ORG_WORD_RE.finditer(text or "")]
    for n in names:
        abbrevs = _org_abbrevs(n)
        for tw, s, e in toks:
            if tw in abbrevs:
                spans.append((s, e, n))
        stems = [w[:6] for w in _org_significant(n)]
        if not stems:
            continue
        need = len(stems) if len(stems) <= 3 else len(stems) - 1
        maxw = len(_org_words(n)) + 3
        for i in range(len(toks)):
            matched = set()
            for j in range(i, min(len(toks), i + maxw)):
                t = toks[j][0]
                for si, st in enumerate(stems):
                    if si not in matched and (t == st or (len(st) >= 3 and t.startswith(st))):
                        matched.add(si)
                        break
                if len(matched) >= need:
                    spans.append((toks[i][1], toks[j][2], n))
                    break
    return spans


def _attr_to_main(window, main_f):
    """Pəncərədə əsas quruma ətribusiya varmı: əsas qurum adı ətribusiya frazasının
    yiyəsi/mübtədası olmalıdır (eyni cümlədə, frazaya yaxın). Təsdiq qurumunun özünə
    ətribusiya ("Mərkəzi Bankın ... məlumatına görə") və ayrıca cümlədəki əsas qurum
    adı (metodoloji ziddiyyət) əsas mənbəyə istinad sayılmır."""
    for seg in re.split(r"(?<=[.!?;])\s+", window or ""):
        if not seg.strip():
            continue
        spans = _main_org_spans(seg, main_f)
        if not spans:
            continue
        for rx in ATTR_RES:
            for am in rx.finditer(seg):
                after_ok = bool(_ATTR_AFTER_RE.search(am.group()))
                for s, e, label in spans:
                    if e <= am.start():
                        gap = seg[e:am.start()]
                        if len(gap) <= 100 and re.fullmatch(r"[\s\w\-'’]*", gap or ""):
                            return label
                    elif after_ok and s >= am.end():
                        gap = seg[am.end():s]
                        if len(gap) <= 80 and re.fullmatch(r"[\s\w\-'’]*", gap or "") and len(_ORG_WORD_RE.findall(gap)) <= 6:
                            return label
    return None


def _word_shingles(text, n=8):
    words = _ORG_WORD_RE.findall(_page_plain(text))
    return {tuple(words[i:i + n]) for i in range(len(words) - n + 1)}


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


UNIT_SCALE = [(r"\b(?:min|thousands?|thsd|ths|k|bin|тыс\.?|тысяч\w*)\b", 1e3),
              (r"\b(?:mln|mn|millions?|milyon|млн\.?|миллион\w*)\b", 1e6),
              (r"\b(?:mlrd|mrd|bln|bn|milyard|milyar|billions?|млрд\.?|миллиард\w*)\b", 1e9),
              (r"\b(?:trln|trillions?|trilyon|трлн\.?|триллион\w*)\b", 1e12),
              (r"\b(?:quadrillion|kvadrilyon|квадриллион\w*)\b", 1e15)]

# Birgə vahid parseri: hipotez calc (__hyp_unit_scale__/unit_scales) və bucaq trianqulyasiyası
# (_unit_key_scale/_unit_scale_of_token) eyni tokenləşdirmə, miqyas və valyuta qanonicalaşdırmasını
# işlədir ("USD mn" = "million USD" = 1e6; "m"/"b" tək miqyas tokeni yalnız valyutaya bitişik olanda).
_UNIT_SYMBOLS = (("₼", " azn "), ("$", " usd "), ("€", " eur "), ("₽", " rub "),
                 ("₺", " try "), ("₾", " gel "), ("£", " gbp "), ("%", " faiz "))
_UNIT_DROP_TOKENS_SHARED = {"abş", "abs", "us", "usa", "american", "amerikan",
                            "azərbaycan", "azerbaycan", "azerbaijani"}


def _unit_tokens(unit):
    """Vahid mətnini hərf tokenlərinə bölür; simvollar ($, €, ₼, £, %...) sözə çevrilir ("$m" -> [usd, m])."""
    s = unicodedata.normalize("NFC", str(unit or "")).lower()
    for sym, word in _UNIT_SYMBOLS:
        s = s.replace(sym, word)
    return re.findall(r"[^\W\d_]+", s, re.UNICODE)


def _shared_currency(tok):
    """Valyuta sinonimi -> kanonik kod (manat/AZN/₼ -> azn, dollar/USD/$ -> usd, ...); deyilsə None."""
    if tok == "azn" or tok.startswith("manat"):
        return "azn"
    if tok == "usd" or tok.startswith("dollar"):
        return "usd"
    if tok == "eur" or tok.startswith("euro") or tok.startswith("avro") or tok.startswith("evro"):
        return "eur"
    if tok == "rub" or tok.startswith("rubl") or tok.startswith("ruble") or tok.startswith("руб"):
        return "rub"
    if tok == "gel" or tok.startswith("lari"):
        return "gel"
    if tok in ("try", "tl") or tok.startswith("lira") or tok.startswith("lirə"):
        return "try"
    if tok == "gbp" or tok.startswith("pound") or tok.startswith("funt"):
        return "gbp"
    return None


def _shared_token_scale(tok):
    """Valyutasız miqyas tokeni -> əmsal (min/k -> 1e3, mln/mn -> 1e6, mlrd/bn -> 1e9, trln -> 1e12).

    "m" və "b" bura daxil deyil: onlar yalnız bitişik valyuta tokeni ilə miqyas sayılır
    (_unit_token_scale_at). Noktalı formalar ("mln.", "тыс.") tokenləşdirmədə nöqtədən azad olur."""
    if tok.startswith(("quadrillion", "kvadrilyon")) or tok.startswith("квадриллион"):
        return 1e15
    if tok.startswith(("trillion", "trilyon")) or tok in ("trln", "tn") or \
            tok.startswith("трлн") or tok.startswith("триллион"):
        return 1e12
    if tok.startswith(("billion", "milyard", "milyar")) or tok in ("mlrd", "bn", "bln", "mrd") or \
            tok.startswith("млрд") or tok.startswith("миллиард"):
        return 1e9
    if tok.startswith(("million", "milyon")) or tok in ("mln", "mn", "mio") or \
            tok.startswith("млн") or tok.startswith("миллион"):
        return 1e6
    if tok in ("k", "min", "bin", "ths", "thsd", "тыс") or tok.startswith("thousand") or \
            tok.startswith("тысяч"):
        return 1e3
    return None


def _unit_token_scale_at(toks, i):
    """İndeksdəki tokenin effektiv miqyası: "m"/"b" yalnız qonşu token valyutadırsa miqyasdır."""
    tok = toks[i]
    sc = _shared_token_scale(tok)
    if sc is not None:
        return sc
    if tok in ("m", "b"):
        for j in (i - 1, i + 1):
            if 0 <= j < len(toks) and _shared_currency(toks[j]):
                return 1e6 if tok == "m" else 1e9
    return None


def unit_scales(unit):
    """Vahiddəki miqyas sözləri: "mln lari" -> [1e6] (value 287, value_num 287000000 eyni dəyərdir)."""
    toks = _unit_tokens(unit)
    return [sc for i in range(len(toks)) if (sc := _unit_token_scale_at(toks, i)) is not None]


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


def looks_js_shell(raw, text):
    """Statik HTML boş JS qabığıdır: çox az görünən mətn, kök div (root/app/__next) və bir neçə <script>."""
    raw = raw or ""
    if len((text or "").split()) >= 80:
        return False
    root = re.search(r'(?i)id=["\'](root|app|__next|__nuxt)["\']', raw)
    scripts = len(re.findall(r"(?i)<script\b", raw))
    return bool(root) and scripts >= 2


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


def _accepts_kwarg(fn, name):
    """fn(name=...) qəbul edirmi; köhnə imzalı mock-ları TypeError tutmadan dəstəkləmək üçün."""
    try:
        params = inspect.signature(fn).parameters.values()
    except (TypeError, ValueError):
        return False
    return any(p.kind == inspect.Parameter.VAR_KEYWORD or
               (p.kind in (inspect.Parameter.POSITIONAL_OR_KEYWORD, inspect.Parameter.KEYWORD_ONLY) and p.name == name)
               for p in params)


def strip_text_fragment(url):
    """URL-in #:~:text= hissəsini atır (əvvəldəki #frag qalır). Sətir deyilsə olduğu kimi qaytarır."""
    if not isinstance(url, str):
        return url
    hash_pos = url.find("#")
    if hash_pos < 0:
        return url
    frag = url[hash_pos + 1:]
    pos = frag.find(":~:text=")
    if pos < 0:
        return url
    if pos == 0:
        return url[:hash_pos]
    return url[:hash_pos + 1 + pos]


def _encode_text_term(term):
    """Text-fragment termini: normal percent-encoding + spec-ə görə -, , və & də kodlanır."""
    return urllib.parse.quote(str(term), safe="").replace("-", "%2D")


def _clean_quote_for_fragment(quote):
    q = str(quote or "").replace(CELL, " ").translate(DIR_MARKS).translate(INVISIBLE)
    return re.sub(r"\s+", " ", q).strip()


def text_fragment_directive(quote):
    """:~:text=... direktivi (sitat boşdursa ""). Uzun sitatda ilk/axır ~6 söz, aradakı vergül ayırıcıdır."""
    q = _clean_quote_for_fragment(quote)
    if not q:
        return ""
    if len(q) <= 80:
        return ":~:text=" + _encode_text_term(q)
    words = q.split(" ")
    start, end = " ".join(words[:6]), " ".join(words[-6:])
    if not end or start == end:
        return ":~:text=" + _encode_text_term(q)
    return ":~:text=" + _encode_text_term(start) + "," + _encode_text_term(end)


def _fragment_excluded(url, finding=None):
    """HTML olmayan/mənasız URL-ə text fragment əlavə etmə: PDF, JSON/API/CSV/XLSX, arxiv, data_query, no_fragment."""
    if isinstance(finding, dict):
        if finding.get("no_fragment") or finding.get("data_query") not in (None, ""):
            return True
        if finding.get("pdf"):
            return True
        for k in ("source_page", "source_format", "format", "source_type", "source_kind", "quote_source"):
            v = finding.get(k)
            if isinstance(v, str) and v.strip():
                lv = v.strip().lower().split("#")[0].split("?")[0]
                if lv.endswith(".pdf") or (k != "source_page" and "pdf" in lv):
                    return True
    if not url or not str(url).strip():
        return True
    u = str(url).strip()
    try:
        p = urllib.parse.urlsplit(u)
    except ValueError:
        return True
    host, path = (p.hostname or "").lower(), (p.path or "").lower()
    if path.endswith((".pdf", ".json", ".csv", ".xlsx")) or re.search(r"\.pdf(?:/|$)", path):
        return True
    if host == "web.archive.org" or host.endswith(".web.archive.org"):
        return True
    if host in ("archive.org", "www.archive.org") and path.startswith("/web/"):
        return True
    if "api" in host.split("."):
        return True
    return False


def add_text_fragment(url, quote=None, finding=None, **kw):
    """URL-ə sitatı vurğulayan #:~:text= əlavə et. PDF/API/arxiv/sitatsız/no_fragment üçün URL dəyişmir.
    URL-də artıq :~: varsa toxunmur; #frag varsa direktiv ondan sonra gəlir (#frag:~:text=...).
    first/ikinci arqument tapıntı obyektini də qəbul edir (url, quote) və ya (url, finding)."""
    if isinstance(url, dict):
        finding, url, quote = url, url.get("source_url"), (quote if quote is not None else url.get("quote"))
    if isinstance(quote, dict) and finding is None:
        finding, quote = quote, quote.get("quote")
    if finding is None and kw.get("data_query") not in (None, ""):
        finding = kw
    if kw.get("no_fragment"):
        return url
    if isinstance(finding, dict) and quote is None:
        quote = finding.get("quote")
    if not url or not str(url).strip():
        return url
    u = str(url).strip()
    if isinstance(finding, dict) and finding.get("no_fragment"):
        return u
    if not quote or not str(quote).strip():
        return u
    if _fragment_excluded(u, finding):
        return u
    hash_pos = u.find("#")
    if hash_pos >= 0 and ":~:" in u[hash_pos + 1:]:
        return u
    directive = text_fragment_directive(quote)
    if not directive:
        return u
    return u + directive if hash_pos >= 0 else u + "#" + directive


def finding_source_url(f):
    """Tapıntının hesabatda yazılacaq mənbə linki (mümkünsə text fragment ilə)."""
    if not isinstance(f, dict):
        return ""
    return add_text_fragment(_str(f.get("source_url")) or "", f.get("quote"), f)


PMC_RE = re.compile(r"(?i)^https?://(?:pmc|www)\.ncbi\.nlm\.nih\.gov/(?:pmc/)?articles/(PMC\d+)/?(?:[?#].*)?$")
EPMC_USED = {}   # PMC URL-i -> bu yoxlamada istifadə olunan Europe PMC ünvanı


def europe_pmc(url, timeout=25):
    """PMC bot yoxlaması göstərəndə eyni məqalənin tam mətni Europe PMC-nin rəsmi açıq API-sindən oxunur.
    Yan keçmə deyil: API maşın oxuması üçündür və yalnız açıq girişli məqalələri verir; yoxdursa None (bloklama qalır)."""
    m = PMC_RE.match(url)
    if not m:
        return None
    alt = "https://www.ebi.ac.uk/europepmc/webservices/rest/%s/fullTextXML" % m.group(1).upper()
    r = _fetch_once(alt, timeout)
    if r[0] != 200 or r[2] or not r[1].strip():
        return None
    EPMC_USED[url] = alt
    return r


def fetch(url, timeout=25, headers=None):
    """(status, text, qeyd, xam_html) qaytarır. Müvəqqəti xətalarda (429, 5xx, bağlantı qırılması)
    gözləyib yenidən cəhd edir: real sınaqda UN Comtrade API-nin 429 cavabı ölü link kimi rədd edilirdi."""
    url = strip_text_fragment(url)
    for attempt in range(RETRIES + 1):
        use_headers = headers is not None and _accepts_kwarg(_fetch_once, "headers")
        r = _fetch_once(url, timeout, headers=headers) if use_headers else _fetch_once(url, timeout)
        status, note = r[0], r[2]
        if status in (202, 403, 429) and PMC_RE.match(url):
            alt = europe_pmc(url, timeout)
            if alt:
                return alt
        transient = status in RETRY_STATUS or (status == 0 and re.search(
            r"(?i)reset|timed? ?out|temporar|refused|remote end closed|incomplete", note or "")) \
            or (status == 200 and (note or "").startswith("PDF oxunmadı:") and attempt == 0)   # yarımçıq yüklənmiş PDF (real sessiya: "Invalid object in /Pages", ikinci cəhddə oxundu)
        if not transient or attempt == RETRIES:
            if transient and attempt:
                r = (r[0], r[1], "%s, %d təkrar cəhddən sonra (müvəqqəti xəta ola bilər)" % (note, attempt), r[3])
            return r
        wait = min(2 ** attempt * 3, 30)
        time.sleep(wait)
    return r


def safe_url(url):
    """Qeyri-ASCII URL (kiril/gürcü yol, IDN domen) urllib-də UnicodeEncodeError verirdi: yol və sorğu kodlanır, domen IDNA olur."""
    url = strip_text_fragment(url)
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


def _api_error_text(e):
    """API-nin JSON xəta mesajı (": Maximum number of periods for preview is 1"). Benchmarkda UN Comtrade 400 qaytarırdı,
    agent yalnız "HTTP 400" görüb eyni səhvi 3 dəfə təkrarladı. HTML səhifə mətni göstərilmir (yalnız qısa JSON)."""
    try:
        raw = e.read(2000)
    except Exception:
        return ""
    try:
        data = json.loads(raw.decode("utf-8", "replace"))
    except Exception:   # ValueError; Python 3.11-də "[[[[..." RecursionError verir və fetch()-i çökdürürdü
        return ""
    msg = None
    if isinstance(data, dict):
        for k in ("error", "message", "detail", "error_description", "title"):
            v = data.get(k)
            if isinstance(v, dict):
                v = v.get("message") or v.get("detail")
            if isinstance(v, str) and v.strip():
                msg = v.strip()
                break
    if not msg:
        return ""
    # serverin mətni: idarəetmə/bidi simvolları silinir, əks olunan açar və tokenlər gizlədilir, sitat kimi göstərilir
    msg = "".join(ch for ch in msg if ch.isprintable() and not ("\u202a" <= ch <= "\u202e" or "\u2066" <= ch <= "\u2069"))
    msg = re.sub(r"(?i)((?:api[_-]?key|apikey|access[_-]?token|token|key|secret|password|passwd|sig|signature|auth)=)[^&\s\"']+", r"\1***", msg)
    msg = re.sub(r"\s+", " ", msg).strip()[:160]
    return ' (server: "%s")' % msg if msg else ""


def _fetch_once(url, timeout=25, headers=None):
    orig_url = url
    url = strip_text_fragment(url)   # #:~:text= şəbəkəyə göndərilmir (safe_url də atır)
    try:
        req = urllib.request.Request(safe_url(url), headers={"User-Agent": UA, "Accept-Language": "*", **(headers or {})})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            status = r.status
            ctype = (r.headers.get("Content-Type") or "").lower()
            body = r.read(80_000_000)   # 15 MB həddi böyük PDF-ləri kəsirdi ("Stream has ended unexpectedly")
            final = r.geturl()
        if final and host_of(final) and registrable(host_of(final)) != registrable(host_of(url)):
            FINAL_URL[url] = final
            if orig_url != url:
                FINAL_URL[orig_url] = final
        if final:
            RESOLVED[url] = final
            if orig_url != url:
                RESOLVED[orig_url] = final
    except urllib.error.HTTPError as e:
        return e.code, "", "HTTP %s%s" % (e.code, _api_error_text(e)), ""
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
    plain = text if "json" in ctype else html_to_text(text)
    if status == 200 and bot_check(plain):
        # PMC bəzən 200 ilə reCAPTCHA qaytarır (real sessiya, 2026-12-15): sitat "tapılmadı" yox, bloklama sayılsın və arxivə yazılmasın
        return 202, "", "BOT YOXLAMASI (CAPTCHA səhifəsi)", ""
    return status, plain, "", text


BOT_MARKS = re.compile(r"(?i)checking your browser|recaptcha|captcha|just a moment\.\.\.|verify you are (a )?human|attention required")


def bot_check(plain):
    """Qısa səhifə + bot yoxlaması ifadəsi. Uzun məqalə "captcha" sözünü çəksə, bloklama sayılmır."""
    return len(re.sub(r"\s+", " ", plain)) < 3000 and bool(BOT_MARKS.search(plain))


RESOLVED = {}    # hər yönləndirmənin son URL-i (Wayback "2026id_" -> dəqiq tarixli nüsxə)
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


def snap_path(url, render=False):
    import hashlib
    key = ("render:js:" if render else "") + str(strip_text_fragment(url))
    return SNAP_DIR / (hashlib.sha256(key.encode("utf-8")).hexdigest()[:24] + ".json.gz")


def fetch_rendered(url, timeout=30):
    """fetch() kimi, amma səhifəni JavaScript render backend ilə yükləyir və HTML-i eyni mətn yoluna verir."""
    orig_url = url
    url = strip_text_fragment(url)
    import render_page
    status, raw, note, final = render_page.render(url, timeout=timeout)
    if status == 200 and note.startswith("HTTP statusu məlum deyil"):
        note = ""   # Chrome ehtiyatı: status bilinmir, amma DOM mətni var
    if final and host_of(final) and registrable(host_of(final)) != registrable(host_of(url)):
        FINAL_URL[url] = final
        if orig_url != url:
            FINAL_URL[orig_url] = final
    if final:
        RESOLVED[url] = final
        if orig_url != url:
            RESOLVED[orig_url] = final
    if status != 200 or note:
        return status, "", note, raw
    plain = html_to_text(raw)
    if status == 200 and bot_check(plain):
        return 202, "", "BOT YOXLAMASI (CAPTCHA səhifəsi)", ""
    return status, plain, "", raw


def fetch_snap(url, headers=None, render=False):
    """fetch() kimi, amma əvvəlcə arxivə baxır; uğurlu (200) cavabı arxivə yazır.
    headers (məs. API-lər üçün Accept) yalnız canlı yükləməyə gedir, arxiv açarı URL-in özüdür.
    render=True: arxiv açarı ayrıdır (statik versiya ilə qarışmasın) və səhifə JS render ilə alınır."""
    url = strip_text_fragment(url)
    render = bool(render)
    if SNAP_DIR is not None and not LIVE:
        try:
            d = json.loads(gzip.decompress(snap_path(url, render).read_bytes()))
            # köhnə versiyanın 200 kimi saxladığı CAPTCHA səhifəsi arxiv sayılmır, canlı yüklənir
            if (today() - datetime.date.fromisoformat(d["fetched"])).days <= SNAP_MAX_DAYS and not bot_check(d["text"]):
                if d.get("final"):
                    FINAL_URL[url] = d["final"]   # yönləndirmə yoxlaması arxivdə də işləsin (Fable: arxiv onu söndürürdü)
                SNAP_USED[url] = d["fetched"]
                return d["status"], d["text"], d["note"], d["raw"]
        except Exception:   # pozuq və ya obyekt olmayan arxiv faylı: canlı yüklə
            pass
    if render:
        r = fetch_rendered(url)
    else:
        use_headers = headers is not None and _accepts_kwarg(fetch, "headers")
        r = fetch(url, headers=headers) if use_headers else fetch(url)
    if LIVE and SNAP_DIR is not None and (r[0] == 0 or r[0] >= 500):
        # sayt müvəqqəti cavab vermir (real sessiya: eeas.europa.eu 502): araşdırma zamanı saxlanmış nüsxə ilə yoxla, "ok-archive" kimi işarələ
        try:
            d = json.loads(gzip.decompress(snap_path(url, render).read_bytes()))
            if (today() - datetime.date.fromisoformat(d["fetched"])).days <= SNAP_MAX_DAYS:
                SNAP_USED[url] = d["fetched"]
                return d["status"], d["text"], d["note"], d["raw"]
        except Exception:
            pass
    if SNAP_DIR is not None and r[0] == 200 and not r[2]:
        try:
            SNAP_DIR.mkdir(parents=True, exist_ok=True)
            snap_path(url, render).write_bytes(gzip.compress(json.dumps(
                {"url": url, "fetched": today().isoformat(), "status": r[0], "note": r[2], "text": r[1], "raw": r[3],
                 "final": FINAL_URL.get(url), "render": "js" if render else None}).encode("utf-8")))
        except OSError:
            pass
    return r


WAYBACK_DIRECT = True
ARCHIVE_STATUSES = (0, 404, 410, 500, 502, 503, 504, 522, 523, 524)   # silinib/cavab vermir; 401/403/429/202 bloklamadır, arxivlə yan keçilmir


def wayback_snapshot(url):
    """Silinmiş və ya cavab verməyən səhifənin Internet Archive nüsxəsi: (dəqiq arxiv URL-i, status, mətn, qeyd, xam) və ya None.
    "id_" forması arxivin öz panelini yox, orijinal səhifəni qaytarır; yönləndirmədən sonrakı URL nüsxənin tarixini daşıyır."""
    url = strip_text_fragment(url)
    alias = "https://web.archive.org/web/%did_/%s" % (today().year, url)
    st, text, note, raw = fetch_snap(alias) if not WAYBACK_DIRECT else _fetch_once(alias, timeout=20)   # tək cəhd: arxiv bağlantını kəsəndə agent dəqiqələrlə gözləyirdi
    if st != 200 or note or not text.strip():
        return None
    exact = RESOLVED.get(alias, alias)
    if not re.search(r"/web/\d{14}id_/", exact):
        return None   # nüsxə yoxdur (arxiv başqa səhifəyə yönləndirdi)
    return exact, st, text, note, raw


def wayback_date(url):
    m = re.search(r"/web/(\d{4})(\d{2})(\d{2})\d{6}", url or "")
    return "%s-%s-%s" % m.groups() if m else ""


# ---------- mənbə keyfiyyəti ----------
def host_of(url):
    try:
        return (urllib.parse.urlsplit(str(strip_text_fragment(url or ""))).hostname or "").lower()
    except ValueError:
        return ""   # pozuq URL (məs. "http://[::1/") çökdürməsin


ARCHIVE_HOSTS = ("archive.ph", "archive.today", "archive.is", "archive.li", "archive.vn", "archive.md", "archive.fo",
                 "ghostarchive.org", "cachedview.nl")


def origin_host(url):
    """Müstəqillik üçün orijinal sayt: arxiv nüsxəsi, Google keşi və tərcümə proksisi orijinalın surətidir.
    Orijinalı URL-dən bilinməyən arxiv (archive.ph) üçün "arxiv:" qaytarır: belə surət heç vaxt müstəqil deyil."""
    url = strip_text_fragment(url or "")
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


def source_diversity_stats(findings, coverage_items=None):
    """Mənbə müxtəlifliyi (informativ, heç vaxt problem yaratmır): fərqli registrable
    domenlər (son iki etiket; gov.az/com.tr/gov.uk/co.uk/com.br/go.id/gov.ge kimi
    ikinci səviyyə sonluqlarında son üç), fakt tapıntıları, üst domenin payı və
    əhatə bölmələri üzrə fərqli domen sayları. Bölmə bağı tapıntının "section"
    sahəsindən və ya əhatə bəndindəki finding_ids/findings siyahısından götürülür."""
    facts = [f for f in (findings or []) if isinstance(f, dict) and f.get("type") != "estimate"]
    counts = {}
    for f in facts:
        url = f.get("source_url") if isinstance(f.get("source_url"), str) else ""
        reg = registrable(origin_host(url))
        if reg:
            counts[reg] = counts.get(reg, 0) + 1
    top_domain, top_count = ("", 0)
    if counts:
        top_domain, top_count = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[0]
    items = coverage_items if isinstance(coverage_items, dict) else {}
    per_section, linked = {}, False
    for sec in sorted(items):
        item = items.get(sec) if isinstance(items.get(sec), dict) else {}
        ids = set()
        for key in ("finding_ids", "findings"):
            v = item.get(key)
            if isinstance(v, list):
                for x in v:
                    s = str(x.get("id")).strip() if isinstance(x, dict) and x.get("id") not in (None, "") else (str(x).strip() if not isinstance(x, dict) else "")
                    if s:
                        ids.add(s)
        doms, n_linked = set(), 0
        for f in facts:
            if str(f.get("section") or "").strip() == sec or (str(f.get("id") or "").strip() in ids and ids):
                n_linked += 1
                url = f.get("source_url") if isinstance(f.get("source_url"), str) else ""
                reg = registrable(origin_host(url))
                if reg:
                    doms.add(reg)
        if n_linked:
            linked = True
        per_section[sec] = len(doms)
    return {"domains": len(counts), "facts": len(facts), "counts": counts,
            "top_domain": top_domain, "top_count": top_count,
            "top_share": (top_count / len(facts)) if facts else 0.0,
            "per_section": per_section, "linked": linked}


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
          ("trilyon", r"trilyon|trillion|trln|trn|tn|трлн|триллион"), ("milyard", r"milyard|milyar|billions?|bln|bn|mlrd|mrd|млрд|миллиард"),
          ("milyon", r"milyon|millions?|mln|mn|mio|млн|миллион"), ("min", r"min|thousands?|ths|thsd|тыс|тысяч|bin")]
_SCALE_RE = re.compile(r"(?i)[ \u00a0]*(?:%s)(?:(?<=[a-zа-я]{4})[a-zəöüğışçа-я]*|(?![a-zа-я]))" % "|".join("(?P<%s>%s)" % (k, v) for k, v in SCALES))


# "7.4 USD bn" / "7.4 USD m" / "7.4 $m": valyutadan sonra gələn miqyas da ədədin miqyasıdır
_SCALE_AFTER_CUR = re.compile(
    r"(?i)[ \u00a0]*(?:manat|azn|usd|eur|dollar\w*|avro|euro\w*|rubl\w*|rub|lira|try|gel|lari|\$|€|₼|₽|£|₺)[ \u00a0]*"
    r"(?:(?P<milyard>billions?|milyard|milyar|bln|bn|mlrd|mrd|млрд|миллиард\w*)"
    r"|(?P<milyon>millions?|milyon|mln|mn|mio|млн|миллион\w*|m)"
    r"|(?P<min>thousands?|min|bin|ths|thsd|тыс|тысяч\w*|k)"
    r"|b)(?![a-zа-яəöüğışç])")

_PCT = re.compile(r"[ \u00a0]*(?:%|faiz|percent|процент)", re.I)
_CUR = re.compile(r"(?i)[ \u00a0]*(?:(?:trilyon|trillions?|milyard|billions?|mlrd|bn|milyon|millions?|mln|mn|min|thousands?|ths|thsd|тыс|млрд|млн)\w*[ \u00a0]*)?"
                  r"(?:manat|azn|usd|eur|dollar|avro|euro|rubl|rub|lira|try|gel|lari|\$|€|₼|₽)")


def unit_kind(text, pos):
    if _PCT.match(text, pos):
        return "faiz"
    if _CUR.match(text, pos):
        return "valyuta"
    return None


def scale_at(text, pos):
    """Ədədin ardınca gələn miqyas sözü (normallaşdırılmış) və ya None.

    Birbaşa miqyas ("7,4 mlrd") və ya valyutadan sonrakı miqyas ("7,4 USD bn", "7,4 USD m", "7,4 $m")."""
    m = _SCALE_RE.match(text, pos)
    found = next((k for k, _ in SCALES if m and m.group(k)), None)
    if found:
        return found
    m = _SCALE_AFTER_CUR.match(text, pos)
    if m:
        return next((k for k in ("milyard", "milyon", "min") if m.group(k)), "milyard")
    return None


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
                      lambda m: m.group() if re.search(r"\d" + _STRONG_Q.pattern.replace("(?i)", "(?i:") + ")", strip_text_fragment(m.group())) else " ", sect)   # link mətnində iddia qalır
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
    return bool(SIGNED_RE.search(strip_text_fragment(url or "")))


def refresh_signed(url, landing):
    """Sabit səhifədə eyni fayla (sorğu hissəsi olmadan eyni yol) gedən təzə linki tapır."""
    url = strip_text_fragment(url or "")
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


def _table_column_year_mismatch(f, text, raw, years):
    """Fable memarlıq rəyi #6 (xəbərdarlıq mərhələsi): dövr ili səhifədə "yaxında" olsa da, rəqəm 2023 və 2024
    sütunları olan cədvəldə 2023 sütunundan götürülə bilər. Rəqəmin olduğu xananın sütun başlığında il varsa və
    tapıntının dövrünün heç bir ili deyilsə, səbəbi qaytarır; əks halda None. Rəqəm bir neçə xanada varsa və
    onlardan birinin başlığı dövrə uyğundursa, xəbərdarlıq yoxdur (qeyri-müəyyənlikdə susur)."""
    if not raw or not years or not re.search(r"(?i)<\s*table\b", str(raw)):
        return None
    if re.search(r"(?i)\b(?:colspan|rowspan)\s*=", str(raw)):
        return None   # birləşmiş xanalar: parser sütun indeksini sürüşdürür, yanlış xəbərdarlıq olmasın
    import extract_claims as _ec
    _title, _heads, tables = _ec._page_structure(text, raw)
    vals = set()
    for r_ in raw_numbers(str(f.get("value", ""))):
        vals.add(re.sub(r"\s+", "", r_))
    if not vals:
        return None
    hits = []   # (sütun başlığının illəri)
    for table in tables or []:
        rows = [r for r in table if r]
        if len(rows) < 2:
            continue
        head_i = next((i for i, r in enumerate(rows) if any(th for _t, th in r)), 0)
        header = [t for t, _th in rows[head_i]]
        for r in rows[head_i + 1:]:
            if len(r) != len(header):
                continue   # colspan/rowspan: sütunu etibarlı müəyyən etmək olmur
            for ci, (cell, _th) in enumerate(r):
                if re.sub(r"\s+", "", norm_text(cell)) in vals:
                    hits.append(set(REPORT_YEAR_RE.findall(header[ci])))
    if not hits:
        return None
    want = set(years)
    if any(not hy or (hy & want) for hy in hits):
        return None
    got = sorted(set().union(*hits))
    return ("rəqəm cədvəldə '%s' sütunundadır, tapıntının dövrü isə %s; başqa ilin sütunu götürülmüş ola bilər"
            % (", ".join(got), ", ".join(sorted(want))))


class Run:
    def __init__(self, delay):
        self.delay, self.cache, self.problems, self.lines = delay, {}, [], []
        self.col_warnings = []   # xəbərdarlıq (rədd deyil): cədvəl sütununun başlıq ili dövrlə uyğun gəlmir
        self.landing, self.refreshed = {}, []  # imzalı link -> sabit səhifə (source_page)
        self.trusted = load_trusted()

    def bad(self, msg):
        self.problems.append(msg)
        self.lines.append("  ✘ " + msg)

    def ok(self, msg):
        self.lines.append("  ✔ " + msg)

    def page(self, url, render=False):
        orig_url = url
        url = strip_text_fragment(url)
        render = bool(render)
        key = (url, render)
        landing_url = url if url in self.landing else orig_url
        if key not in self.cache:
            archived = SNAP_DIR is not None and not LIVE and snap_path(url, render).exists()
            if self.cache and not archived:
                time.sleep(self.delay)
            r = fetch_snap(url, render=True) if render else fetch_snap(url)
            if r[0] in (401, 403, 410) and signed_url(url) and self.landing.get(landing_url):
                fresh = refresh_signed(url, self.landing[landing_url])
                if fresh:
                    time.sleep(self.delay)
                    r2 = fetch(fresh)
                    if r2[0] == 200:
                        self.refreshed.append("%s -> %s səhifəsindən təzə link" % (url.split("?")[0], self.landing[landing_url]))
                        r = r2
                if r[0] != 200:
                    r = (r[0], r[1], "%s; imzalı linkin müddəti bitib, source_page-də eyni fayl tapılmadı" % r[2], r[3])
            elif r[0] in (401, 403, 410) and signed_url(url):
                r = (r[0], r[1], "%s; link imzalıdır və müddəti bitə bilər: tapıntıya sənədin göründüyü sabit səhifəni "
                     "source_page kimi yaz" % r[2], r[3])
            self.cache[key] = r
        return self.cache[key]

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

    def check_source(self, label, value, url, quote, render=False):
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
        status, text, note, raw = self.page(url, render=render)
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
            hint = ' səhifə JavaScript ilə qurulur; tapıntıya "render": "js" əlavə et'
            if looks_js_only(raw, text):
                self.bad("SƏHİFƏ JAVASCRIPT İLƏ YÜKLƏNİR, sitat yoxlanıla bilmir: %s. Eyni datanın statik "
                         "səhifəsini, PDF-ini və ya API-sini tap.%s" % (url, "" if render else hint))
                return False
            if not render and looks_js_shell(raw, text):
                self.bad("SİTAT TAPILMADI mənbə səhifəsində: %s \"%s\".%s" % (url, quote[:120], hint))
                return False
            self.bad("SİTAT TAPILMADI mənbə səhifəsində: %s \"%s\"" % (url, quote[:120]))
            return False
        return True

    def check_data_query(self, label, f):
        """`data_query` olan tapıntı: sorğu yenidən işlədilir və dəqiq API xanası tapıntı dəyəri ilə tutuşdurulur.

        Sitat köçürülmür və mətn-sitat yoxlaması (`check_source`) bu tapıntı üçün keçirilmir. Səviyyə,
        köhnəlik və əsas rəqəm qaydaları adi qaydada qalır (çağıran hissə onları ayrıca yoxlayır)."""
        q = f.get("data_query")
        try:
            import api_data as A
            canonical = A.canonical_url(q)
            query = A.normalize_query(q)
        except Exception as e:
            self.bad("API SORĞUSU İŞLƏMƏDİ: %s, %s. data_query-ni api_data.py çıxışındakı kimi yazın" % (label, e))
            return False
        if str(query.get("period", "")).strip() != str(f.get("period", "")).strip():
            self.bad("API SORĞUSU DÖVRƏ UYĞUN DEYİL: %s, data_query.period \"%s\", tapıntı period \"%s\"; "
                     "dövrü eyniləşdirin" % (label, query.get("period"), f.get("period")))
            return False
        f_country = str(f.get("country", "")).strip().upper()
        if len(f_country) == 3:
            try:
                f_country = A.iso3_to_iso2(f_country)
            except Exception:
                pass
        try:
            q_country = A.query_country_iso2(query)
        except Exception as e:
            self.bad("API ÖLKƏ KODU TANINMIR: %s, %s. Kodu scripts/api_data.py-dəki ISO2↔ISO3 cədvəlinə əlavə edin"
                     % (label, e))
            return False
        if not f_country or q_country != f_country:
            self.bad("API SORĞUSU ÖLKƏYƏ UYĞUN DEYİL: %s, sorğu ölkəsi %s, tapıntı country \"%s\" (ISO2); "
                     "ölkəni eyniləşdirin" % (label, q_country, f.get("country")))
            return False
        source_url = str(strip_text_fragment(str(f.get("source_url", "")).strip()))
        if source_url != canonical:
            self.bad("API SORĞUSU URL-Ə UYĞUN DEYİL: %s, source_url \"%s\" olmalıdır (api_data.py çıxışındakı "
                     "kanonik URL), yazılıb \"%s\"" % (label, canonical, source_url))
            return False
        try:
            url2, api_value, api_label = A.run_query(query)
        except Exception as e:
            self.bad("API SORĞUSU İŞLƏMƏDİ: %s, %s (%s)" % (label, e, canonical))
            return False
        if url2 != canonical:
            self.bad("API SORĞUSU URL-Ə UYĞUN DEYİL: %s, adapter \"%s\" qaytardı, \"%s\" gözlənirdi" % (label, url2, canonical))
            return False
        if not api_value_matches(f, api_value):
            self.bad("API DƏYƏRİ UYĞUN DEYİL: %s = %s, API cavabı %s (%s). Dəyəri və ya data_query-ni düzəldin"
                     % (label, f.get("value"), api_value, api_label))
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
        status, text, note, raw = self.page(f.get("source_url", ""), render=f.get("render") == "js")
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
            return
        try:
            w = _table_column_year_mismatch(f, text, raw, years)
        except Exception:
            w = None
        if w:
            self.col_warnings.append("%s = %s: %s" % (label, f.get("value"), w))

    def check_tier(self, label, item):
        """Səviyyəni yoxlayır; (səviyyə, 'siyahı'|'əsaslandırma') və ya (None, None)."""
        t = item.get("source_tier")
        if isinstance(t, bool) or not isinstance(t, int) or not 1 <= t <= 6:
            self.bad("MƏNBƏ SƏVİYYƏSİ YOXDUR (source_tier 1–6 lazımdır): %s" % label)
            return None, None
        url = item.get("source_url", "")
        host = host_of(url)
        final = FINAL_URL.get(url) or FINAL_URL.get(strip_text_fragment(url))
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


def api_value_matches(f, api_value):
    """API xanası tapıntı dəyərinə uyğun gəlirmi.

    Görünən `value` vahidin miqyas sözləri ilə (`mlrd`, `mln`, ...) birgə API dəyərinə, `value`-da yazılan
    onluqlara qədər yuvarlaqlaşdırılmış şəkildə uyğun gəlməlidir: 1.4123, "1,4" üçün keçir. `value_num` varsa o da
    API ilə eyni qaydada uyğun olmalıdır (API vahidində və ya `value`-nun vahidində) və yalnız `value`-nun
    birmənalı olmayan oxunuşlarını (məs. "1,234" = 1,234 və ya 1234) seçməyə kömək edir, `value`-nu əvəz etmir."""
    from decimal import Decimal, ROUND_HALF_UP
    try:
        api_dec = Decimal(str(api_value))
    except Exception:
        return False
    value_str = str(f.get("value", ""))
    nums = raw_numbers(value_str)
    if len(nums) != 1:
        return False
    sign = Decimal(-1) if re.match(r"\s*[-−–]\s*\d", to_ascii(value_str)) else Decimal(1)
    interps = []
    for c in canon(nums[0]):
        try:
            interps.append((Decimal(c) * sign, len(c.split(".")[1]) if "." in c else 0))
        except Exception:
            pass
    if not interps:
        return False
    scales = [Decimal(str(s)) for s in unit_scales(f.get("unit"))] or [Decimal(1)]
    vn = f.get("value_num")
    has_vn = isinstance(vn, (int, float)) and not isinstance(vn, bool)
    vn_dec = None
    if has_vn:
        try:
            vn_dec = Decimal(str(vn))
        except Exception:
            return False
    if len(interps) > 1:
        if not has_vn:
            return False   # "1,234" kimi birmənalı olmayan yazılış value_num-suz API ilə müqayisə oluna bilmir
        close = [(v, d) for v, d in interps
                 if any(abs(vn_dec - v * sc) <= (Decimal(10) ** -d) * abs(sc) for sc in scales)]
        if not close:
            return False
        interps = close

    def rounded_match(target, step):
        try:
            return (api_dec / step).quantize(Decimal("1"), rounding=ROUND_HALF_UP) * step == target
        except Exception:
            return False

    matched = []
    for val_dec, dec in interps:
        step = Decimal(10) ** -dec
        for sc in scales:
            if rounded_match(val_dec * sc, step * sc):
                matched.append((dec, sc))
    if not matched:
        return False
    if has_vn:
        # value_num da API ilə uyğun olmalıdır: API vahidində və ya value-nun vahidində (məs. mlrd), eyni onluqlarla
        return any(rounded_match(vn_dec, (Decimal(10) ** -dec) * sc) or
                   rounded_match(vn_dec * sc, (Decimal(10) ** -dec) * sc)
                   for dec, sc in matched)
    return True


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


SIDECARS = (".findings.json", ".coverage.json", ".critique.json", ".brief.json", ".src.md", ".factcheck.json", ".hypotheses.json", ".angles.json", ".brainstorm.json", ".claims.json", ".attribution.json", ".readings.json")

# ---------- token rejimi: hesabat <ad>.src.md-dən yaradılır, rəqəmlər tapıntılardan gəlir ----------
# Regex istisnaları ilə mətn skanı beş müstəqil tənqid dövrəsində hər dəfə yeni boşluq verdi. Token rejimində
# qayda sadədir: mənbə mətnində token xaricində rəqəm olmur (il, ISO tarix, siyahı nömrəsi istisna).
F_TOKEN = re.compile(r"\{\{\s*f\s*:\s*([\w.-]+)\s*\}\}")
N_TOKEN = re.compile(r"\{\{\s*n\s*:\s*([^{}\n]{1,80}?)\s*\}\}")
FU_TOKEN = re.compile(r"\{\{\s*fu\s*:\s*([\w.-]+)\s*\}\}")          # dəyər + vahid tapıntıdan
Y_TOKEN = re.compile(r"\{\{\s*y\s*:\s*([^{}\n]{1,40}?)\s*\}\}")       # il, dövr, tarix
KT_TOKEN = re.compile(r"\{\{\s*key_table(?:\s*:\s*(\w+))?\s*\}\}")   # əsas rəqəmlər cədvəli tapıntılardan
HYP_TOKEN = re.compile(r"\{\{\s*hypotheses(?:\s*:\s*(\w+))?\s*\}\}")   # hipotezlər cədvəli hypotheses.json-dan
ANGLE_TOKEN = re.compile(r"\{\{\s*angles(?:\s*:\s*(\w+))?\s*\}\}")   # yanaşmalar cədvəli angles.json-dan
SEARCH_TOKEN = re.compile(r"\{\{\s*search_appendix(?:\s*:\s*(\w+))?\s*\}\}")   # axtarış jurnalı əlavəsi
CAV_TOKEN = re.compile(r"\{\{\s*caveats(?:\s*:\s*(\w+))?\s*\}\}")   # məhdudiyyətlər siyahısı tapıntılardan + attribution sidecar-dan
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
       r"|два|две|три|четыре|пять|шесть|семь|восемь|девять|одиннадцать|двенадцать|тринадцать|четырнадцать|пятнадцать|шестнадцать|семнадцать|восемнадцать|девятнадцать|двести|триста|четыреста|пятьсот|шестьсот|семьсот|восемьсот|девятьсот|тысяч\w*|десять|двадцать|тридцать|сорок|пятьдесят|шестьдесят|семьдесят|восемьдесят|девяносто|сто)")
SPELLED_Q = re.compile(r"(?i)(?<![\w-])(%s(?:[\s-]+(?:and\s+)?%s)*)\s+((?:faiz\w*|percent\w*|per cent|процент\w*|yüzde|milyon\w*|milyard\w*|million\w*|billion\w*|trillion\w*|mln|mlrd"
                       r"|миллион\w*|миллиард\w*|manat\w*|манат\w*|доллар\w*|рубл\w*|евро|(?:(?:ABŞ|US)\s+)?dollar\w*|%%|azn|usd|eur|lari|ten[gq]e|euros?|pounds|avro|rubl\w*|lir[aə]\w*))(?![\w])"
                       r"|(?<![\w-])(?:yüzdə|yüzde)\s+%s(?:\s+%s)*(?![\w])" % (_NW, _NW, _NW, _NW))
_ENGLISH_RE = re.compile(r"(?i)\b(?:the|of|is|are|and|based|depends?|relies|rely|to|for)\b")


def spelled_quantities(t):
    """Sözlə yazılmış kəmiyyətlər ("altmış iki faiz"). Kəmiyyət olmayanlar: "bir manat = ..." (məzənnə vahidi), vahidin miqyası
    ("min manatla", "в тысячах рублей"), ingiliscə "on" ("based on dollar quotes")."""
    out = []
    for m in SPELLED_Q.finditer(t):
        g, n, u = m.group().strip(), (m.group(1) or "").lower(), (m.group(2) or "").lower()
        if n in ("bir", "one", "один") and not _SCALE_RE.match(" " + u):
            continue
        if n.startswith("тысяч") and " " not in n or (n in ("min", "bin", "thousand") and re.search(r"(?:l[aəe]|s)$", u)):
            continue
        if re.fullmatch(r"min|bin|thousand", n) and re.search(r"\x00\s*$", t[:m.start()]):
            continue   # "{{f:x}} min manat": miqyas tapıntı dəyərinin davamıdır
        if n == "on" and re.fullmatch(r"euros?|dollars?|percent\w*|per cent|[mbt]r?illions?|pounds", u) and _ENGLISH_RE.search(t[max(0, m.start() - 60):m.end() + 40]):
            continue
        out.append(g)
    return out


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
    fc = Path(fc)
    data = fc.read_bytes()
    if fc.name.endswith(".attribution.json"):
        # Hökmlər hansı iddialara (cümlə + sitat + dəyər) verilibsə, qəbz o claims.json-a da bağlıdır: tapıntı dəyişib
        # extract_claims yenidən işlədilsə, köhnə "supported" hökmü yeni sübuta keçmir, judge yenidən çağırılmalıdır.
        cl = fc.with_name(fc.name[:-len(".attribution.json")] + ".claims.json")
        data += b"\0claims\0" + (cl.read_bytes() if cl.exists() else b"")
    return hmac.new(_receipt_key(), data, "sha256").hexdigest()


def factcheck_receipt(fc):
    receipt_path(fc).write_text(_mac(fc), encoding="utf-8")


def attribution_receipt(fc):
    """attribution.json üçün də eyni qəbz (hook yalnız attribution-judge-in Write-ına verir)."""
    receipt_path(fc).write_text(_mac(fc), encoding="utf-8")


def _critique_payload(cp):
    """critique.json-un TƏNQİDÇİYƏ aid hissəsi: fərziyyələr, əks mövqe, etirazların mətni və ciddiliyi.
    response / response_note sahələrini hesabatın müəllifi doldurur, ona görə imzaya daxil deyil."""
    try:
        d = json.loads(Path(cp).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return b""
    if not isinstance(d, dict):
        return b""
    objs = [{"text": o.get("text"), "severity": o.get("severity")}
            for o in (d.get("objections") if isinstance(d.get("objections"), list) else []) if isinstance(o, dict)]
    payload = {"author": d.get("author"), "assumptions": d.get("assumptions"),
               "counter_case": d.get("counter_case"), "objections": objs}
    return json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8")


def critique_receipt(cp):
    """Hook critic subagentinin Write/Edit-inə qəbz verir (Fable memarlıq rəyi #7: author: critic öz-özünə elan idi)."""
    import hmac
    receipt_path(cp).write_text(hmac.new(_receipt_key(), b"critique\0" + _critique_payload(cp), "sha256").hexdigest(),
                                encoding="utf-8")


def critique_receipt_ok(cp):
    import hmac
    try:
        got = receipt_path(cp).read_text(encoding="utf-8").strip()
    except OSError:
        return False
    return hmac.compare_digest(got, hmac.new(_receipt_key(), b"critique\0" + _critique_payload(cp), "sha256").hexdigest())


def _readings_mac(rp):
    """İmza fayl adına da bağlıdır: birmənalı sualın imzalı faylı başqa hesabata köçürülə bilməz (müstəqil rəy, 0.13.0)."""
    import hmac
    return hmac.new(_receipt_key(), b"readings\0" + Path(rp).name.encode("utf-8", "surrogatepass") + b"\0" + RD.payload(rp), "sha256").hexdigest()


def readings_receipt(rp):
    """Hook question-interpreter subagentinin Write-ına qəbz verir; imza yalnız yorumçunun hissəsini əhatə edir (readings.payload)."""
    receipt_path(rp).write_text(_readings_mac(rp), encoding="utf-8")


def readings_receipt_ok(rp):
    import hmac
    try:
        got = receipt_path(rp).read_text(encoding="utf-8").strip()
    except OSError:
        return False
    return hmac.compare_digest(got.encode("utf-8"), _readings_mac(rp).encode("ascii"))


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
    _bind = lambda k, v: norm_text(str(strip_text_fragment(v or "") if k == "source_url" else v or ""))
    ok = 0
    for f in keyf:
        fid, lab = str(f.get("id") or ""), f.get("indicator", "?")
        x = by.get(fid) if fid else None
        if not fid:
            R.bad("ƏSAS TAPINTININ id-si YOXDUR: %s (fakt yoxlaması id ilə bağlanır)" % lab)
        elif x is None:
            R.bad("FAKT YOXLANMAYIB: %s (id \"%s\" factcheck.json-da yoxdur)" % (lab, fid))
        elif [k for k in FC_BIND if _bind(k, x.get(k)) != _bind(k, f.get(k))]:
            diff = [k for k in FC_BIND if _bind(k, x.get(k)) != _bind(k, f.get(k))]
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


# ---------- cümlə-sübut (attribution) yoxlaması: claims.json + attribution.json ----------
ATTR_VERDICTS = ("supported", "partial", "unsupported")


def _sidecar_list(data, keys):
    """claims/attribution faylı siyahı və ya {keys[0]: [...]} ola bilər."""
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for k in keys:
            if isinstance(data.get(k), list):
                return data.get(k)
    return None


def _attr_norm_claim(c):
    if not isinstance(c, dict):
        return None
    ev = []
    for e in (c.get("evidence") if isinstance(c.get("evidence"), list) else []):
        if isinstance(e, dict):
            ev.append((str(e.get("id") or ""),) + tuple(
                norm_text(str(strip_text_fragment(str(e.get(k) or "")))) if k == "source_url"
                else norm_text(str(e.get(k) or "")) for k in
                ("indicator", "value", "unit", "period", "country", "quote", "source_url")))
    return (str(c.get("cid") or ""), re.sub(r"\s+", " ", str(c.get("sentence") or "")).strip(),
            tuple(str(x) for x in (c.get("findings") or [])), tuple(ev))


_CTX_WORD_RE = re.compile(r"[^\W\d_]{4,}")


def _ctx_norm(t):
    return re.sub(r"\s+", " ", str(t or "")).strip().casefold()


def _ctx_differs(exp_c, got_c, page_text=None):
    """claims.json-dakı page_context əl ilə dəyişdirilibmi (hakimi aldatmaq üçün).
    Struktur sahələri (title, heading, table_header) dəqiq tutuşdurulur. Ətraf mətn (before/after) isə canlı
    yoxlamada arxiv yenidən yazıldığı üçün dəyişə bilər (tarix, saat, sayğac): orada yalnız claims-dəki
    4+ hərfli sözlərin səhifənin indiki mətnində olub-olmadığı yoxlanır. Rəqəm/saat dəyişikliyi uyğunsuzluq
    sayılmır; "Gürcüstan" yerinə "Azərbaycan" yazmaq sayılır. Yalnız hər iki tərəfdə kontekst varsa müqayisə olunur."""
    exp_ev = exp_c.get("evidence") if isinstance(exp_c, dict) and isinstance(exp_c.get("evidence"), list) else []
    got_ev = got_c.get("evidence") if isinstance(got_c, dict) and isinstance(got_c.get("evidence"), list) else []
    for e_exp, e_got in zip(exp_ev, got_ev):
        if not (isinstance(e_exp, dict) and isinstance(e_got, dict)):
            continue
        p_exp, p_got = e_exp.get("page_context"), e_got.get("page_context")
        if p_exp is None or p_got is None:
            continue
        if not isinstance(p_exp, dict) or not isinstance(p_got, dict):
            if p_exp != p_got:
                return True
            continue
        for k in ("title", "heading", "table_header_row"):
            if _ctx_norm(p_exp.get(k)) != _ctx_norm(p_got.get(k)):
                return True
        hay = _ctx_norm(" ".join(str(p_exp.get(k) or "") for k in ("before", "after", "title", "heading", "table_header_row")))
        if page_text is not None:
            hay += " " + _ctx_norm(page_text(e_exp.get("source_url")) or "")
        hay_words = set(_CTX_WORD_RE.findall(hay))
        for k in ("before", "after"):
            for w in _CTX_WORD_RE.findall(_ctx_norm(p_got.get(k))):
                if w not in hay_words:
                    return True
    return False


def check_attribution(R, stem, findings, src_text):
    """Token rejimində cümlə↔sitat məna yoxlaması (factcheck nümunəsi ilə): claims.json src-dən
    yenidən çıxarılan iddialarla müqayisə olunur (köhnədirsə rədd), attribution.json qəbzli
    olmalıdır və əsas tapıntılı hər cümlə üçün hökm olmalıdır. `unsupported` əsas cümlədə rədd
    səbəbidir, `partial` və əsas olmayan tapıntılardakı `unsupported` keyfiyyət xülasəsinə
    "insan baxmalıdır" kimi düşür. Qaytarır: {"claims", "key_claims", "supported", "manual"}."""
    info = {"claims": 0, "key_claims": 0, "supported": 0, "key_ok": 0, "manual": []}
    import extract_claims as _ec
    expected = _ec.extract_claims(src_text, findings, snap_dir=SNAP_DIR)
    info["claims"] = len(expected)
    by_fid = {str(f.get("id")): f for f in findings if isinstance(f, dict) and f.get("id") not in (None, "")}
    key_ids = {c["cid"] for c in expected if any((by_fid.get(fid) or {}).get("key") for fid in c["findings"])}
    info["key_claims"] = len(key_ids)
    cpath = Path(str(stem) + ".claims.json")
    if not cpath.exists():
        R.bad("İDDİA FAYLI YOXDUR: %s. Cümlə-sübut yoxlaması məcburidir: extract_claims.py-ni işlət "
              "(python3 \"${CLAUDE_PLUGIN_ROOT}/scripts/extract_claims.py\" reports/<ad>.src.md), "
              "sonra attribution-judge-i çağır" % cpath.name)
        return info
    try:
        filed = _sidecar_list(json.loads(cpath.read_text(encoding="utf-8")), ("claims", "sentences"))
    except ValueError as e:
        R.bad("claims.json oxunmadı: %s. extract_claims.py-ni yenidən işlət" % e)
        return info
    if filed is None:
        R.bad("claims.json yanlış formadadır ([{...}] və ya {\"claims\": [...]} olmalıdır). "
              "extract_claims.py-ni yenidən işlət")
        return info
    exp_norm = [_attr_norm_claim(c) for c in expected]
    got_norm = [_attr_norm_claim(c) for c in filed]
    stale_at = next((i for i, (a, b) in enumerate(zip(exp_norm, got_norm)) if a != b), None)
    if stale_at is None and len(exp_norm) != len(got_norm):
        stale_at = min(len(exp_norm), len(got_norm))
    if stale_at is not None:
        cid = expected[stale_at]["cid"] if stale_at < len(expected) else (str((filed[stale_at] or {}).get("cid")) if stale_at < len(filed) and isinstance(filed[stale_at], dict) else "?")
        R.bad("İDDİALAR KÖHNƏDİR: %s (claims.json src.md-dəki cümlələrlə uyğun gəlmir, ilk fərq %s). "
              "extract_claims.py-ni yenidən işlət və attribution-judge-i yenidən çağır" % (cpath.name, cid))
        return info
    _page_cache = {}

    def _page_text(url):
        if url not in _page_cache:
            snap = _ec._load_snapshot(SNAP_DIR, url, False) if SNAP_DIR is not None and url else None
            if snap is None and SNAP_DIR is not None and url:
                snap = _ec._load_snapshot(SNAP_DIR, url, True)
            _page_cache[url] = (snap or {}).get("text") or ""
        return _page_cache[url]
    ctx_at = next((i for i, (a, b) in enumerate(zip(expected, filed)) if _ctx_differs(a, b, _page_text)), None)
    if ctx_at is not None:
        R.bad("İDDİALAR KÖHNƏDİR: %s (claims.json-dakı səhifə konteksti arxivlə uyğun gəlmir, ilk fərq %s). "
              "extract_claims.py-ni yenidən işlət və attribution-judge-i yenidən çağır" % (cpath.name, expected[ctx_at]["cid"]))
        return info
    apath = Path(str(stem) + ".attribution.json")
    if not apath.exists():
        if key_ids:
            R.bad("CÜMLƏ-SÜBUT HÖKMLƏRİ YOXDUR: %s. verified-research:attribution-judge-i çağır; "
                  "o hər əsas tapıntılı cümlə üçün hökmü bu fayla yazır" % apath.name)
        return info
    try:
        adata = json.loads(apath.read_text(encoding="utf-8"))
    except ValueError as e:
        R.bad("attribution.json oxunmadı: %s" % e)
        return info
    if not receipt_ok(apath):
        R.bad("CÜMLƏ-SÜBUT HÖKMLƏRİ ATTRIBUTION-JUDGE-DƏN DEYİL: %s attribution-judge subagentinin Write aləti ilə "
              "yazılmayıb, sonra dəyişib və ya hökmdən sonra claims.json yenilənib (sübut dəyişib). Faylı özün yazma və dəyişmə; verified-research:attribution-judge-i "
              "yenidən çağır" % apath.name)
        return info
    verdicts = _sidecar_list(adata, ("verdicts", "checked", "attribution", "judgements", "judgments"))
    if verdicts is None:
        R.bad("attribution.json yanlış formadadır ({\"verdicts\": [...]} olmalıdır)")
        return info
    exp_by_cid = {c["cid"]: c for c in expected}
    by_cid, dups = {}, []
    for v in verdicts:
        if isinstance(v, dict) and str(v.get("cid") or ""):
            cid = str(v["cid"])
            if cid in by_cid:
                dups.append(cid)
            by_cid.setdefault(cid, v)
    for cid in dict.fromkeys(dups):
        R.bad("CÜMLƏ-SÜBUT HÖKMÜ TƏKRARLANIR: %s" % cid)
    for cid in by_cid:
        if cid not in exp_by_cid:
            R.bad("CÜMLƏ-SÜBUT HÖKMÜNÜN CİD-Sİ İDDİAYA AİD DEYİL: %s" % cid)
    R.lines.append("[cümlə-sübut yoxlaması]")
    for c in expected:
        cid, is_key = c["cid"], c["cid"] in key_ids
        lab = '%s ("%s")' % (cid, re.sub(r"\s+", " ", c["sentence"])[:100])
        v = by_cid.get(cid)
        if v is None:
            if is_key:
                R.bad("CÜMLƏ-SÜBUT HÖKMÜ YOXDUR: %s. Əsas tapıntılı cümlə üçün attribution-judge hökmü lazımdır" % lab)
            else:
                info["manual"].append("%s (əsas olmayan tapıntı): hökm yoxdur, cümlə yoxlanmayıb — %s" % (cid, c["sentence"]))
            continue
        bind_miss = []
        if re.sub(r"\s+", " ", str(v.get("sentence") or "")).strip() != re.sub(r"\s+", " ", c["sentence"]).strip():
            bind_miss.append("sentence")
        if [str(x) for x in (v.get("findings") or [])] != [str(x) for x in c["findings"]]:
            bind_miss.append("findings")
        if bind_miss:
            R.bad("CÜMLƏ-SÜBUT HÖKMÜ KÖHNƏDİR: %s. Hökmdə köçürülməyib və ya dəyişib: %s; "
                  "attribution-judge-i yenidən çağır" % (lab, ", ".join(bind_miss)))
            continue
        verdict = str(v.get("verdict") or "").strip().lower()
        reason = str(v.get("reason") or v.get("note") or "").strip()
        if verdict not in ATTR_VERDICTS:
            R.bad("CÜMLƏ-SÜBUT HÖKMÜ TANINMIR: %s, hökm \"%s\" (supported / partial / unsupported olmalıdır)" % (lab, v.get("verdict")))
            continue
        if verdict in ("partial", "unsupported") and not reason:
            R.bad("CÜMLƏ-SÜBUT HÖKMÜ SƏBƏBSİZDİR: %s, \"%s\" hökmü üçün bir cümləlik səbəb yazılmalıdır" % (lab, verdict))
            continue
        if verdict == "supported":
            info["supported"] += 1
            if is_key:
                info["key_ok"] += 1
        elif verdict == "partial":
            if is_key:
                info["key_ok"] += 1
            info["manual"].append("%s: partial — %s. Səbəb: %s" % (cid, c["sentence"], reason))
        elif is_key:
            R.bad("CÜMLƏ-SÜBUT UYUĞUNSUZLUĞU: %s, hökm \"unsupported\": %s. Cümləni düzəlt və ya yumşalt, "
                  "sonra attribution-judge-i yenidən çağır" % (lab, reason))
        else:
            info["manual"].append("%s (əsas olmayan tapıntı): unsupported — %s. Səbəb: %s" % (cid, c["sentence"], reason))
    if key_ids and info["key_ok"] == len(key_ids):
        R.ok("%d əsas tapıntılı cümlənin cümlə-sübut əlaqəsi attribution-judge tərəfindən yoxlanıb" % len(key_ids))
    return info


GAPS_TOKEN = re.compile(r"\{\{\s*gaps(?:\s*:\s*(\w+))?\s*\}\}")   # boşluqlar cədvəli coverage.json-dan
GAPS_HEAD = {"az": ("Bölmə", "Status", "Harada axtarıldı", "Dillər", "qismən", "tapılmadı", "Bütün bölmələr üzrə data tapıldı."),
             "en": ("Section", "Status", "Where searched", "Languages", "partial", "not found", "Data was found for all sections."),
             "ru": ("Раздел", "Статус", "Где искали", "Языки", "частично", "не найдено", "Данные найдены по всем разделам."),
             "tr": ("Bölüm", "Durum", "Nerede arandı", "Diller", "kısmi", "bulunamadı", "Tüm bölümler için veri bulundu.")}


def gap_items(coverage):
    items = (coverage or {}).get("items") if isinstance(coverage, dict) else None
    return [(k, v) for k, v in (items or {}).items() if isinstance(v, dict) and v.get("status") in ("partial", "not_found")]


def check_search_refs(R, key, item, report_path, where="coverage.json"):
    """Token rejimində not_found/partial bəndi axtarış jurnalına istinad etməlidir (ən azı 2 dil)."""
    refs = [str(x).strip() for x in _lst(item.get("searched_refs")) if str(x).strip()]
    if not refs:
        R.bad("AXTARIŞ JURNALI İSTİNADI YOXDUR: %s tapılmayıb və ya natamamdır; %s-da "
              "\"searched_refs\": [\"S1\", \"S2\"] yaz (searx_search.py hər axtarışı "
              "research-data/search-log.jsonl-a yazır və sid çap edir)" % (key, where))
        return
    log_path = SL.resolve_log_path(report_path)
    if log_path is None or not Path(log_path).exists():
        R.bad("AXTARIŞ JURNALI YOXDUR: %s. not_found/partial bəndləri üçün research-data/search-log.jsonl lazımdır. "
              "Axtarışı searx_search.py ilə et — hər çağırış jurnala avtomatik yazılır "
              "(VERIFIED_RESEARCH_SEARCH_LOG=off söndürür; mühit dəyişəni ilə yol dəyişir)"
              % (log_path or "research-data/search-log.jsonl"))
        return
    entries = SL.read_log(log_path)
    by_sid = {str(e.get("sid")): e for e in entries}
    missing = [r for r in refs if r not in by_sid]
    if missing:
        R.bad("AXTARIŞ JURNALINDA İSTİNAD YOXDUR: %s -> %s. search-log.jsonl-da bu sid-lər tapılmadı "
              "(mövcud: %s). searx_search.py çıxışındakı sid-i searched_refs-ə yaz"
              % (key, ", ".join(missing), ", ".join(sorted(by_sid)) or "yoxdur"))
        return
    # Eyni sorğu iki dil etiketi ilə (və ya bir girişdə dil siyahısı ilə) iki dil sayılmır:
    # ən azı 2 FƏRQLİ sorğu, hər biri ayrı dildə olmalıdır.
    by_query = {}
    for r in refs:
        e = by_sid[r]
        qn = re.sub(r"\s+", " ", str(e.get("query") or r)).strip().casefold()
        by_query.setdefault(qn, set()).update(SL.languages_of(e))
    langs = set()
    for v in by_query.values():
        langs |= v
    qsets = list(by_query.values())
    two_ok = any(l1 != l2 for i, a in enumerate(qsets) for b in qsets[i + 1:] for l1 in a for l2 in b)
    if not two_ok:
        langs = set(list(langs)[:1]) if langs else langs
    if len(langs) < 2:
        R.bad("AXTARIŞ JURNALINDA DİL AZDIR: %s üçün istinad edilən axtarışlar (%s) yalnız %d fərqli dildədir "
              "(%s); not_found/partial üçün ən azı 2 dildə axtarış et və müvafiq sid-ləri searched_refs-də göstər"
              % (key, ", ".join(refs), len(langs), ", ".join(sorted(langs)) or "yoxdur"))


def gaps_table(coverage, lang="az"):
    """Tapılmayan və qismən tapılan bölmələr: hesabatda əl ilə yox, coverage.json-dan yaranır (heç biri gizlənə bilməz)."""
    h = GAPS_HEAD.get(lang, GAPS_HEAD["en"])
    gi = gap_items(coverage)
    if not gi:
        return h[6]
    cell = lambda x: re.sub(r"\s+", " ", str(x or "")).replace("|", "/").strip()
    rows = ["| %s |" % " | ".join(h[:4]), "|---|---|---|---|"]
    for k, v in gi:
        langs = ", ".join(cell(x) for x in _lst(v.get("languages")))
        if str(v.get("languages_note", "")).strip():
            langs = (langs + "; " if langs else "") + cell(v["languages_note"])
        rows.append("| %s | %s | %s | %s |" % (cell(k), h[4] if v["status"] == "partial" else h[5],
                                               "; ".join(cell(x) for x in _lst(v.get("searched"))), langs))
    return "\n".join(rows)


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


# İndeksin bazası: "= 100"-dən dərhal əvvəl il və ya "əvvəlki il / baza ili / previous year" ifadəsi. Əvvəlki versiya sahənin
# istənilən yerində "baza"/"base" sözünü axtarırdı və "bazar həcmi = 100 mln" keçirdi (müstəqil rəy, 4-cü dövrə).
INDEX_BASE_BEFORE = re.compile(
    r"(?i)(?:(?<!\d)(?:19|20)\d\d|əvvəlki il|ötən il|baza ili|bazis ili|previous year|prior year|base year|base period|"
    r"предыдущ\w* год\w*|базисн\w* год\w*|önceki yıl|geçen yıl|baz yıl\w*|Vorjahr\w*|Basisjahr|ano anterior|tahun sebelumnya)\s*=\s*$")


def field_digit_ok(d, text, f):
    """Sahədəki rəqəm iddia deyil: maddə/kod nömrəsidir ("m. 98", "HS 0901") və ya tapıntının öz sitatında var ("1 iş günü")."""
    t = str(text or "")
    occ = list(re.finditer(r"(?<![\d.,])" + re.escape(d) + r"(?![\d])", t))
    # hər görünüş ayrıca əsaslandırılmalıdır: bir "2015=100" sahədəki başqa "= 100 mlrd"-i keçirməməlidir (müstəqil rəy)
    # indeksin bazası ("əvvəlki il = 100", "2015=100") iddia deyil, göstəricinin adıdır (real sessiya, 0.11.2)
    if occ and all(CODE_BEFORE.search(t[:m.start()]) or (d == "100" and INDEX_BASE_BEFORE.search(t[:m.start()]))
                   for m in occ):
        return True
    src = " ".join(str(f.get(k) or "") for k in ("quote", "context"))
    return bool(re.search(r"(?<![\d.,])" + re.escape(d) + r"(?![\d]|[.,]\d)", src))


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
        link_url = finding_source_url(f) if url else ""
        src = "[%s](%s)" % (host_of(url) or url, link_url) if url else (h[4] if f.get("type") == "estimate" else "—")
        rows.append("| %s | %s | %s | %s |" % (cell(f.get("indicator")), val, cell(f.get("period")), src))
    return "\n".join(rows)


HYP_HEAD = {
    "az": ("Hipotez", "Növ", "Proqnoz", "Sınaq", "Nəticə", "Hökm"),
    "en": ("Hypothesis", "Kind", "Prediction", "Test", "Result", "Verdict"),
    "ru": ("Гипотеза", "Вид", "Прогноз", "Проверка", "Результат", "Вердикт"),
    "tr": ("Hipotez", "Tür", "Öngörü", "Test", "Sonuç", "Karar"),
}


def read_hypotheses(stem):
    """reports/<ad>.hypotheses.json -> dict və ya None (pozuq/fayl yoxdursa)."""
    try:
        d = json.loads(Path(str(stem) + ".hypotheses.json").read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else None
    except (OSError, ValueError):
        return None


def _expect_holds(value, expect):
    """expect: '> 0', '< 5', '>= 1.1', '<= 2', 'between 2 and 5'. True/False və ya None (pozuq)."""
    t = to_ascii(str(expect or "")).replace("≥", ">=").replace("≤", "<=").strip()
    m = re.fullmatch(r"(>=|<=|>|<)\s*(-?\d+(?:[.,]\d+)?)", t)
    m2 = re.fullmatch(r"(?i)between\s+(-?\d+(?:[.,]\d+)?)\s+and\s+(-?\d+(?:[.,]\d+)?)", t)
    if m:
        op, x = m.group(1), float(m.group(2).replace(",", "."))
        return {">": value > x, "<": value < x, ">=": value >= x, "<=": value <= x}[op]
    if m2:
        lo, hi = (float(x.replace(",", ".")) for x in m2.groups())
        return lo <= value <= hi
    return None


def _hyp_sourcing_values(findings):
    vals = []
    for f in findings:
        if isinstance(f, dict) and f.get("value") not in (None, ""):
            for raw in raw_numbers(str(f.get("value"))):
                for c in canon(raw):
                    try:
                        vals.append(float(c))
                    except ValueError:
                        pass
    return vals


def _hyp_normalized(calc):
    """calc mətnini AST/safe_calc üçün normallaşdır: × ÷ − -> * / - (və ^ -> **, safe_calc kimi)."""
    s = to_ascii(str(calc))
    return s.replace("×", "*").replace("÷", "/").replace("−", "-").replace("^", "**")


def _hyp_additive_consts(calc):
    """Toplama/çıxmada birbaşa operand olan sabitlər ("5.0 - 7.4 + 100", "+ -100", "+ 10*10"):
    sınağı istənilən nəticəyə itələyə bilər. Unary işarə və sabit-altifadə literalları da daxildir.
    Oxunmayan calc üçün [] qaytarır; _hyp_calc onu ayrıca rədd edir (keçib getmir)."""
    import ast
    out = []
    try:
        tree = ast.parse(_hyp_normalized(calc), mode="eval")
    except (SyntaxError, ValueError, MemoryError):
        return out
    for node in ast.walk(tree):
        if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub)):
            for side in (node.left, node.right):
                s = side
                while isinstance(s, ast.UnaryOp) and isinstance(s.op, (ast.UAdd, ast.USub)):
                    s = s.operand
                if isinstance(s, ast.Constant) and isinstance(s.value, (int, float)) and not isinstance(s.value, bool):
                    out.append(abs(float(s.value)))
                elif isinstance(s, ast.BinOp):
                    # "+ 10*10" / "+ 1000/10": toplanan sabitdən ibarət alt ifadənin literalları
                    lits_n = [c for c in ast.walk(s) if isinstance(c, ast.Constant)
                              and isinstance(c.value, (int, float)) and not isinstance(c.value, bool)]
                    other = [c for c in ast.walk(s) if not isinstance(c, (ast.Constant, ast.BinOp, ast.UnaryOp,
                                                                          ast.operator, ast.unaryop, ast.Expression))]
                    if lits_n and not other:
                        out.extend(abs(float(c.value)) for c in lits_n)
    return out


def _hyp_unit_scale(f):
    """Tapıntının vahid miqyası (mlrd=1e9, mln=1e6, min=1e3; miqyas sözü yoxdursa 1).

    Kütlə vahidləri kq-a görə nisbi miqyaslanır (ton=1000 kq, qram=0.001 kq), ona görə
    "7.4 ton * 1000" ilə "5000 kq" eyni miqyasda müqayisə oluna bilir."""
    scales = unit_scales((f or {}).get("unit"))
    scale = float(scales[0]) if scales else 1.0
    toks = _unit_tokens((f or {}).get("unit"))
    if any(t == "t" or t.startswith("ton") or t.startswith("тонн") for t in toks):
        scale *= 1000.0
    elif any(t in ("g", "q") or t.startswith(("gram", "qram")) for t in toks):
        scale *= 0.001
    return scale


_SUBANNUAL_RE = re.compile(
    r"\b(?:ayl[ıi]q|aylar[ıi]|monthly|per\s+month|a\s+month|/\s*(?:ay|month|mo)\b|r[üu]bl[üu]k|quarterly|"
    r"per\s+quarter|h[əe]ft[əe]lik|weekly|per\s+week|g[üu]nd[əe]lik|daily|per\s+day|a\s+day|/\s*(?:g[üu]n|day)\b|"
    r"saatl[ıi]q|hourly|per\s+hour|/\s*(?:saat|hour|h)\b|ежемесячн|месячн|в\s+месяц|квартал|недел|в\s+день|суточн)",
    re.I)
_SUBANNUAL_PERIOD_RE = re.compile(r"(?:19|20)\d{2}\s*-?\s*(?:M?\d{1,2}\b|Q[1-4]|[1-4]Q|W\d{1,2}|\d{2}-\d{2})", re.I)


def _is_subannual(f):
    """Tapıntı aydan/rübdən/həftədən/gündən kiçik dövrə aiddirmi (vaxt sabiti ×12, ×365 yalnız onda məna verir)."""
    if not isinstance(f, dict):
        return False
    txt = " ".join(str(f.get(k) or "") for k in ("indicator", "unit", "period"))
    return bool(_SUBANNUAL_RE.search(txt) or _SUBANNUAL_PERIOD_RE.search(str(f.get("period") or "")))


def _hyp_calc(calc, findings, evidence=None):
    """(nəticə, xəta). safe_calc ilə hesablanır və AST üzərində yoxlanılır: hər ədəd proqnozun
    sübut tapıntılarının dəyərindən olmalı, ya da icazəli sabitdən — vurma/bölmədə 100 və ya 10^n,
    toplama/çıxmada yalnız bir dəfə 1 ("(7.4 / 5.0 - 1) * 100"). Sabitlərdən ibarət alt ifadələr,
    sabitə unary +/- və qüvvət rədd olunur; oxunmayan calc da rədd olunur (atlandırmır).
    Miqyaslanmış sübut (×1000^k və ya birbaşa ×1000) yalnız başqa tapıntının vahidinə çevirəndə olar.
    Adi formalar da keçir: vaxt sabitləri vurma/bölmədə (12, 4, 52, 365, 7, 24), orta ((a+b)/2),
    artım (a/b*100-100), faiz kəsri (12,5% tapıntısı üçün 0.125) və CAGR ((a/b)**(1/n)-1, n<=50)."""
    import ast, math

    def _close(a, b):
        return abs(a - b) <= 1e-6 * max(1.0, abs(a), abs(b))

    def _pow10(v):
        if v <= 0 or not math.isfinite(v):
            return False
        lg = math.log10(v)
        return abs(lg - round(lg)) <= 1e-9

    def _pow1000_ratio(r):
        if r <= 0 or not math.isfinite(r):
            return None
        k = round(math.log10(r) / 3.0)
        if k == 0 or not _close(r, 1000.0 ** k if abs(k) <= 100 else float("inf")):
            return None
        return k

    norm = _hyp_normalized(calc)
    result, lits, err = safe_calc(norm)
    if err:
        return None, "calc oxunmur (%s): %s" % (calc, err)
    try:
        tree = ast.parse(norm, mode="eval")
    except (SyntaxError, ValueError, MemoryError) as e:
        return None, "calc oxunmur (%s): %s" % (calc, getattr(e, "msg", type(e).__name__))
    pool = findings
    if evidence:
        ids = {str(e) for e in evidence}
        pool = [f for f in findings if isinstance(f, dict) and str(f.get("id")) in ids]
    entries = []   # (tapıntı, dəyər): canon-un bütün mənaları
    for f in pool:
        if isinstance(f, dict) and f.get("value") not in (None, ""):
            vn = f.get("value_num")
            vn_val = float(vn) if isinstance(vn, (int, float)) and not isinstance(vn, bool) \
                and math.isfinite(float(vn)) else None
            vn_scales = [1.0] + [float(s) for s in unit_scales(f.get("unit"))]
            for raw in raw_numbers(str(f.get("value"))):
                reads = []
                for c in canon(raw):
                    try:
                        reads.append(float(c))
                    except ValueError:
                        pass
                if vn_val is not None and reads:
                    # "7,400" (7400 və ya 7.4) kimi qeyri-müəyyən oxunuşu value_num birmənalılaşdırır;
                    # əks halda qarışıq miqyas sınağı yanlış oxunuşla keçə bilər (7400 mln - 4800000 min)
                    cons = [x for x in reads if any(_close(abs(vn_val), x * s) for s in vn_scales)]
                    if cons:
                        reads = cons
                entries.extend((f, x) for x in reads)

    def _matches(v):
        """Literalın uyğunlaşdığı (tapıntı, dəyər, nisbət) siyahısı: nisbət 1 = miqyassız sübut."""
        out = []
        for f, x in entries:
            if x == 0:
                if v == 0:
                    out.append((f, x, 1.0))
                continue
            r = v / x
            if _close(r, 1.0):
                out.append((f, x, 1.0))
            elif _pow1000_ratio(r) is not None:
                out.append((f, x, r))
            elif _close(r, 100.0) or _close(r, 0.01):
                out.append((f, x, r))   # faiz forması (12,5% -> 0.125): miqyas qaydası yenə yoxlayacaq
        return out

    parents = {}
    for node in ast.walk(tree):
        for ch in ast.iter_child_nodes(node):
            parents[ch] = node
    _ALLOWED = (ast.Expression, ast.BinOp, ast.UnaryOp, ast.Constant, ast.Add, ast.Sub, ast.Mult, ast.Div,
                ast.Pow, ast.UAdd, ast.USub, ast.Load)
    for n in ast.walk(tree):
        if not isinstance(n, _ALLOWED):
            return None, "calc-da icazəsiz ifadə var (%s): %s" % (type(n).__name__, calc)

    def _consts(node):
        return [c for c in ast.walk(node) if isinstance(c, ast.Constant)
                and isinstance(c.value, (int, float)) and not isinstance(c.value, bool)]

    def _contains_evidence(node):
        return any(_matches(float(c.value)) for c in _consts(node))

    def _is_const_val(node, val):
        return (isinstance(node, ast.Constant) and isinstance(node.value, (int, float))
                and not isinstance(node.value, bool) and _close(float(node.value), val))

    def _findings_in(node):
        out = []
        for c in _consts(node):
            for f, _x, _r in _matches(float(c.value)):
                if not any(f is o for o in out):
                    out.append(f)
        return out

    _calc_findings = _findings_in(tree)
    _has_subannual = any(_is_subannual(f) for f in _calc_findings)

    def _add_flatten(node, sign, out):
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
            _add_flatten(node.left, sign, out); _add_flatten(node.right, sign, out)
        elif isinstance(node, ast.BinOp) and isinstance(node.op, ast.Sub):
            _add_flatten(node.left, sign, out); _add_flatten(node.right, -sign, out)
        else:
            out.append((node, sign))

    _TIME_CONSTS = (4.0, 7.0, 12.0, 24.0, 52.0, 365.0)

    # CAGR: yalnız (a / b) ** (1 / n) forması, n kiçik müsbət tam (<= 50); başqa qüvvət rədd olunur
    _cagr_exp_divs, _cagr_exp_consts = set(), set()
    for pn in [n for n in ast.walk(tree) if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Pow)]:
        base, exp = pn.left, pn.right
        n_ok = (isinstance(exp.right, ast.Constant) and isinstance(exp.right.value, (int, float))
                and not isinstance(exp.right.value, bool)
                and float(exp.right.value).is_integer() and 1 <= float(exp.right.value) <= 50) \
            if isinstance(exp, ast.BinOp) and isinstance(exp.op, ast.Div) else False
        if not (isinstance(base, ast.BinOp) and isinstance(base.op, ast.Div)
                and _contains_evidence(base.left) and _contains_evidence(base.right)
                and isinstance(exp, ast.BinOp) and isinstance(exp.op, ast.Div)
                and _is_const_val(exp.left, 1.0) and n_ok):
            return None, "calc-da qüvvət yalnız CAGR formasında ola bilər ((a/b)**(1/n)-1): %s" % calc
        n_val = float(exp.right.value)
        top_ys = {int(y) for f in _findings_in(base.left) for y in _period_years(f)}
        bot_ys = {int(y) for f in _findings_in(base.right) for y in _period_years(f)}
        gaps = {a - b for a in top_ys for b in bot_ys if a > b}
        if not gaps:
            return None, ("calc-da CAGR (a/b)**(1/n): surətdəki tapıntının dövrü məxrəcdəkindən sonra olmalıdır "
                          "(sonrakı il / əvvəlki il): %s" % calc)
        if not any(_close(n_val, float(g)) for g in gaps):
            return None, ("calc-da CAGR-in n-i (%g) tapıntıların dövrləri arasındakı il fərqinə (%s) bərabər deyil: %s"
                          % (n_val, ", ".join(str(g) for g in sorted(gaps)), calc))
        _cagr_exp_divs.add(id(exp))
        _cagr_exp_consts.add(id(exp.left)); _cagr_exp_consts.add(id(exp.right))

    # sabitlərdən ibarət alt ifadə (10*10, 1000/10, 1+1, -(-100) ...) harada olursa olsun rədd;
    # CAGR qüvvətinin (1/n) hissəsi istisnadır (sübutsuz sabit cütüdür, forma ilə məhduddur)
    for n in ast.walk(tree):
        if id(n) in _cagr_exp_divs:
            continue
        if isinstance(n, (ast.BinOp, ast.UnaryOp)) and _consts(n) and not _contains_evidence(n):
            try:
                sub = ast.unparse(n)
            except Exception:
                sub = "?"
            return None, "calc-da yalnız sabitlərdən ibarət alt ifadə (%s) sınağın nəticəsini dəyişə bilər: %s" % (sub, calc)

    def _operand_of_binop(node):
        """Unary sarğını keçərək BinOp operandı (node, BinOp) qaytar; birbaşa deyilsə (None, None)."""
        cur = node
        while isinstance(parents.get(cur), ast.UnaryOp):
            cur = parents[cur]
        p = parents.get(cur)
        return (cur, p) if isinstance(p, ast.BinOp) else (None, None)

    def _is_average_divisor(cnode, parent):
        """(a + b + ...) / N: N cəmdəki sübut həddlərinin sayına bərabərdirsə orta böləndir."""
        if not (isinstance(parent, ast.BinOp) and isinstance(parent.op, ast.Div) and parent.right is cnode):
            return False
        v = float(cnode.value)
        if v <= 0 or not float(v).is_integer():
            return False
        terms = []
        _add_flatten(parent.left, 1, terms)
        n_ev = sum(1 for t, _s in terms if _contains_evidence(t))
        return n_ev >= 2 and _close(v, float(n_ev))

    def _is_ratio100_term(tnode):
        """a / b * 100 həddi (faiz artımı): hər iki tərəfi sübut olan nisbət × 100."""
        if not (isinstance(tnode, ast.BinOp) and isinstance(tnode.op, ast.Mult)):
            return False
        for ratio, hundred in ((tnode.left, tnode.right), (tnode.right, tnode.left)):
            if _is_const_val(hundred, 100.0) and isinstance(ratio, ast.BinOp) \
                    and isinstance(ratio.op, ast.Div) and _contains_evidence(ratio.left) \
                    and _contains_evidence(ratio.right):
                return True
        return False

    # a / b * 100 - 100: çıxılan 100 yalnız bu faiz-artımı şəklində icazəlidir (eyni toplama zəncirində)
    _growth100_ok = set()
    for node in ast.walk(tree):
        if not (isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub))):
            continue
        if isinstance(parents.get(node), ast.BinOp) and isinstance(parents[node].op, (ast.Add, ast.Sub)):
            continue
        terms = []
        _add_flatten(node, 1, terms)
        cands = [t for t, s in terms if s < 0 and _is_const_val(t, 100.0)]
        if len(cands) == 1 and any(s > 0 and _is_ratio100_term(t) for t, s in terms):
            _growth100_ok.add(id(cands[0]))

    loose, bad_add, one_count, time_bad, one_bad = [], [], 0, [], False
    for cnode in _consts(tree):
        v = float(cnode.value)
        if not math.isfinite(v):
            loose.append("%g" % v)
            continue
        if id(cnode) in _cagr_exp_consts:
            continue   # CAGR qüvvətinin 1 və n-i: forma yuxarıda yoxlanılıb
        if _matches(v):
            continue
        # sübut olmayan literal: unary işarə ilə gizlədilmişsə (parent UnaryOp) yuxarıda
        # sabit-altifadə tutdu; burada birbaşa BinOp operandı kimi təsnif et
        operand, parent = _operand_of_binop(cnode)
        if parent is None:
            loose.append("%g" % v)
            continue
        if isinstance(parent.op, (ast.Mult, ast.Div)):
            if operand is not cnode:   # unary ilə sarılmış sabit (subtree tutardı, ehtiyat)
                loose.append("%g" % v)
            elif _close(v, 100.0) or _pow10(v) or _is_average_divisor(cnode, parent):
                continue   # 100/10^n və ya orta böləni (a+b)/2
            elif any(_close(v, tc) for tc in _TIME_CONSTS):
                if _has_subannual:
                    continue   # vaxt sabiti (aylıq*12 ...): yalnız calc-da aylıq/rüblük/... tapıntı olanda
                time_bad.append("%g" % v)
            else:
                loose.append("%g" % v)
        elif isinstance(parent.op, (ast.Add, ast.Sub)):
            if operand is not cnode:
                loose.append("%g" % v)
            elif _close(v, 1.0):
                one_count += 1
                other = parent.right if parent.left is operand else parent.left
                if not _contains_evidence(other):
                    bad_add.append(v)
                elif not (isinstance(other, ast.BinOp) and isinstance(other.op, (ast.Div, ast.Pow))):
                    one_bad = True   # 1 yalnız nisbətin (a/b - 1) və ya CAGR qüvvətinin yanında
            elif _close(v, 100.0) and id(cnode) in _growth100_ok:
                continue   # a/b*100 - 100 artım forması
            else:
                bad_add.append(v)
        else:
            loose.append("%g" % v)
    if loose:
        return None, ("calc-dakı %s proqnozun sübut tapıntılarının (evidence) dəyəri deyil" % ", ".join(loose[:6])
                      if evidence else "calc-dakı %s heç bir tapıntının dəyəri deyil" % ", ".join(loose[:6]))
    if bad_add:
        return None, ("calc-da toplanan/çıxılan sabit %s sınağın nəticəsini dəyişir "
                      "(yalnız 1, və ya a/b*100-100 artım formasındakı 100 icazəlidir)"
                      % ", ".join("%g" % c for c in bad_add[:4]))
    if one_count > 1:
        return None, "calc-da toplanan/çıxılan sabit 1 bir dəfədən çox işlənib (yalnız 1 icazəlidir)"
    if one_bad:
        return None, ("calc-da toplanan/çıxılan 1 yalnız nisbət (a/b - 1) və ya CAGR ((a/b)**(1/n) - 1) "
                      "yanında ola bilər; fərqə 1 əlavə etmək sınağın nəticəsini dəyişir: %s" % calc)
    if time_bad:
        return None, ("calc-da vaxt sabiti %s işlənib, amma calc-dakı tapıntıların heç biri aylıq/rüblük/həftəlik/"
                      "gündəlik deyil (göstərici, vahid və ya dövr belə göstərmir); illik rəqəmi 12-yə vurmaq "
                      "sınağı saxtalaşdırır: %s" % (", ".join(time_bad[:4]), calc))

    # --- miqyas: sübut literalı (və ya birbaşa vurma/bölmə sabiti ilə miqyaslanmış sübut) ---
    used = []   # calc-da işlənən tapıntılar (obyekt kimliyi ilə)
    for cnode in _consts(tree):
        for f, _x, _r in _matches(float(cnode.value)):
            if not any(f is u for u in used):
                used.append(f)

    def _factor_exempt(sib, parent):
        """Vaxt sabiti / orta böləni miqyas dəyişmir (484.2*12 aylıq->illik; 1000^k isə dəyişir)."""
        sv = float(sib.value)
        return any(_close(sv, tc) for tc in _TIME_CONSTS) or _is_average_divisor(sib, parent)

    def _mult_factor(cnode):
        """Sübut literalının birbaşa vurma/bölmə sabitləri ilə ümumi vurğu (məs. 5.0*1000 -> 1000)."""
        factor, cur = 1.0, cnode
        while True:
            p = parents.get(cur)
            if not isinstance(p, ast.BinOp) or not isinstance(p.op, (ast.Mult, ast.Div)):
                break
            if isinstance(p.op, ast.Mult):
                sib = p.right if p.left is cur else p.left
                if not (isinstance(sib, ast.Constant) and isinstance(sib.value, (int, float))
                        and not isinstance(sib.value, bool) and not _matches(float(sib.value))):
                    break
                if not _factor_exempt(sib, p):
                    factor *= float(sib.value)
            else:   # Div: yalnız sol operand miqyaslanır; sağ operand sübut/default deyilsə dayan
                if p.left is not cur:
                    break
                sib = p.right
                if not (isinstance(sib, ast.Constant) and isinstance(sib.value, (int, float))
                        and not isinstance(sib.value, bool) and not _matches(float(sib.value))):
                    break
                if float(sib.value) == 0:
                    break
                if not _factor_exempt(sib, p):
                    factor /= float(sib.value)
            cur = p
        return factor

    mixed = []
    for cnode in _consts(tree):
        v = float(cnode.value)
        ms = _matches(v)
        if not ms:
            continue
        factor = _mult_factor(cnode)
        ok = False
        for f, x, r in ms:
            if x == 0:
                ok = True
                break
            total = r * factor
            if _close(total, 1.0):
                ok = True
                break
            if _pow1000_ratio(total) is not None:
                target = _hyp_unit_scale(f) / total
                if any(u is not f and _close(_hyp_unit_scale(u), target) for u in used):
                    ok = True
                    break
            elif (_close(total, 0.01) or _close(total, 100.0)) \
                    and _unit_key_scale(f.get("unit"))[0] == "faiz":
                ok = True   # faiz kəsri: 12,5% tapıntısı calc-da 0.125 kimi (və ya əksi)
                break
        if not ok:
            mixed.append("%g" % v)
    if mixed:
        return None, ("calc-da miqyas qarışıqdır: %s yalnız başqa sübut tapıntısının vahidinə çevirəndə "
                      "işlənə bilər; eyni vahidli ədədlər miqyassız işlənməlidir" % ", ".join(mixed[:4]))

    # --- öz-özünü ləğv: eyni sübut literalı toplama zəncirində əks işarələrlə ---
    # İstisna: bütün calc-in özü tək cüt (7.4 - 7.4) — bərabərlik sınağı kimi r10-da işlənir;
    # əlavə həddi olan (a - a + 100) və ya alt ifadədəki (a - a) ləğv rədd olunur.
    def _flatten(node, sign, out):
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
            _flatten(node.left, sign, out); _flatten(node.right, sign, out)
        elif isinstance(node, ast.BinOp) and isinstance(node.op, ast.Sub):
            _flatten(node.left, sign, out); _flatten(node.right, -sign, out)
        else:
            out.append((node, sign))

    # toplama zəncirində tək sübutlu hər hədd eyni effektiv miqyasa gəlməlidir:
    # "5000 (mln) - 7.4 (mlrd)" miqyassız da qarışıqdır, çevirmə ("5000 - 7400") tələb olunur
    for n in ast.walk(tree):
        if not (isinstance(n, ast.BinOp) and isinstance(n.op, (ast.Add, ast.Sub))):
            continue
        p = parents.get(n)
        if isinstance(p, ast.BinOp) and isinstance(p.op, (ast.Add, ast.Sub)):
            continue
        terms0 = []
        _flatten(n, 1, terms0)
        common, n_scales = None, 0
        for tnode, _sgn in terms0:
            ev = [c for c in _consts(tnode) if _matches(float(c.value))]
            if len(ev) != 1:
                continue
            cnode = ev[0]
            scales = []
            for f, x, r in _matches(float(cnode.value)):
                if x == 0:
                    continue
                total = r * _mult_factor(cnode)
                if total:
                    scales.append(_hyp_unit_scale(f) / total)
            if not scales:
                continue
            n_scales += 1
            common = scales if common is None else [s for s in common if any(abs(s - t) <= 1e-6 * max(abs(s), abs(t)) for t in scales)]
            if n_scales >= 2 and not common:
                return None, "calc-da miqyas qarışıqdır: toplanan/çıxılan sübutlar vahid çevirmədən eyni miqyasda deyil: %s" % calc

    for n in ast.walk(tree):
        if not (isinstance(n, ast.BinOp) and isinstance(n.op, (ast.Add, ast.Sub))):
            continue
        p = parents.get(n)
        if isinstance(p, ast.BinOp) and isinstance(p.op, (ast.Add, ast.Sub)):
            continue   # alt zəncir: maximal kökdən düzələnir
        terms = []
        _flatten(n, 1, terms)
        if n is tree.body and len(terms) == 2:
            continue   # yuxarıdakı istisna: tək fərq (a - a) özü
        seen = {}
        for tnode, sgn in terms:
            cur, s2 = tnode, sgn
            while isinstance(cur, ast.UnaryOp) and isinstance(cur.op, (ast.UAdd, ast.USub)):
                if isinstance(cur.op, ast.USub):
                    s2 = -s2
                cur = cur.operand
            if isinstance(cur, ast.Constant) and isinstance(cur.value, (int, float)) and not isinstance(cur.value, bool):
                fv = float(cur.value)
                if _matches(fv):
                    seen.setdefault(fv, set()).add(s2)
        canc = [v for v, ss in seen.items() if len(ss) > 1]
        if canc:
            return None, "calc-da eyni sübut dəyəri özü ilə ləğv olunur (a - a): %s" % ", ".join("%g" % v for v in canc[:4])
    return result, None


def hypotheses_table(hypotheses, findings, lang="az"):
    h = HYP_HEAD.get(lang, HYP_HEAD["en"])
    cell = lambda x: re.sub(r"\s+", " ", str(x or "")).replace("|", "/").strip()
    rows = ["| %s |" % " | ".join(h), "|---|---|---|---|---|---|"]
    hyps = hypotheses.get("hypotheses") if isinstance(hypotheses, dict) else None
    for hyp in (hyps if isinstance(hyps, list) else []):
        if not isinstance(hyp, dict):
            continue
        preds = [p for p in _lst(hyp.get("predictions")) if isinstance(p, dict)]
        name = cell(hyp.get("statement"))
        if str(hyp.get("id") or "").strip():
            name = "**%s** — %s" % (cell(hyp.get("id")), name)
        tests = []
        for p in preds:
            t = p.get("test")
            if isinstance(t, dict) and str(t.get("calc") or "").strip():
                calc = cell(t.get("calc"))
                res, err = _hyp_calc(t.get("calc"), findings, p.get("evidence") if isinstance(p.get("evidence"), list) else None)
                val = ("%g" % res) if err is None and res is not None else "?"
                tests.append("%s = %s vs %s" % (calc, val, cell(t.get("expect"))))
        rows.append("| %s | %s | %s | %s | %s | %s |" % (
            name, cell(hyp.get("kind")), "; ".join(cell(p.get("text")) for p in preds),
            "; ".join(tests) or "—", "; ".join(cell(p.get("result")) for p in preds), cell(hyp.get("verdict"))))
    return "\n".join(rows)


def _note_present(note):
    """Sübutsuz proqnoz üçün nəyin çatışmadığını deyən qısa qeyd."""
    return len(re.findall(r"[^\W\d_]{2,}", str(note or ""))) >= 2


def _note_ok(note):
    """Supported hipotezdə zidd proqnozu izah edən ən azı bir cümlə."""
    return _note_present(note) and len(str(note or "").strip()) >= MIN_NOTE


COMPAT_RE = re.compile(r"(?i)(uyğun\w*|birlikdə|eyni\s+vaxtda|hər\s+ikisi\s+mümkün|kompat\w*|compatib\w*|coexist\w*|"
                       r"both\s+(?:can|may|are|hold)|same\s+time|совмест\w*|одновремен\w*|оба\s+(?:могут|верн)|"
                       r"birlikte|uyumlu|birlikte\s+geçerli)")


def _hyp_finding_page(R, f, cache):
    """Tapıntının səhifəsi (R.page keşindən); API tapıntısı və ya səhifə metodu yoxdursa boş."""
    url = str((f or {}).get("source_url") or "")
    if not url or (f or {}).get("data_query") not in (None, "") or not hasattr(R, "page"):
        return (0, "", "", "")
    key = (url, (f or {}).get("render") == "js")
    if key not in cache:
        try:
            cache[key] = R.page(url, render=key[1])
        except Exception:
            cache[key] = (0, "", "", "")
    return cache[key]


def _hyp_pair_dependent(R, main_f, other_f, cache):
    """other_f, main_f-dən müstəqil sübut xətti deyilmi — təsdiq (corroboration) məntiqinin
    güzgü/origin/source_org hissəsi: eyni sitat, əsas quruma istinad (origin/source_org və ya
    səhifədə ATTR pəncərəsi), eyni mətnin surəti (eyni mətn / shingle / qarşılıqlı sitat)."""
    if copied_quote(main_f.get("quote", ""), other_f.get("quote", "")):
        return True
    for field in ("origin", "source_org"):
        for ov in _name_list(other_f.get(field)):
            if unicodedata.normalize("NFC", ov).strip().lower() == "own":
                continue
            if match_main_org(ov, main_f):
                return True
    names_m = {unicodedata.normalize("NFC", n).strip().lower() for n in _main_org_identities(main_f)[0]}
    names_o = {unicodedata.normalize("NFC", n).strip().lower() for n in _main_org_identities(other_f)[0]}
    if names_m & names_o:
        return True
    m_page = _hyp_finding_page(R, main_f, cache)
    c_page = _hyp_finding_page(R, other_f, cache)
    if c_page[0] == 200:
        for w in _occ_windows(c_page[1], other_f.get("quote", ""), other_f.get("value", "")):
            if any(rx.search(w) for rx in ATTR_RES) and match_main_org(w, main_f):
                return True
        if m_page[0] == 200 and m_page[1] and c_page[1]:
            tm, tc = _page_plain(m_page[1]), _page_plain(c_page[1])
            if tm and tm == tc:
                return True
            sh_m, sh_c = _word_shingles(m_page[1]), _word_shingles(c_page[1])
            if len(sh_m) >= 40 and len(sh_c) >= 40:
                short = sh_m if len(sh_m) <= len(sh_c) else sh_c
                if len(sh_m & sh_c) >= 0.5 * len(short):
                    return True
    if (len(str(main_f.get("quote", ""))) >= 10 and c_page[0] == 200
            and quote_in_text(main_f.get("quote", ""), c_page[1])):
        return True
    if (len(str(other_f.get("quote", ""))) >= 8 and m_page[0] == 200
            and quote_in_text(other_f.get("quote", ""), m_page[1])):
        return True
    return False


def _hyp_independent_domains(R, by_id, ev_ids):
    """Supports sübutlarının müstəqil domenləri: eyni registrable domen, arxiv surəti və ya
    güzgü/origin ilə bağlanan tapıntılar ikinci domen sayılmır."""
    cache, reps = {}, []
    for sid in dict.fromkeys(ev_ids):
        f = by_id.get(sid) or {}
        host = origin_host(f.get("source_url", ""))
        reg = registrable(host) if host else ""
        if not reg or reg.startswith("arxiv:"):
            continue
        if any(reg == registrable(origin_host(r.get("source_url", ""))) for r in reps):
            continue
        if any(_hyp_pair_dependent(R, r, f, cache) or _hyp_pair_dependent(R, f, r, cache) for r in reps):
            continue
        reps.append(f)
    return sorted({registrable(origin_host(r.get("source_url", ""))) for r in reps})


def check_hypotheses(R, stem, findings, md, src, token_mode):
    """Token rejimində <ad>.hypotheses.json: rəqib hipotezlər, proqnozlar, maşın sınaqları, hökmlər, bölmə/token."""
    if not token_mode:
        return
    p = Path(str(stem) + ".hypotheses.json")
    if not p.exists():
        R.bad("HİPOTEZ FAYLI YOXDUR: %s. Token rejimində ən azı 3 rəqib hipotez (alternative və null daxil) yaz: "
              "statement, refute_if, predictions, verdict, conclusion" % p.name)
        hdata = None
    else:
        try:
            hdata = json.loads(p.read_text(encoding="utf-8"))
            assert isinstance(hdata, dict)
        except Exception as e:
            R.bad("HİPOTEZ FAYLI OXUNMUR: %s (%s)" % (p.name, e))
            hdata = None

    # Bölmə başlığı və tokeni
    if not re.search("(?m)" + heading_re(HYP_HEADINGS, HYP_MARK), md):
        R.bad("HİPOTEZLƏR BÖLMƏSİ YOXDUR: başlıq bunlardan biri olmalıdır: %s"
              % ", ".join("## " + h for h in HYP_HEADINGS[:3]))
    if not re.search(r"(?m)^\s*\{\{\s*hypotheses(?:\s*:\s*\w+)?\s*\}\}\s*$", src):
        R.bad("HİPOTEZLƏR TOKENİ YOXDUR: src.md-də ayrıca sətirdə {{hypotheses}} yaz (cədvəl hypotheses.json-dan yaranır)")

    if hdata is None:
        return
    if not str(hdata.get("question", "")).strip():
        R.bad("HİPOTEZ SUALI YOXDUR: hypotheses.json-da \"question\" yaz")
    hyps = hdata.get("hypotheses")
    if not isinstance(hyps, list):
        R.bad("HİPOTEZLER SİYAHISI YOXDUR: hypotheses.json-da \"hypotheses\" siyahısı olmalıdır")
        return
    if len(hyps) < 3:
        R.bad("HİPOTEZ AZDIR: ən azı 3 rəqib hipotez lazımdır (indiki: %d)" % len(hyps))
    kinds = {str(h.get("kind", "")).strip() for h in hyps if isinstance(h, dict)}
    badk = kinds - {"main", "alternative", "null"}
    if badk:
        R.bad("HİPOTEZ NÖVÜ YANLIŞDIR: %s (main / alternative / null olmalıdır)" % ", ".join(sorted(badk)))
    if "alternative" not in kinds:
        R.bad("HİPOTEZ ALTERNATİVİ YOXDUR: ən azı bir \"alternative\" hipotez lazımdır")
    if "null" not in kinds:
        R.bad("HİPOTEZ NULL YOXDUR: ən azı bir \"null\" (effekt yoxdur / status-kvo) hipotez lazımdır")

    by_id = {str(f.get("id")): f for f in findings if isinstance(f, dict) and f.get("id") not in (None, "")}
    verdicts = []
    for i, h in enumerate(hyps, 1):
        if not isinstance(h, dict):
            R.bad("HİPOTEZ OBYEKT DEYİL: #%d" % i)
            continue
        hid = str(h.get("id") or "").strip() or "#%d" % i
        if not str(h.get("statement", "")).strip():
            R.bad("HİPOTEZ BƏYANI YOXDUR: %s" % hid)
        if not str(h.get("refute_if", "")).strip():
            R.bad("HİPOTEZ İNKAR ŞƏRTİ YOXDUR: %s (refute_if yaz)" % hid)
        preds = h.get("predictions")
        if not isinstance(preds, list) or not preds:
            R.bad("HİPOTEZ PROQNOZU YOXDUR: %s (ən azı bir prediction lazımdır)" % hid)
            preds = []
        verdict = str(h.get("verdict", "")).strip()
        if verdict not in {"supported", "refuted", "inconclusive"}:
            R.bad("HİPOTEZ HÖKMÜ YANLIŞDIR: %s (%s; supported / refuted / inconclusive olmalıdır)" % (hid, verdict or "boş"))
        verdicts.append(verdict)
        results, ev_ids, missing_ev_note = [], [], []
        for j, pr in enumerate(preds, 1):
            lab = "%s proqnoz %d" % (hid, j)
            if not isinstance(pr, dict):
                R.bad("HİPOTEZ PROQNOZU OBYEKT DEYİL: %s" % lab)
                continue
            if not str(pr.get("text", "")).strip():
                R.bad("HİPOTEZ PROQNOZ MƏTNİ YOXDUR: %s" % lab)
            res = str(pr.get("result", "")).strip()
            if res not in {"supports", "contradicts", "inconclusive"}:
                R.bad("HİPOTEZ PROQNOZ NƏTİCƏSİ YANLIŞDIR: %s (%s)" % (lab, res or "boş"))
            else:
                results.append(res)
            ev = pr.get("evidence")
            if not isinstance(ev, list):
                R.bad("HİPOTEZ SÜBUT SİYAHISI YOXDUR: %s (evidence: [\"<tapıntı id>\"] və ya [])" % lab)
                ev = []
            if not ev:
                if res != "inconclusive":
                    R.bad("HİPOTEZ SÜBUTSUZDUR: %s, evidence [] yalnız result \"inconclusive\" üçün ola bilər" % lab)
                else:
                    note = str(pr.get("note") or h.get("note") or "").strip()
                    if not _note_present(note):
                        missing_ev_note.append(lab)
            else:
                for eid in ev:
                    sid = str(eid)
                    f = by_id.get(sid)
                    if f is None:
                        R.bad("HİPOTEZ SÜBUTU TAPILMADI: %s, evidence \"%s\" findings.json-da yoxdur" % (lab, sid))
                    elif f.get("type") not in ("fact", "estimate"):
                        R.bad("HİPOTEZ SÜBUTU FAYL NÖVÜ YANLIŞDIR: %s, \"%s\" fact və ya estimate olmalıdır" % (lab, sid))
                    elif res == "supports":
                        # "2 domen" qaydası yalnız hipotezi dəstəkləyən proqnozların sübutunu sayır
                        ev_ids.append(sid)
            t = pr.get("test")
            if t is not None:
                if not isinstance(t, dict):
                    R.bad("HİPOTEZ SINAĞI OBYEKT DEYİL: %s (test {\"calc\": ..., \"expect\": ...} olmalıdır)" % lab)
                else:
                    calc = str(t.get("calc") or "").strip()
                    expect = str(t.get("expect") or "").strip()
                    if not calc or not expect:
                        R.bad("HİPOTEZ SINAĞI NATAMAMDIR: %s (calc və expect lazımdır)" % lab)
                    else:
                        val, cerr = _hyp_calc(calc, findings, ev if ev else None)
                        if cerr:
                            R.bad("HİPOTEZ SINAĞI MƏNBƏSİZDİR: %s; %s" % (lab, cerr))
                        else:
                            holds = _expect_holds(val, expect)
                            if holds is None:
                                R.bad("HİPOTEZ SINAĞI ŞƏRTİ YANLIŞDIR: %s, expect \"%s\"" % (lab, expect))
                            else:
                                want = "supports" if holds else "contradicts"
                                if res != want:
                                    R.bad("HİPOTEZ SINAĞI UYĞUN DEYİL: %s, calc %s = %g, expect %s -> result \"%s\" olmalıdır, "
                                          "yazılıb \"%s\"" % (lab, calc, val, expect, want, res))
        for lab in missing_ev_note:
            R.bad("HİPOTEZ QEYDİ YOXDUR: %s, evidence [] üçün nəyin çatışmadığını note-da yaz" % lab)

        if verdict == "supported":
            if "supports" not in results:
                R.bad("HİPOTEZ HÖKMÜ SÜBUTSUZDUR: %s, \"supported\" üçün ən azı bir supports proqnoz lazımdır" % hid)
            if "contradicts" in results and not _note_ok(h.get("note")):
                R.bad("HİPOTEZ HÖKMÜ İZAHSIZDIR: %s, supported hipotezdə contradicts proqnoz var; note-da izah et" % hid)
            domains = _hyp_independent_domains(R, by_id, ev_ids)
            if len(domains) < 2:
                R.bad("HİPOTEZ TƏK MƏNBƏYƏ SÖYKƏNİR: %s, \"supported\" hipotez ən azı 2 fərqli domen sübutuna söykənməlidir "
                      "(indiki: %s). İkinci sübut xətti tap və ya hökmü endir (refuted/inconclusive)"
                      % (hid, ", ".join(domains) or "yoxdur"))
        elif verdict == "refuted":
            if "contradicts" not in results:
                R.bad("HİPOTEZ HÖKMÜ UYĞUN DEYİL: %s, \"refuted\" üçün ən azı bir contradicts proqnoz lazımdır" % hid)

    conclusion = str(hdata.get("conclusion", "")).strip()
    if not conclusion:
        R.bad("HİPOTEZ NƏTİCƏSİ YOXDUR: hypotheses.json-da \"conclusion\" yaz")
    elif len(hyps) >= 3 and verdicts and all(v == "supported" for v in verdicts):
        if len(re.findall(r"[^\W\d_]{2,}", conclusion)) < 8 or not COMPAT_RE.search(conclusion):
            R.bad("HİPOTEZ HÖKMLƏRİ BİTTƏRƏF SÜBUT OLUNUB: bütün hipotezlər \"supported\" ola bilməz; conclusion-da "
                  "rəqib hipotezlərin niyə uyğun olduğunu izah et və ya ən azı birinin hökmünü endir")


ANGLE_HEAD = ("Yanaşma", "Sual", "Cavab", "Status", "Tapıntılar")


def read_angles(stem):
    """reports/<ad>.angles.json -> dict və ya None (pozuq/fayl yoxdursa)."""
    try:
        d = json.loads(Path(str(stem) + ".angles.json").read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else None
    except (OSError, ValueError):
        return None


def _angle_unit(f):
    return re.sub(r"\s+", " ", str((f or {}).get("unit") or "").strip())


def _angle_tier(f):
    t = (f or {}).get("source_tier")
    if isinstance(t, bool) or not isinstance(t, (int, float)):
        return None
    try:
        x = float(t)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(x):
        return None
    return int(x) if x.is_integer() else None


def _unit_scale_of_token(tok):
    """Vahid sözünün miqyas əmsalı (birgə parser): min/k -> 1e3, mln/mn -> 1e6, mlrd/bn -> 1e9, trln -> 1e12.

    Tək token kontekstsizdir, ona görə "m"/"b" burada miqyas deyil (valyuta bitişikliyi
    _unit_key_scale-də _unit_token_scale_at ilə yoxlanılır)."""
    return _shared_token_scale(str(tok or "").lower())


def _unit_currency_of_token(tok):
    """Valyuta sinonimi -> kanonik kod (birgə parser _shared_currency)."""
    return _shared_currency(str(tok or "").lower())


_UNIT_DROP_TOKENS = _UNIT_DROP_TOKENS_SHARED


def _unit_key_scale(unit):
    """(normallaşmış vahid açarı, miqyas): "mln AZN" və "milyon manat" eyni açar+miqyasa gəlir.

    Birgə vahid parserindən istifadə edir (unit_scales ilə eyni): "USD mn"/"$m" -> (usd, 1e6),
    "%" = "percent" = "faiz", "ton" = "tonnes" = "tons" = "t" eyni açara gəlir."""
    toks = _unit_tokens(unit)
    scale, seen_scale, rest = 1.0, False, []
    for i, tok in enumerate(toks):
        if tok in _UNIT_DROP_TOKENS or tok.startswith(("amerikan", "американ")):
            continue
        sc = _unit_token_scale_at(toks, i)
        if sc is not None:
            scale = sc if not seen_scale else scale * sc
            seen_scale = True
            continue
        cur = _unit_currency_of_token(tok)
        if cur:
            rest.append(cur)
        elif tok in ("percent", "pct", "faiz", "yüzde", "yuzde") or tok.startswith("процент"):
            rest.append("faiz")
        elif tok == "t" or tok.startswith("ton") or tok.startswith("тонн"):
            rest.append("ton")
        else:
            rest.append(tok)
    return " ".join(sorted(set(rest))), float(scale)


def _angle_unit_norm(f):
    return _unit_key_scale(_angle_unit(f))


def _angle_value_interps(f):
    """Tapıntının `value`-sunun mümkün ədədi oxunuşları (verify_report-un öz parseri ilə)."""
    if not isinstance(f, dict):
        return []
    val = f.get("value")
    if isinstance(val, bool):
        return []
    if isinstance(val, (int, float)):
        v = float(val)
        return [v] if math.isfinite(v) else []
    if val in (None, ""):
        return []
    raws = raw_numbers(str(val))
    if len(raws) != 1:
        return []
    out = []
    for c in canon(raws[0]):
        try:
            v = float(c)
        except (TypeError, ValueError):
            continue
        if math.isfinite(v):
            out.append(v)
    return out


def _angle_range_bounds(f):
    """Aralıq `value` ("3–4", "3-4") üçün (lo, hi, value_num_uyğunsuzdurmu) əsas vahiddə; deyilsə None.

    Aralıq cavabı trianqulyasiyada sükutla atılmır: orta nöqtəsi dəyər, sərhədləri isə
    yayılma (spread) yoxlamasına daxil olur (_angle_answer_items/_triangulate_items)."""
    if not isinstance(f, dict):
        return None
    val = f.get("value")
    if not isinstance(val, str):
        return None
    s = to_ascii(val)
    ms = list(NUM_RE.finditer(s))
    if len(ms) != 2:
        return None
    between = s[ms[0].end():ms[1].start()]
    if not re.fullmatch(r"\s*[–—\-~]\s*", between):
        return None
    if re.search(r"[-−]\s*$", s[:ms[0].start()]):
        return None   # mənfi ilk uc: işarə oxunuşu qeyri-müəyyəndir, aralıq kimi götürülmür

    def _reads(m):
        out = []
        for c in canon(m.group()):
            try:
                v = float(c)
            except (TypeError, ValueError):
                continue
            if math.isfinite(v):
                out.append(v)
        return out

    combos = [(lo, hi) for lo in _reads(ms[0]) for hi in _reads(ms[1]) if lo <= hi]
    if not combos:
        return None
    _key, scale = _angle_unit_norm(f)
    scale = float(scale)
    vn = f.get("value_num")
    vn_val = float(vn) if isinstance(vn, (int, float)) and not isinstance(vn, bool) \
        and math.isfinite(float(vn)) else None
    bad = False
    if vn_val is not None:
        scales = {1.0, scale}
        for sc in unit_scales(f.get("unit")):
            try:
                scales.add(float(sc))
            except (TypeError, ValueError):
                pass
        cons = [(lo, hi) for lo, hi in combos
                if any(math.isclose(vn_val, v * sc, rel_tol=1e-6, abs_tol=1e-9)
                       for v in ((lo + hi) / 2.0, lo, hi) for sc in scales)]
        if cons:
            combos = cons
        else:
            bad = True
    if len({(lo + hi) / 2.0 for lo, hi in combos}) != 1:
        return None   # qeyri-müəyyən oxunuşlarda orta nöqtə birmənalı deyil
    lo, hi = max(combos, key=lambda p: p[1] - p[0])
    return lo * scale, hi * scale, bad


def _angle_base_value(f):
    """(əsas vahiddə dəyər, value_num uyğunsuzdurmu).

    `value_num` ya `value`-nun özünə, ya vahidin miqyasına vurulmuşuna (məs. 58 997,7 mln ->
    58997700000) bərabər olmalıdır; başqa əmsal (100 000 mln üçün 100) uyğunsuzdur.
    Aralıq dəyərin ("3–4") əsas dəyəri orta nöqtəsidir.
    """
    if not isinstance(f, dict):
        return None, False
    interps = _angle_value_interps(f)
    _key, scale = _angle_unit_norm(f)
    vn = f.get("value_num")
    vn_val = None
    if isinstance(vn, (int, float)) and not isinstance(vn, bool):
        try:
            x = float(vn)
        except (TypeError, ValueError):
            x = None
        if x is not None and math.isfinite(x):
            vn_val = x
    rng = _angle_range_bounds(f)
    if rng is not None:
        return (rng[0] + rng[1]) / 2.0, rng[2]
    if not interps:
        return (vn_val, False) if vn_val is not None else (None, False)
    if vn_val is not None:
        scales = {1.0, float(scale)}
        for sc in unit_scales(f.get("unit")):
            try:
                scales.add(float(sc))
            except (TypeError, ValueError):
                pass
        for p in interps:
            if any(math.isclose(vn_val, p * sc, rel_tol=1e-6, abs_tol=1e-9) for sc in scales):
                return p * float(scale), False
        if len(interps) == 1:
            return interps[0] * float(scale), True
        return None, True
    if len(interps) != 1:
        return None, False
    return interps[0] * float(scale), False


def _angle_num(f):
    v, _bad = _angle_base_value(f)
    return v


def _triangulate_fallback(items):
    """triangulate.py hazır olmayanda eyni interfeysli ehtiyat: median, ±50% kənar, tier çəkili mərkəz."""
    vals = []
    for it in items or []:
        if not isinstance(it, dict):
            continue
        try:
            v = float(it.get("value"))
        except (TypeError, ValueError):
            continue
        if math.isfinite(v):
            vals.append((str(it.get("id") or ""), v, it.get("tier")))
    n = len(vals)
    if not n:
        return {"n": 0, "median": 0.0, "lo": 0.0, "hi": 0.0, "spread_pct": 0.0, "outliers": [],
                "converged": False, "weighted_center": 0.0}
    vs = sorted(v for _, v, _ in vals)
    med = vs[n // 2] if n % 2 else (vs[n // 2 - 1] + vs[n // 2]) / 2.0
    lo, hi = vs[0], vs[-1]
    spread = (hi - lo) / med * 100.0 if n >= 2 and med != 0 else 0.0
    outliers = []
    for aid, v, _ in vals:
        if (aid not in outliers) and abs(v - med) > 0.5 * abs(med):
            outliers.append(aid)
        elif med == 0 and v != 0 and aid not in outliers:
            outliers.append(aid)
    converged = n >= 2 and spread <= 30 and not outliers
    tw = sum((3 if t == 1 else 2 if t == 2 else 1) for _, _, t in vals)
    wc = sum(v * (3 if t == 1 else 2 if t == 2 else 1) for _, v, t in vals) / tw if tw else 0.0
    return {"n": n, "median": med, "lo": lo, "hi": hi, "spread_pct": spread, "outliers": outliers,
            "converged": converged, "weighted_center": wc}


def _apply_range_bounds(items, tri):
    """Aralıq cavablarının sərhədlərini yayılmaya daxil edir: lo/hi genişlənir, spread_pct
    sərhədlərlə yenidən hesablanır, median ±50% zolağından kənar aralıq outlier sayılır."""
    if not isinstance(tri, dict) or not items:
        return tri
    ranged = []
    for it in items:
        if isinstance(it, dict) and it.get("lo") is not None and it.get("hi") is not None:
            try:
                ranged.append((str(it.get("id") or ""), float(it["lo"]), float(it["hi"])))
            except (TypeError, ValueError):
                continue
    ranged = [(a, lo, hi) for a, lo, hi in ranged if math.isfinite(lo) and math.isfinite(hi)]
    if not ranged:
        return tri
    out = dict(tri)
    med = out.get("median")
    med = float(med) if isinstance(med, (int, float)) and not isinstance(med, bool) else 0.0
    lo = min(([float(out.get("lo"))] if isinstance(out.get("lo"), (int, float)) else []) +
             [r[1] for r in ranged])
    hi = max(([float(out.get("hi"))] if isinstance(out.get("hi"), (int, float)) else []) +
             [r[2] for r in ranged])
    outliers = [str(x) for x in out.get("outliers")] if isinstance(out.get("outliers"), list) else []
    if med != 0:
        spread = (hi - lo) / abs(med) * 100.0
        band_lo, band_hi = med - 0.5 * abs(med), med + 0.5 * abs(med)
        for aid, ilo, ihi in ranged:
            if aid and aid not in outliers and (ihi < band_lo or ilo > band_hi):
                outliers.append(aid)
    else:
        spread = 0.0 if hi == lo else math.inf
        for aid, ilo, ihi in ranged:
            if aid and aid not in outliers and (ilo != 0 or ihi != 0):
                outliers.append(aid)
    out["lo"], out["hi"], out["spread_pct"], out["outliers"] = lo, hi, float(spread), outliers
    out["converged"] = bool(out.get("converged")) and spread <= 30 and not outliers
    return out


def _triangulate_items(items):
    """triangulate.py-ni tənbəl yüklə; modul hələ yazılmayıbsa ehtiyat funksiya işlədilir."""
    try:
        import triangulate as _tm
        fn = getattr(_tm, "triangulate", None)
        if callable(fn):
            out = fn(items)
            if isinstance(out, dict):
                base = _triangulate_fallback(items) if not out and items else out
                return _apply_range_bounds(items, base)
    except Exception:
        pass
    return _apply_range_bounds(items, _triangulate_fallback(items))


def _angle_answer_items(angles, findings):
    """(items, mixed, meta): cavablar əsas vahidə (ədədi × vahid miqyası) çevrilir.

    Vahidlər normallaşmış açarla müqayisə olunur ("mln AZN" = "milyon manat"); yalnız miqyas
    fərqi varsa çevirmə ilə eyni açara gəlir. Açarlar fərqlidirsə mixed=True (müqayisə olunmur).
    meta: {"bad_value_num": [(angle_id, answer_id)], "unit_keys": [...], "units": {key: [raw]}}.
    """
    by_id = {str(f.get("id")): f for f in findings if isinstance(f, dict) and f.get("id") not in (None, "")}
    raw_items, bad_vn = [], []
    unit_keys, units_by_key = set(), {}
    for a in (angles if isinstance(angles, list) else []):
        if not isinstance(a, dict):
            continue
        aid = str(a.get("id") or "").strip()
        ans = a.get("answer_id")
        if ans in (None, ""):
            continue
        ansid = str(ans).strip()
        f = by_id.get(ansid)
        if f is None:
            continue
        num, bad = _angle_base_value(f)
        if bad:
            bad_vn.append((aid or ansid, ansid))
        if num is None:
            continue
        key, _scale = _angle_unit_norm(f)
        unit_keys.add(key)
        units_by_key.setdefault(key, set()).add(_angle_unit(f))
        rng = _angle_range_bounds(f)
        raw_items.append((aid or ansid, num, _angle_tier(f), key,
                          (rng[0], rng[1]) if rng is not None else None))
    meta = {"bad_value_num": bad_vn, "unit_keys": sorted(unit_keys),
            "units": {k: sorted(v) for k, v in sorted(units_by_key.items())}}
    if len(unit_keys) > 1:
        return None, True, meta
    items = []
    for aid, val, tier, _key, bounds in raw_items:
        it = {"id": aid, "value": val, "tier": tier}
        if bounds is not None:
            it["lo"], it["hi"] = bounds   # aralıq cavab: orta nöqtə + sərhədlər
        items.append(it)
    return items, False, meta


def _tri_val(tri, key, default=0):
    v = tri.get(key, default) if isinstance(tri, dict) else default
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else default


def _fmt_num(v):
    return "%g" % v if isinstance(v, (int, float)) and not isinstance(v, bool) else str(v)


def _tri_line(tri, mixed=False):
    med, lo, hi, sp = _tri_val(tri, "median"), _tri_val(tri, "lo"), _tri_val(tri, "hi"), _tri_val(tri, "spread_pct")
    conv = bool(tri.get("converged")) if isinstance(tri, dict) else False
    line = ("Triangulation: median %s, range %s–%s, spread %s%%, converged: %s"
            % (_fmt_num(med), _fmt_num(lo), _fmt_num(hi), _fmt_num(sp), "yes" if conv else "no"))
    if mixed:
        line += " (mixed units)"
    return line


def angles_table(angles, findings, lang="az"):
    by_id = {str(f.get("id")): f for f in _lst(findings) if isinstance(f, dict) and f.get("id") not in (None, "")}
    cell = lambda x: RD.fill(str(x or ""), by_id).replace("|", "/").strip()
    arr = angles.get("angles") if isinstance(angles, dict) and isinstance(angles.get("angles"), list) else []
    rows = ["| %s |" % " | ".join(ANGLE_HEAD), "|---|---|---|---|---|"]
    for a in arr:
        if not isinstance(a, dict):
            continue
        aid = str(a.get("id") or "").strip()
        ap = cell(a.get("approach"))
        name = ("**%s** — %s" % (cell(aid), ap)) if aid else ap
        fl = a.get("findings")
        fltxt = ", ".join(cell(str(x)) for x in fl if str(x).strip()) if isinstance(fl, list) else ""
        rows.append("| %s | %s | %s | %s | %s |" % (
            name, cell(a.get("question")), cell(a.get("answer")) or "—", cell(a.get("status")) or "—", fltxt or "—"))
    items, mixed, _meta = _angle_answer_items(arr, findings)
    tri = _triangulate_items(items or []) if not mixed else _triangulate_items([])
    rows.append(_tri_line(tri, mixed))
    return "\n".join(rows)


def _angle_sentences(text):
    return len([x for x in re.split(r"[.!?…]+", str(text or "")) if re.search(r"[^\W\d_]", x)])


# Cədvəl xanaları (yorum, yanaşma) hesabata src.md skanından yan keçib köçür. Xana src.md ilə EYNİ token qaydasına tabedir
# (check_text): {{f:}}/{{fu:}} kəmiyyət, {{y:}} il/tarix, {{n:}} ad. Aşkar tarix, ad, tərif və sitatdakı kontekstli rəqəm
# avtomatik tokenləşir ki, düzgün mətn boş yerə rədd olunmasın; qalan hər rəqəm rədd edilir.
_CELL_HTML_RE = re.compile(r"<[/!a-zA-Z]|\]\(|https?://|www\.", re.I)
_CELL_DATE_RE = re.compile(
    r"(?i)(?<![\d.,])(?:\d{1,2}[./]\d{1,2}[./](?:19|20)\d{2}|(?:19|20)\d{2}-\d{2}-\d{2}|(?:19|20)\d{2}\s*[/-]\s*(?:19|20)?\d{2}"
    r"|\d{1,2}\s+(?:%s)[^\W\d_]*\s+(?:19|20)\d{2}|(?:%s)\s+\d{1,2},?\s+(?:19|20)\d{2}|(?:19|20)\d{2})(?!\d|[.,]\d)" % (_MON, _MON))
_CELL_DEF_RE = re.compile(   # dövrün və əhali qrupunun tərifi: kəmiyyət iddiası deyil
    r"(?i)(?<![\d.,])(?:\d{1,2}(?:\s*-\s*\d{1,2})?\.?\s+(?:%s)(?![^\W\d_])"
    r"|\d{1,2}(?:-month|-ay\b|\s?-?\s?aylıq|\s?-?\s?aylık|-месячн)\w*|(?<=ilin )\d{1,2}\s+ay\w*"
    r"|(?:\d{1,2}\s*-\s*\d{1,2}|\d{1,2}\+)\s*(?:yaş|лет|years?\s+old|-?year-old)\w*)"
    r"|(?<![^\W\d_])(?:son|last|past|əvvəlki|previous|последн\w+|за)\s+\d{1,2}\s+(?:ay|il|month|year|quarter|rüb|месяц|лет|год|yıl)\w*"
    r"|(?<![^\W\d_])(?:%s)[^\W\d_]*\s+\d{1,2}(?:\s*-\s*\d{1,2})?(?!\d|[.,]\d)"
    r"|(?<![^\W\d_])(?:aged|ages|в возрасте)\s+\d{1,2}(?:\s*-\s*\d{1,2}|\+)?(?!\d|[.,]\d)" % (_MON, _MON))
_CELL_ID_RE = re.compile(r"(?<![^\W_])(?:[RAHP]\d{1,2}|Q[1-4]|[1-4]Q|COP\d{2}|U-[1-6]|PM10)(?![^\W_])|(?<=[^\W\d_])\^[23](?!\d)")
_CELL_LAW_RE = re.compile(   # qanun və maddə nömrəsi, "hər 100 000 nəfərə" bazası, tanınmış ad: heç biri kəmiyyət iddiası deyil
    r"(?i)(?<![\w.,/])\d+(?:\.\d+)*(?:\s*-?\s*c[iıuü])?\s+(?:madd[əe]\w*|bənd(?:in|i|inə)\b|hissəsi\w*|sayılı|nömrəli|numaralı)(?!\w)"
    r"|(?<!\w)(?:стать\w*|sections?|articles?|directive|regulation(?:\s+\(\w+\))?|form|qanun\s+№|закон\w*\s+№)\s+\d+(?:[./-]\d+)*(?:\s+(?:and|və|и)\s+\d+)?(?![\w%]|[.,]\d)"
    r"|(?<!\w)(?:hər|per|на|her)\s+(?:100|1[ ,.]?000|10[ ,.]?000|100[ ,.]?000)(?=\s+[^\W\d_])|(?<![\w.,])(?:100|1[ ,.]?000|10[ ,.]?000|100[ ,.]?000)\s+nəfərə(?!\w)"
    r"|S&P 500|FTSE 100|(?<![\w/])24/7(?![\w/])")
_CELL_NUM_RE = re.compile(r"(?:%s)(?:\s*-\s*(?:%s))?" % (NUM_RE.pattern, NUM_RE.pattern))
_UNIT_SYN = (("%", "faiz", "percent", "per cent", "процент", "yüzde"), ("manat", "azn", "₼", "манат"), ("dollar", "usd", "$", "доллар"),
             ("euro", "eur", "avro", "€", "евро"), ("lari", "gel", "₾"), ("rubl", "rub", "₽", "рубл"), ("lira", "try", "₺", "lirə"), ("tenge", "kzt", "₸", "tenqe"),
             ("milyard", "mlrd", "billion", "bn", "миллиард", "млрд", "milyar"), ("milyon", "mln", "million", "mn", "миллион", "млн"),
             ("min", "bin", "thousand", "тыс", "k"), ("nəfər", "people", "persons", "человек", "kişi"))


def _unit_follows(f, after):
    """Tapıntının dəyərindən sonra yazılan vahid sözü onun öz vahididirmi ("930 dəfə", "1 100 mln manat" manat tapıntısından deyil)."""
    m = re.match(r"[ \u00a0-]*(%|‰|[$€₼₽₺₾₸]|[^\W\d_]+)", after)
    if not m or not (QUANTITY_AFTER.match(after) or _SCALE_RE.match(after) or re.match(r"(?i)[ \u00a0]*(?:usd|eur|azn|gel|euro|avro|lir[aə]|ten[gq]e)", after)):
        return True
    w = m.group(1).lower()
    u = ((_str(f.get("unit")) or "") + " " + (_str(f.get("value")) or "")).lower()
    has = lambda x, s: x in s if not x.isalpha() or len(x) > 3 else re.search(r"(?<![^\W\d_])%s(?![^\W\d_])" % re.escape(x), s)
    for syn in _UNIT_SYN:
        if any(w == x or (len(x) > 3 and w.startswith(x)) for x in syn) or (syn[0] == "min" and w == "min"):
            return any(has(x, u) for x in syn)
    return w[:4] in u


def _num_context(text):
    """{(rəqəm, qonşu sözün kökü)}: rəqəm yalnız sitatdakı və ya sualdakı öz konteksti ilə işlənə bilər."""
    out = set()
    for m in _CELL_NUM_RE.finditer(text):
        for w in _num_neighbours(text, *m.span()):
            out.add((re.sub(r"\s", "", norm_num(m.group())), w))
    return out


def _num_neighbours(t, a, b):
    after = re.match(r"(?:[\s-]*(?:c[iıuü]|nci|ıncı|uncu|üncü|й|й|го|ой|th|st|nd|rd)(?![^\W\d_]))?[\s\-.:)«\"]*(%|[^\W\d_]+)", t[b:])
    before = re.search(r"([^\W\d_]+)[\s\-.:(«\"]*$", t[:a])
    return [w.group(1).lower()[:4] for w in (after, before) if w and (w.group(1) == "%" or len(w.group(1)) > 2)]


class _Bad:
    def __init__(self):
        self.problems = []

    def bad(self, msg):
        self.problems.append(msg)


def cell_problems(text, findings, tokens=True, own=(), said="", echo=True):
    """Cədvəl xanasındakı mənbəsiz və ya gizlədici məzmun (siyahı; boş = təmiz).

    tokens=False: tapıntının dəyəri öz vahidi ilə hərfi də yazıla bilər (yanaşmalar cədvəli). own: token yalnız bu id-lərdən ola bilər.
    said: istifadəçinin sualı və imzalanmış yorumlar; oradakı rəqəm öz konteksti ilə təkrarlana bilər ("40 saatlıq həftə").
    echo=False (cavab xanası): sualdakı kəmiyyət cavab kimi təkrarlana bilməz ("20 faiz artıb" — bəli, 20 faiz)."""
    raw = str(text or "")
    if not raw.strip():
        return []
    fs = [f for f in findings if isinstance(f, dict)]
    by_id = {str(f.get("id")): f for f in fs if f.get("id") not in (None, "")}
    flat = lambda x: to_ascii(x).replace("\u2013", "-")
    out = ["HTML və ya link: %s" % m.group() for m in list(_CELL_HTML_RE.finditer(raw))[:2]]
    out += ["HTML kodu: %s" % m.group() for m in re.finditer(r"&#?\w+;?", raw) if html.unescape(m.group()) != m.group()][:2]
    out += ["başqa token: %s" % m.group() for m in re.finditer(r"\{\{[^{}]*\}\}?", raw)
            if not re.fullmatch(r"\{\{\s*(?:(?:f|fu)\s*:\s*[\w.-]+|[yn]\s*:\s*[^{}\n]{1,80}?)\s*\}\}", m.group())][:2]
    for m in ANY_F_TOKEN_RE.finditer(raw):
        kind, fid = m.group(1), m.group(2)
        f, tok = by_id.get(fid), "{{%s:%s}}" % (kind, fid)
        before, after = flat(raw[:m.start()]), flat(raw[m.end():])
        if f is None:
            out.append("%s tapıntısı yoxdur" % tok)
            continue
        if own and fid not in own:
            out.append("%s bu yorumun findings siyahısında deyil" % tok)
        if kind == "fu":
            u = _str(f.get("unit")) or ""
            out += ["%s (tapıntı %s, unit)" % (d, fid) for d in stray_field_digits(u) if not field_digit_ok(d, u, f)]
        if re.search(r"(?:\d[\s.,]*|\}\}\s*|(?:^|[\s(])-)$", before) or re.match(r"\s*\{\{|[.,]?\d", after):
            out.append("%s başqa rəqəmə, tokenə və ya mənfi işarəyə yapışıqdır" % tok)
        elif kind == "fu" and (_SCALE_RE.match(after) or re.match(r"(?i)\s*(?:%|(?:dəfə|times|раза?|kat)\b)", after)) or (kind == "f" and not _unit_follows(f, after)):
            out.append("%s arxasındakı vahid tapıntının vahidi deyil ({{fu:}} işlət)" % tok)
    # tokenləri qoru, qalan mətndəki aşkar tarix/ad/tərifi tokenləşdir
    parts = re.split(r"(\{\{[^{}]*\}\})", html.unescape(raw))
    said_c = _num_context(flat(str(said or "")))
    quote_c = _num_context(flat(" . ".join(str(f.get(k) or "") for f in fs for k in ("quote", "context", "indicator", "period"))))
    cz = lambda r: {c.rstrip("0").rstrip(".") if "." in c else c for c in canon(r)}
    vals = [(cz(r), f) for f in fs for r in raw_numbers(str(f.get("value") or ""))] if not tokens else []

    def num(m):
        s, (a, b) = m.string, m.span()
        glued = (a and (s[a - 1].isalnum() or s[a - 1] in "^_")) or (b < len(s) and s[b].isalpha())
        if glued:
            return m.group()
        n, nb = re.sub(r"\s", "", norm_num(m.group())), _num_neighbours(s, a, b)
        qty = bool(QUANTITY_AFTER.match(s, b) or QUANTITY_BEFORE.search(s[:a]) or _SCALE_RE.match(s, b) or re.match(r"\s*%", s[b:]))
        if vals and not re.search(r"[$€£]\s*$", s[:a]):
            nums = [cz(r) for r in raw_numbers(m.group())]
            if nums and all(any(k & c and _unit_follows(f, s[b:]) for k, f in vals) for c in nums):
                return " "
        if any((n, w) in said_c for w in nb) and (echo or not qty):
            return " "
        if any((n, w) in quote_c for w in nb) and (not qty or n in ("100", "1000", "10000", "100000")):
            return " "   # "Maddə 120", "15 yaşdan yuxarı", "hər 1 000 diri doğulana"
        if CODE_BEFORE.search(s[:a]) and not qty:
            return " "
        return " " if re.fullmatch(r"\d", n) and not qty else m.group()

    for i in range(0, len(parts), 2):
        t = flat(parts[i])
        t = _CELL_ID_RE.sub(" ", _CELL_DEF_RE.sub(" ", _CELL_LAW_RE.sub(" ", t)))
        t = N_NAME_OK.sub(lambda m: m.group() if m.group()[0].islower() or (m.start() and m.string[m.start() - 1].isalnum())
                          or (m.end() < len(m.string) and m.string[m.end()].isalnum()) else "{{n:%s}}" % m.group(), t)
        segs = re.split(r"(\{\{[^{}]*\}\})", t)
        for k in range(0, len(segs), 2):
            segs[k] = _CELL_DATE_RE.sub(lambda m: "{{y:%s}}" % m.group() if DATE_OK.fullmatch(m.group()) or "-" in m.group() else m.group(), segs[k])
            sub = re.split(r"(\{\{[^{}]*\}\})", segs[k])
            for q in range(0, len(sub), 2):
                sub[q] = _CELL_NUM_RE.sub(num, sub[q])
            segs[k] = "".join(sub)
        parts[i] = "".join(segs)
    c = _Bad()
    check_text(c, "".join(parts), findings, said=str(said or "") if echo else "")
    for msg in c.problems:
        m = re.search(r"\"([^\"]+)\"|: ([^ ].*?)\. K", msg)
        out.append(((m.group(1) or m.group(2)) if m else msg)[:60])
    return list(dict.fromkeys(out))


def check_angles(R, stem, findings, md, src, token_mode):
    """Token rejimində <ad>.angles.json: ən azı 3 fərqli yanaşma, müstəqil sübut, rəqəmli trianqulyasiya, raundlar."""
    if not token_mode:
        return None
    p = Path(str(stem) + ".angles.json")
    data = read_angles(stem)
    if not p.exists():
        R.bad("YANAŞMA FAYLI YOXDUR: %s. Token rejimində ən azı 3 fərqli yanaşma (approaches) ilə angles.json yaz"
              % p.name)
    elif data is None:
        R.bad("YANAŞMA FAYLI OXUNMUR: %s (obyekt JSON olmalıdır)" % p.name)

    if not re.search("(?m)" + heading_re(ANGLES_HEADINGS, ANGLE_MARK), md):
        R.bad("YANAŞMA BÖLMƏSİ YOXDUR: başlıq bunlardan biri olmalıdır: %s"
              % ", ".join("## " + h for h in ANGLES_HEADINGS[:3]))
    if not re.search(r"(?m)^\s*\{\{\s*angles(?:\s*:\s*\w+)?\s*\}\}\s*$", src):
        R.bad("YANAŞMA TOKENİ YOXDUR: src.md-də ayrıca sətirdə {{angles}} yaz (cədvəl angles.json-dan yaranır)")

    info = {"approaches": [], "tri": None, "mixed_units": False}
    if data is None:
        return info
    angles = data.get("angles")
    if not isinstance(angles, list):
        R.bad("YANAŞMALAR SİYAHISI YOXDUR: angles.json-da \"angles\" siyahısı olmalıdır")
        return info
    if len(angles) < 3:
        R.bad("YANAŞMA AZDIR: ən azı 3 yanaşma lazımdır (indiki: %d)" % len(angles))
    said = RD.signed_text(RD.read(stem))
    orig_q = str(data.get("question") or "").strip()
    orig_n = norm_text(orig_q) if orig_q else ""
    if not orig_n:
        R.bad("YANAŞMA SUALI YOXDUR: angles.json-da \"question\" yaz")

    by_id = {str(f.get("id")): f for f in findings if isinstance(f, dict) and f.get("id") not in (None, "")}
    seen_ids, seen_q, approach_list = set(), set(), []
    seen_answer_ids = {}
    entries = []   # (label, status, approach, fset)
    for i, a in enumerate(angles, 1):
        if not isinstance(a, dict):
            R.bad("YANAŞMA OBYEKT DEYİL: #%d" % i)
            continue
        aid = str(a.get("id") or "").strip()
        label = aid or "#%d" % i
        if not aid:
            R.bad("YANAŞMA ID-Sİ YOXDUR: #%d" % i)
        elif aid in seen_ids:
            R.bad("YANAŞMA ID-Sİ TƏKRARLANIR: %s" % aid)
        if aid:
            seen_ids.add(aid)
        approach = str(a.get("approach") or "").strip()
        if approach not in ANGLE_APPROACHES:
            R.bad("YANAŞMA ÜSULU TANINMIR: %s (%s; bunlardan biri olmalıdır: %s)"
                  % (label, approach or "boş", ", ".join(sorted(ANGLE_APPROACHES))))
        if approach and approach not in approach_list:
            approach_list.append(approach)
        q = str(a.get("question") or "").strip()
        if not q:
            R.bad("YANAŞMA SUALI YOXDUR: %s" % label)
        else:
            qn = norm_text(q)
            if orig_n and qn == orig_n:
                R.bad("YANAŞMA SUALI ORİJİNALLA EYNİDİR: %s (yanaşma sualı yenidən formalaşdırılmalıdır)" % label)
            if "[YENİDƏN YAZ]" in q or (orig_n and len(qn) > len(orig_n) and qn.endswith(orig_n)):
                R.bad("YANAŞMA SUALI ŞABLONDUR: %s sualı öz mövzuna uyğun yenidən yaz" % label)
            if qn in seen_q:
                R.bad("YANAŞMA SUALI TƏKRARLANIR: %s (başqa yanaşmanın sualı ilə eynidir)" % label)
            seen_q.add(qn)
        status = str(a.get("status") or "").strip()
        if status not in ANGLE_STATUSES:
            R.bad("YANAŞMA STATUSU YANLIŞDIR: %s (%s; answered / partial / not_found olmalıdır)" % (label, status or "boş"))
        note = str(a.get("note") or "").strip()
        if status in ("partial", "not_found") and not note:
            R.bad("YANAŞMA QEYDİ YOXDUR: %s (%s üçün note yaz: nə çatışmır və ya harada axtarıldı)" % (label, status))
        if status == "answered" and len(str(a.get("answer") or "").split()) < 2:
            R.bad("YANAŞMA CAVABI YOXDUR: %s (\"answered\" yanaşma üçün ən azı 2 sözdən ibarət answer yaz)" % label)
        # Cavab xanası {{angles}} ilə hesabata köçür: mətn skanı yalnız src.md-yə baxır, ona görə mənbəsiz rəqəm buradan keçirdi
        for fld in ("answer", "question"):
            loose = cell_problems(a.get(fld), findings, tokens=False, said=said, echo=fld == "question")
            if loose:
                R.bad("YANAŞMA CAVABINDA MƏNBƏSİZ RƏQƏM: %s, %s (%s). Kəmiyyəti {{fu:<id>}}, ili {{y:...}}, ad və maddəni {{n:...}} ilə yaz; "
                      "HTML və link yazma" % (label, fld, ", ".join(loose)))
        fl = a.get("findings")
        fset = set()
        if isinstance(fl, list):
            for x in fl:
                if x not in (None, ""):
                    fset.add(str(x).strip())
        if status in ("answered", "partial"):
            if not isinstance(fl, list) or not fset:
                R.bad("YANAŞMA TAPINTILARI YOXDUR: %s (%s üçün findings siyahısı boş ola bilməz)" % (label, status))
            else:
                for fid in sorted(fset):
                    if fid not in by_id:
                        R.bad("YANAŞMA TAPINTISI TAPILMADI: %s, findings \"%s\" findings.json-da yoxdur" % (label, fid))
        ans = a.get("answer_id")
        if ans not in (None, ""):
            ansid = str(ans).strip()
            if ansid not in by_id:
                R.bad("YANAŞMA CAVABI TAPILMADI: %s, answer_id \"%s\" findings.json-da yoxdur" % (label, ans))
            if ansid not in fset:
                R.bad("YANAŞMA CAVABI ÖZ TAPINTISI DEYİL: %s, answer_id \"%s\" bu bucağın findings "
                      "siyahısında yoxdur; hər bucaq öz tapıntısındakı rəqəmlə cavab verməlidir" % (label, ansid))
            if ansid in seen_answer_ids:
                R.bad("YANAŞMA CAVABI TƏKRARLANIR: %s və %s eyni answer_id \"%s\"-i göstərir; "
                      "bir rəqəm bir neçə bucağın cavabı ola bilməz" % (seen_answer_ids[ansid], label, ansid))
            else:
                seen_answer_ids[ansid] = label
        entries.append((label, status, approach, fset))

    if len(set(approach_list)) < 3:
        R.bad("YANAŞMA ÜSULU AZDIR: ən azı 3 fərqli approach lazımdır (indiki: %d)" % len(set(approach_list)))
    if approach_list and not ({"inverse", "stakeholder"} & set(approach_list)):
        R.bad("YANAŞMA DƏSTİ NATAMAMDIR: dəstdə inverse və ya stakeholder bucağı yoxdur; "
              "multi-angle SKILL qaydasına görə təsdiq qərəzinə qarşı hər dəstdə onlardan biri olmalıdır")
    answered_n = sum(1 for _, st, _, _ in entries if st == "answered")
    if answered_n < 2:
        R.bad("YANAŞMA CAVABSIZDIR: ən azı 2 yanaşma \"answered\" olmalıdır (indiki: %d)" % answered_n)
    for idx, (label, st, approach, fset) in enumerate(entries):
        if st != "answered" or not fset:
            continue
        others = set()
        for j, (_, _, _, fs) in enumerate(entries):
            if j != idx:
                others |= fs
        if not (fset - others):
            R.bad("YANAŞMA MÜSTƏQİL DEYİL: %s (%s) tapıntıları başqa yanaşmanın tapıntıları ilə eynidir; hər cavablı "
                  "yanaşmanın ən azı bir unikal səbut tapıntısı olmalıdır" % (label, approach or "?"))
    def _angle_page(fid):
        u = str((by_id.get(fid) or {}).get("source_url") or "").strip()
        return u.split("#", 1)[0] if u else ""
    _angle_text_cache = {}

    def _angle_page_text(fid):
        if fid in _angle_text_cache:
            return _angle_text_cache[fid]
        f = by_id.get(fid) or {}
        text = ""
        url = _angle_page(fid)
        if url and f.get("data_query") in (None, "") and f.get("type") != "estimate" and hasattr(R, "page"):
            try:
                st_, text_, _n, _r = R.page(url, render=f.get("render") == "js")
                if st_ == 200:
                    text = text_ or ""
            except Exception:
                text = ""
        _angle_text_cache[fid] = text
        return text

    def _angle_same_source(fid_a, fid_b):
        """İki tapıntı eyni mənbədəndirmi: eyni səhifə, yaxud başqa hostdakı güzgü surəti.

        Güzgü meyarları təsdiq müstəqilliyindəkilərdir (origin_host, copied_quote, səhifə mətnlərinin
        eyniliyi/əhata olunması, 8-sözlük shingle-lərin >=50% üst-üstə düşməsi, çarpaz sitat və
        əsas mənbəyə ətribusiya). Eyni hostdakı fərqli yol güzgü sayılmır (səhifə qaydası ayrıca işləyir).
        """
        if fid_a == fid_b:
            return True
        fa, fb = by_id.get(fid_a) or {}, by_id.get(fid_b) or {}
        ua, ub = _angle_page(fid_a), _angle_page(fid_b)
        if ua and ub and ua == ub:
            return True
        if not ua or not ub:
            return False
        ha, hb = host_of(ua), host_of(ub)
        if not ha or not hb or ha == hb:
            return False
        oa, ob = origin_host(ua), origin_host(ub)
        if oa and ob and oa == ob and not oa.startswith("arxiv:"):
            return True
        qa, qb = str(fa.get("quote") or ""), str(fb.get("quote") or "")
        if copied_quote(qa, qb):
            return True
        ta, tb = _angle_page_text(fid_a), _angle_page_text(fid_b)
        if ta and tb:
            pa, pb = _page_plain(ta), _page_plain(tb)
            if pa and pb:
                if pa == pb:
                    return True
                short, long_ = sorted((pa, pb), key=len)
                if len(short) >= 40 and short in long_:
                    return True
            sha, shb = _word_shingles(ta), _word_shingles(tb)
            if len(sha) >= 40 and len(shb) >= 40:
                short_sh = sha if len(sha) <= len(shb) else shb
                if len(short_sh & (shb if short_sh is sha else sha)) >= 0.5 * len(short_sh):
                    return True
        if ta and tb:
            if len(qa) >= 10 and quote_in_text(qa, tb):
                return True
            if len(qb) >= 8 and quote_in_text(qb, ta):
                return True
            for f_self, f_other, t_other in ((fa, fb, tb), (fb, fa, ta)):
                bad_indep = None
                for ov in _name_list(f_other.get("origin")):
                    if unicodedata.normalize("NFC", ov).strip().lower() == "own":
                        continue
                    bad_indep = match_main_org(ov, f_self)
                    if bad_indep:
                        break
                if bad_indep is None:
                    for w in _occ_windows(t_other, f_other.get("quote", ""), f_other.get("value", "")):
                        if not any(rx.search(w) for rx in ATTR_RES):
                            continue
                        bad_indep = match_main_org(w, f_self)
                        if bad_indep:
                            break
                if bad_indep:
                    return True
        return False

    for idx, (label, st, approach, fset) in enumerate(entries):
        if st != "answered" or not fset:
            continue
        other_fids = set()
        for j, (_, _, _, fs) in enumerate(entries):
            if j != idx:
                other_fids |= fs
        unique_source = any(
            not any(_angle_same_source(fid, ofid) for ofid in other_fids)
            for fid in fset)
        if not unique_source:
            R.bad("YANAŞMA MÜSTƏQİL DEYİL: %s bütün tapıntıları başqa bucaqların mənbə səhifələrindəndir "
                  "və ya başqa hostdakı güzgü surətlərindən götürülüb" % label)

    rounds = data.get("rounds")
    if rounds is None:
        rounds_list = []
    elif not isinstance(rounds, list):
        R.bad("YANAŞMA RAUNDLARI SİYAHI DEYİL: angles.json-da \"rounds\" siyahı olmalıdır")
        rounds_list = []
    else:
        rounds_list = rounds
    angle_ids = set(seen_ids)
    for k, rd in enumerate(rounds_list, 1):
        if not isinstance(rd, dict):
            R.bad("YANAŞMA RAUNDU OBYEKT DEYİL: #%d" % k)
            continue
        if not str(rd.get("question") or "").strip():
            R.bad("YANAŞMA RAUNDU SUALI YOXDUR: #%d (question lazımdır)" % k)
        trig = str(rd.get("trigger") or "").strip()
        if not trig:
            R.bad("YANAŞMA RAUNDU TETİKİ YOXDUR: #%d (trigger lazımdır)" % k)
        elif trig not in ANGLE_TRIGGERS:
            R.bad("YANAŞMA RAUNDU TETİKİ YANLIŞDIR: #%d (%s; divergence / gap / surprise olmalıdır)" % (k, trig))
        fr = rd.get("from")
        fr_ids = [str(x).strip() for x in fr if x not in (None, "")] if isinstance(fr, list) else []
        if not isinstance(fr, list) or not fr_ids:
            R.bad("YANAŞMA RAUNDU MƏNBƏYİ YOXDUR: #%d (from: mövcud yanaşma id-ləri siyahısı lazımdır)" % k)
        else:
            for x in fr_ids:
                if x not in angle_ids:
                    R.bad("YANAŞMA RAUNDU MƏNBƏYİ TAPILMADI: #%d, from \"%s\" mövcud yanaşma id-si deyil" % (k, x))
        rangle = str(rd.get("angle_id") or "").strip()
        if not rangle:
            R.bad("YANAŞMA RAUNDU YANAŞMASI YOXDUR: #%d (angle_id lazımdır)" % k)
        elif rangle not in angle_ids:
            R.bad("YANAŞMA RAUNDU YANAŞMASI TAPILMADI: #%d, angle_id \"%s\" mövcud yanaşma id-si deyil" % (k, rangle))

    items, mixed, ameta = _angle_answer_items(angles, findings)
    info["approaches"] = approach_list
    info["mixed_units"] = mixed
    tri_obj = data.get("triangulation") if isinstance(data.get("triangulation"), dict) else {}
    expl_all = str(tri_obj.get("explanation") or "").strip()
    if _angle_sentences(expl_all) < 1 or len(expl_all.split()) < 5:
        R.bad("YANAŞMA İZAHI YOXDUR: triangulation.explanation ən azı 1 cümlə və 5 söz olmalıdır (converged olub-olmamasından asılı olmayaraq)")
    for _aid, _ansid in ameta.get("bad_value_num") or []:
        _f = by_id.get(_ansid) or {}
        R.bad("YANAŞMA CAVABININ value_num-I DƏYƏRLƏ UYĞUN DEYİL: %s, answer_id \"%s\" (value \"%s\", "
              "value_num %s, vahid \"%s\"): value_num value-nun özünə və ya vahidin miqyasına "
              "vurulmuşuna bərabər olmalıdır"
              % (_aid, _ansid, _f.get("value"), json.dumps(_f.get("value_num"), ensure_ascii=False),
                 _f.get("unit") or ""))
    if mixed:
        # Müqayisə olunmayan vahidlər: bu, sükutla buraxıla bilməz — converged true rədd olunur
        # və vahid fərqi izahda açıq göstərilməlidir (yalnız miqyas fərqi artıq mixed deyil).
        all_units = []
        for _k in ameta.get("unit_keys") or []:
            for _u in (ameta.get("units") or {}).get(_k) or []:
                if _u and _u not in all_units:
                    all_units.append(_u)
        units_txt = ", ".join('"%s"' % u for u in all_units) or "(vahid yoxdur)"
        written_mixed = tri_obj.get("converged")
        if written_mixed is True:
            R.bad("YANAŞMA ÜST-ÜSTƏ DÜŞMƏ YANLIŞDIR: converged true yazıla bilməz, çünki bucaq "
                  "cavablarının vahidləri müqayisə olunmur (%s); vahid fərqini izahda göstər və "
                  "converged-i false et" % units_txt)
        elif not isinstance(written_mixed, bool):
            R.bad("YANAŞMA ÜST-ÜSTƏ DÜŞMƏ YANLIŞDIR: vahidlər müqayisə olunmur (%s), "
                  "triangulation.converged true/false olmalıdır (yazılıb: %s)"
                  % (units_txt, json.dumps(written_mixed, ensure_ascii=False)))
        expl_low = norm_text(expl_all)
        unit_tokens = set()
        for _u in all_units:
            unit_tokens |= {t for t in re.findall(r"[^\W\d_]+", str(_u).lower(), re.UNICODE) if len(t) >= 3}
        _key, _sc = _unit_key_scale(" ".join(all_units))
        mentions_units = bool(re.search(r"vahid|unit|валют|единиц|birim", expl_low)) or \
            any(re.search(r"(?<![\w])%s(?![\w])" % re.escape(t), expl_low) for t in unit_tokens) or \
            bool(_key and re.search(r"(?<![\w])%s(?![\w])" % re.escape(_key), expl_low))
        if not mentions_units:
            R.bad("YANAŞMA İZAHI NATAMAMDIR: vahidlər müqayisə olunmur (%s); vahid fərqi "
                  "triangulation.explanation-da açıq göstərilməlidir" % units_txt)
        return info
    if not items:
        return info
    tri = _triangulate_items(items)
    info["tri"] = tri
    computed = bool(tri.get("converged"))
    written = tri_obj.get("converged")
    if not isinstance(written, bool) or written != computed:
        R.bad("YANAŞMA ÜST-ÜSTƏ DÜŞMƏ YANLIŞDIR: triangulation.converged hesablanmış \"%s\" ilə uyğun deyil (yazılıb: %s)"
              % (str(computed).lower(), json.dumps(written, ensure_ascii=False)))
    spread = _tri_val(tri, "spread_pct", 0.0)
    outliers = [str(x) for x in (tri.get("outliers") if isinstance(tri.get("outliers"), list) else [])]
    divergent = outliers if outliers else [str(it.get("id")) for it in items]
    if spread > 30 or outliers:
        expl = str(tri_obj.get("explanation") or "").strip()
        missing = [did for did in divergent if did and not re.search(r"(?<![\w])" + re.escape(did) + r"(?![\w])", expl)]
        if missing:
            R.bad("YANAŞMA İZAHI NATAMAMDIR: divergent/outlier angle id-ləri izahda çəkilməlidir: %s (bütün divergent: %s)"
                  % (", ".join(missing), ", ".join(divergent)))
        if _angle_sentences(expl) < 2:
            R.bad("YANAŞMA İZAHI QISADIR: divergence explanation ən azı 2 cümlə olmalıdır")
        has_round = False
        for rd in rounds_list:
            if not isinstance(rd, dict) or str(rd.get("trigger") or "").strip() != "divergence":
                continue
            fr = rd.get("from")
            fr_ids = [str(x).strip() for x in fr] if isinstance(fr, list) else []
            rangle = str(rd.get("angle_id") or "").strip()
            if (set(fr_ids) & set(divergent)) and rangle in angle_ids:
                has_round = True
                break
        if not has_round:
            R.bad("YANAŞMA FƏRQLİ NƏTİCƏSİ RAUNDSUZDUR: divergent angle(lar) %s üçün trigger \"divergence\", "
                  "from-da divergent yanaşma və mövcud angle_id olan dərinləşdirmə raundu lazımdır" % ", ".join(divergent))
    return info


BRAIN_KINDS = {"subquestion", "hypothesis", "angle", "risk", "data_source",
               "stakeholder", "counter", "assumption"}
BRAIN_TECHNIQUES = {"5w1h", "five_whys", "premortem", "inversion", "first_principles",
                    "analogy", "stakeholder_map", "assumption_check"}
BRAIN_COUNTER_KINDS = {"counter", "risk", "assumption"}
BRAIN_MIN_IDEAS, BRAIN_MIN_KINDS, BRAIN_MIN_TECHNIQUES, BRAIN_MIN_SELECTED = 15, 4, 4, 5
BRAIN_MIN_WORDS, BRAIN_MIN_WHY_WORDS = 5, 4
BRAIN_NEAR_EXTRA_WORDS = 2   # yaxın-təkrar: eyni söz dəsti + ən çox bu qədər əlavə söz
BRAIN_MAX_SELECTED = (3, 5)   # seçilənlər ideyaların ən çox 3/5-i (60%) ola bilər


def _brain_word_list(text):
    """Hərfli sözlər (rəqəmlər atılır): az/tr i-qatlanması ilə kiçik hərflə. 'İdeya 1' -> ['ideya']."""
    folded = str(text or "").replace("İ", "i").replace("I", "i").replace("ı", "i")
    return re.findall(r"[^\W\d_]+", folded.lower(), flags=re.UNICODE)


def read_brainstorm(stem):
    """reports/<ad>.brainstorm.json -> dict və ya None (pozuq/fayl yoxdursa)."""
    try:
        d = json.loads(Path(str(stem) + ".brainstorm.json").read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else None
    except (OSError, ValueError):
        return None


def check_brainstorm(R, stem, token_mode, hyp_ids=None, angle_ids=None, cov_sections=None):
    """Token rejimində <ad>.brainstorm.json: divergent faza — geniş ideya siyahısı və seçim.

    Yoxlanır: >=15 ideya, hər mətn >=5 hərfli söz, >=4 növ (kind), >=4 texnika,
    təkrar / yaxın-təkrar (eyni söz dəsti və ya ≤2 əlavə söz) mətn yox, >=5 və <=60% seçilmiş,
    hər seçilmiş ideyanın `used_in`-i mövcud hipotez/yanaşma/əhatə bölməsinə aparır,
    hər atılmış ideyanın >=4 sözlü `why`-si var, ən azı bir seçilmiş counter/risk/assumption.
    Qaytarır: {"n": ideya sayı, "selected": seçilən sayı, "techniques": [...]}.
    """
    info = {"n": 0, "selected": 0, "techniques": []}
    if not token_mode:
        return info
    hyp_ids = {str(x).strip() for x in (hyp_ids or set()) if str(x).strip()}
    angle_ids = {str(x).strip() for x in (angle_ids or set()) if str(x).strip()}
    cov_sections = {str(x).strip() for x in (cov_sections or set()) if str(x).strip()}
    p = Path(str(stem) + ".brainstorm.json")
    if not p.exists():
        R.bad("BEYİN FIRTINASI FAYLI YOXDUR: %s. Token rejimində divergent faza məcburidir: "
              "brainstorm.py-ni işə sal, ən azı 15 ideya yaz, ən dəyərlilərini seçib "
              "`used_in` ilə əhatə/hipotez/yanaşmaya bağla" % p.name)
        return info
    data = read_brainstorm(stem)
    if data is None:
        R.bad("BEYİN FIRTINASI FAYLI OXUNMUR: %s (obyekt JSON olmalıdır)" % p.name)
        return info
    if not str(data.get("question", "")).strip():
        R.bad("BEYİN FIRTINASI SUALI YOXDUR: brainstorm.json-da \"question\" yaz")
    ideas = data.get("ideas")
    if not isinstance(ideas, list):
        R.bad("BEYİN FIRTINASI İDEYALARI YOXDUR: brainstorm.json-da \"ideas\" siyahısı olmalıdır")
        return info
    info["n"] = len(ideas)
    if len(ideas) < BRAIN_MIN_IDEAS:
        R.bad("BEYİN FIRTINASI AZDIR: ən azı %d ideya lazımdır (indiki: %d)"
              % (BRAIN_MIN_IDEAS, len(ideas)))
    seen_ids, seen_texts, kinds, techniques = set(), set(), set(), []
    seen_wordsets = []   # [(id, hərfli söz dəsti)] yaxın-təkrar (Jaccard) yoxlaması üçün
    selected_n, has_counter = 0, False
    for i, idea in enumerate(ideas, 1):
        if not isinstance(idea, dict):
            R.bad("BEYİN FIRTINASI İDEYASI OBYEKT DEYİL: #%d" % i)
            continue
        iid = str(idea.get("id") or "").strip() or "#%d" % i
        if not str(idea.get("id") or "").strip():
            R.bad("BEYİN FIRTINASI ID-Sİ YOXDUR: #%d" % i)
        elif str(idea.get("id")).strip() in seen_ids:
            R.bad("BEYİN FIRTINASI ID-Sİ TƏKRARLANIR: %s" % iid)
        seen_ids.add(str(idea.get("id") or "").strip())
        text = str(idea.get("text") or "").strip()
        if not text:
            R.bad("BEYİN FIRTINASI MƏTNİ YOXDUR: %s" % iid)
        else:
            wtoks = _brain_word_list(text)
            if len(wtoks) < BRAIN_MIN_WORDS:
                R.bad("BEYİN FIRTINASI MƏTNI QISADIR: %s (ən azı %d hərfli söz lazımdır, rəqəmlər sayılmır; indiki: %d)"
                      % (iid, BRAIN_MIN_WORDS, len(wtoks)))
            nt = norm_text(text.replace("İ", "i").replace("I", "i").replace("ı", "i"))   # az/tr: i/ı/İ/I hamısı "i"-yə yığılır (Python upper() i ilə ı-nı I-da birləşdirir)
            exact_dup = nt in seen_texts
            if exact_dup:
                R.bad("BEYİN FIRTINASI MƏTNI TƏKRARLANIR: %s (eyni mətnli ideya var; ideyalar fərqli olmalıdır)" % iid)
            seen_texts.add(nt)
            wset = set(wtoks)
            if wset and not exact_dup:
                for pid, pset in seen_wordsets:
                    if not pset:
                        continue
                    # Yaxın-təkrar: söz dəsti eynidir (durğu/rəqəm/registr fərqi) və ya biri digərinin içindədir və
                    # ən çox 2 doldurucu söz əlavə olunub. Bir mənalı sözün dəyişməsi ("İdxal" -> "İxrac") yeni
                    # ideyadır: əvvəlki Jaccard >= 0.8 qaydası bunları rədd edirdi (müstəqil rəy 2).
                    small, big = (wset, pset) if len(wset) <= len(pset) else (pset, wset)
                    if small <= big and len(big) - len(small) <= BRAIN_NEAR_EXTRA_WORDS:
                        R.bad("BEYİN FIRTINASI MƏTNI OXŞARDIR: %s (%s ilə eyni sözlər, ən çox 2 əlavə söz; "
                              "durğu/rəqəm/registr və ya doldurucu söz fərqi ideyanı fərqli etmir)" % (iid, pid))
                        break
            seen_wordsets.append((iid, wset))
        kind = str(idea.get("kind") or "").strip()
        if kind not in BRAIN_KINDS:
            R.bad("BEYİN FIRTINASI NÖVÜ YANLIŞDIR: %s (%s; bunlardan biri olmalıdır: %s)"
                  % (iid, kind or "boş", ", ".join(sorted(BRAIN_KINDS))))
        if kind:
            kinds.add(kind)
        technique = str(idea.get("technique") or "").strip()
        if technique not in BRAIN_TECHNIQUES:
            R.bad("BEYİN FIRTINASI TEXNİKASI YANLIŞDIR: %s (%s; bunlardan biri olmalıdır: %s)"
                  % (iid, technique or "boş", ", ".join(sorted(BRAIN_TECHNIQUES))))
        if technique and technique not in techniques:
            techniques.append(technique)
        sel = idea.get("selected")
        if not isinstance(sel, bool):
            R.bad("BEYİN FIRTINASI SEÇİMİ YANLIŞDIR: %s (selected true/false olmalıdır, yazılıb: %s)"
                  % (iid, json.dumps(sel, ensure_ascii=False)))
            sel = False
        why = str(idea.get("why") or "").strip()
        _ui = idea.get("used_in")
        used_list = [str(x).strip() for x in (_ui if isinstance(_ui, list) else re.split(r"[,;]", str(_ui or ""))) if str(x).strip()]
        used_in = ", ".join(used_list)
        if sel:
            selected_n += 1
            if kind in BRAIN_COUNTER_KINDS:
                has_counter = True
            if not used_in:
                R.bad("BEYİN FIRTINASI İSTİFADƏ YERİ YOXDUR: %s (seçilmiş ideya `used_in` ilə "
                      "mövcud hipotez id-sinə, yanaşma id-sinə və ya \"coverage:<bölmə>\"-yə bağlanmalıdır)" % iid)
            else:
                for ref in used_list:   # bir ideya bir neçə yeri qidalandıra bilər: "H1, A1" və ya ["H1", "A1"]
                    ok = False
                    if ref.startswith("coverage:"):
                        ok = ref[len("coverage:"):].strip() in cov_sections
                    elif ref in hyp_ids or ref in angle_ids or ref in cov_sections:
                        ok = True
                    if not ok:
                        R.bad("BEYİN FIRTINASI İSTİFADƏ YERİ TANINMIR: %s, used_in \"%s\" mövcud "
                              "hipotez/yanaşma id-si və ya coverage bölməsi deyil" % (iid, ref))
        else:
            if len(_brain_word_list(why)) < BRAIN_MIN_WHY_WORDS:
                R.bad("BEYİN FIRTINASI ƏSASLANDIRMASI YOXDUR: %s (atılmış ideya üçün ən azı %d hərfli sözdən "
                      "ibarət `why` yaz: nəyə görə atıldı; indiki: %d söz)"
                      % (iid, BRAIN_MIN_WHY_WORDS, len(_brain_word_list(why))))
    info["selected"], info["techniques"] = selected_n, techniques
    if len(kinds) < BRAIN_MIN_KINDS:
        R.bad("BEYİN FIRTINASI NÖVLƏRİ AZDIR: ən azı %d fərqli kind lazımdır (indiki: %d: %s)"
              % (BRAIN_MIN_KINDS, len(kinds), ", ".join(sorted(kinds)) or "yoxdur"))
    if len(techniques) < BRAIN_MIN_TECHNIQUES:
        R.bad("BEYİN FIRTINASI TEXNİKALARI AZDIR: ən azı %d fərqli technique lazımdır (indiki: %d: %s)"
              % (BRAIN_MIN_TECHNIQUES, len(techniques), ", ".join(techniques) or "yoxdur"))
    if selected_n < BRAIN_MIN_SELECTED:
        R.bad("BEYİN FIRTINASI SEÇİMİ AZDIR: ən azı %d selected ideya lazımdır (indiki: %d)"
              % (BRAIN_MIN_SELECTED, selected_n))
    _mxn, _mxd = BRAIN_MAX_SELECTED
    if ideas and selected_n * _mxd > len(ideas) * _mxn:
        R.bad("BEYİN FIRTINASI SEÇİMİ ÇOXDUR: %d/%d ideya selected-dir (ən çox %d%% seçilə bilər; "
              "divergent faza daraltma tələb edir, ən azı hər 3 ideyadan 1-i atılmalıdır)"
              % (selected_n, len(ideas), _mxn * 100 // _mxd))
    if not has_counter:
        R.bad("BEYİN FIRTINASI ƏKS FİKİRİ YOXDUR: ən azı bir selected counter/risk/assumption "
              "ideyası lazımdır (təsdiq qərəzinə qarşı)")
    return info


# ---------- çarpaz ziddiyyət yoxlaması və {{caveats}} ----------
# Eyni göstərici ayrıca tapıntılarda fərqli dəyər ala bilər (iki mənbə bir-birindən xəbərsiz);
# corroboration daxili 10% qaydası bunu tutmur. Qrup: eyni ölkə, eyni dövr illəri, eyni vahid ailəsi
# (mövcud vahid parseri _unit_key_scale) və oxşar göstərici adı (token Jaccard >= 0.6).
_CONFLICT_STOPWORDS = {
    "və", "ilə", "üçün", "haqqında", "olan", "olaraq", "üzrə", "daxil",
    "the", "a", "an", "of", "in", "for", "and", "or", "to", "by", "per", "on", "at", "as", "is",
    "в", "на", "и", "для", "по", "с", "к", "от", "до", "за", "из", "у", "о", "об", "со", "во",
    "ve", "ile", "için", "olan", "olarak", "üzere", "üzerine", "bir", "bu",
}
_CONFLICT_COUNTRY_ALIASES = {
    "azərbaycan": "AZ", "azerbaycan": "AZ", "azerbaijan": "AZ", "азербайджан": "AZ",
    "gürcüstan": "GE", "gurcustan": "GE", "georgia": "GE", "грузия": "GE",
    "qazaxıstan": "KZ", "kazakhstan": "KZ", "казахстан": "KZ",
    "türkiyə": "TR", "türkiye": "TR", "turkiye": "TR", "turkey": "TR", "турция": "TR",
    "özbəkistan": "UZ", "ozbekistan": "UZ", "uzbekistan": "UZ", "узбекистан": "UZ",
    "abş": "US", "usa": "US", "united states": "US", "amerika": "US", "сша": "US", "америка": "US",
    "rusiya": "RU", "russia": "RU", "россия": "RU",
    "böyük britaniya": "GB", "great britain": "GB", "united kingdom": "GB",
}
_CONFLICT_DIRECTION_TOKENS = {"export", "exports", "import", "imports", "ixrac", "idxal",
                              "экспорт", "импорт", "ihracat", "ithalat"}


def _indicator_tokens(indicator):
    s = unicodedata.normalize("NFC", str(indicator or "")).casefold().replace("i\u0307", "i")   # "İxrac" -> "ixrac", "i̇" + "xrac" yox
    return {t for t in re.findall(r"[^\W\d_]+", s, re.UNICODE) if t not in _CONFLICT_STOPWORDS}


def _indicator_bins(indicator):
    """Göstəricidəki sərhədlər ("400-500 manat", "$400 to $500", "500 manatdan çox", "65+ yaş"). Bir bölgünün iki ayrı sətri ziddiyyət
    deyil (real sınaq, 0.13.0: maaş bölgüsü "213% fərqlənir" deyə rədd olunurdu). İl sayılmır; vahidi olan "2000 manat" il deyil."""
    t = to_ascii(str(indicator or "")).replace("\u2013", "-")
    out = set()
    for m in _CELL_NUM_RE.finditer(t):
        qty = bool(QUANTITY_AFTER.match(t, m.end()) or QUANTITY_BEFORE.search(t[:m.start()]))
        ns = [norm_num(x) for x in NUM_RE.findall(m.group())]
        if all(re.fullmatch(r"(?:19|20)\d{2}", n) for n in ns) and not qty or (len(ns) == 1 and len(ns[0]) == 1 and not qty):
            continue
        out |= set(ns)
    return out


def _conflict_discriminators(toks):
    """Mənanı dəyişən token kateqoriyaları: tək tərəfində olması göstəricini fərqli edir
    (re-export, per capita, nominal/real, gross/net, proqnoz)."""
    cats = set()
    for t in toks:
        if t == "re" or t in ("reexport", "reexports", "reeksport", "təkrar", "tekrar") or t.startswith("реэкспорт"):
            cats.add("reexport")
        if t == "capita" or t.startswith("adambaş") or t in ("başına", "basina", "душу"):
            cats.add("percapita")
        if t == "nominal" or t.startswith("номинал"):
            cats.add("nominal")
        if t == "real" or t == "reel" or t.startswith("реальн"):
            cats.add("real")
        if t in ("gross", "net", "ümumi", "xalis", "netto") or t.startswith(("валов", "чист")):
            cats.add("grossnet")
        if t in ("forecast", "təxmin", "tahmin", "tahmini") or t.startswith(("proqnoz", "прогноз")):
            cats.add("forecast")
    return cats


def _indicator_similar(a, b):
    if not a or not b:
        return False
    if _conflict_discriminators(a) != _conflict_discriminators(b):
        return False
    if (a & _CONFLICT_DIRECTION_TOKENS) != (b & _CONFLICT_DIRECTION_TOKENS):
        return False
    # Söz dəstləri EYNİ olmalıdır. Real ge_market sessiyasında oxşarlıq (Jaccard >= 0.6) yanlış ziddiyyət verdi:
    # "Aktiv subyektlər" / "Qeydiyyatda olan subyektlər", "Qəhvə idxalı" / "Rusiyadan qəhvə idxalı" — bir sözlük
    # təyin mənanı dəyişir. Eyni göstəricinin iki mənbədən fərqli rəqəmi (seçmə sübutun əsas halı) yenə tutulur.
    return a == b


def _conflict_country(f):
    raw = str((f or {}).get("country") or "").strip()
    if not raw:
        return ""
    key = re.sub(r"\s+", " ", unicodedata.normalize("NFC", raw).casefold()).strip(" .")
    if key in _CONFLICT_COUNTRY_ALIASES:
        return _CONFLICT_COUNTRY_ALIASES[key]
    if re.fullmatch(r"[A-Za-z]{2}", raw):
        return raw.upper()
    return key


def _discrepancy_note_ok(f):
    return len(re.findall(r"\S+", str((f or {}).get("discrepancy_note") or ""))) >= 5


def _superseded_ids(findings):
    ids = {str(f.get("id")) for f in (findings or []) if isinstance(f, dict) and f.get("id") not in (None, "")}
    sup = set()
    for f in (findings or []):
        if not isinstance(f, dict):
            continue
        raw = f.get("supersedes")
        targets = list(raw) if isinstance(raw, (list, tuple, set)) else ([raw] if raw not in (None, "") else [])
        for t in targets:
            t = str(t).strip()
            if t and t in ids and t != str(f.get("id") or ""):
                sup.add(t)
    return sup


def _corr_entry_matches(entry, other):
    if not isinstance(entry, dict) or not isinstance(other, dict):
        return False
    oid = str(other.get("id") or "")
    for k in ("id", "finding_id", "fid"):
        eid = str(entry.get(k) or "")
        if eid and oid and eid == oid:
            return True
    eurl, ourl = str(entry.get("source_url") or ""), str(other.get("source_url") or "")
    if not eurl or not ourl or strip_text_fragment(eurl) != strip_text_fragment(ourl):
        return False
    ev, ov = entry.get("value"), other.get("value")
    if ev in (None, "") or ov in (None, ""):
        return True
    if norm_num(ev) == norm_num(ov):
        return True
    evn, ovn = entry.get("value_num"), other.get("value_num")
    return (isinstance(evn, (int, float)) and not isinstance(evn, bool)
            and isinstance(ovn, (int, float)) and not isinstance(ovn, bool)
            and math.isfinite(float(evn)) and math.isfinite(float(ovn)) and float(evn) == float(ovn))


def _corr_linked(a, b):
    """İki tapıntı bir-birinin corroboration girdisidirsə, cüt ayrıca çarpaz yoxlamadan azaddır
    (həmin fərq tapıntının öz discrepancy_note qaydası ilə idarə olunur)."""
    for owner, other in ((a, b), (b, a)):
        corr = (owner or {}).get("corroboration") if isinstance(owner, dict) else None
        if isinstance(corr, list) and any(_corr_entry_matches(e, other) for e in corr):
            return True
    return False


def _conflict_period_key(f):
    """(dövr illəri, subillik əlaməti): illik 2024 ilə 2024-Q1, Q1 ilə Q2 eyni qrupa düşmür
    (illər dəsti təkbaşına onları ayırmır, yanlış rədd olardı)."""
    p = unicodedata.normalize("NFC", str(f.get("period") or "")).casefold()
    sub = ""
    m = re.search(r"(?<!\d)(?:q([1-4])|([1-4])q)(?!\d)", p)
    if m:
        sub = "q" + (m.group(1) or m.group(2))
    else:
        m = re.search(r"\bw(\d{1,2})(?!\d)", p)
        if m:
            sub = "w" + m.group(1)
        else:
            m = re.search(r"\b\d{4}-\d{2}-\d{2}\b", p)
            if m:
                sub = m.group()
            else:
                m = re.search(r"\b((?:19|20)\d{2})[-/](\d{1,2})(?![\d-])", p)
                if m and 1 <= int(m.group(2)) <= 12:
                    sub = "%s-%02d" % (m.group(1), int(m.group(2)))
                elif _is_subannual(f):
                    sub = "subannual"
    return (frozenset(_period_years(f)), sub)


def _conflict_groups(findings):
    """Eyni ölkə/dövr/vahid ailəsi və oxşar göstəricili fakt tapıntılarının komponentləri.
    Dəyərlər vahid miqyası ilə normallaşdırılıb (_angle_base_value / _unit_key_scale)."""
    findings = findings if isinstance(findings, list) else []
    sup = _superseded_ids(findings)
    cands = []
    for f in findings:
        if not isinstance(f, dict):
            continue
        if str(f.get("type") or "fact").strip().lower() != "fact":
            continue
        fid = str(f.get("id") or "")
        if fid and fid in sup:
            continue
        val, _bad = _angle_base_value(f)
        if val is None or not math.isfinite(val):
            continue
        cands.append({"f": f, "value": float(val), "country": _conflict_country(f),
                      "period": _conflict_period_key(f), "unit_key": _unit_key_scale(f.get("unit"))[0],
                      "toks": _indicator_tokens(f.get("indicator")), "bins": _indicator_bins(f.get("indicator"))})
    n = len(cands)
    parent = list(range(n))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i in range(n):
        for j in range(i + 1, n):
            a, b = cands[i], cands[j]
            if a["country"] != b["country"] or not a["period"][0] or a["period"] != b["period"]:
                continue
            if a["unit_key"] != b["unit_key"]:
                continue
            if _corr_linked(a["f"], b["f"]):
                continue
            if not _indicator_similar(a["toks"], b["toks"]):
                continue
            if a["bins"] and b["bins"] and a["bins"] != b["bins"]:
                continue
            ri, rj = find(i), find(j)
            if ri != rj:
                parent[rj] = ri
    comps = {}
    for i in range(n):
        comps.setdefault(find(i), []).append(i)
    groups = []
    for idxs in comps.values():
        if len(idxs) < 2:
            continue
        members = [cands[i]["f"] for i in sorted(idxs)]
        vals = [cands[i]["value"] for i in sorted(idxs)]
        if all(v == 0 for v in vals):
            spread = 0.0
        elif any(v == 0 for v in vals) or (any(v > 0 for v in vals) and any(v < 0 for v in vals)):
            spread = None
        else:
            spread = max(abs(v) for v in vals) / min(abs(v) for v in vals) - 1.0
        groups.append({"findings": members, "values": vals, "spread": spread,
                       "all_notes": all(_discrepancy_note_ok(f) for f in members),
                       "any_note": any(_discrepancy_note_ok(f) for f in members),
                       "label": str(members[0].get("indicator") or members[0].get("id") or "?"),
                       "ids": [str(f.get("id") or "") for f in members]})
    groups.sort(key=lambda g: (g["label"].casefold(), g["ids"]))
    return groups


def _conflict_part(f):
    lab = re.sub(r"\s+", " ", str(f.get("indicator") or f.get("id") or "?")).strip()
    fid = str(f.get("id") or "").strip()
    if fid and fid != lab:
        lab = "%s (%s)" % (lab, fid)
    u = str(f.get("unit") or "").strip()
    val = re.sub(r"\s+", " ", str(f.get("value") or "?")).strip()
    return "%s = %s%s" % (lab, val, "%" if u == "%" else ((" " + u) if u else ""))


def check_conflicts(R, findings):
    """Çarpaz tapıntı ziddiyyəti: qrupda max/min - 1 > 10% isə rədd, əgər hər tapıntıda
    >= 5 sözlük discrepancy_note yoxdursa. Qaytarır: >10% fərqli qruplar (qeydlilər daxil)."""
    out = []
    for g in _conflict_groups(findings):
        spread = g["spread"]
        if spread is None or spread <= AGREE_TOLERANCE:
            continue
        out.append(g)
        if g["all_notes"]:
            continue
        R.bad("ZİDDİYYƏTLİ RƏQƏMLƏR: %s (%.0f%% fərqlənir). Hər tapıntıya discrepancy_note "
              "(>= 5 söz) yaz və hesabatda hər iki rəqəmi göstər; köhnə rəqəmi supersedes ilə "
              "işarələ və ya təsdiq əlaqəsini göstər" % ("; ".join(_conflict_part(f) for f in g["findings"]), spread * 100))
    return out


CAVEATS_HEAD = {
    "az": ("Tək mənbəyə söykənən əsas rəqəmlər:",
           "Mənbələr arasında fərqlənən rəqəmlər (izahı discrepancy_note-dədir):",
           "Attribution yoxlamasında partial hökmü alan cümlələr:",
           "Qeyd yoxdur: tək mənbəli əsas rəqəm, mənbələr arasında fərqlənən rəqəm qrupu və ya partial attribution hökmü tapılmadı."),
    "en": ("Key figures based on a single source:",
           "Figures that differ between sources (explained in discrepancy_note):",
           "Sentences with a partial attribution verdict:",
           "No caveats: no single-source key figure, cross-source discrepancy group, or partial attribution verdict was found."),
    "ru": ("Ключевые показатели, основанные на единственном источнике:",
           "Показатели, различающиеся между источниками (объяснение в discrepancy_note):",
           "Предложения с вердиктом partial в атрибуционной проверке:",
           "Оговорок нет: не найдено ключевых показателей из единственного источника, расхождений между источниками или вердиктов partial."),
    "tr": ("Tek kaynağa dayanan temel rakamlar:",
           "Kaynaklar arasında farklılık gösteren rakamlar (açıklama discrepancy_note içindedir):",
           "Atıf denetiminde partial kararı alan cümleler:",
           "Uyarı yok: tek kaynaklı temel rakam, kaynaklar arası farklılık grubu veya partial atıf kararı bulunamadı."),
}


def _caveat_cell(x):
    return re.sub(r"\s+", " ", str(x or "")).replace("|", "/").strip()


def _caveat_value(f):
    v, u = _caveat_cell(f.get("value")), _caveat_cell(f.get("unit"))
    if not u:
        return v
    return v + "%" if u == "%" else ((v + " " + u) if v else u)


def _caveat_meta(f):
    meta = []
    for x in (_caveat_cell(f.get("period")), _conflict_country(f), host_of(str(f.get("source_url") or ""))):
        if x and x not in meta:
            meta.append(x)
    return " (%s)" % ", ".join(meta) if meta else ""


def _partial_verdicts(attribution):
    if isinstance(attribution, dict):
        data = _sidecar_list(attribution, ("verdicts", "checked", "attribution", "judgements", "judgments"))
    elif isinstance(attribution, list):
        data = attribution
    else:
        data = None
    return [v for v in (data or []) if isinstance(v, dict)
            and str(v.get("verdict") or "").strip().lower() == "partial"]


def caveats_text(findings, attribution=None, lang="az"):
    """{{caveats}} məzmunu: tək mənbəli əsas rəqəmlər, discrepancy_note-lu ziddiyyət qrupları
    (hər iki dəyər) və varsa attribution sidecar-dakı partial hökmlər; heç biri yoxdursa bir cümlə."""
    findings = findings if isinstance(findings, list) else []
    h = CAVEATS_HEAD.get(lang, CAVEATS_HEAD["en"]) if lang else CAVEATS_HEAD["az"]
    lines = []
    sup = _superseded_ids(findings)
    singles = []
    for f in findings:
        if not isinstance(f, dict) or not f.get("key") or f.get("type") == "estimate":
            continue
        if str(f.get("id") or "") in sup:
            continue
        corr = f.get("corroboration")
        if isinstance(corr, list) and any(isinstance(c, dict) and c for c in corr):
            continue
        singles.append(f)
    if singles:
        lines.append(h[0])
        for f in singles:
            lines.append("- %s = %s%s" % (_caveat_cell(f.get("indicator")), _caveat_value(f), _caveat_meta(f)))
    groups = [g for g in _conflict_groups(findings)
              if g["spread"] is not None and g["spread"] > AGREE_TOLERANCE and g["any_note"]]
    if groups:
        lines.append(h[1])
        for g in groups:
            parts = ["%s = %s%s" % (_caveat_cell(f.get("indicator")), _caveat_value(f), _caveat_meta(f))
                     for f in g["findings"]]
            notes = []
            for f in g["findings"]:
                if _discrepancy_note_ok(f):
                    note = _caveat_cell(f.get("discrepancy_note"))[:200].rstrip()
                    if note and note not in notes:
                        notes.append(note)
            bullet = "- %s (%s%%)" % ("; ".join(parts), _fmt_num(round(g["spread"] * 100, 1)))
            if notes:
                bullet += ": " + " ".join(notes)
            lines.append(bullet)
    parts = _partial_verdicts(attribution)
    if parts:
        lines.append(h[2])
        for v in parts:
            cid = _caveat_cell(v.get("cid")) or "?"
            reason = _caveat_cell(v.get("reason") or v.get("note"))[:200].rstrip()
            lines.append("- %s: partial%s" % (cid, (" — " + reason) if reason else ""))
    return "\n".join(lines) if lines else h[3]


def _caveat_note_errors(findings, attribution):
    """Caveats hesabat mətninə köçürür: qeyd/səbəb mətnində mənbəsiz rəqəm gizlədilə bilməz."""
    errs = []
    for f in (findings if isinstance(findings, list) else []):
        if not isinstance(f, dict):
            continue
        note = str(f.get("discrepancy_note") or "")
        if not note.strip():
            continue
        bad = [d for d in stray_field_digits(note) if not field_digit_ok(d, note, f)]
        if bad:
            errs.append("QEYD MƏTNİNDƏ MƏNBƏSİZ RƏQƏM: %s (%s). discrepancy_note-da yalnız izah yaz; "
                        "rəqəm ayrıca tapıntı olmalıdır" % (f.get("indicator") or f.get("id") or "?", ", ".join(bad)))
    for v in _partial_verdicts(attribution):
        txt = str(v.get("reason") or v.get("note") or "")
        if not txt.strip():
            continue
        bad = [d for d in stray_field_digits(txt) if not field_digit_ok(d, txt, {})]
        if bad:
            errs.append("ATTRIBUTION SƏBƏBİNDƏ MƏNBƏSİZ RƏQƏM: %s (%s). Səbəbdə rəqəm yazma; "
                        "rəqəm ayrıca tapıntı olmalıdır" % (v.get("cid") or "?", ", ".join(bad)))
    return errs


def render_src(src, findings, coverage=None, hypotheses=None, angles=None, log_path=None, attribution=None, readings=None):
    """{{f:id}} -> tapıntının dəyəri (təxmindirsə sətrə TƏXMİN işarəsi), {{n:mətn}} -> mətn. (mətn, [xətalar])."""
    by_id = {str(f.get("id")): f for f in findings if isinstance(f, dict) and f.get("id") not in (None, "")}
    errs, out = [], []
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
        sat = SEARCH_TOKEN.search(ln)
        if sat:
            if SEARCH_TOKEN.sub("", ln).strip():
                errs.append("{{search_appendix}} AYRICA SƏTİRDƏ OLMALIDIR (sətrin qalan mətni silinərdi): \"%s\"" % ln.strip()[:80])
            entries = SL.read_log(log_path) if log_path else []
            out.append(SL.search_appendix(entries))
            continue
        gt = GAPS_TOKEN.search(ln)
        if gt:
            if GAPS_TOKEN.sub("", ln).strip():
                errs.append("{{gaps}} AYRICA SƏTİRDƏ OLMALIDIR: \"%s\"" % ln.strip()[:80])
            for k, v in gap_items(coverage):
                txt = " ".join(map(str, _lst(v.get("searched")) + [v.get("languages_note") or ""]))
                txt = re.sub(r"https?://\S+|\bwww\.\S+", " ", txt)
                bad = [d for d in stray_field_digits(txt) if not field_digit_ok(d, txt, {})]
                if bad:
                    errs.append("BOŞLUQ MƏTNİNDƏ MƏNBƏSİZ RƏQƏM: %s (%s). searched-də yalnız harada axtardığını və nəticəni sözlə yaz; "
                                "rəqəm tapıntıdır" % (k, ", ".join(bad)))
            out.append(gaps_table(coverage, gt.group(1) or "az"))
            continue
        ct = CAV_TOKEN.search(ln)
        if ct:   # məhdudiyyətlər tapıntılardan və attribution sidecar-dan yaranır (token məcburi deyil)
            if CAV_TOKEN.sub("", ln).strip():
                errs.append("{{caveats}} AYRICA SƏTİRDƏ OLMALIDIR: \"%s\"" % ln.strip()[:80])
            errs.extend(_caveat_note_errors(findings, attribution))
            out.append(caveats_text(findings, attribution, ct.group(1) or "az"))
            continue
        ht = HYP_TOKEN.search(ln)
        if ht:   # hipotezlər cədvəli hypotheses.json-dan yaranır (rəqəmlər calc-dan)
            if HYP_TOKEN.sub("", ln).strip():
                errs.append("HİPOTEZLƏR TOKENİ AYRICA SƏTİRDƏ OLMALIDIR (sətrin qalan mətni silinərdi): \"%s\"" % ln.strip()[:80])
            out.append(hypotheses_table(hypotheses, findings, ht.group(1) or "az"))
            continue
        at = ANGLE_TOKEN.search(ln)
        if at:   # yanaşmalar cədvəli angles.json-dan yaranır (rəqəmlər triangulate-dan)
            if ANGLE_TOKEN.sub("", ln).strip():
                errs.append("YANAŞMA TOKENİ AYRICA SƏTİRDƏ OLMALIDIR (sətrin qalan mətni silinərdi): \"%s\"" % ln.strip()[:80])
            out.append(angles_table(angles, findings, at.group(1) or "az"))
            continue
        rt = RD.TOKEN.search(ln)
        if rt:   # sualın yorumları cədvəli readings.json-dan yaranır
            if RD.TOKEN.sub("", ln).strip():
                errs.append("{{readings}} AYRICA SƏTİRDƏ OLMALIDIR (sətrin qalan mətni silinərdi): \"%s\"" % ln.strip()[:80])
            out.append(RD.table(readings, findings, rt.group(1) or "az"))
            continue
        kt = KT_TOKEN.search(ln)
        if kt:   # müstəqil Fable tənqidi (#2): əsas rəqəmlər cədvəli əl ilə yox, tapıntılardan yaranır
            if KT_TOKEN.sub("", ln).strip():
                errs.append("{{key_table}} AYRICA SƏTİRDƏ OLMALIDIR (sətrin qalan mətni silinərdi): \"%s\"" % ln.strip()[:80])
            for f in findings:
                if isinstance(f, dict) and f.get("key"):
                    for k in ("indicator", "unit", "period"):
                        bad = [d for d in stray_field_digits(f.get(k)) if not field_digit_ok(d, f.get(k), f)]
                        if bad:
                            errs.append("TAPINTI SAHƏSİNDƏ MƏNBƏSİZ RƏQƏM: %s \"%s\" (%s). Sahədə yalnız söz, il və tarix olsun; "
                                        "rəqəm ayrıca tapıntıdır (maddə/kod nömrəsi və tapıntının öz sitatındakı rəqəm qəbul olunur)" % (k, f.get(k), ", ".join(bad)))
            out.append(key_table(findings, kt.group(1) or "az"))
            continue
        def sub_fu(m):
            v = sub_f(m)
            f = by_id.get(m.group(1))
            u = (_str(f.get("unit")) or "").strip() if f else ""
            if stray_field_digits(u):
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
                       r"|G7|G8|G20|EA-?(?:19|20|21)|EU-?(?:27|28)|S&P 500|FTSE 100|M[0-3]|FY ?(?:19|20)\d{2}|[1-4]Q|CO2|H2O|PM2\.5|COVID-19|SARS-CoV-2|[2-6]G|B2B|B2C|C2C|D2C|P2P|Web\s?[23](?:\.0)?|Industry 4\.0|Sənaye 4\.0|Q[1-4]|H[12]"
                       r"|(?:19|20)\d{2}\s*=\s*100(?!\d)")   # indeks bazası etiketi: "2010=100"


YEAR_MONTH_AFTER = re.compile(r"(?i)-?[^\W\d_]{0,4}\s+(?:%s)" % _MON)   # "qiyməti {{y:2025}}-in dekabrında": ildən sonra ay adı, tarixdir
YEAR_SUFFIX = re.compile(r"(?i)\s*(?:-?(?:c[iıuü]|ci|cı|cu|cü)\b|-?(?:ildə|ilin|ili|il)\b|\s*(?:year|il|г\.|года?|году|yılında|yılı)\b)")
# {{y:}}-dən əvvəl/sonra say mənası verən sözlər (Fable #8: "has {{y:2025}} outlets", "AZN {{y:1999}}", "{{y:2030}} tona")
Y_BAD_BEFORE = re.compile(r"(?i)(?:[$€£₼₽₺]|\b(?:AZN|USD|EUR|GEL|RUB|TRY|manat|lari|has|have|had|reached|reach|totall?(?:ed|s)?|count|number(?: of)?|"
                          r"sayı|çatıb|çatdı|çatır|qiyməti?|price[sd]?|stood at|amounted to|equals?|составил[аио]?|достиг\w*)|[:=])\s*$")
Y_BAD_AFTER = re.compile(r"(?i)[\s-]*(?:(?:dır|dir|dur|dür|tır|tir|tur|tür)\b|təşkil\b|tona?\b|tons?\b|branches|outlets|nəfər|filial|ədəd|dollar|manat|lari|euro|bal\b|xal\b|points?\b|баллов|балла?\b|puan)")   # "In 2025 customers..." il ola bilər


YEAR_TOKEN_RE = re.compile(r"\{\{\s*y\s*:\s*([^{}\n]{1,40}?)\s*\}\}")
ANY_F_TOKEN_RE = re.compile(r"\{\{\s*(f|fu)\s*:\s*([\w.-]+)\s*\}\}")
SRC_YEAR_TOK_RE = re.compile(r"\{\{\s*(y|f|fu|n)\s*:\s*([^{}\n]{1,80}?)\s*\}\}")
REPORT_YEAR_RE = re.compile(r"(?<!\d)(?:19|20)\d{2}(?!\d)")
_NONPERIOD_AFTER_RE = re.compile(
    r"(?i)^\s*[-–]?\s*(?:c[ıiuü]|ci)?\s*(?:strateg\w*|plan\w*|proqram\w*|hədəf\w*|vision\w*|baxış\w*|sənəd\w*|"
    r"qanun\w*|law\w*|acts?\b|directive\w*|regulation\w*|model\w*|target\w*|mağaza\w*|store\w*|outlet\w*|"
    r"employees?|customers?|ton\w*|tonne\w*|usd|eur|azn|dollar\w*|manat\w*|avro\w*|euro\w*|rubl\w*|"
    r"lir[ae]\w*|lari|tenge|dirham\w*|riyal\w*|nəfər|ədəd|filial\w*|milyon\w*|milyard\w*|mln|mlrd|min|"
    r"thousand|faiz|percent|процент|"
    r"buraxılış\w*|hesabat\w*|nəşr\w*|bülleten\w*|sorğu\w*|"
    r"report\w*|release\w*|edition\w*|bulletin\w*|survey\w*|publication\w*|"
    r"выпуск\w*|отч[её]т\w*|издан\w*|бюллетен\w*|обзор\w*|опрос\w*|релиз\w*|"
    r"rapor\w*|bülten\w*|yayın\w*|baskı\w*|sürüm\w*|anket\w*|dergi\w*|neşir\w*|"
    r"yanvar\w*|fevral\w*|mart\w*|aprel\w*|may\w*|iyun\w*|iyul\w*|avqust\w*|sentyabr\w*|oktyabr\w*|noyabr\w*|dekabr\w*|"
    r"january\w*|february\w*|march\w*|april\w*|june\w*|july\w*|august\w*|september\w*|october\w*|november\w*|december\w*|"
    r"ocak\w*|şubat\w*|nisan\w*|mayıs\w*|haziran\w*|temmuz\w*|ağustos\w*|eylül\w*|ekim\w*|kasım\w*|aralık\w*|"
    r"январ\w*|феврал\w*|март\w*|апрел\w*|ма[йя]\w*|июн\w*|июл\w*|август\w*|сентябр\w*|октябр\w*|ноябр\w*|декабр\w*)")


def _period_years(f):
    per = str(f.get("period", ""))
    ys = set(REPORT_YEAR_RE.findall(per))
    ys |= {y[:2] + z for y, z in re.findall(r"((?:19|20)\d{2})/(\d{2})\b", per)}
    return ys


def _year_allowed(f):
    """Rəqəmin yanında yazıla bilən illər: yalnız tapıntının öz dövrü. Müqayisə bazası, sabit qiymət bazası,
    nəşr tarixi, müəllif-il sitatı kimi istinad illəri _year_ref_ok-dakı konkret qəliblərlə keçir.
    Əvvəlki "sitatda olan hər il keçir" qaydası yanlış təsdiq verirdi: sitat "2024-cü ildə 12,1 …, 2023-cü ildə
    isə 11,5" olanda 2024 rəqəmi "2023-cü ildə 12,1" kimi yazıla bilirdi (Claude yoxlaması, v0.10.2)."""
    ys = set(_period_years(f))
    if ys and all(int(y) >= today().year for y in ys):
        # Cari/gələcək dövr (proqnoz, hədəf): mənbə dövrün ilini özü yazmırsa yoxlama aparılmır; yazırsa aparılır
        # (2030 proqnozu "2024-cü ildə olub" kimi yazılsa rədd).
        qys = set()
        for k in ("quote", "context"):
            qys |= set(REPORT_YEAR_RE.findall(str(f.get(k) or "")))
        if not (ys & qys):
            return set()
    return ys


def _year_is_period_like(text, m):
    before = to_ascii(text[max(0, m.start() - 30):m.start()])
    after = to_ascii(text[m.end():m.end() + 60])
    if re.search(r"(?i)(?:©|\(c\)|copyright)\s*$", before):
        return False
    if re.search(r"(?i)\b(?:since|bəri|бəri)\s*$", before):
        return False
    if re.search(r"(?i)(?:\d{1,2}\s+(?:%s)\.?\s+|\b(?:%s)\.?\s+\d{1,2}(?:st|nd|rd|th)?,?\s+|\d{1,2}[./-]\d{1,2}[./-])\s*$"
                 % (MONTHS, MONTHS), before):
        return False
    if re.search(r"\d{2}[-./]$", before) or re.match(r"[-./]\d{2}[-./]\d{2}", after) or re.match(r"-\d{2}-\d{2}", after):
        return False
    return not _NONPERIOD_AFTER_RE.match(after)


def _year_unit_context(text, pos):
    ls = text.rfind("\n", 0, pos) + 1
    le = text.find("\n", pos)
    le = len(text) if le < 0 else le
    line = text[ls:le]
    if line.lstrip().startswith("|"):
        return line, line, pos - ls
    rel = pos - ls
    s = 0
    for m in re.finditer(r"[.!?](?:\s|$)", line[:rel]):
        s = m.end()
    mm = re.search(r"[.!?](?:\s|$)", line[rel:])
    e = rel + mm.start() + 1 if mm else len(line)
    sent = line[s:e]
    srel = rel - s
    cs, ce = 0, len(sent)
    for m in re.finditer(r";\s*|,\s+", sent):
        if m.end() <= srel:
            cs = m.end()
        elif m.start() >= srel:
            ce = m.start()
            break
    clause = sent[cs:ce]
    return clause, sent, srel


def _year_ctx_for(clause, sent, allowed, fig_pos=None):
    if REPORT_YEAR_RE.search(clause):
        return clause
    if not allowed:
        return ""
    return sent[:fig_pos] if fig_pos is not None else sent


_YEAR_AFTER_FIG_RE = re.compile(
    r"^[^.;]{0,40}?\b(?:in|for|during|as\s+of|by\s+end\s+of|at\s+the\s+end\s+of|в|за|на\s+конец)\s+"
    r"(?:(?:fiscal|FY|calendar)\s+)?(?:19|20)\d{2}\b", re.I)

_REL_PREV_YEAR_RE = re.compile(
    r"(?i)əvvəlki il|ötən il|keçən il|bir il əvvəl|il əvvəl|previous year|prior year|a year earlier|a year before|"
    r"year earlier|year before|last year|годом ранее|прошл\w* год|предыдущ\w* год|geçen yıl|önceki yıl|bir önceki")

# Bazis/müqayisə/nəşr ili: rəqəmin dövrü deyil, istinad ili keçə bilər (AZ/EN/RU/TR).
_YEAR_AFTER_REF_RES = [re.compile(p, re.I) for p in (
    r"^\s*(?:-\w{1,4})?\s*(?:illə|ilə|il)?\s*(?:müqayisə\w*|nisbət\w*)",          # "-cü illə müqayisədə", "-cü ilə nisbətən"
    r"^\s*['’][a-zəöüğışç]+\s+(?:göre|kıyasla|nazaran)",                    # "2023'e göre" (TR)
    r"^\s+(?:compared|versus|vs\.?)\b",                                     # "2023 compared with ..."
    r"^\s+(?:baseline|base\s+year)\b",                                      # EN baza ili
    r"^\s*(?:-\w{1,4})?\s*il\s+qiymət\w*",                                  # "2015-ci il qiymətləri ilə"
    r"^\s*=\s*\d+\b",                                                       # "(2010=100)" indeks bazası
    r"^\s*[-–—/]\s*(?:19|20)\d{2}",                                         # aralıq başı "2019–2024"
    r"^\s*(?:-\w{1,4})?\s*(?:il\s+|year\s+)?(?:\w+\s+){0,2}?(?:buraxılış\w*|nəşr\w*|bülleten\w*|hesabat\w*|rapor\w*|report\w*|release\w*|edition\w*|publication\w*|bulletin\w*|baskı\w*|выпуск\w*|отч[её]т\w*|издан\w*|релиз\w*|обзор\w*)",  # nəşr ili
)]
_YEAR_BEFORE_REF_RES = [re.compile(p, re.I) for p in (
    r"(?:compared\s+(?:with|to)\s+(?:a\s+)?|in\s+comparison\s+(?:with|to)\s+|versus\s+|vs\.?\s+|relative\s+to\s+)$",  # EN müqayisə
    r"(?:в\s+сравнении\s+с|по\s+сравнению\s+с|в\s+сравнении\s+с\s+202\d\s+года)\s*$",                                  # RU müqayisə ("в сравнении с 2023")
    r"(?:base\s+year\s+(?:of\s+)?|baseline\s+(?:of\s+)?)$",                                                             # EN baza ili qabaqda
    r"(?:constant|fixed[\s-](?:price|prices))\s*$",                                                                     # "constant 2015 US$"
    r"(?:\d\s*[-–—]\s*)$",                                                                                              # aralıq sonu "2019–2024"
    r"(?:published|released|issued)\s+(?:in\s+)?(?:\w+\s+)?$",                                                          # "published in March 2025"
)]


def _year_ref_ok(ctx, m):
    """İl rəqəmə istinaddırsa (müqayisə bazası, sabit qiymət, nəşr tarixi, müəllif-il sitatı,
    indeks bazası, aralıq ucu) True qaytarır."""
    before = ctx[max(0, m.start() - 90):m.start()]
    after = ctx[m.end():m.end() + 90]
    if any(rx.match(after) for rx in _YEAR_AFTER_REF_RES):
        return True
    if any(rx.search(before) for rx in _YEAR_BEFORE_REF_RES):
        return True
    # "in 2015 prices" (EN sabit qiymət): il + prices sözü
    if re.search(r"(?i)\b(?:in|at)\s+$", before) and re.match(r"(?i)^\s+(?:prices|price|deflator)\b", after):
        return True
    # Müəllif-il sitatı: "(World Bank 2025)" — mötərizədə yalnız baş hərfli ad(lar) + il + ")"
    if (re.search(r"\(\s*(?:[A-ZÇƏĞİÖŞÜa-zçəğışöü][\w\-'’]*[\s,]+){1,4}$", before)
            and re.search(r"(?i)^\s*(?:\)|,?\s*(?:p\.|s\.|pp\.|p))", after)
            and re.search(r"\(\s*[A-ZÇƏĞİÖŞÜ][\w\-'’]*(?:\s+[A-ZÇƏĞİÖŞÜ][\w\-'’]*)*[\s,]*$", before)):
        return True
    return False


def _year_problem(R, label, f, ctx, allowed, seen):
    years = REPORT_YEAR_RE.findall(ctx)
    if not years or any(y in allowed for y in years):
        return
    if _REL_PREV_YEAR_RE.search(ctx) and any(str(int(y) - 1) in allowed for y in years):
        return
    like = [y for m in REPORT_YEAR_RE.finditer(ctx) for y in [m.group()]
            if not _year_ref_ok(ctx, m) and _year_is_period_like(ctx, m)]
    if not like:
        return
    ys = ", ".join(dict.fromkeys(years))
    msg = ("İL UYĞUN DEYİL: %s, hesabatda %s, tapıntının dövrü %s. Cümlədəki ili tapıntının dövrü ilə "
           "uyğunlaşdır və ya düzgün tapıntıya istinad et" % (label, ys, f.get("period")))
    key = (label, ys, str(f.get("period")), str(f.get("value")))
    if key not in seen:
        seen.add(key)
        R.bad(msg)


# Rəqəmdən dərhal sonra mötərizədə öz ili: "X (2024)", "X mln manat (2024-cü il)", "X (Patzl et al., 2024)". Fellə başlayan mötərizə
# ("(up from 2022)") bura düşmür. Real hesabatlarda (2026-12-13/15) "X (2012) və Y (2024)" formasının hamısı yanlış rədd olunurdu.
_OWN_YEAR_RE = re.compile(
    r"^[\"”»'’*_\s]*(?:[^\W\d_][^\W\d_/.%]*[\"”»*_]*\s+){0,3}\(([A-ZÇƏĞİÖŞÜА-ЯЁ][^()\d\x01]{1,60}[\s,]+)?"
    r"((?:19|20)\d{2})(?:-?(?:ci|cı|cu|cü)?\s*(?:il|г\.?|год))?\)")


def _own_year(sent, fpos, allowed):
    """Rəqəmin öz mötərizəsindəki il: "ok", yanlış il (sətir) və ya None (qərar yoxdur, adi yoxlama işləyir).
    Müəllif-il istinadında ("(Gerwig, 2021)") il nəşr ili ola bilər, ona görə uyğunsuzluğu rədd səbəbi deyil. Cümlədə rəqəmdən
    əvvəl mötərizədən kənar başqa il varsa ("2023-cü ildə X (Geostat, 2024)"), uyğunluq da qərar vermir."""
    m = _OWN_YEAR_RE.match(sent[fpos + 1:])
    if not m:
        return None
    if m.group(2) not in allowed:
        return None if m.group(1) else m.group(2)
    head = re.sub(r"\([^()]*\)", " ", sent[:fpos])
    return "ok" if all(y in allowed for y in REPORT_YEAR_RE.findall(head)) else None


def _mask_note_cells(work, st):
    """Cədvəl sətrində rəqəmdən SONRAKI uzun izah xanalarının ilini silir ("WCP-nin 2023 sayından fərqli tərif ola bilər").
    Qısa dövr xanası ("| 2023 |") və rəqəmdən əvvəlki sətir adı qalır. Uzunluq dəyişmir."""
    ls = work.rfind("\n", 0, st) + 1
    le = work.find("\n", st)
    le = len(work) if le < 0 else le
    if not work[ls:le].lstrip().startswith("|"):
        return work
    cut = work.find("|", st, le)
    if cut < 0:
        return work
    cells = work[cut:le].split("|")
    cells = [REPORT_YEAR_RE.sub(lambda m: " " * len(m.group()), c)
             if len(re.findall(r"[^\W\d_]", c)) > 25 and "\x01" not in c else c for c in cells]
    return work[:cut] + "|".join(cells) + work[le:]


def check_report_years(R, findings, md, src=None, token_mode=False):
    seen = set()
    if token_mode and src is not None:
        out, toks, pos = [], [], 0
        cur = 0
        for m in SRC_YEAR_TOK_RE.finditer(src):
            out.append(src[cur:m.start()])
            pos += m.start() - cur
            kind, body = m.group(1), m.group(2).strip()
            if kind == "y":
                out.append(body)
                pos += len(body)
            elif kind == "n":
                b = re.sub(r"\d", " ", body)
                out.append(b)
                pos += len(b)
            else:
                out.append("\x01")
                toks.append((pos, pos + 1, body))
                pos += 1
            cur = m.end()
        out.append(src[cur:])
        work = "".join(out)
        by_id = {str(f.get("id")): f for f in findings if isinstance(f, dict) and f.get("id") not in (None, "")}
        for st, en, fid in toks:
            f = by_id.get(fid)
            if not f:
                continue
            if f.get("type") == "estimate" and not _period_years(f):
                continue
            allowed = _year_allowed(f)
            if not allowed:
                continue
            clause, sent, fpos = _year_unit_context(_mask_note_cells(work, st), st)
            own = _own_year(sent, fpos, allowed)
            if own == "ok":
                continue
            if own:
                key = (f.get("indicator", fid), own, str(f.get("period")), str(f.get("value")))
                if key not in seen:
                    seen.add(key)
                    R.bad("İL UYĞUN DEYİL: %s, rəqəmin mötərizəsində %s, tapıntının dövrü %s. Cümlədəki ili "
                          "tapıntının dövrü ilə uyğunlaşdır və ya düzgün tapıntıya istinad et" % (key[0], own, f.get("period")))
                continue
            ctx = _year_ctx_for(clause, sent, allowed, fpos)
            # Rəqəmdən əvvəl eyni bənddə ən yaxın dövr ili həlledicidir: "2023-cü ildə ixrac X olub və
            # 2024-cü ildə də artım davam edib" cümləsində sonrakı 2024 əvvəlki 2023-ü "ört-basdır" etməməlidir.
            cidx = sent.find(clause) if clause else -1
            if cidx >= 0 and cidx <= fpos <= cidx + len(clause) and not _REL_PREV_YEAR_RE.search(clause):
                head = clause[:fpos - cidx]
                head = head[head.rfind("\x01") + 1:]            # əvvəlki rəqəmdən sonrakı hissə
                tail = clause[fpos - cidx + 1:].split("\x01", 1)[0]
                after = _YEAR_AFTER_FIG_RE.match(tail)          # "X bn in 2025": sonrakı il həlledicidir
                pre = [] if after else [m for m in REPORT_YEAR_RE.finditer(head)
                                        if not _year_ref_ok(head, m) and _year_is_period_like(head, m)]
                if pre and pre[-1].group() not in allowed:
                    y = pre[-1].group()
                    key = (f.get("indicator", fid), y, str(f.get("period")), str(f.get("value")))
                    if key not in seen:
                        seen.add(key)
                        R.bad("İL UYĞUN DEYİL: %s, hesabatda rəqəmdən əvvəl %s, tapıntının dövrü %s. Cümlədəki ili "
                              "tapıntının dövrü ilə uyğunlaşdır və ya düzgün tapıntıya istinad et"
                              % (f.get("indicator", fid), y, f.get("period")))
                    continue
            _year_problem(R, f.get("indicator", fid), f, ctx, allowed, seen)
        return
    clean = drop_comments(md)
    clean = re.sub(r"\]\((?:https?://|www\.|/)[^)]*\)", "]", clean)
    clean = re.sub(r"https?://\S+|\bwww\.\S+", " ", clean)
    groups = {}
    for f in findings:
        if not isinstance(f, dict):
            continue
        if not _period_years(f):
            continue
        raws = raw_numbers(str(f.get("value", "")))
        if len(raws) != 1:
            continue
        key = norm_num(raws[0])
        if key:
            groups.setdefault(key, []).append(f)
    if not groups:
        return
    for m in NUM_RE.finditer(to_ascii(clean)):
        raw = m.group()
        if len(raw) > 80:
            continue
        grp = None
        for k, fs in groups.items():
            if same_number(raw, str(fs[0].get("value", ""))):
                grp = fs
                break
        if not grp:
            continue
        allowed = set()
        for f in grp:
            allowed |= _year_allowed(f)
        if not allowed:
            continue
        clause, sent, fpos = _year_unit_context(clean, m.start())
        ctx = _year_ctx_for(clause, sent, allowed, fpos)
        _year_problem(R, grp[0].get("indicator", "?"), grp[0], ctx, allowed, seen)


CUR_PATTERNS = [
    ("AZN", r"manat[a-zəöüğışç]*|(?<![a-zəöüğışç])azn(?![a-zəöüğışç])|₼|манат[a-zа-я]*"),
    ("USD", r"(?<![a-zəöüğışç])usd(?![a-zəöüğışç])|(?:abş|azərbaycan)\s+dollar[a-zəöüğışç]*|dollar[a-zəöüğışç]*|доллар[a-zа-я]*|\$"),
    ("EUR", r"(?<![a-zəöüğışç])eur(?![a-zəöüğışç])|avro[a-zəöüğışç]*|euro[a-zəöüğışç]*|евро|€"),
    ("RUB", r"(?<![a-zəöüğışç])rub(?![a-zəöüğışç])|rubl[a-zəöüğışç]*|рубл[a-zа-я]*|₽"),
    ("TRY", r"(?<![a-zəöüğışç])try(?![a-zəöüğışç])|(?<![a-zəöüğışç])tl(?![a-zəöüğışç])|lir[ae][a-zəöüğışç]*|лир[a-zа-я]*|₺"),
    ("GEL", r"(?<![a-zəöüğışç])gel(?![a-zəöüğışç])|(?<![a-zəöüğışç])lari(?![a-zəöüğışç])|(?<![а-я])лари(?![а-я])|₾"),
    ("KZT", r"(?<![a-zəöüğışç])kzt(?![a-zəöüğışç])|tenge|теңге|тенге|₸"),
    ("UZS", r"(?<![a-zəöüğışç])uzs(?![a-zəöüğışç])|so['’ʻ‘]?m|(?<![а-я])сум(?![а-я])"),
    ("GBP", r"(?<![a-zəöüğışç])gbp(?![a-zəöüğışç])|£"),
    ("AED", r"(?<![a-zəöüğışç])aed(?![a-zəöüğışç])|dirham[a-zəöüğışç]*|дирхам[a-zа-я]*"),
    ("SAR", r"(?<![a-zəöüğışç])sar(?![a-zəöüğışç])|riyal[a-zəöüğışç]*|риял[a-zа-я]*"),
]
_CUR_RES = [(code, re.compile(pat, re.I)) for code, pat in CUR_PATTERNS]
CUR_ANY_RE = re.compile("(?i)(?:%s)" % "|".join("(?:%s)" % p for _, p in CUR_PATTERNS))
_CUR_SCALE_PREFIX = re.compile(
    r"(?i)[\s\-–—:()\[\]*,]*(?:(?:(?:trilyon|trillion|milyard|billion|mlrd|bn|milyon|million|mln|min|thousand|"
    r"тыс|млрд|млн|трлн|milyar)\w*\.?|(?:m|b|k)\.)[\s\-–—]*)*")
_RATE_RE = re.compile(
    r"(?i)məzənnə|exchange\s*rate|валютн\w*\s+курс|конверс|conversion\s+rate|valyuta\s+kəsi|"
    r"курс\s+валют|usd\s*/\s*azn|azn\s*/\s*usd|dollar\w*\s*/\s*manat|manat\w*\s*/\s*dollar")


def _currencies_in(text):
    s = to_ascii(str(text or ""))
    return {code for code, rx in _CUR_RES if rx.search(s)}


def _strip_md_local(s):
    return re.sub(r"[*_`~]", "", s)


def _currency_adjacent(before, after):
    res = set()
    s = _strip_md_local(to_ascii(after))
    for m in CUR_ANY_RE.finditer(s[:120]):
        if _CUR_SCALE_PREFIX.fullmatch(s[:m.start()]):
            res |= _currencies_in(m.group())
            break
    b = _strip_md_local(to_ascii(before))[-80:]
    for m in reversed(list(CUR_ANY_RE.finditer(b))):
        if re.fullmatch(r"[\s\-–—:()\[\]*,]*", b[m.end():]):
            res |= _currencies_in(m.group())
            break
    return res


def _currencies_near(text, m):
    return _currency_adjacent(text[max(0, m.start() - 40):m.start()], text[m.end():m.end() + 50])


def _quote_currencies(f):
    q = f.get("quote")
    if not isinstance(q, str) or not q or f.get("data_query"):
        return set()
    raws = raw_numbers(str(f.get("value", "")))
    if len(raws) != 1:
        return set()
    core = raws[0]
    qa = to_ascii(q)
    res = set()
    for m in NUM_RE.finditer(qa):
        if len(m.group()) > 80:
            continue
        if same_number(m.group(), core):
            res |= _currencies_near(qa, m)
    return res


def _declared_currencies(f):
    cur = f.get("currency")
    if isinstance(cur, str) and cur.strip():
        cs = _currencies_in(cur)
        if cs:
            return cs
    unit = f.get("unit")
    return _currencies_in(unit) if isinstance(unit, str) else set()


def _is_rate_finding(g):
    txt = " ".join(str(g.get(k) or "") for k in ("indicator", "unit", "currency", "quote", "formula"))
    if _RATE_RE.search(txt):
        return True
    return len(_currencies_in(txt)) >= 2


def _estimate_rate_conversion(f, findings):
    if f.get("type") != "estimate" or not f.get("calc"):
        return False
    res, lits, err = safe_calc(f.get("calc"))
    if err or not lits:
        return False
    for g in findings:
        if g is f or not isinstance(g, dict) or g.get("type") == "estimate":
            continue
        if not _is_rate_finding(g):
            continue
        for raw in raw_numbers(str(g.get("value", ""))):
            for c in canon(raw):
                try:
                    rv = float(c)
                except ValueError:
                    continue
                if any(abs(abs(x) - abs(rv)) <= 1e-6 * max(1.0, abs(rv)) or _scaled_eq(abs(x), abs(rv)) for x in lits):
                    return True
    return False


def _cur_msg(label, where, got, want):
    return ("VALYUTA UYĞUN DEYİL: %s, %s %s, mənbə sitatında %s. Rəqəmi mənbədəki valyutada yaz "
            "və ya məzənnə tapıntısı ilə açıq çevirmə et"
            % (label, where, "/".join(sorted(got)), "/".join(sorted(want))))


def check_currency(R, findings, md, src=None, token_mode=False):
    reported, seen = set(), set()
    for f in findings:
        if not isinstance(f, dict) or _estimate_rate_conversion(f, findings):
            continue
        qc = _quote_currencies(f)
        if not qc:
            continue
        dc = _declared_currencies(f)
        if dc and not (dc & qc):
            msg = _cur_msg(f.get("indicator", "?"), "tapıntı vahidi/valyutası", dc, qc)
            if msg not in seen:
                seen.add(msg)
                R.bad(msg)
            reported.add(id(f))
    if token_mode and src is not None:
        by_id = {str(f.get("id")): f for f in findings if isinstance(f, dict) and f.get("id") not in (None, "")}
        for m in ANY_F_TOKEN_RE.finditer(src):
            f = by_id.get(m.group(2))
            if not f or id(f) in reported or _estimate_rate_conversion(f, findings):
                continue
            qc = _quote_currencies(f)
            if not qc:
                continue
            before = src[max(0, m.start() - 40):m.start()]
            after = src[m.end():m.end() + 50]
            if m.group(1) == "fu":
                after = " " + str(f.get("unit") or "") + " " + after
            rc = _currency_adjacent(before, after)
            if rc and not (rc & qc):
                msg = _cur_msg(f.get("indicator", m.group(2)), "hesabatda", rc, qc)
                if msg not in seen:
                    seen.add(msg)
                    R.bad(msg)
                reported.add(id(f))
        return
    clean = drop_comments(md)
    clean = re.sub(r"\]\((?:https?://|www\.|/)[^)]*\)", "]", clean)
    clean = re.sub(r"https?://\S+|\bwww\.\S+", " ", clean)
    ta = to_ascii(clean)
    groups = {}
    for f in findings:
        if not isinstance(f, dict) or id(f) in reported or _estimate_rate_conversion(f, findings):
            continue
        qc = _quote_currencies(f)
        if not qc:
            continue
        raws = raw_numbers(str(f.get("value", "")))
        if len(raws) != 1:
            continue
        key = norm_num(raws[0])
        if key:
            groups.setdefault(key, []).append((f, qc))
    if not groups:
        return
    for m in NUM_RE.finditer(ta):
        raw = m.group()
        if len(raw) > 80:
            continue
        items = None
        for k, arr in groups.items():
            if same_number(raw, str(arr[0][0].get("value", ""))):
                items = arr
                break
        if not items:
            continue
        rc = _currencies_near(ta, m)
        if not rc:
            continue
        qall = set().union(*(qc for _, qc in items))
        if rc & qall:
            continue
        f = items[0][0]
        msg = _cur_msg(f.get("indicator", "?"), "hesabatda", rc, qall)
        if msg not in seen:
            seen.add(msg)
            R.bad(msg)


def check_src(R, src, findings, md, coverage=None, hypotheses=None, angles=None, log_path=None, attribution=None, readings=None):
    """Token rejimi: hesabat mənbədən yaradılıbmı, mənbədə tokensiz rəqəm varmı, {{n:}} içində kəmiyyət varmı."""
    rendered, errs = render_src(src, findings, coverage, hypotheses, angles, log_path=log_path, attribution=attribution, readings=readings)
    if gap_items(coverage) and not GAPS_TOKEN.search(src):
        R.bad("BOŞLUQLAR BÖLMƏSİ YOXDUR: coverage.json-da %d bölmə tapılmayıb və ya qismən tapılıb. src.md-də boşluqlar başlığının "
              "altına ayrıca sətirdə {{gaps}} yaz (cədvəl coverage.json-dan yaranır)" % len(gap_items(coverage)))
    for e in errs:
        R.bad(e)
    if normalize_report(rendered).strip() != md.strip():
        R.bad("HESABAT MƏNBƏDƏN YARADILMAYIB: <ad>.md <ad>.src.md-nin render nəticəsi ilə eyni deyil. "
              "Hesabatı əl ilə dəyişmə; src.md-ni düzəlt və render_report.py-ni işə sal")
    return check_text(R, src, findings)


def check_text(R, src, findings, said=""):
    """Tokenli mətnin rəqəm qaydaları: src.md və cədvəl xanaları (cell_problems) eyni yoxlamadan keçir. Qaytarır: {{n:}} adları."""
    nonq = []
    plain = FU_TOKEN.sub("\x00", F_TOKEN.sub("\x00", src))   # {{f:}} yerinə işarə: {{n:}}/{{y:}}-in qonşusu tokendirsə görünsün
    # {{y:}}: yalnız il/dövr/tarix; arxasında vahid, qabağında say sözü və ya başqa rəqəmə yapışıq ola bilməz
    for m in Y_TOKEN.finditer(plain):
        body = m.group(1).strip()
        before = to_ascii(Y_TOKEN.sub("\x01", N_TOKEN.sub("\x00", plain[max(0, m.start() - 30):m.start()])))   # \x01 = qonşu {{y:}} token
        before = re.split(r"[.!?]\s|\n", before)[-1]   # say sözü əvvəlki cümlədə ola bilər ("Cəmi X edir.\n- {{y:2026}}-cı il")
        after = to_ascii(Y_TOKEN.sub("\x01", N_TOKEN.sub("\x00", plain[m.end():m.end() + 40])))
        # "Dövr: {{y:...}}." / "Məlumatların tarixi: {{y:...}}." etiket iki nöqtəsi say göstəricisi deyil;
        # "Sayı:"/"Qiymət:" kimi kəmiyyət etiketləri istisna qalır
        colon_label_ok = bool(re.search(r":\s*$", before)) and not re.search(
            r"(?i)(?:sayı|count|number|total|cəmi|qiymət|price|amount|sum|məbləğ|dəyər|value|has|have|had|equals?|bərabər|составил|достиг|çatıb|çatdı|çatır|reached?)\w*\s*:\s*$", before)
        # "Around {{y:2024}}," / "Over {{y:2019–2024}}," zaman mənasındadır (kəmiyyət mənası arxadakı vahidlə tutulur)
        temporal_ok = bool(re.search(r"(?i)\b(?:around|over)\s*$", before))
        why = None
        if not DATE_OK.fullmatch(body):
            why = "İL VƏ YA TARİX DEYİL"
        elif QUANTITY_AFTER.match(after) or _SCALE_RE.match(after):
            why = "ARXASINDA VAHİD (il kimi yazılmış say)"
        elif QUANTITY_BEFORE.search(before[-4:]) or (YEAR_COUNT_BEFORE.search(before) and not temporal_ok) or Y_BAD_AFTER.match(after) or \
                (Y_BAD_BEFORE.search(before) and not colon_label_ok and not YEAR_SUFFIX.match(after) and not YEAR_MONTH_AFTER.match(after)):   # "...dövriyyəsidir: {{y:2025}}-ci ildə" ildir
            why = "QABAĞINDA SAY SÖZÜ VƏ YA VAHİD"
        elif re.search(r"(?:\x00|\d)[\s\-\u2013\u2014]{0,2}$", before) or re.search(r"\x01\s*$", before) or \
                re.match(r"[\s\-\u2013\u2014]{0,2}(?:\x00|\d)", after) or re.match(r"\s*\x01", after):   # "{{y:2019}}–{{y:2024}}" aralıqdır, yapışıqlıq deyil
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
        group = re.fullmatch(r"G7|G8|G20|E[AU]-?\d{2}", body.strip()) and re.match(r"(?i)\s+(?:ölkə|countr|econom|стран|ülke|member)", after)   # "G20 ölkələri": addır, 20 ölkə deyil
        if why is None and not group and re.search(r"\d$", body) and (QUANTITY_AFTER.match(after) or _SCALE_RE.match(after)):
            why = "ARXASINDA VAHİD"
        if why is None and re.match(r"\d", body) and QUANTITY_BEFORE.search(before[-4:]):
            why = "QABAĞINDA VAHİD"
        if why is None and ((re.match(r"\d", body) and re.search(r"(?:\x00[\s\-\u2013\u2014]{0,2}|\d[\-\u2013\u2014]?)$", before))
                            or (re.search(r"\d$", body) and re.match(r"(?:[\s\-\u2013\u2014]{0,2}\x00|[\-\u2013\u2014]?\d)", after))):
            why = "BAŞQA RƏQƏMƏ YAPIŞIQ"
        if why is None and re.fullmatch(r"[\d\s.,:/\u2013-]+", body) and not re.fullmatch(
                r"\d{1,2}[./]\d{1,2}[./](?:19|20)\d{2}|(?:19|20)\d{2}\s*[/\u2013-]\s*(?:19|20)?\d{2}|\d{1,2}:\d{2}", body.strip()):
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
        is_pct = "%" in unit or any(w in unit for w in ("percent", "faiz", "процент", "yüzde", "p.p", "pp", "bənd")) or str(f.get("value", "")).strip().endswith("%")
        after = to_ascii(F_TOKEN.sub(" ", N_TOKEN.sub(" ", src[m.end():m.end() + 30])))
        if is_pct and _SCALE_RE.match(after):
            R.bad("VAHİD UYĞUN DEYİL: {{f:%s}} faiz tapıntısıdır, hesabatda miqyas sözü ilə yazılıb" % m.group(1))
        elif unit and not is_pct and PCT_AFTER.match(after):
            R.bad("VAHİD UYĞUN DEYİL: {{f:%s}} vahidi \"%s\", hesabatda faiz kimi yazılıb" % (m.group(1), unit))
    t = normalize_report(src)
    t = drop_comments(t)
    t = SEARCH_TOKEN.sub(" ", CAV_TOKEN.sub(" ", ANGLE_TOKEN.sub(" ", HYP_TOKEN.sub(" ", GAPS_TOKEN.sub(" ", KT_TOKEN.sub(" ", FU_TOKEN.sub(" \x00 ", F_TOKEN.sub(" \x00 ", t))))))))   # \x00 = tapıntı dəyərinin yeri
    t = N_TOKEN.sub(lambda m: re.sub(r"\d", " ", m.group(1)), t)
    t = re.sub(r"(\{\{\s*y\s*:[^{}]*\}\})\s*=\s*100(?!\d)", r"\1", t)   # indeks bazası "(2010=100)": 100 tokensiz say deyil
    t = Y_TOKEN.sub(" ", t)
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
    quotes += " " + str(said).lower()
    for g in spelled_quantities(t):
        if g.lower() in quotes:
            continue   # mənbənin öz sözləri ("eight to nine million tenge")
        R.bad("YAZI İLƏ RƏQƏM src.md-də: \"%s\". Kəmiyyəti sözlə təkrarlama; yalnız {{f:id}} işlət" % g)
    for r in sorted(set(bad))[:30]:
        R.bad("TOKENSİZ RƏQƏM src.md-də: %s. Kəmiyyəti {{f:id}} və ya {{fu:id}}, ili/tarixi {{y:...}}, ad/versiya/maddəni {{n:...}} ilə yaz" % r)
    return nonq


def plugin_version():
    try:
        p = Path(__file__).resolve().parent.parent / ".claude-plugin" / "plugin.json"
        return str(json.loads(p.read_text(encoding="utf-8")).get("version") or "")
    except Exception:
        return ""


def write_verified_sidecar(stem, findings_path):
    """Yalnız keçmiş yoxlama üçün maşın-oxunaqlı yan fayl: <ad>.verified.json."""
    try:
        import hashlib
        h = hashlib.sha256(Path(findings_path).read_bytes()).hexdigest()
        d = {"verdict": "KEÇDİ", "date": today().isoformat(), "plugin_version": plugin_version(),
             "findings_sha256": h}
        Path(str(stem) + ".verified.json").write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    except Exception:
        pass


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
    EPMC_USED.clear()
    R = Run(delay)
    src_path = Path(str(stem) + ".src.md")
    token_mode = src_path.exists()
    # müstəqil tənqid (#4): iki yol (token və köhnə mətn skanı) agentə tokensiz yazmağa imkan verirdi; token rejimi məcburidir.
    # VERIFY_LEGACY_MD=1 yalnız köhnə mətn yoxlamalarının regressiya sınaqları üçündür: belə nəticə "ok" sayılmır (marker "test").
    legacy = not token_mode and os.environ.get("VERIFY_LEGACY_MD") == "1"
    if not token_mode and not legacy:
        R.bad("HESABAT MƏNBƏSİ YOXDUR: %s tapılmadı. Hesabatı token rejimində yaz (report-template): rəqəmlər {{f:id}}, "
              "illər {{y:...}}, sonra render_report.py ilə <ad>.md-ni yarat" % src_path.name)
    scan = strip_for_scan(md)
    allowed, period_years, raw_vals = set(), set(), []
    st = {"key_single": [], "assumptions": [], "ambiguous": [], "facts": 0, "verified": 0, "estimates": 0, "tiers": {}, "manual_tier": [], "key": 0,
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
                    R.landing[strip_text_fragment(src["source_url"])] = src["source_page"]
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
        has_api_query = f.get("data_query") not in (None, "")
        if has_api_query:
            src_ok = R.check_data_query(name, f)   # sorğu yenidən işlədilir; sitat və dövr-mətn yoxlaması keçirilmir
        else:
            src_ok = R.check_source(name, f.get("value"), f.get("source_url", ""), f.get("quote", ""),
                                    render=f.get("render") == "js")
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
        good_corr, corr_tiers = 0, []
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
            bad_indep = None
            for so in _name_list(c.get("source_org")):
                hit = match_main_org(so, f)
                if hit:
                    bad_indep = hit
                    break
            if bad_indep:
                R.bad("MÜSTƏQİL DEYİL: %s, təsdiq mənbəyi eyni quruma (%s) aiddir; bu eyni datadır. "
                      "Rəqəmi özü ölçən başqa qurum tap" % (lab, bad_indep))
                continue
            if has_api_query:   # API cavabı mətn sitatı daşımır: səhifə köçürmə yoxlaması API URL-ni əbəs yükləməsin
                c_page = m_page = (0, "", "", "")
            else:
                c_page = R.page(c.get("source_url", ""), render=c.get("render") == "js") if c.get("source_url") else (0, "", "", "")
                m_page = R.page(f.get("source_url", ""), render=f.get("render") == "js") if f.get("source_url") else (0, "", "", "")
            if not has_api_query and c_page[0] == 200:
                bad_indep = None
                for ov in _name_list(c.get("origin")):
                    if unicodedata.normalize("NFC", ov).strip().lower() == "own":
                        continue
                    hit = match_main_org(ov, f)
                    if hit:
                        bad_indep = hit
                        break
                if bad_indep is None:
                    for w in _occ_windows(c_page[1], c.get("quote", ""), c.get("value", "")):
                        hit = _attr_to_main(w, f)
                        if hit:
                            bad_indep = hit
                            break
                if bad_indep:
                    R.bad("MÜSTƏQİL DEYİL: %s, təsdiq səhifəsi rəqəmi əsas mənbəyə (%s) istinadla verir; bu eyni datadır. "
                          "Rəqəmi özü ölçən başqa qurum tap" % (lab, bad_indep))
                    continue
                if m_page[0] == 200 and m_page[1]:
                    sh_m, sh_c = _word_shingles(m_page[1]), _word_shingles(c_page[1])
                    if len(sh_m) >= 40 and len(sh_c) >= 40:
                        short, long_ = (sh_m, sh_c) if len(sh_m) <= len(sh_c) else (sh_c, sh_m)
                        pct = int(round(100.0 * len(short & long_) / len(short)))
                        if len(short & long_) >= 0.5 * len(short):
                            R.bad("MÜSTƏQİL DEYİL: %s, təsdiq səhifəsi əsas səhifənin surətidir (mətnin %d%%-i eynidir)"
                                  % (lab, pct))
                            continue
            if (c_page[0] == 200 and len(str(f.get("quote", ""))) >= 10 and quote_in_text(f.get("quote", ""), c_page[1])) or \
                    (m_page[0] == 200 and len(str(c.get("quote", ""))) >= 8 and quote_in_text(c.get("quote", ""), m_page[1])):
                R.bad("MÜSTƏQİL DEYİL: %s, təsdiq səhifəsində əsas mənbənin sitatı hərfi keçir (eyni mətnin surəti). "
                      "Rəqəmi özü ölçən başqa qurum tap" % lab)
                continue
            if copied_quote(f.get("quote", ""), c.get("quote", "")):
                R.bad("MÜSTƏQİL DEYİL: %s, sitat əsas mənbədəki sitatla eynidir (köçürmə əlaməti). "
                      "Rəqəmi özü ölçən başqa qurum tap" % lab)
                continue
            c_ok = R.check_source(lab, c.get("value"), c.get("source_url", ""), c.get("quote", ""),
                                  render=c.get("render") == "js")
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
    src_text = None
    angle_info = None
    brain_info = None
    attr_info = None
    read_info = None
    if token_mode:
        R.lines.append("[token rejimi: %s]" % src_path.name)
        try:
            cov_json = json.loads(coverage_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            cov_json = None
        src_text = src_path.read_text(encoding="utf-8")
        hyp_json = read_hypotheses(stem)
        ang_json = read_angles(stem)
        _attr_path = Path(str(stem) + ".attribution.json")
        try:
            _attr_json = json.loads(_attr_path.read_text(encoding="utf-8")) if _attr_path.exists() else None
        except (OSError, ValueError):
            _attr_json = None   # formatını check_attribution ayrıca bildirir
        nonq = check_src(R, src_text, findings, md, cov_json, hyp_json, ang_json,
                         log_path=SL.resolve_log_path(report_path), attribution=_attr_json, readings=RD.read(stem))
        read_info = RD.check(R, stem, findings, md, src_text, report_path, sys.modules[__name__])
        check_hypotheses(R, stem, findings, md, src_text, token_mode)
        angle_info = check_angles(R, stem, findings, md, src_text, token_mode)
        _hyp_ids = {str(h.get("id")).strip() for h in (hyp_json.get("hypotheses") or [])
                    if isinstance(h, dict) and str(h.get("id") or "").strip()} if isinstance(hyp_json, dict) else set()
        _ang_ids = {str(a.get("id")).strip() for a in (ang_json.get("angles") or [])
                    if isinstance(a, dict) and str(a.get("id") or "").strip()} if isinstance(ang_json, dict) else set()
        _cov_secs = set((cov_json.get("items") or {}).keys()) if isinstance(cov_json, dict) and isinstance(cov_json.get("items"), dict) else set()
        brain_info = check_brainstorm(R, stem, token_mode, _hyp_ids, _ang_ids, _cov_secs)
        attr_info = check_attribution(R, stem, findings, src_text)
        for _cg in check_conflicts(R, findings):
            if _cg.get("all_notes"):
                st["discrepancies"].append("%s: %s (%.0f%%). %s" % (
                    _cg["label"], "; ".join(_conflict_part(f) for f in _cg["findings"]),
                    _cg["spread"] * 100,
                    "; ".join(str(f.get("discrepancy_note") or "").strip() for f in _cg["findings"])))
    check_report_years(R, findings, md, src_text, token_mode)
    check_currency(R, findings, md, src_text, token_mode)
    for n in stray:
        R.bad("MƏNBƏSİZ RƏQƏM hesabatda (findings.json-da yoxdur): %s" % n)
    # Miqyas: mənbədə "57,4 milyard", hesabatda "57,4 trilyon" (müstəqil tənqid a01)
    quote_scale = {}
    for f in findings:
        if isinstance(f, dict) and f.get("type") != "estimate" and f.get("quote") and not f.get("data_query"):
            for m in NUM_RE.finditer(to_ascii(f["quote"])):
                sc = scale_at(to_ascii(f["quote"]), m.end())
                if sc:
                    quote_scale.setdefault(norm_num(m.group()), set()).add(sc)
    quote_kind = {}
    for f in findings:
        if isinstance(f, dict) and f.get("type") != "estimate" and f.get("quote") and not f.get("data_query"):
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
                            stripped = str(strip_text_fragment(src[k]))
                            srcs.add(stripped.rstrip("/"))
                            srcs.add(stripped.split("#")[0].rstrip("/"))
        for r in rows:
            if any(k in r for k in EST_MARKS):
                continue
            links = re.findall(r"\]\((https?://[^)\s]+)\)", r) + [refs[x] for x in re.findall(r"\]\[([^\]]+)\]", r) if x in refs]
            if not links:
                R.bad("CƏDVƏL SƏTRİNDƏ MƏNBƏ LİNKİ YOXDUR: %s" % r.strip()[:100])
            elif not any(strip_text_fragment(l).rstrip("/") in srcs or strip_text_fragment(l).split("#")[0].rstrip("/") in srcs for l in links):
                R.bad("CƏDVƏL SƏTRİNDƏKİ LİNK HEÇ BİR TAPINTININ MƏNBƏYİ DEYİL: %s" % r.strip()[:100])
    if st["facts"] and not st["key"]:
        R.bad("ƏSAS RƏQƏM SEÇİLMƏYİB: nəticənin söykəndiyi tapıntılara \"key\": true yaz")
    if not stray and rows:
        R.ok("mənbəsiz rəqəm yoxdur, cədvəl sətirlərində link var")

    # əhatə
    R.lines.append("[əhatə]")
    cov = {"found": 0, "partial": 0, "not_found": 0, "gaps": []}
    cov_items = {}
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
        cov_items = items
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
                langs = {str(x).strip().lower() for x in _lst(v.get("languages")) if str(x).strip()}
                if len(langs) < 2 and not str(v.get("languages_note", "")).strip():
                    R.bad("AXTARIŞ DİLLƏRİ GÖSTƏRİLMƏYİB: %s tapılmayıb və ya natamamdır; ən azı 2 dildə axtar (yerli dil, ingilis, "
                          "regionun ortaq dili) və \"languages\" siyahısına yaz; ikinci dil mənasızdırsa, languages_note-da səbəbini yaz" % k)
                if len(searched) < 2:
                    R.bad("AXTARIŞ YERİ GÖSTƏRİLMƏYİB: %s tapılmayıb və ya natamamdır; ən azı 2 axtarış yeri yaz (searched)" % k)
                else:
                    cov["gaps"].append("%s (%s): axtarılıb: %s" % (k, s, "; ".join(map(str, searched))))
                if token_mode:
                    check_search_refs(R, k, v, report_path)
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
        elif token_mode and not critique_receipt_ok(critique_path):
            R.bad("TƏNQİD İMZASIZDIR: %s critic subagenti tərəfindən yazılmayıb və ya sonra etirazların mətni, "
                  "ciddiliyi, fərziyyələr və ya əks mövqe dəyişdirilib/silinib. critic faylı özü yazır (hook imzalayır); "
                  "sən yalnız response və response_note sahələrini doldura bilərsən" % critique_path.name)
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
    if read_info is not None:
        q.insert(len(q) - 1, "- Yorumlanan sual: \"%s\"\n- Sualın yorumları: %d yorum, %d araşdırılıb%s" % (
            read_info["question"],
            read_info["n"], read_info["researched"],
            "; birmənalı sual sayılıb" if read_info["single"] else
            {True: "; cavab yorumdan asılıdır", False: "; cavab yorumdan asılı deyil"}.get(read_info["changes"], "; cavabın yorumdan asılı olub-olmadığı bilinmir")))
    if angle_info is not None:
        _aps = ", ".join(angle_info.get("approaches") or []) or "yoxdur"
        if angle_info.get("mixed_units"):
            _atxt = "mixed units, skipped"
        elif isinstance(angle_info.get("tri"), dict):
            _tri = angle_info["tri"]
            _atxt = ("median %s, range %s–%s, spread %s%%, converged: %s"
                     % (_fmt_num(_tri_val(_tri, "median")), _fmt_num(_tri_val(_tri, "lo")), _fmt_num(_tri_val(_tri, "hi")),
                        _fmt_num(_tri_val(_tri, "spread_pct")), "yes" if _tri.get("converged") else "no"))
        else:
            _atxt = "numeric answers yoxdur"
        q.insert(len(q) - 1, "- Yanaşmalar: %s; triangulation: %s" % (_aps, _atxt))
    if brain_info is not None:
        q.insert(len(q) - 1, "- Beyin fırtınası: %d ideya, %d seçildi, texnikalar: %s"
                 % (brain_info.get("n", 0), brain_info.get("selected", 0),
                    ", ".join(brain_info.get("techniques") or []) or "yoxdur"))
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
            cited = {strip_text_fragment(f.get("source_url")) for f in findings if isinstance(f, dict) and f.get("source_url")}
            q.insert(len(q) - 1,
                     "- Korpus (dərin araşdırma): %d sənəd tarandı, %d oxuna bildi, %d domen, %d sorğu; hesabatda %d mənbə URL-i istinad edilib"
                     % (scanned, okd, doms, nq, len(cited)))
        except Exception:
            pass
    if st.get("fc_total"):
        q += ["## Fakt yoxlaması", "- %d/%d əsas rəqəmin göstəricisi, dövrü, vahidi və ölkəsi fact-checker subagenti tərəfindən "
              "yoxlanıb (<ad>.factcheck.json). Bu, modelin hökmüdür, skriptin sübutu deyil." % (st["fc_ok"], st["fc_total"]), ""]
    if attr_info and attr_info.get("claims"):
        q += ["## Cümlə-sübut yoxlaması", "- %d iddiadan %d əsas tapıntılı cümlə attribution-judge tərəfindən yoxlanıb "
              "(<ad>.attribution.json); %d supported. Bu, modelin hökmüdür, skriptin sübutu deyil."
              % (attr_info["claims"], attr_info["key_claims"], attr_info["supported"]), ""]
    if EPMC_USED:
        q += ["## Europe PMC", "- PMC bot yoxlaması göstərdi; %d məqalənin sitatı eyni məqalənin Europe PMC nüsxəsində yoxlandı: %s"
              % (len(EPMC_USED), ", ".join(sorted(EPMC_USED.values()))), ""]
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
                       ("Sualdakı yanlış fərziyyələr", (read_info or {}).get("false_premises") or []),
                       ("İnsan baxmalıdır: sualın araşdırılmamış yorumları", (read_info or {}).get("open") or []),
                       ("İnsan baxmalıdır: sorğuları axtarış jurnalında tapılmayan yorumlar", (read_info or {}).get("unlogged") or []),
                       ("İnsan baxmalıdır: təxminlərdəki mənbəsiz fərziyyələr", st["assumptions"]),
                       ("İnsan baxmalıdır: tək (rəsmi) mənbəyə söykənən, ikinci mənbə ilə təsdiqlənməmiş əsas rəqəmlər", st["key_single"][:40]),
                       ("İnsan baxmalıdır: {{n:}} ilə kəmiyyət olmayan kimi işarələnmiş rəqəmlər", nonq[:60]),
                       ("İnsan baxmalıdır: cümlədəki deyim sitatdan tam çıxmayan cümlə-sübut hökmü (partial / unsupported)",
                        ((attr_info or {}).get("manual") or [])[:60]),
                       ("İnsan baxmalıdır: rəqəmin cədvəl sütununun başlığındakı il dövrlə uyğun gəlmir (xəbərdarlıq)",
                        R.col_warnings[:40]),
                       ("Köhnə data", st["stale"]), ("Mənbələr arası fərqlər", st["discrepancies"]),
                       ("Boşluqlar", cov["gaps"]), ("Problemlər", R.problems)):
        if arr:
            q += ["## " + title] + ["- " + a for a in arr] + [""]
    dv = source_diversity_stats(findings, cov_items)
    dv_lines = ["## Mənbə müxtəlifliyi",
                "- Fərqli registrable domenlər: %d" % dv["domains"],
                "- Fakt tapıntıları: %d" % dv["facts"]]
    if dv["top_domain"]:
        dv_lines.append("- Ən böyük pay: %s (%d/%d, %s%%)" % (
            dv["top_domain"], dv["top_count"], dv["facts"], "%g" % round(dv["top_share"] * 100, 1)))
    if dv["per_section"] and dv["linked"]:   # bağ yoxdursa hər bölmə 0 göstərilirdi (real sessiya), bu səs-küydür
        dv_lines.append("- Bölmə üzrə fərqli registrable domenlər: " +
                        "; ".join("%s: %d" % (s, n) for s, n in dv["per_section"].items()))
    q += dv_lines + [""]
    q += ["## Skript nəyi yoxlamır",
          "- Mənbənin özünün düzgünlüyünü", "- Sitatın həqiqətən həmin göstəriciyə, ölkəyə və tərifə aid olduğunu (bunu fact-checker modeli yoxlayır; skript yalnız hökmün mövcudluğunu və dövrün ilini yoxlayır)", "- Cümlədə rəqəm haqqında deyilənin sitatdan çıxıb-çıxmadığını (bunu attribution-judge modeli yoxlayır; skript yalnız claims-in təzəliyini, hökmün qəbzini və iddia ilə bağını yoxlayır)",
          "- Daha yaxşı mənbənin mövcud olub-olmadığını", "- Təhlil və tövsiyələrin əsaslılığını",
          "- Etirazların və onlara verilən cavabların haqlı olub-olmadığını (yalnız mövcudluğunu yoxlayır)", ""]
    try:
        q.insert(0, "<!-- verified-research: %s %s -->" % ("fail" if R.problems else ("test" if legacy else ("ok-archive" if SNAP_USED else "ok")), report_hash(report_path)))
        Path(str(stem) + ".quality.md").write_text("\n".join(q), encoding="utf-8")
    except OSError:
        pass

    if not R.problems and not legacy:
        write_verified_sidecar(stem, findings_path)
        try:
            if os.environ.get("VERIFIED_RESEARCH_KB", "").strip().lower() != "off":
                import findings_kb
                findings_kb.index_dir(Path(report_path).resolve().parent)
        except Exception:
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
