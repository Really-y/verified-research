#!/usr/bin/env python3
"""Tərəfdaş / lead siyahısı: reports/<ad>.leads.json-un yoxlanması, {{lead_table}} və CRM üçün CSV.

Qayda: hər şirkətin hər uyğunluq meyarı mənbə + hərfi sitatla, hər e-poçt mənbə səhifəsində HƏRFİ (mətn, mailto: və ya
Cloudflare-in gizlətdiyi ünvan) tapılmalıdır. Təxmin edilmiş ünvan ("info@" + domen, ad.soyad@ nümunəsi) mənbədə olmadığı
üçün rədd olunur. Şəxsə bağlı ünvan yalnız şirkətin öz saytı və ya rəsmi reyestrdən gəlirsə qəbul olunur və quality.md-də
insan baxışına verilir: plugin fiziki şəxslərin şəxsi məlumatını toplamır.

leads.json:
{"criteria": [{"id": "c1", "text": "Gürcüstanda qeydiyyatlı qəhvə idxalçısı", "required": true}, ...],
 "leads": [{"id": "l1", "name": "X LLC", "country": "GE", "website": "https://x.ge", "role": "idxalçı",
            "evidence": [{"criterion": "c1", "source_url": "...", "quote": "..."}],
            "emails": [{"email": "info@x.ge", "source_url": "https://x.ge/contact"}],
            "contacts": [{"name", "position", "source_url", "quote", "email"?, "email_source_url"?}],   # öz sayt / reyestr
            "legal_name": "შპს X", "legal_name_source": {"source_url": <öz sayt>, "quote": ...},
            "registry": {"source_url": <dövlət reyestri>, "quote": "<kod> <ad> <status>"},
            "contact_note": "yalnız əlaqə forması: https://x.ge/contact"},  # e-poçt tapılmayanda
           ...],
 "excluded": [{"name": "Y", "reason": "..."}]}
"""
import csv
import json
import html
import re
import unicodedata
import urllib.parse

EMAIL_RE = re.compile(r"(?i)(?<![\w.+-])[a-z0-9][a-z0-9._%+-]{0,63}@(?:[a-z0-9-]+\.)+"
                      r"(?!(?:png|jpe?g|gif|webp|svg|avif|ico|css|js|pdf|mp4|woff2?)\b)[a-z]{2,24}(?![\w-])")   # logo@2x.png e-poçt deyil
ROLE_LOCAL = re.compile(r"(?i)^(?:info|sales?|office|contact|contacts|export|import|hello|mail|admin|support|orders?|"
                        r"purchas\w*|procurement|marketing|partners?|partnership|b2b|trade|service|reception|secretary|"
                        r"hr|careers?|jobs|pr|press|media|ofis|satis|satish|satış|elaqe|əlaqə|biz|business|enquir\w*|"
                        r"inquir\w*|general|team|kontakt|zakaz|post|mailbox|dealer|dealers|distribution|wholesale|"
                        r"commercial|customer\w*|client\w*|help|desk|tender|logistics|supply|finance|accounting|legal|"
                        r"ceo|director|management|board|secretariat|noreply|no-reply|webmaster)(?:[._-]?[a-z]{0,3}\d*)?$")
# ümumi qutu: qərar verən şəxsə çatmaya bilər (şöbə ünvanı və ya adlı əlaqə şəxsi daha dəyərlidir)
GENERIC_LOCAL = re.compile(r"(?i)^(?:info|office|hello|hi|mail|contacts?|general|post|mailbox|admin|support|reception|secretary|"
                           r"kontakt|elaqe|əlaqə|team|help|webmaster|noreply|no-reply|ofis|welcome|company|main)\d*(?:[._-][a-z0-9]{1,8})?$")


def email_kind(addr):
    """generic (info@), department (sales@, b2b@, purchasing@), personal (ad.soyad@)."""
    if is_personal(addr):
        return "personal"
    local = addr.split("@", 1)[0]
    if GENERIC_LOCAL.match(local):
        return "generic"
    return "department" if ROLE_LOCAL.match(local) or re.search(r"(?i)sales|export|import|b2b|horeca|wholesale|purchas|procure|"
                                                                r"partner|order|dealer|distrib|trade|commercial|marketing|tender|supply", local) \
        else "generic"


FREEMAIL = {"gmail.com", "googlemail.com", "yahoo.com", "hotmail.com", "outlook.com", "live.com", "mail.ru", "bk.ru",
            "inbox.ru", "list.ru", "yandex.ru", "yandex.com", "ya.ru", "rambler.ru", "icloud.com", "aol.com", "gmx.com",
            "gmx.de", "web.de", "proton.me", "protonmail.com", "mail.com", "box.az", "rambler.ua", "ukr.net", "i.ua",
            "mail.az", "yandex.az", "yandex.kz", "yandex.ua", "yandex.by", "hotmail.com.tr", "outlook.com.tr", "msn.com",
            "ymail.com", "rocketmail.com", "yahoo.co.uk", "hotmail.co.uk", "me.com", "mac.com", "zoho.com", "tutanota.com"}


def cf_decode(hexs):
    """Cloudflare email protection: data-cfemail="<hex>" (brauzer bunu göstərir; ilk bayt açardır)."""
    try:
        b = bytes.fromhex(hexs)
        return "".join(chr(x ^ b[0]) for x in b[1:])
    except ValueError:
        return ""


def _clean_raw(raw):
    """HTML şərhləri, <style> və JSON-LD olmayan <script> atılır: istifadəçinin görmədiyi ünvan sayılmır."""
    raw = re.sub(r"(?s)<!--.*?-->", " ", raw or "")
    raw = re.sub(r"(?is)<style\b.*?</style>", " ", raw)
    return re.sub(r"(?is)<script\b(?![^>]*ld\+json)[^>]*>.*?</script>", " ", raw)


def page_emails(text, raw):
    """Səhifədə görünən, mailto:, Cloudflare ilə gizlədilmiş və JSON-LD ünvanlar (kiçik hərflə)."""
    raw = _clean_raw(raw)
    in_raw = {m.group().lower().rstrip(".") for m in EMAIL_RE.finditer(html.unescape(raw))}
    found = set()
    # "<span>Email</span>info@x.ge" mətndə "emailinfo@x.ge" kimi yapışır: HTML-də ayrıca "info@x.ge" varsa, yapışıq atılır.
    # HTML-də yapışıq formada yazılıbsa ("mailorders@"), həqiqi ünvan odur: içindən başqa ünvan "çıxarılmır".
    label = re.compile(r"^(?:e-?mail|mail|e-?poçt|eposta|e-posta|почта|эл\.?почта|email:)[:._-]?")
    for m in EMAIL_RE.finditer(text or ""):
        e = m.group().lower().rstrip(".")
        lm = label.match(e)
        if raw and e not in in_raw and lm and e[lm.end():] in in_raw:
            e = e[lm.end():]
        found.add(e)
    for m in re.finditer(r"(?i)mailto:\s*([^\"'?>\s]+)", raw):
        for e in re.split(r"[,;]", urllib.parse.unquote(html.unescape(m.group(1)))):   # mailto:a@x,b@x
            e = e.strip().lower()
            if EMAIL_RE.fullmatch(e):
                found.add(e)
    # HTML-də ayrıca yazılan ünvan mətndə hərfə yapışıbsa ("Почтаsales@x.ge", "x.geთბილისი"): görünən mətndə varsa qəbul
    low = (text or "").lower()
    found.update(e for e in in_raw if e in low)
    for m in re.finditer(r"(?i)data-cfemail=[\"']([0-9a-f]+)[\"']|/cdn-cgi/l/email-protection#([0-9a-f]+)", raw):
        e = cf_decode(m.group(1) or m.group(2)).lower()
        if EMAIL_RE.fullmatch(e):
            found.add(e)
    for blk in re.findall(r"(?is)<script\b[^>]*ld\+json[^>]*>(.*?)</script>", raw):   # JSON-LD Organization.email
        found.update(m.group().lower().rstrip(".") for m in EMAIL_RE.finditer(html.unescape(blk)))
    return found


