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
            "contact_note": "yalnız əlaqə forması: https://x.ge/contact"},  # e-poçt tapılmayanda
           ...],
 "excluded": [{"name": "Y", "reason": "..."}]}
"""
import csv
import html
import re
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
            "gmx.de", "web.de", "proton.me", "protonmail.com", "mail.com", "box.az", "rambler.ua", "ukr.net", "i.ua"}


def cf_decode(hexs):
    """Cloudflare email protection: data-cfemail="<hex>" (brauzer bunu göstərir; ilk bayt açardır)."""
    try:
        b = bytes.fromhex(hexs)
        return "".join(chr(x ^ b[0]) for x in b[1:])
    except ValueError:
        return ""


def page_emails(text, raw):
    """Səhifədə görünən, mailto: və Cloudflare ilə gizlədilmiş ünvanlar (kiçik hərflə)."""
    found = {m.group().lower().rstrip(".") for m in EMAIL_RE.finditer(text or "")}
    raw = raw or ""
    for m in re.finditer(r"(?i)mailto:([^\"'?>\s]+)", raw):
        e = urllib.parse.unquote(html.unescape(m.group(1))).strip().lower()
        if EMAIL_RE.fullmatch(e):
            found.add(e)
    for m in re.finditer(r"(?i)data-cfemail=[\"']([0-9a-f]+)[\"']|/cdn-cgi/l/email-protection#([0-9a-f]+)", raw):
        e = cf_decode(m.group(1) or m.group(2)).lower()
        if EMAIL_RE.fullmatch(e):
            found.add(e)
    for m in EMAIL_RE.finditer(html.unescape(raw)):   # JSON-LD, atributlar
        found.add(m.group().lower().rstrip("."))
    # "<span>Email</span>info@x.ge" mətndə "emailinfo@x.ge" kimi yapışır: etiketi atılmış ünvan da varsa, yapışığı at
    label = re.compile(r"^(?:e-?mail|mail|e-?poçt|eposta|e-posta|почта|эл\.?почта|email:)[:._-]?")
    for e in list(found):
        m = label.match(e)
        rest = e[m.end():] if m else ""
        if m and (rest in found or ROLE_LOCAL.match(rest.split("@", 1)[0])):   # "mailroom@" toxunulmur: "room" rol deyil
            found.discard(e)
            found.add(rest)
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


def _name_on_page(name, text):
    """Şirkətin adı səhifədə varmı (hüquqi forma sözləri atılır: LLC, MMC, ООО, Ltd ...)."""
    stop = {"llc", "ltd", "inc", "mmc", "jsc", "ojsc", "cjsc", "gmbh", "ag", "sa", "srl", "ooo", "ооо", "зао", "оао", "ао",
            "ip", "ип", "aş", "as", "ltd.", "co", "company", "şti", "sti", "a.ş.", "the", "group", "qsc", "asc", "llp", "plc"}
    t = re.sub(r"\s+", " ", (text or "").casefold())
    words = [w for w in re.findall(r"[^\W_]{3,}", name.casefold()) if w not in stop]
    return bool(words) and all(w in t for w in words[:3])


def site_key(V, web):
    """Saytın açarı: domen + yol prefiksi (facebook.com/alfa və facebook.com/beta fərqli şirkətlərdir)."""
    u = urllib.parse.urlsplit(web)
    path = re.sub(r"/(?:index\.\w+)?$", "", u.path or "").rstrip("/")
    # sayt kimi haqqımızda/əlaqə səhifəsi verilibsə ("/georgia/about-us"), şirkətin bölməsi onun valideynidir
    path = re.sub(r"(?i)/(?:about(?:-us)?|contacts?(?:-us)?|home|main|haqqimizda|haqqımızda|elaqe|əlaqə|o-nas|kontakty?|"
                  r"iletisim|hakkimizda|company|ka|en|ru|az|tr)(?:\.\w+)?$", "", path).rstrip("/")
    return V.registrable(V.host_of(web)) + path.lower()


def on_site(V, url, web):
    """URL şirkətin öz saytındadır: eyni domen və (saytın yolu varsa) həmin yolun altında."""
    k, u = site_key(V, web), urllib.parse.urlsplit(url)
    return (V.registrable(V.host_of(url)) + (u.path or "/").lower()).startswith(k + "/") or \
        V.registrable(V.host_of(url)) + (u.path or "").rstrip("/").lower() == k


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
    seen_id, seen_dom, rows = set(), {}, []
    for i, ld in enumerate(leads, 1):
        if not isinstance(ld, dict):
            R.bad("LEAD OBYEKT DEYİL: #%d" % i)
            continue
        name, web = _s(ld.get("name")), _s(ld.get("website"))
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
            if dom and not on_site(V, url, web) and name and not _name_on_page(name, text):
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
            if not own_page and not official and name and not _name_on_page(name, text):
                R.bad("E-POÇT BAŞQA ŞİRKƏTƏ AİDDİR: %s, %s səhifəsində \"%s\" adı yoxdur" % (el, url, name))
                return False
            if personal and not (own_page or official):
                R.bad("ŞƏXSƏ BAĞLI E-POÇT ÜÇÜNCÜ TƏRƏF SAYTINDAN: %s (%s, %s). Şəxsi ünvan yalnız şirkətin öz saytından və ya "
                      "rəsmi reyestrdən götürülə bilər; şirkətin ümumi ünvanını (info@, sales@) tap" % (el, addr, V.host_of(url)))
                return False
            flags = []
            if personal:
                flags.append("şəxsə bağlı ünvan (şirkətin öz saytında dərc olunub)")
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
            fold = lambda t: re.sub(r"\s+", " ", (t or "").casefold())
            if not all(w in fold(q) for w in re.findall(r"[^\W\d_]{2,}", fold(pn))):
                R.bad("ƏLAQƏ ŞƏXSİNİN ADI SİTATDA YOXDUR: %s (\"%s\")" % (el, pn))
                continue
            own_page = bool(dom) and on_site(V, url, web)
            official = V.known_tier(V.host_of(url), R.trusted if hasattr(R, "trusted") else {}) == 1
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
        if good and set(kinds) == {"generic"} and not people:
            st["generic_only"].append("%s: %s" % (name or lab, ", ".join(a for a, _ in good)))
        if good or any(p[2] for p in people):
            st["with_email"] += 1
            st["emails"] += len(good)
        elif not ems and not _s(ld.get("contact_note")):
            R.bad("E-POÇT YOXDUR: %s. Şirkətin saytında/reyestrdə ünvan tap və ya contact_note-da səbəbi yaz "
                  "(məs. \"yalnız əlaqə forması: <url>\")" % lab)
        rows.append({"id": lid, "name": name, "country": _s(ld.get("country")), "role": _s(ld.get("role")), "website": web,
                     "criteria_met": "%d/%d" % (len(met), len(cids)), "criteria": "; ".join(cids[c] for c in sorted(met)),
                     "emails": "; ".join(a for a, _ in good), "email_sources": "; ".join(u for _, u in good),
                     "contact_note": _s(ld.get("contact_note")),
                     "best_email": best_email(good, people), "best_email_type": best_email(good, people, kind=True),
                     "contact_name": "; ".join(p[0] for p in people), "contact_position": "; ".join(p[1] for p in people),
                     "contact_email": "; ".join(p[2] for p in people if p[2]), "contact_source": "; ".join(p[3] for p in people)})
    try:
        with open(csv_path, "w", newline="", encoding="utf-8-sig") as fh:
            w = csv.DictWriter(fh, fieldnames=["id", "name", "country", "role", "website", "criteria_met", "criteria",
                                               "best_email", "best_email_type", "contact_name", "contact_position",
                                               "contact_email", "contact_source", "emails", "email_sources", "contact_note"])
            w.writeheader()
            w.writerows(rows)
    except OSError as e:
        R.bad("leads.csv yazılmadı: %s" % e)
    return st