def is_personal(addr):
    """Ad.soyad@, a.soyad@, ad_soyad@: şəxsə bağlı ünvan; rol ünvanı (sales@) və tək söz (brendgeorgia@) deyil."""
    local = addr.split("@", 1)[0].lower()
    if ROLE_LOCAL.match(local):
        return False
    parts = [p for p in re.split(r"[._-]", local) if p]
    return len(parts) == 2 and all(p.isalpha() for p in parts) and len(parts[1]) >= 2 and \
        not any(ROLE_LOCAL.match(p) for p in parts)


def _s(x):
    return x.strip() if isinstance(x, str) else ""


_INVIS = dict.fromkeys(map(ord, "­​‌‍⁠﻿"))   # yumşaq defis, sıfır enli simvollar


def norm(t, camel=True):
    """Müqayisə üçün: NFKC, casefold, türk İ/ı -> i, apostroflar və görünməz simvollar atılır, durğu boşluğa çevrilir.
    camel=True: HTML yapışığı "BeridzeFounder" -> "beridze founder" (ad "AzerSun" kimi yazılıbsa camel=False ilə də yoxlanır)."""
    t = unicodedata.normalize("NFKC", (t or "").translate(_INVIS)).replace("⁣", " ")
    if camel:
        t = re.sub(r"(?<=[A-ZÀ-ÞƏĞİŞÇÖÜА-Я])(?=[A-ZÀ-ÞƏĞİŞÇÖÜА-Я][a-zà-ÿəğışçöüа-я])", " ", t)
        t = re.sub(r"(?<=[a-zà-ÿəğışçöüа-я])(?=[A-ZÀ-ÞƏĞİŞÇÖÜА-Я])", " ", t)
    t = t.replace("I", "ı") if re.search(r"[əğışçöüƏĞİŞÇÖÜ]", t) else t   # türkcə: QIZIL ~ Qızıl
    t = t.casefold().replace("̇", "").replace("ı", "i")
    t = re.sub(r"[’'`ʼ]", " ", t)   # "Gıda'nın" -> "gida nin"
    if camel:
        t = re.sub(r"(?<=\d)(?=[^\W\d_])|(?<=[^\W\d_])(?=\d)", " ", t)   # "7DAYS" ~ "7 Days"
    return " " + re.sub(r"[\W_]+", " ", t).strip() + " "


def phrase_in(p, t):
    """Ad/ifadə mətndə bütöv sözlərlə varmı; camel yapışığı ilə və onsuz."""
    return any(norm(p, c).strip() and norm(p, c) in norm(t, c) for c in (True, False))


NAME_STOP = {"llc", "ltd", "inc", "mmc", "jsc", "ojsc", "cjsc", "gmbh", "ag", "sa", "srl", "ooo", "ооо", "зао", "оао", "ао",
             "ip", "ип", "aş", "as", "co", "company", "şti", "sti", "the", "group", "qsc", "asc", "llp", "plc", "შპს", "სს",
             "of", "and", "və", "и", "ve", "n1", "no", "san", "tic", "sanayi", "тоо", "тов", "пао", "пат", "ат", "kft", "sp",
             "zoo", "oy", "ab", "bv", "nv", "spa", "sarl", "sas", "pvt", "pte", "sdn", "bhd", "kg", "corp", "corporation",
             "limited", "geo", "eng", "a", "s", "ş", "mtk", "ltd şti"}
NAME_GENERIC = {"coffee", "tea", "cafe", "café", "trade", "trading", "import", "imports", "export", "exports", "distribution",
                "distributor", "georgia", "gürcüstan", "azerbaijan", "azərbaycan", "international", "global", "holding",
                "service", "services", "food", "foods", "products", "market", "shop", "store", "roasters", "roastery",
                "ყავა", "ყავის", "საქართველო", "кофе", "торг", "трейд", "грузия", "kahve", "qəhvə", "ticaret", "ticarət",
                "enterprise", "industrial", "partners", "solutions", "systems", "company", "sales", "კომპანია", "სადისტრიბუციო",
                "компания", "дистрибуция", "şirkət", "şirket", "firma", "distribusiya", "dağıtım", "gida", "gıda", "qida"}
LEGAL_FORM_LONG = re.compile(r"(?i)məhdud\s+məsuliyyətli\s+cəmiyyət|səhmdar\s+cəmiyyət|limited\s+(?:liability|şirket)|anonim\s+şirket|"
                             r"общество\s+с\s+ограниченной|акционерное\s+общество|შეზღუდული\s+პასუხისმგებლობის|სააქციო\s+საზოგადოება|"
                             r"ინდივიდუალური\s+მეწარმე|fərdi\s+sahibkar|private\s+limited|public\s+limited")
LEGAL_FORM = re.compile(r"(?i)(?:^|[\s,.(«„\"])(?:შპს|სს|ი/მ|llc|ltd|inc|mmc|jsc|ojsc|cjsc|qsc|asc|gmbh|ag|s\.?a\.?|srl|ooo|ооо|"
                        r"зао|оао|ао|пао|тоо|тов|ип|a\.?ş\.?|şti|plc|llp|corp|limited|kft|sp\. z o\.o\.|b\.?v\.?|"
                        r"n\.?v\.?|s\.?p\.?a\.?|sarl|sas|pvt|pte)(?=$|[\s,.)»“\"])")


def name_variants(name, extra=()):
    """[(variant, bütöv_ad)]: "Mziuri (სადისტრიბუციო კომპანია „მზიური“)" -> bütöv ad + mötərizədəki variant; legal_name da."""
    out = []
    for n in (name,) + tuple(extra):
        parts = [v for v in re.split(r"[()/|]", n or "") if v.strip()]
        out += [(v, len(parts) == 1) for v in parts]
    return out


def _variant_on_page(v, whole, text):
    for camel in (True, False):
        t = norm(text, camel)
        words = norm(v, camel).split()
        core = [w for w in words if w not in NAME_STOP and len(w) >= 2]
        key = [w for w in core if w not in NAME_GENERIC][:3]
        gen = [w for w in core if w in NAME_GENERIC]
        if key:
            # gürcü sözünə 2 hərfə qədər hal şəkilçisi ("აიდ გრუპი" ~ "გრუპ"); latın/kiril sözləri bütöv ("Gold" ≠ "Golden")
            def pat(w):
                if re.search(r"[\u10d0-\u10ff]", w) and len(w) >= 4:   # ჯგუფი -> ჯგუფმა, ჯგუფს, ჯგუფის
                    return r" %s[\u10d0-\u10ff]{0,3} " % re.escape(w[:-1] if w.endswith("\u10d8") else w)
                return r" %s " % re.escape(w)
            if all(re.search(pat(w), t) for w in key) and (len(key) > 1 or not gen or not whole or any(" %s " % g in t for g in gen)):
                return True
        elif whole and words and " %s " % " ".join(words) in t:   # "Coffee Co": yalnız bütöv ad
            return True
    return False


def _name_on_page(name, text, extra=()):
    """Şirkətin adı səhifədə bütöv söz kimi varmı (hüquqi forma sözləri atılır: LLC, MMC, შპს ...).
    Tək fərqləndirici sözlü adda ("Royal Coffee") addakı ümumi sözlərdən biri də səhifədə olmalıdır."""
    return any(_variant_on_page(v, whole, text) for v, whole in name_variants(name, extra))


_TR = str.maketrans({"ə": "a", "ı": "i", "ş": "s", "ç": "c", "ğ": "g", "ö": "o", "ü": "u", "ა": "a", "ბ": "b", "გ": "g",
                     "დ": "d", "ე": "e", "ვ": "v", "ზ": "z", "თ": "t", "ი": "i", "კ": "k", "ლ": "l", "მ": "m", "ნ": "n",
                     "ო": "o", "პ": "p", "ჟ": "zh", "რ": "r", "ს": "s", "ტ": "t", "უ": "u", "ფ": "f", "ქ": "k", "ღ": "gh",
                     "ყ": "q", "შ": "sh", "ჩ": "ch", "ც": "ts", "ძ": "dz", "წ": "ts", "ჭ": "ch", "ხ": "kh", "ჯ": "j", "ჰ": "h",
                     "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ж": "zh", "з": "z", "и": "i", "й": "y",
                     "к": "k", "л": "l", "м": "m", "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u",
                     "ф": "f", "х": "kh", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "sch", "ы": "y", "э": "e", "ю": "yu", "я": "ya"})


def _translits(w):
    b = w.translate(_TR)
    return {w, b, b.replace("kh", "x"), b.replace("f", "p"), w.replace("ə", "e").translate(_TR)}


def brand_words(name, web, V, extra=()):
    """Şirkətin fərqləndirici sözləri (adından) və saytın domen adı (alfa-coffee.ge -> "alfa-coffee")."""
    ws = set()
    for v, _ in name_variants(name, extra):
        ws.update(w for w in norm(v).split() if len(w) >= 2 and w not in NAME_STOP and w not in NAME_GENERIC)
    return ws


def _name_concats(name, extra=()):
    """"Alfa Coffee LLC" -> {"alfa", "alfacoffee", "alfacoffeellc"}: domen/ünvan çox vaxt adın birləşdirilmiş formasıdır."""
    out = set()
    for v, _ in name_variants(name, extra):
        ws = norm(v).split()
        for k in range(1, len(ws) + 1):
            if all(w in NAME_GENERIC or w in NAME_STOP for w in ws[:k]):   # "Coffee Lab" -> "coffee" brend deyil
                continue
            for x in _translits("".join(ws[:k])):
                out.add(x)
    return {x for x in out if len(x) >= 2}


def _lev(a, b):
    if abs(len(a) - len(b)) > 2:
        return 9
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def pos_near_name(pn, pos, text, win=60):
    """Vəzifə səhifədə adın dərhal yanında yazılıbmı (sitat şəxsi telefonu daxil etməmək üçün yalnız ad ola bilər)."""
    t, n = norm(text), norm(pn).strip()
    pw = [w for w in norm(pos).split() if len(w) >= 3]
    if not n or not pw:
        return False
    for m in re.finditer(re.escape(" %s " % n), t):
        ctx = t[max(0, m.start() - win):m.end() + win]
        if all(" %s " % w in ctx for w in pw):
            return True
    return False


def typo_of(label, name, web, V, extra=()):
    """E-poçt domeni şirkətin adının/saytının 1-2 hərflik yanlış yazılışıdırsa düzgün formanı qaytarır
    (real AZ sessiyası: coffee@sensmbyamapola.az, şirkət "SENSUM by Amapola")."""
    lab = re.sub(r"[-\d]", "", (label or "").lower())
    if len(lab) < 6:
        return ""
    plain = set()
    for v, _ in name_variants(name, extra):
        ws = norm(v).split()
        plain |= {"".join(ws[:k]) for k in range(1, len(ws) + 1)}
    if lab in plain or lab in _name_concats(name, extra):
        return ""   # ünvan şirkətin adının özüdür (Cofferica: sayt coffeerica.az, ünvan cofferica.com)
    base = {x for x in plain if len(x) >= 6}
    sl = re.sub(r"[-\d]", "", site_label(V, web)) if V else ""
    if sl:
        base.add(sl)
    for b in sorted(base):
        if b != lab and 0 < _lev(lab, b) <= (1 if len(b) < 9 else 2):
            return b
    return ""


def site_label(V, web):
    host = V.registrable(V.host_of(web)) if web else ""
    return "" if (not host or re.fullmatch(r"[\d.]+", host) or "." not in host) else host.split(".")[0]


def brandish_token(tok, words, name="", web="", V=None, extra=()):
    """Bir hissə şirkətə aiddir: brend sözü/adın birləşmiş forması, və ya onun yer/ümumi sözlə yapışığı ("alfacoffeegeorgia")."""
    if not tok:
        return False
    cands = set()
    for w in words:
        cands |= _translits(w)
    conc = _name_concats(name, extra) if name else set()
    lab = re.sub(r"[-\d]", "", site_label(V, web)) if V else ""
    base = cands | conc | ({lab} if lab else set())
    if tok in base:
        return True
    tail = PLACE_WORDS | NAME_GENERIC | {"official", "llc", "ltd", "mmc", "co", "group", "shop", "store", "page"}
    return any(tok.startswith(b) and (tok[len(b):] in tail or tok[len(b):].isdigit()) for b in base if len(b) >= 3)


def owned_label(s, words, name="", web="", V=None, extra=()):
    """Domen/handle bütövlükdə şirkətindir: bütün hissələr brend, yer və ya ümumi sözdür və ən azı biri brenddir.
    "alfa-coffee" bəli; "alfa-bank", "alfa-stroy", "nino.beridze.alfacoffee" xeyr."""
    parts = [p for p in re.split(r"[-._+]", (s or "").lower()) if p and not p.isdigit()]
    if not parts:
        return False
    if re.sub(r"[-._+\d]", "", s.lower()) in (_name_concats(name, extra) if name else set()):
        return True
    brand = [brandish_token(p, words, name, web, V, extra) for p in parts]
    return any(brand) and all(b or p in PLACE_WORDS or p in NAME_GENERIC for p, b in zip(parts, brand))


def brand_in(words, s, name="", web="", V=None, extra=()):
    """Domen adı və ya ünvanın yerli hissəsi şirkətə aiddirmi: hissələrdən biri şirkətin fərqləndirici sözü (transliterasiya
    ilə: Əliyev ~ aliyev/eliyev, ალფა ~ alfa), bütöv etiket adın birləşmiş forması və ya saytın domen adıdır.
    Alt sətir uyğunluğu YOXDUR: "alfa" ≠ "alfabank"."""
    s = (s or "").lower()
    parts = [p for p in re.split(r"[-._+]", s) if p]
    flat = re.sub(r"[-._+\d]", "", s)
    cands = set()
    for w in words:
        cands |= _translits(w)
    if any(p in cands for p in parts):
        return True
    if name and any(p in _name_concats(name, extra) for p in parts):   # instagram.com/alfacoffee.ge
        return True
    if name and flat in _name_concats(name, extra):
        return True
    lab = site_label(V, web) if V else ""
    return bool(lab) and flat == re.sub(r"[-\d]", "", lab)


ROLE_WORDS = {"info", "sale", "sales", "office", "contact", "contacts", "export", "import", "hello", "hi", "mail", "admin",
              "support", "order", "orders", "purchase", "purchasing", "purchases", "procurement", "marketing", "partner",
              "partners", "partnership", "b2b", "b2c", "trade", "service", "reception", "secretary", "hr", "career", "careers",
              "jobs", "pr", "press", "media", "ofis", "satis", "satish", "elaqe", "biz", "business", "enquiry", "enquiries",
              "inquiry", "inquiries", "general", "team", "kontakt", "zakaz", "post", "mailbox", "dealer", "dealers",
              "distribution", "distributor", "wholesale", "commercial", "customer", "customers", "client", "clients", "help",
              "desk", "tender", "tenders", "logistics", "supply", "finance", "accounting", "legal", "management", "board",
              "secretariat", "noreply", "webmaster", "horeca", "retail", "production", "producer", "factory", "shop", "store",
              "booking", "events", "event", "manager", "department", "dept", "export", "corporate", "corp", "welcome",
              "company", "main", "feedback", "service", "services", "sklad", "opt", "optom", "torg", "hq", "headoffice",
              "sifaris", "sifarish", "siparis", "muhasibat", "muhasib", "muhasebe", "buh", "buhgalter", "buhgalteriya",
              "snab", "snabzhenie", "prodazhi", "prodazha", "zakupki", "zakupka", "kadr", "kadry", "satinalma", "satin",
              "tedarik", "ihracat", "ithalat", "magaza", "magazin", "reklam", "pazarlama", "musteri", "destek",
              "kancelyariya", "priemnaya"}
PLACE_WORDS = {"tbilisi", "batumi", "kutaisi", "rustavi", "georgia", "geo", "ge", "baku", "baki", "ganja", "gence", "az",
               "aze", "azerbaijan", "yerevan", "am", "tr", "istanbul", "ankara", "kz", "almaty", "astana", "ua", "kyiv", "ru",
               "moscow", "eu", "us", "uk", "int", "global", "intl", "en", "ka", "office"}


def role_like(local, name="", web="", V=None, extra=()):
    """Rol/şöbə ünvanı: bütün hissələr rol sözü, yer adı, rəqəm və ya şirkətin brendidir, ən azı biri rol sözüdür.
    "nino.sales@", "info.giorgi@", "hrant@" rol deyil (tanınmayan hissə ad ola bilər)."""
    parts = [re.sub(r"\d+$", "", p) for p in re.split(r"[._+-]", (local or "").lower()) if p]
    parts = [p for p in parts if p]
    if not parts:
        return False
    bw = brand_words(name, web, V, extra) if name else set()
    rp = ROLE_WORDS | PLACE_WORDS
    has_role, ok = False, True
    for p in parts:
        if p in ROLE_WORDS or any(p == a + b and (a in ROLE_WORDS or b in ROLE_WORDS) for a in rp for b in rp if len(a + b) == len(p)):
            has_role = True
        elif p in PLACE_WORDS or (name and brandish_token(p, bw, name, web, V, extra)):
            continue
        else:
            ok = False
    # "tbilisi@", "georgia@": filial/ölkə qutusu (şəxs deyil)
    return ok and (has_role or all(p in PLACE_WORDS for p in parts))


def site_key(V, web):
    """Saytın açarı: domen + yol prefiksi (facebook.com/alfa və facebook.com/beta fərqli şirkətlərdir)."""
    u = urllib.parse.urlsplit(web)
    path = _npath(u.path)
    path = re.sub(r"/(?:index\.\w+)?$", "", path).rstrip("/")
    # sayt kimi haqqımızda/əlaqə səhifəsi verilibsə ("/georgia/en/about-us"), şirkətin bölməsi onun valideynidir
    while True:
        p2 = re.sub(r"(?i)/(?:about(?:-us)?|contacts?(?:-us)?|home|main|haqqimizda|haqqımızda|elaqe|əlaqə|o-nas|kontakty?|"
                    r"iletisim|hakkimizda|company|ka|en|ru|az|tr|ge|de|fr)(?:\.\w+)?$", "", path).rstrip("/")
        if p2 == path:
            break
        path = p2
    # profile.php?id=111 və ?id=222 fərqli səhifələrdir
    q = urllib.parse.parse_qsl(u.query)
    qs = "&".join("%s=%s" % kv for kv in sorted(q) if kv[0].lower() in ("id", "user", "profile", "company", "org", "page_id"))
    return V.registrable(V.host_of(web)) + path.lower() + ("?" + qs if qs else "")


def _npath(p):
    """"/alfa/../beta/x" -> "/beta/x": yol qaçışı başqa şirkətin bölməsini "öz sayt" etməsin."""
    import posixpath
    p = urllib.parse.unquote(p or "/")
    n = posixpath.normpath(p) if p else "/"
    return "" if n in (".", "/") else n


def on_site(V, url, web):
    """URL şirkətin öz saytındadır: eyni domen və (saytın yolu varsa) həmin yolun altında."""
    k, u = site_key(V, web), urllib.parse.urlsplit(url)
    if "?" in k:   # profil səhifəsi: yalnız eyni səhifə
        return site_key(V, url) == k
    base = V.registrable(V.host_of(url)) + _npath(u.path).lower()
    return (base + "/").startswith(k + "/")


def lead_table(leads_doc, lang="az"):
    head = {"az": ("Şirkət", "Ölkə", "Rol", "Meyarlar", "Əlaqə şəxsi", "E-poçt", "Sayt"),
            "en": ("Company", "Country", "Role", "Criteria", "Contact person", "Email", "Website"),
            "ru": ("Компания", "Страна", "Роль", "Критерии", "Контактное лицо", "E-mail", "Сайт"),
            "tr": ("Şirket", "Ülke", "Rol", "Kriterler", "İrtibat kişisi", "E-posta", "Site")}.get(lang) or \
           ("Company", "Country", "Role", "Criteria", "Contact person", "Email", "Website")
    crit = [c for c in (leads_doc or {}).get("criteria") or [] if isinstance(c, dict)]
    cell = lambda x: re.sub(r"\s+", " ", str(x or "")).replace("|", "/").strip()
    rows = ["| %s |" % " | ".join(head), "|" + "---|" * len(head)]
    for ld in (leads_doc or {}).get("leads") or []:
        if not isinstance(ld, dict):
            continue
        met = sorted({_s(e.get("criterion")) for e in ld.get("evidence") or [] if isinstance(e, dict)} & {_s(c.get("id")) for c in crit})
        cts = [c for c in ld.get("contacts") or [] if isinstance(c, dict) and _s(c.get("name"))]
        addrs = [_s(c.get("email")) for c in cts if _s(c.get("email"))] + \
                sorted((_s(e.get("email")) for e in ld.get("emails") or [] if isinstance(e, dict) and _s(e.get("email"))),
                       key=lambda a: {"personal": 0, "department": 1, "generic": 2}[email_kind(a.lower())])
        people = "; ".join("%s (%s)" % (_s(c.get("name")), _s(c.get("position"))) for c in cts)
        web = _s(ld.get("website"))
        rows.append("| %s | %s | %s | %d/%d (%s) | %s | %s | %s |" % (
            cell(ld.get("name")), cell(ld.get("country")), cell(ld.get("role")), len(met), len(crit), ", ".join(met),
            cell(people) or "—", cell(", ".join(dict.fromkeys(addrs))) or "—", "[%s](%s)" % (urllib.parse.urlsplit(web).hostname or web, web) if web else "—"))
    return "\n".join(rows)


def best_email(good, people, kind=False):
    """Ən dəyərli ünvan: adlı əlaqə şəxsinin e-poçtu > şöbə (sales@, b2b@) > ümumi (info@)."""
    cand = [(0, p[2], email_kind(p[2])) for p in people if p[2]] + \
           [({"personal": 0, "department": 1, "generic": 2}[email_kind(a)], a, email_kind(a)) for a, _ in good]
    if not cand:
        return ""
    best = min(cand, key=lambda t: t[0])
    return best[2] if kind else best[1]


CONTACT_KEYS = {"name", "position", "source_url", "quote", "email", "email_source_url"}
PERSONAL_KEY = re.compile(r"(?i)phone|mobile|\bmob\b|\btel\b|telefon|cell|gsm|whatsapp|viber|telegram|skype|signal|instagram|"
                          r"facebook|linkedin|tiktok|twitter|social|e-?mail|home_?address|birth|passport|personal|private")
LEAD_KEYS = {"id", "name", "country", "website", "role", "evidence", "emails", "contacts", "contact_note", "legal_name",
             "legal_name_source", "registry"}
PHONE_RE = re.compile(r"(?<![\w/=.-])\+?\d[\d\s.()   -]{6,}\d(?![\w/])")
SOCIAL_LINK = re.compile(r"(?i)(?<![\w.-])(?:https?://)?(?:www\.|m\.|mobile\.)?(facebook|fb|instagram|tiktok|vk|twitter|x|linkedin|"
                         r"ok|threads|youtube|t|wa)\.(?:com|me|ru|net)/((?:in/|company/|profile/)?[\w.%@-]+)")
MESSENGER_ID = re.compile(r"(?i)\b(?:whatsapp|viber|telegram|skype|signal|imo)\b\s*[:\-–]?\s*(?:\+?\d|@|[a-z][\w.]{3,}\d)")
HANDLE = re.compile(r"(?<![\w.@/])@([a-z_][a-z0-9_.]{2,})\b", re.I)
# telefona bənzəyən, amma telefon olmayanlar: tarix, saat, məbləğ, aralıq, kod
NOT_PHONE = re.compile(r"(?i)(?<![\d.+])\b\d{1,2}[./-]\d{1,2}[./-]\d{2,4}\b(?![.\d])|(?<![\d.+])\b\d{4}-\d{2}-\d{2}\b(?![-\d])|\b\d{1,2}[.:]\d{2}\s*[-–]\s*\d{1,2}[.:]\d{2}\b|"
                       r"\d{1,3}(?:[  .,]\d{3})+(?:[.,]\d+)?(?:\s*[-–]\s*\d{1,3}(?:[  .,]\d{3})+)?\s*(?:gel|azn|usd|eur|"
                       r"₾|\$|€|manat|lari|tl|₺|try|rub|руб|kq|kg|ton|t\b|man\b)|(?:gel|azn|usd|eur|₾|\$|€)\s*\d[\d  .,-]*")
PHONE_CTX = re.compile(r"(?i)(?:tel|mob|mobil|phone|telefon|gsm|cell|ტელ|моб|тел|zəng|nömrə|number)\w*\.?\s*[:\-–]?\s*$")


# telefonun fiziki şəxsə aid olduğunu göstərən kontekst (kənarlaşdırılan şirkətin ofis telefonu problem deyil)
PERSON_CTX = re.compile(r"(?i)direkt|director|ceo|təsisçi|founder|menecer|manager|şəxsi|personal|mobil|\bmob\b|личн|директор|"
                        r"менеджер|დირექტ|მენეჯ|sahib|owner|müdür")


def codes_of(s):
    """Şirkət kodları (ს/კ, VÖEN, ИНН): 9-12 rəqəmli bütöv ədədlər."""
    return set(re.findall(r"(?<!\d)\d{9,12}(?!\d)", s or ""))


def personal_in_text(txt, name, web, V, alt, bw, phones=True):
    """Sərbəst mətndə fiziki şəxsin telefonu, sosial hesabı və ya şəxsi e-poçtu (şirkətin öz səhifəsi/rol ünvanı olar)."""
    if not txt:
        return ""
    for m in EMAIL_RE.finditer(txt):
        loc, dm = m.group().lower().split("@", 1)
        if not (role_like(loc, name, web, V, alt) or owned_label(loc, bw, name, web, V, alt)):
            return "şəxsi ola biləcək e-poçt %s" % m.group()
    t = EMAIL_RE.sub(" ", txt)
    for m in SOCIAL_LINK.finditer(t):
        net, h = m.group(1).lower(), m.group(2).lower().lstrip("@")
        if net in ("t", "wa"):
            return "messencer linki %s" % m.group()
        if h.startswith("in/") or h.startswith("profile") or h.startswith("profile.php"):
            return "şəxsi profil %s" % m.group()
        h = h.split("/")[-1] if not h.startswith("company/") else h.split("/", 1)[1]
        if not owned_label(h, bw, name, web, V, alt):
            return "sosial hesab %s" % m.group()
    t = SOCIAL_LINK.sub(" ", t)
    t = re.sub(r"(?i)https?://\S+|www\.\S+", " ", t)
    m = MESSENGER_ID.search(t)
    if m:
        return "messencer (%s)" % m.group()
    for m in HANDLE.finditer(t):
        if not owned_label(m.group(1), bw, name, web, V, alt):
            return "sosial hesab @%s" % m.group(1)
    t = NOT_PHONE.sub(" ", t)
    for m in (PHONE_RE.finditer(t) if phones else ()):
        g = m.group().strip()
        digits = re.sub(r"\D", "", g)
        if len(digits) < 7 or len(digits) > 15:
            continue
        ctx = bool(PHONE_CTX.search(t[:m.start()][-25:]))
        seps = len(re.findall(r"[\s.()   -]+", g))
        if g.startswith("+") or ctx or seps >= 2:
            if not ctx and not g.startswith("+") and re.fullmatch(r"\d{1,3}(?:[ .]\d{3})+", g):   # 100 000 kimi ədəd
                continue
            return "telefon %s" % g
    return ""


def check_leads(R, V, doc, csv_path):
    """leads.json-u yoxlayır (R.bad), CSV yazır, quality.md üçün statistika qaytarır."""
    st = {"leads": 0, "with_email": 0, "emails": 0, "own_domain": 0, "flags": [], "excluded": 0,
          "department": 0, "contacts": 0, "contact_email": 0, "generic_only": []}
    if not isinstance(doc, dict):
        R.bad("leads.json OBYEKT DEYİL: {\"criteria\": [...], \"leads\": [...]} olmalıdır")
        return st
    crit = doc.get("criteria")
    if not isinstance(crit, list) or not crit:
        R.bad("LEAD MEYARLARI YOXDUR: leads.json-da \"criteria\" siyahısı (id, text) lazımdır")
        crit = []
    cids, required = {}, set()
    for c in crit:
        if not (isinstance(c, dict) and _s(c.get("id")) and _s(c.get("text"))):
            R.bad("LEAD MEYARI NATAMAMDIR: %s (id və text lazımdır)" % str(c)[:80])
            continue
        cids[_s(c["id"])] = _s(c["text"])
        if c.get("required"):
            required.add(_s(c["id"]))
    leads = doc.get("leads")
    if not isinstance(leads, list) or not leads:
        R.bad("LEAD SİYAHISI BOŞDUR: leads.json-da \"leads\" siyahısı lazımdır")
        return st
    st["excluded"] = len([x for x in doc.get("excluded") or [] if isinstance(x, dict)])
    for x in doc.get("excluded") or []:
        if isinstance(x, dict):
            xs = json.dumps(x, ensure_ascii=False)
            why = personal_in_text(xs, _s(x.get("name")), "", V, (), set(), phones=bool(PERSON_CTX.search(xs)))
            if why and not why.startswith("şəxsi ola biləcək e-poçt"):
                R.bad("EXCLUDED-DƏ ŞƏXSİ MƏLUMAT: %s (%s)" % (_s(x.get("name")) or "?", why))
    seen_id, seen_dom, seen_name, seen_email, seen_code, rows = set(), {}, {}, {}, {}, []
    for i, ld in enumerate(leads, 1):
        if not isinstance(ld, dict):
            R.bad("LEAD OBYEKT DEYİL: #%d" % i)
            continue
        name, web = _s(ld.get("name")), _s(ld.get("website"))
        alt = ()   # reyestrdəki hüquqi ad (məs. gürcü dilində): şirkətin öz saytında göstərilibsə ad variantıdır
        if _s(ld.get("legal_name")):
            ls = ld.get("legal_name_source") if isinstance(ld.get("legal_name_source"), dict) else {}
            lu, lq = _s(ls.get("source_url")), _s(ls.get("quote"))
            web0 = _s(ld.get("website"))
            ln0 = " " + _s(ld.get("legal_name")) + " "
            if not (LEGAL_FORM.search(ln0) or LEGAL_FORM.search(ln0.replace(".", "")) or LEGAL_FORM_LONG.search(ln0)):
                R.bad("HÜQUQİ AD DEYİL: lead %s (legal_name \"%s\"): hüquqi forma (შპს, სს, LLC, MMC, ООО ...) ilə reyestrdəki ad "
                      "olmalıdır" % (_s(ld.get("id")) or i, _s(ld.get("legal_name"))))
            elif not (lu and lq):
                R.bad("HÜQUQİ AD ƏSASLANDIRILMAYIB: lead %s (legal_name \"%s\"): şirkətin öz saytında (şərtlər, rekvizitlər, "
                      "footer) hüquqi adı göstərən legal_name_source {source_url, quote} lazımdır" % (_s(ld.get("id")) or i, _s(ld.get("legal_name"))))
            elif not (re.match(r"(?i)^https?://", web0) and on_site(V, lu, web0)):
                R.bad("HÜQUQİ AD ŞİRKƏTİN ÖZ SAYTINDAN DEYİL: lead %s (%s)" % (_s(ld.get("id")) or i, V.host_of(lu)))
            else:
                st0, t0, n0, r0 = R.page(lu)
                if st0 != 200 or not V.quote_in_text(lq, t0):
                    R.bad("HÜQUQİ AD SİTATI SƏHİFƏDƏ YOXDUR: lead %s, \"%s\" (%s)" % (_s(ld.get("id")) or i, lq[:80], lu))
                elif not _name_on_page(_s(ld.get("legal_name")), lq):
                    R.bad("HÜQUQİ AD SİTATDA YOXDUR: lead %s (\"%s\")" % (_s(ld.get("id")) or i, _s(ld.get("legal_name"))))
                else:
                    alt = (_s(ld.get("legal_name")),)
        lab = "lead %s (%s)" % (_s(ld.get("id")) or i, name or "adsız")
        if not name:
            R.bad("LEAD ADI YOXDUR: %s" % lab)
        lid = _s(ld.get("id"))
        if not lid or lid in seen_id:
            R.bad("LEAD ID-Sİ YOXDUR VƏ YA TƏKRARLANIR: %s" % lab)
        seen_id.add(lid)
        if not (re.match(r"(?i)^https?://", web) and urllib.parse.urlsplit(web).hostname):
            R.bad("LEAD SAYTI YOXDUR: %s (\"website\": şirkətin rəsmi saytı, http(s)://...)" % lab)
            dom = ""
        else:
            dom = V.registrable(V.host_of(web))
            key = site_key(V, web)
            if key in seen_dom:
                R.bad("LEAD TƏKRARLANIR: %s və %s eyni sayt (%s)" % (lab, seen_dom[key], key))
            seen_dom[key] = lab
        nk = (" ".join(w for w in norm(name).split() if w not in NAME_STOP), _s(ld.get("country")).upper())
        if nk[0] and nk in seen_name:
            R.bad("LEAD TƏKRARLANIR: %s və %s eyni ad və ölkə (fərqli saytlar: filialdırsa birini saxla, "
                  "fərqli şirkətdirsə adı dəqiqləşdir)" % (lab, seen_name[nk]))
        seen_name.setdefault(nk, lab)
        st["leads"] += 1
        # uyğunluq sübutları
        met = set()
        ev = ld.get("evidence")
        if not isinstance(ev, list) or not ev:
            R.bad("LEAD SÜBUTSUZDUR: %s, ən azı bir meyar üçün evidence (criterion, source_url, quote) lazımdır" % lab)
            ev = []
        for j, e in enumerate(ev, 1):
            el = "%s, sübut %d" % (lab, j)
            if not isinstance(e, dict):
                R.bad("SÜBUT OBYEKT DEYİL: %s" % el)
                continue
            cr, url, q = _s(e.get("criterion")), _s(e.get("source_url")), _s(e.get("quote"))
            if cr not in cids:
                R.bad("SÜBUTUN MEYARI TANINMIR: %s (\"%s\"; criteria id-lərindən biri olmalıdır)" % (el, cr))
                continue
            if len(q) < 8 or not url:
                R.bad("SÜBUT NATAMAMDIR: %s (source_url və ən azı 8 simvollu hərfi quote lazımdır)" % el)
                continue
            st_, text, note, raw = R.page(url)
            if st_ != 200:
                R.bad("SÜBUT SƏHİFƏSİ AÇILMADI: %s, %s (%s %s)" % (el, url, st_, note))
                continue
            if not V.quote_in_text(q, text):
                R.bad("SÜBUT SİTATI SƏHİFƏDƏ YOXDUR: %s, \"%s\" (%s)" % (el, q[:80], url))
                continue
            if dom and not on_site(V, url, web) and name and not _name_on_page(name, text, alt):
                R.bad("SÜBUT BAŞQA ŞİRKƏTƏ AİDDİR: %s, %s səhifəsində \"%s\" adı yoxdur" % (el, url, name))
                continue
            met.add(cr)
        miss = required - met
        if miss:
            R.bad("MƏCBURİ MEYAR TƏSDİQLƏNMƏYİB: %s (%s). Sübut tap və ya şirkəti excluded-ə köçür" % (lab, ", ".join(sorted(miss))))
        # e-poçtlar
        good = []
        ems = ld.get("emails") or []
        if not isinstance(ems, list):
            R.bad("E-POÇT SİYAHI DEYİL: %s" % lab)
            ems = []
        def check_email(el, addr, url):
            addr = (addr or "").lower()
            if not EMAIL_RE.fullmatch(addr or "-"):
                R.bad("E-POÇT FORMATI YANLIŞDIR: %s (\"%s\")" % (el, addr))
                return False
            if not url:
                R.bad("E-POÇTUN MƏNBƏSİ YOXDUR: %s (%s), source_url lazımdır" % (el, addr))
                return False
            st_, text, note, raw = R.page(url)
            if st_ != 200:
                R.bad("E-POÇT SƏHİFƏSİ AÇILMADI: %s, %s (%s %s)" % (el, url, st_, note))
                return False
            if addr not in page_emails(text, raw):
                R.bad("E-POÇT MƏNBƏDƏ YOXDUR: %s, %s ünvanı %s səhifəsində tapılmadı. Ünvanı təxmin etmə: yalnız "
                      "səhifədə yazılanı köçür" % (el, addr, url))
                return False
            own_page = bool(dom) and on_site(V, url, web)
            official = V.known_tier(V.host_of(url), R.trusted if hasattr(R, "trusted") else {}) == 1
            edom = addr.split("@", 1)[1]
            local = addr.split("@", 1)[0]
            personal = is_personal(addr)
            bw = brand_words(name, web, V, alt)
            edom_label = V.registrable(edom).split(".")[0]
            company_dom = V.registrable(edom) == dom or (edom not in FREEMAIL and owned_label(edom_label, bw, name, web, V, alt))
            if not own_page and company_dom and V.registrable(V.host_of(url)) == V.registrable(edom):
                own_page = True   # şirkətin ikinci domeni (meama.ge saytı, production.meama.com səhifəsində @meama.com)
            if not own_page:
                # üçüncü tərəf və ya rəsmi səhifə: şirkətin adı səhifədə, ünvan da şirkətin özünə aid olmalıdır
                if name and V.registrable(edom) != dom and not _name_on_page(name, text, alt):
                    R.bad("E-POÇT BAŞQA ŞİRKƏTƏ AİDDİR: %s, %s səhifəsində \"%s\" adı yoxdur" % (el, url, name))
                    return False
                dom_ok = company_dom
                if edom not in FREEMAIL and not dom_ok:
                    R.bad("E-POÇT BAŞQA ŞİRKƏTƏ AİDDİR: %s, %s ünvanının domeni şirkətin saytı/adı ilə uyğun gəlmir (%s səhifəsində "
                          "başqa şirkətin ünvanı ola bilər)" % (el, addr, V.host_of(url)))
                    return False
                lparts = [p for p in re.split(r"[._+-]", local) if p and not p.isdigit()]
                brand_local = owned_label(local, bw, name, web, V, alt)
                if edom in FREEMAIL and not brand_local:
                    R.bad("E-POÇT BAŞQA ŞİRKƏTƏ AİDDİR: %s, pulsuz poçt ünvanı %s üçüncü tərəf səhifəsində şirkətin adını "
                          "daşımır (şəxsi ünvan ola bilər)" % (el, addr))
                    return False
                if not official and not (role_like(local, name, web, V, alt) or brand_local):
                    R.bad("ŞƏXSƏ BAĞLI E-POÇT ÜÇÜNCÜ TƏRƏF SAYTINDAN: %s (%s, %s). Şəxsi ünvan yalnız şirkətin öz saytından və ya "
                          "rəsmi reyestrdən götürülə bilər; şirkətin ümumi ünvanını (info@, sales@) tap" % (el, addr, V.host_of(url)))
                    return False
            flags = []
            if personal:
                flags.append("şəxsə bağlı ünvan (şirkətin öz saytında dərc olunub)")
            typo = typo_of(V.registrable(edom).split(".")[0], name, web, V, alt) if V.registrable(edom) != dom else ""
            if typo:
                flags.append("ehtimal ki yazı xətası (\"%s\" yerinə?) — göndərməzdən əvvəl yoxla" % typo)
            if edom in FREEMAIL:
                flags.append("pulsuz poçt domeni")
            elif dom and V.registrable(edom) != dom:
                flags.append("e-poçt domeni saytdan fərqlidir (%s)" % edom)
            if not own_page:
                flags.append("üçüncü tərəf səhifəsindən (%s)" % V.host_of(url))
            if flags:
                st["flags"].append("%s: %s — %s" % (name or lab, addr, "; ".join(flags)))
            if V.registrable(edom) == dom:
                st["own_domain"] += 1
            return True

        for j, e in enumerate(ems, 1):
            el = "%s, e-poçt %d" % (lab, j)
            if not isinstance(e, dict):
                R.bad("E-POÇT OBYEKT DEYİL: %s" % el)
                continue
            addr, url = _s(e.get("email")).lower(), _s(e.get("source_url"))
            if check_email(el, addr, url):
                good.append((addr, url))
        # adlı əlaqə şəxsi: ad və vəzifə mənbədən sitatla; e-poçt yalnız şirkət özü dərc edibsə
        people = []
        cts = ld.get("contacts") or []
        if not isinstance(cts, list):
            R.bad("ƏLAQƏ ŞƏXSLƏRİ SİYAHI DEYİL: %s" % lab)
            cts = []
        for j, c in enumerate(cts, 1):
            el = "%s, əlaqə şəxsi %d" % (lab, j)
            if not isinstance(c, dict):
                R.bad("ƏLAQƏ ŞƏXSİ OBYEKT DEYİL: %s" % el)
                continue
            extra_keys = sorted(set(c) - CONTACT_KEYS)
            if extra_keys:
                R.bad("ƏLAQƏ ŞƏXSİNDƏ İCAZƏSİZ SAHƏ: %s (%s). Fiziki şəxsin telefonu, sosial hesabı və s. toplanmır; "
                      "yalnız name, position, source_url, quote, email, email_source_url" % (el, ", ".join(extra_keys)))
                continue
            pn, pos, url, q = _s(c.get("name")), _s(c.get("position")), _s(c.get("source_url")), _s(c.get("quote"))
            if not (pn and pos and url and q):
                R.bad("ƏLAQƏ ŞƏXSİ NATAMAMDIR: %s (name, position, source_url, quote lazımdır)" % el)
                continue
            st_, text, note, raw = R.page(url)
            if st_ != 200:
                R.bad("ƏLAQƏ ŞƏXSİ SƏHİFƏSİ AÇILMADI: %s, %s (%s %s)" % (el, url, st_, note))
                continue
            if not V.quote_in_text(q, text):
                R.bad("ƏLAQƏ ŞƏXSİ SİTATI SƏHİFƏDƏ YOXDUR: %s, \"%s\" (%s)" % (el, q[:80], url))
                continue
            rest = norm(q).replace(norm(pn), " ") if norm(pn).strip() else norm(q)
            near = pos_near_name(pn, pos, text)
            if norm(pn).strip() and phrase_in(pn, q) and not re.search(r"[^\W\d_]{3,}", rest) and not near:
                R.bad("ƏLAQƏ ŞƏXSİNİN VƏZİFƏSİ SİTATDA YOXDUR: %s (sitat yalnız addır: \"%s\"). Ad ilə vəzifəni birlikdə göstərən "
                      "sətri hərfi götür" % (el, q[:60]))
                continue
            if not norm(pn).strip() or not phrase_in(pn, q) or not phrase_in(pn, text):
                R.bad("ƏLAQƏ ŞƏXSİNİN ADI SİTATDA YOXDUR: %s (\"%s\"; ad sitatda və səhifədə bütöv yazılmalıdır)" % (el, pn))
                continue
            own_page = bool(dom) and on_site(V, url, web)
            official = V.known_tier(V.host_of(url), R.trusted if hasattr(R, "trusted") else {}) == 1
            if official and not own_page and name and not _name_on_page(name, text, alt):
                R.bad("ƏLAQƏ ŞƏXSİ BAŞQA ŞİRKƏTƏ AİDDİR: %s, rəsmi %s səhifəsində \"%s\" adı yoxdur (reyestrdəki hüquqi adı "
                      "legal_name-ə yaz)" % (el, url, name))
                continue
            if not near and not any(" %s " % w in norm(q) for w in norm(pos).split() if len(w) >= 3):
                st["flags"].append("%s: əlaqə şəxsi %s — vəzifə (\"%s\") sitatda hərfi yoxdur (tərcümədirsə yoxla)" % (name or lab, pn, pos))
            if not (own_page or official):
                R.bad("ƏLAQƏ ŞƏXSİ ŞİRKƏTİN ÖZ SAYTINDAN VƏ YA RƏSMİ REYESTRDƏN DEYİL: %s (%s). Fiziki şəxs haqqında yalnız "
                      "şirkətin özünün və ya rəsmi qurumun dərc etdiyi iş rolu götürülür" % (el, V.host_of(url)))
                continue
            pe = _s(c.get("email")).lower()
            if pe and not check_email(el + " e-poçtu", pe, _s(c.get("email_source_url")) or url):
                continue
            people.append((pn, pos, pe, url))
        kinds = [email_kind(a) for a, _ in good] + ["personal" for p in people if p[2]]
        if people:
            st["contacts"] += 1
        if any(p[2] for p in people):
            st["contact_email"] += 1
        if "department" in kinds:
            st["department"] += 1
        for a, _ in good:
            if a in seen_email and seen_email[a] != lab:
                R.bad("LEAD TƏKRARLANIR: %s və %s eyni e-poçt (%s): eyni şirkət iki dəfədir və ya ünvan səhv şirkətə yazılıb"
                      % (lab, seen_email[a], a))
            seen_email.setdefault(a, lab)
        for ed in sorted({V.registrable(a.split("@", 1)[1]) for a, _ in good} - FREEMAIL - {dom}):
            k = "@" + ed
            if k in seen_email and seen_email[k] != lab:
                R.bad("LEAD TƏKRARLANIR: %s və %s eyni şirkət e-poçt domenindən istifadə edir (%s)" % (lab, seen_email[k], ed))
            seen_email.setdefault(k, lab)
        if dom and "." in dom and not re.fullmatch(r"[\d.]+", dom):
            k = "@" + dom
            if k in seen_email and seen_email[k] != lab:
                R.bad("LEAD TƏKRARLANIR: %s və %s eyni şirkət e-poçt domenindən istifadə edir (%s)" % (lab, seen_email[k], dom))
            seen_email.setdefault(k, lab)
        if good and set(kinds) == {"generic"} and not people:
            st["generic_only"].append("%s: %s" % (name or lab, ", ".join(a for a, _ in good)))
        if good or any(p[2] for p in people):
            st["with_email"] += 1
            st["emails"] += len(good)
        elif not ems and not _s(ld.get("contact_note")):
            R.bad("E-POÇT YOXDUR: %s. Şirkətin saytında/reyestrdə ünvan tap və ya contact_note-da səbəbi yaz "
                  "(məs. \"yalnız əlaqə forması: <url>\")" % lab)
        # rəsmi reyestr: hüquqi ad, kod və status (məs. enreg.reestri.gov.ge axtarış nəticəsi)
        reg = ld.get("registry")
        reg_ok = None
        if reg is not None:
            rl = "%s, reyestr" % lab
            ru, rq = (_s(reg.get("source_url")), _s(reg.get("quote"))) if isinstance(reg, dict) else ("", "")
            if not (ru and len(rq) >= 8):
                R.bad("REYESTR QEYDİ NATAMAMDIR: %s (source_url və hərfi quote lazımdır)" % rl)
            elif V.known_tier(V.host_of(ru), R.trusted if hasattr(R, "trusted") else {}) != 1:
                R.bad("REYESTR RƏSMİ DEYİL: %s (%s). Yalnız dövlət reyestri (tier 1); aqreqator saytlar reyestr sayılmır" % (rl, V.host_of(ru)))
            else:
                st_, text, note, raw = R.page(ru)
                if st_ != 200:
                    R.bad("REYESTR SƏHİFƏSİ AÇILMADI: %s, %s (%s %s)" % (rl, ru, st_, note))
                elif not V.quote_in_text(rq, text):
                    R.bad("REYESTR SİTATI SƏHİFƏDƏ YOXDUR: %s, \"%s\"" % (rl, rq[:80]))
                else:
                    site_codes = codes_of(_s((ld.get("legal_name_source") or {}).get("quote")))
                    reg_codes = codes_of(rq)
                    same_code = bool(site_codes & reg_codes)
                    lname = alt[0] if alt else name
                    if site_codes and reg_codes and not same_code:
                        R.bad("REYESTR KODU UYĞUN GƏLMİR: %s (saytda %s, reyestrdə %s): başqa şirkətin sətri" % (
                            rl, ", ".join(sorted(site_codes)), ", ".join(sorted(reg_codes))))
                    elif not same_code and not (phrase_in(alt[0], rq) if alt else _name_on_page(name, rq)):
                        R.bad("REYESTR QEYDİ BAŞQA ŞİRKƏTƏ AİDDİR: %s, sitatda \"%s\" adı bütöv yoxdur (reyestrdəki adı legal_name-ə, "
                              "kodu legal_name_source sitatına yaz)" % (rl, lname))
                    elif not same_code and len(re.findall(re.escape(norm(lname).strip()), norm(text))) > 1:
                        R.bad("REYESTRDƏ BİR NEÇƏ EYNİ ADLI ŞİRKƏT: %s (\"%s\"). Şirkətin kodu saytında yoxdursa reyestr sətrini ona "
                              "bağlama" % (rl, lname))
                    elif re.search(r"(?i)შეჩერებულ|გაუქმებულ|ლიკვიდ|ləğv|dayandırıl|ликвид|прекращ|исключ|liquidat|dissolved|"
                                   r"struck off|inactive|suspended|tasfiye|terkin|kapan|iflas|bankrot|bankrupt|банкрот", rq):
                        R.bad("REYESTRDƏ AKTİV DEYİL: %s — \"%s\". Fəaliyyəti dayandırılmış/ləğv edilmiş şirkəti excluded-ə köçür" % (rl, rq[:120]))
                    elif re.search(r"(?i)ი/მ|ინდივიდუალური\s+მეწარმე|fərdi\s+sahibkar|\bип\b|индивидуальн", rq + " " + lname) and \
                            re.search(r"(?<!\d)\d{11}(?!\d)", rq):
                        R.bad("REYESTR SİTATINDA ŞƏXSİ NÖMRƏ: %s. Fərdi sahibkarın 11 rəqəmli şəxsi nömrəsi toplanmır: sitatı nömrəsiz götür" % rl)
                    else:
                        reg_ok = (ru, rq)
                        for c in reg_codes:
                            if c in seen_code and seen_code[c] != lab:
                                R.bad("LEAD TƏKRARLANIR: %s və %s eyni reyestr kodu (%s)" % (lab, seen_code[c], c))
                            seen_code.setdefault(c, lab)
        bad_keys = sorted(k for k in ld if k not in LEAD_KEYS and PERSONAL_KEY.search(str(k)))
        bad_keys += sorted({"emails[].%s" % k for e in (ld.get("emails") or []) if isinstance(e, dict) for k in e
                            if k not in ("email", "source_url") and PERSONAL_KEY.search(str(k)) and k != "email"})
        if bad_keys:
            R.bad("LEAD-DƏ ŞƏXSİ MƏLUMAT SAHƏSİ: %s (%s). Fiziki şəxsin telefonu/sosial hesabı toplanmır" % (lab, ", ".join(bad_keys)))
        bw = brand_words(name, web, V, alt)
        free = [("contact_note", _s(ld.get("contact_note"))), ("role", _s(ld.get("role")))] + \
               [("əlaqə şəxsinin vəzifəsi", _s(c.get("position"))) for c in cts if isinstance(c, dict)] + \
               [("əlaqə şəxsinin adı", _s(c.get("name"))) for c in cts if isinstance(c, dict)] + \
               [(str(k), json.dumps(v, ensure_ascii=False)) for k, v in ld.items() if k not in LEAD_KEYS] + \
               [("emails[].%s" % k, json.dumps(v, ensure_ascii=False)) for e in (ld.get("emails") or []) if isinstance(e, dict)
                for k, v in e.items() if k not in ("email", "source_url")]
        for fld, txt in free:
            why = personal_in_text(txt, name, web, V, alt, bw)
            if why:
                R.bad("%s-DA ŞƏXSİ MƏLUMAT: %s (%s). Fiziki şəxsin telefonu, sosial hesabı, şəxsi e-poçtu toplanmır; qeyddə yalnız "
                      "səbəb, şirkətin rol ünvanı və ya əlaqə formasının linki olsun" % (fld.upper(), lab, why))
        rows.append({"id": lid, "name": name, "country": _s(ld.get("country")), "role": _s(ld.get("role")), "website": web,
                     "criteria_met": "%d/%d" % (len(met), len(cids)), "criteria": "; ".join(cids[c] for c in sorted(met)),
                     "emails": "; ".join(a for a, _ in good), "email_sources": "; ".join(u for _, u in good),
                     "contact_note": _s(ld.get("contact_note")), "legal_name": _s(ld.get("legal_name")),
                     "registry_quote": reg_ok[1] if reg_ok else "", "registry_source": reg_ok[0] if reg_ok else "",
                     "best_email": best_email(good, people), "best_email_type": best_email(good, people, kind=True),
                     "contact_name": "; ".join(p[0] for p in people), "contact_position": "; ".join(p[1] for p in people),
                     "contact_email": "; ".join(p[2] for p in people if p[2]), "contact_source": "; ".join(p[3] for p in people)})
    try:
        with open(csv_path, "w", newline="", encoding="utf-8-sig") as fh:
            w = csv.DictWriter(fh, fieldnames=["id", "name", "country", "role", "website", "criteria_met", "criteria",
                                               "best_email", "best_email_type", "contact_name", "contact_position",
                                               "contact_email", "contact_source", "emails", "email_sources", "contact_note",
                                               "legal_name", "registry_quote", "registry_source"])
            w.writeheader()
            w.writerows(rows)
    except OSError as e:
        R.bad("leads.csv yazılmadı: %s" % e)
    return st
