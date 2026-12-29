#!/usr/bin/env python3
"""Elmi məqaləni yoxlayır: Crossref (geri çağırma/düzəliş xəbərdarlıqları) və Unpaywall (açıq tam mətn).
arXiv DOI-ləri (10.48550/arXiv.*) və Crossref-in tanımadığı DOI-lər (Zenodo və s.) DataCite-dən oxunur; arXiv
preprintinin jurnal versiyası varsa, o da Crossref-də yoxlanılır.

İstifadə: paper_check.py DOI [DOI ...] [--json]
Giriş DOI, DOI olan URL və ya arxiv.org abs/pdf/html linki ola bilər. Çıxış kodu: 0 təmiz və ya yalnız düzəliş,
2 geri çağırma/çıxarılma/narahatlıq bəyanatı, 1 şəbəkə və ya axtarış xətası.
Yalnız Crossref works/<DOI> (və ya DataCite dois/<DOI>) sorğusu məcburidir; filter=updates: və Unpaywall
sorğuları istəklidir — onlar uğursuz olarsa nəticə xəbərdarlıqla davam edir və
bilinən geri çağırma/narahatlıq zamanı çıxış kodu 2 xəbərdarlığı üstələyir.
"""
import argparse
import hashlib
import html
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

DEFAULT_EMAIL = "research-bot@example.org"
USER_AGENT = "deepsearch-harness (paper_check)"
TIMEOUT = 25
MIN_INTERVAL = 1.0
RETRY_STATUS = {429, 502, 503, 504}
RETRY_BACKOFF = (2, 5, 10)
RETRY_AFTER_CAP = 30
TITLE_RETRACTION_PREFIXES = ("retracted article:", "retracted:", "withdrawn:")
DOI_RE = re.compile(r"10\.\d{4,9}/[^\s\"'<>?#]+")
ARXIV_PREFIX = "10.48550/arXiv."
# Yeni (2601.13217v2) və köhnə (hep-th/9901001, math.GT/0309136, cond-mat.mes-hall/0102536) ID-lər; DOI versiyasız və alt bölməsizdir.
ARXIV_ID = r"(\d{4}\.\d{4,5}|[a-z-]+(?:\.[a-z-]+)?/\d{7})(?:v\d+)?(?!\d)"
ARXIV_URL_RE = re.compile(r"\barxiv\.org/(?:abs|pdf|html)/" + ARXIV_ID, re.I)
ARXIV_DOI_RE = re.compile(re.escape(ARXIV_PREFIX) + ARXIV_ID, re.I)
# Yalnız məqalənin özü haqqında deyilən sayılır. Real şərhlər, amma məqalə yerindədir: "supersedes arXiv:..., which has been
# withdrawn", "the first version of the paper was withdrawn", "this paper was withdrawn from the ... proceedings".
WITHDRAWN_RE = re.compile(
    r"(?:^\W*withdrawn|\b(?<!the )paper withdrawn|"
    r"(?<!of )\b(?:this|the) (?:paper|article|manuscript|preprint|submission|work|note) (?:has been|was|is) withdrawn)\b(?! from\b)", re.I)
# Bu tarixdən sonrakı versiyada mətn tək başına həlledici deyil, arxiv_restored() versiya tarixçəsinə baxır: arXiv çıxarılmanı
# DataCite-də özü qeyd edir (2010-cu ilin martından müntəzəm), amma müəllif bəzən yalnız şərhdə yazır (1805.07837).
# arXivRaw ilə yoxlanıb (2026-12), mətni uyğun gələn 224 yazı: sonrakı 86-nın heç birinin son versiyasını arXiv çıxarılmış
# saymır (66-sı çıxarılıb, sonra yeni versiya qoyulub, şərh isə köhnədir); əvvəlki 138-in 108-i boş qalıqdır.
WITHDRAWN_FLAG_SINCE = "2010-03"
PUBLISHED_TYPES = {"journal-article", "proceedings-article", "book-chapter",   # Crossref
                   "JournalArticle", "ConferencePaper", "BookChapter"}         # DataCite
_last_request = 0.0


class PaperLookupError(Exception):
    def __init__(self, message, status=None):
        super().__init__(message)
        self.status = status


def clean_doi(doi):
    doi = doi.strip()
    while doi and doi[-1] in ".,;:!?":
        doi = doi[:-1]
    for op, cl in (("(", ")"), ("[", "]"), ("{", "}")):
        while doi.endswith(cl) and doi.count(cl) > doi.count(op):
            doi = doi[:-1]
            while doi and doi[-1] in ".,;:!?":
                doi = doi[:-1]
    return doi


def arxiv_doi(match):
    return ARXIV_PREFIX + re.sub(r"\.[a-z-]+/", "/", match.group(1), flags=re.I)


def is_arxiv(doi):
    return doi.lower().startswith(ARXIV_PREFIX.lower())


def extract_dois(values):
    out = []
    seen = set()
    for value in values:
        value = ARXIV_URL_RE.sub(lambda m: " %s " % arxiv_doi(m), value)
        value = ARXIV_DOI_RE.sub(arxiv_doi, value)
        found = DOI_RE.findall(value)
        if not found:
            raise PaperLookupError("DOI tapılmadı: %s" % value)
        for doi in found:
            doi = clean_doi(doi)
            if doi and doi.lower() not in seen:
                seen.add(doi.lower())
                out.append(doi)
    return out


def fixtures_dir():
    value = os.environ.get("VERIFIED_RESEARCH_API_FIXTURES")
    return Path(value) if value else None


def unpaywall_email():
    if fixtures_dir():
        return DEFAULT_EMAIL
    value = os.environ.get("UNPAYWALL_EMAIL")
    if value and value.strip():
        return value.strip()
    env = Path.cwd() / ".env"
    if env.is_file():
        try:
            for line in env.read_text(encoding="utf-8", errors="ignore").splitlines():
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, val = line.split("=", 1)
                key = key.strip()
                if key.startswith("export "):
                    key = key[7:].strip()
                if key == "UNPAYWALL_EMAIL":
                    val = val.strip().strip('"').strip("'")
                    if val:
                        return val
        except OSError:
            pass
    return DEFAULT_EMAIL


def user_agent(email=None):
    email = email or unpaywall_email()
    return "deepsearch-harness (paper_check; mailto:%s)" % email


def _mailto(email=None):
    return email or unpaywall_email()


def _retry_after_delay(error, default):
    headers = getattr(error, "headers", None) or getattr(error, "hdrs", None)
    if headers is None:
        try:
            headers = error.info()
        except Exception:
            headers = None
    value = None
    if headers is not None:
        try:
            value = headers.get("Retry-After")
        except Exception:
            value = None
        if value is None:
            try:
                for k, v in dict(headers).items():
                    if str(k).lower() == "retry-after":
                        value = v
                        break
            except Exception:
                pass
    if value is not None:
        try:
            secs = float(str(value).strip())
        except (TypeError, ValueError):
            return default
        if secs >= 0:
            secs = min(secs, float(RETRY_AFTER_CAP))
            return int(secs) if float(secs).is_integer() else secs
    return default


def fetch_raw(url, email=None, accept="application/json"):
    fdir = fixtures_dir()
    if fdir:
        key = hashlib.sha256(url.encode("utf-8")).hexdigest()[:24] + (".json" if accept.endswith("json") else ".xml")
        path = fdir / key
        if not path.is_file():
            raise PaperLookupError("fixture tapılmadı: %s (%s)" % (path, url), 404)
        try:
            return path.read_bytes()
        except Exception as e:
            raise PaperLookupError("fixture oxunmadı: %s: %s" % (path, e))
    global _last_request
    wait = MIN_INTERVAL - (time.monotonic() - _last_request)
    if wait > 0:
        time.sleep(wait)
    for attempt in range(len(RETRY_BACKOFF) + 1):
        req = urllib.request.Request(url, headers={"User-Agent": user_agent(email), "Accept": accept})
        _last_request = time.monotonic()
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
                return resp.read()
        except urllib.error.HTTPError as e:
            if e.code in RETRY_STATUS and attempt < len(RETRY_BACKOFF):
                time.sleep(_retry_after_delay(e, RETRY_BACKOFF[attempt]))
                continue
            raise PaperLookupError("HTTP %s: %s" % (e.code, url), e.code)
        except Exception as e:
            raise PaperLookupError("şəbəkə xətası: %s (%s)" % (e, url))


def fetch_json(url, email=None):
    raw = fetch_raw(url, email)
    try:
        return json.loads(raw.decode("utf-8"))
    except Exception as e:
        raise PaperLookupError("JSON oxunmadı: %s (%s)" % (e, url))


def work_url(doi, email=None):
    return ("https://api.crossref.org/works/" + urllib.parse.quote(doi, safe="/") +
            "?mailto=" + urllib.parse.quote(_mailto(email), safe="@"))


def notices_url(doi, email=None):
    return ("https://api.crossref.org/works?filter=updates:" +
            urllib.parse.quote(doi, safe="/") +
            "&mailto=" + urllib.parse.quote(_mailto(email), safe="@"))


def unpaywall_url(doi, email=None):
    return ("https://api.unpaywall.org/v2/" + urllib.parse.quote(doi, safe="/") +
            "?email=" + urllib.parse.quote(_mailto(email), safe="@"))


def datacite_url(doi):
    return "https://api.datacite.org/dois/" + urllib.parse.quote(doi, safe="/")


def clean_text(value):
    if isinstance(value, list):
        value = value[0] if value else ""
    if not value:
        return ""
    text = re.sub(r"<[^>]+>", "", str(value))
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def date_from_parts(value):
    if isinstance(value, dict):
        parts = value.get("date-parts")
        if parts and isinstance(parts[0], list) and parts[0]:
            p = parts[0]
            if len(p) >= 3 and p[0] is not None and p[1] is not None and p[2] is not None:
                return "%04d-%02d-%02d" % (int(p[0]), int(p[1]), int(p[2]))
            if len(p) >= 2 and p[0] is not None and p[1] is not None:
                return "%04d-%02d" % (int(p[0]), int(p[1]))
            if p[0] is not None:
                return "%04d" % int(p[0])
        if value.get("date-time"):
            return str(value["date-time"])[:10]
    if isinstance(value, str) and value:
        return value[:10]
    return None


def crossref_year(msg):
    for key in ("published-print", "published-online", "published", "issued", "created"):
        year = date_from_parts(msg.get(key))
        if year:
            return int(year[:4]) if year[:4].isdigit() else year
    return None


def norm_type(value):
    return re.sub(r"[\s_-]+", "-", (value or "").strip().lower()).strip("-")


def is_title_retraction(title):
    return clean_text(title).lower().startswith(TITLE_RETRACTION_PREFIXES)


# Alias sometimes used for the title-prefix signal.
title_is_retraction = is_title_retraction
title_retraction = is_title_retraction


def collect_notices(doi, work_msg, query_msg):
    work_msg = work_msg or {}
    notices = []
    seen = set()

    def add(ntype, date, ndoi, title="", source=None):
        ntype = norm_type(ntype) or "notice"
        key = ((ndoi or "").lower(), ntype)
        if key in seen:
            return
        seen.add(key)
        notices.append({"type": ntype, "date": date, "doi": ndoi, "title": title, "source": source})

    target = doi.lower()
    items = ((query_msg or {}).get("message") or {}).get("items") or []
    for item in items:
        if not isinstance(item, dict):
            continue
        ndoi = item.get("DOI")
        title = clean_text(item.get("title"))
        updates = [u for u in (item.get("update-to") or [])
                   if isinstance(u, dict) and (u.get("DOI") or "").lower() == target]
        if not updates:
            # bu DOI-ni hədəfləməyən qeyd başqa məqaləyə aiddir: onu götürmək təmiz məqaləni "geri çağırılıb" göstərə bilər
            continue
        for update in updates:
            ntype = update.get("type") or "notice"
            date = (date_from_parts(update.get("updated")) or
                    date_from_parts(item.get("published-online")) or
                    date_from_parts(item.get("published-print")) or
                    date_from_parts(item.get("published")) or
                    date_from_parts(item.get("issued")) or
                    date_from_parts(item.get("created")))
            add(ntype, date, ndoi, title, source=update.get("source"))

    for update in work_msg.get("updated-by") or []:
        if not isinstance(update, dict):
            continue
        add(update.get("type") or "notice", date_from_parts(update.get("updated")),
            update.get("DOI"), source=update.get("source"))
    if not notices:
        title = clean_text(work_msg.get("title"))
        if is_title_retraction(title):
            add("retraction", None, work_msg.get("DOI") or doi, title, source="title")
    return notices


def classify(notices):
    types = {norm_type(n.get("type")) for n in notices}
    if types & {"retraction", "retracted", "withdrawal", "withdrawn", "partial-retraction"}:
        return "retracted", "GERİ ÇAĞIRILIB (retracted)", 2
    if types & {"expression-of-concern", "expression-of-concerns"}:
        return "concern", "NARAHATLIQ BƏYANI (expression of concern)", 2
    if notices:
        return "correction", "DÜZƏLİŞ VAR (correction)", 0
    return "clean", "TƏMİZ", 0


def _fetch_json(url, email):
    # Tolerate historical one-argument fetch_json replacements.
    try:
        return fetch_json(url, email)
    except TypeError:
        return fetch_json(url)


def arxiv_history_url(doi):
    return "https://oaipmh.arxiv.org/oai?verb=GetRecord&metadataPrefix=arXivRaw&identifier=oai:arXiv.org:" + doi[len(ARXIV_PREFIX):]


def arxiv_restored(doi, email):
    """Müəllif çıxarıb, sonra yeni versiya qoyub? Belə məqalədə əvvəlki versiyanın source_type-ı "I"-dir (çıxarılıb), sonuncununku yox."""
    xml = fetch_raw(arxiv_history_url(doi), email, "text/xml").decode("utf-8", "replace")
    flags = ["<source_type>I</source_type>" in v for v in re.findall(r"(?s)<version\b.*?</version>", xml)]
    if not flags:
        raise PaperLookupError("arXiv versiya tarixçəsi oxunmadı: %s" % doi)
    return any(flags[:-1]) and not flags[-1]


def is_publication(paper):
    """Jurnal məqaləsi, konfrans məruzəsi və ya kitab fəslidirmi? Zenodo və ResearchGate-də növü müəllif özü yazır, ona görə
    nəşrin adı da (container) tələb olunur: LIPIcs kimi DataCite nəşrlərində var, depozitlərdə yoxdur. SSRN preprintdir,
    amma bir hissəsi Crossref-də "SSRN Electronic Journal" məqaləsi kimi yazılıb; F1000 platformaları (10.12688) və Qeios
    (10.32388) resenziyadan əvvəl dərc edir."""
    return bool(paper["type"] in PUBLISHED_TYPES and paper["journal"]
                and not paper["doi"].lower().startswith(("10.2139/ssrn", "10.12688/", "10.32388/")))


def datacite_notices(doi, attrs, texts):
    """Çıxarılma: ən son versiyanın tarixi "Withdrawn" növündədir (arXiv səbəbi də ora yazır). Mətn yalnız
    WITHDRAWN_FLAG_SINCE-dən əvvəlki versiyalar üçün ehtiyatdır: onların bəzilərində çıxarılmanı yalnız şərh və ya xülasə deyir."""
    dates = [d for d in attrs.get("dates") or []
             if isinstance(d, dict) and d.get("dateType") in ("Submitted", "Withdrawn")]
    last = max(dates, key=lambda d: (str(d.get("date") or ""), d["dateType"] == "Withdrawn"), default={})
    if last.get("dateType") == "Withdrawn":
        return [{"type": "withdrawal", "date": date_from_parts(last.get("date")), "doi": doi,
                 "title": clean_text(last.get("dateInformation")), "source": "datacite"}]
    for text in texts:
        if str(last.get("date") or "") < WITHDRAWN_FLAG_SINCE and WITHDRAWN_RE.search(text):
            return [{"type": "withdrawal", "date": None, "doi": doi, "title": text[:300], "source": "arxiv-text"}]
    title = clean_text(((attrs.get("titles") or [{}])[0] or {}).get("title"))
    if is_title_retraction(title):
        return [{"type": "retraction", "date": None, "doi": doi, "title": title, "source": "title"}]
    return []


def fetch_datacite(doi, email):
    # shortcut: arXiv yalnız "withdrawn" şərhi olanda soruşulur (arxiv_restored), çünki şərh, jurnal DOI-si və çıxarılma tarixi DataCite-də var; arXiv onu
    # bir neçə günə qədər gecikmə ilə yeniləyir. Gecikmə problem yaratsa, export.arxiv.org/api/query əlavə et (3 saniyə interval).
    data = _fetch_json(datacite_url(doi), email)
    data = data.get("data") if isinstance(data, dict) else None
    attrs = data.get("attributes") if isinstance(data, dict) else None
    if not isinstance(attrs, dict):
        raise PaperLookupError("DataCite cavabı gözlənilən deyil: %s" % doi)
    arxiv = is_arxiv(doi)
    # arXiv-də "Other" müəllif şərhi, "Abstract" xülasədir
    texts = {d.get("descriptionType"): clean_text(d.get("description"))
             for d in attrs.get("descriptions") or [] if isinstance(d, dict)} if arxiv else {}
    own_texts = [texts.get("Other", ""), texts.get("Abstract", "")]
    notices = datacite_notices(doi, attrs, own_texts)
    relations = [{"type": r.get("relationType"), "id": r.get("relatedIdentifier")}
                 for r in attrs.get("relatedIdentifiers") or [] if isinstance(r, dict) and r.get("relatedIdentifier")]
    published, warnings = [], []
    withdrawn_text = next((t for t in own_texts if not notices and WITHDRAWN_RE.search(t)), "")
    if withdrawn_text:
        try:
            if not arxiv_restored(doi, email):
                notices.append({"type": "withdrawal", "date": None, "doi": doi, "title": withdrawn_text[:300], "source": "arxiv-text"})
                withdrawn_text = ""
        except PaperLookupError as e:
            warnings.append("müəllif \"withdrawn\" yazıb, məqalənin bərpa olunub-olunmadığı yoxlanmadı: %s" % e)
    withdrawn = bool(notices)
    # Zenodo-da IsVersionOf jurnal yox, ümumi yazının DOI-sidir, ona görə yalnız arXiv-də izlənilir.
    # DOI bütöv götürülür: köhnə DOI-lərdə "<" və ">" də var (10.1002/(sici)...46:4/5<493::aid-prop493>3.0.co;2-p).
    version_dois = [clean_doi(re.sub(r"^(?:https?://(?:dx\.)?doi\.org/|doi:)", "", r["id"].strip(), flags=re.I))
                    for r in relations if arxiv and r["type"] == "IsVersionOf"]
    journal_dois = [d for d in version_dois if d.startswith("10.") and not is_arxiv(d)]
    for jdoi in journal_dois:
        try:
            paper = fetch_paper(jdoi, email)
        except PaperLookupError as e:
            published.append({"doi": jdoi, "error": str(e)})
            warnings.append("jurnal versiyası yoxlanmadı (%s): %s" % (jdoi, e))
            continue
        published.append(dict(paper, journal_version=is_publication(paper)))
        notices += paper["notices"]
        warnings += ["jurnal versiyası: %s" % w for w in paper["warnings"]]
    code, label, _ = classify(notices)
    kind = (attrs.get("types") or {}).get("resourceTypeGeneral")
    preprint = arxiv or kind == "Preprint"
    pdf = "https://arxiv.org/pdf/" + doi[len(ARXIV_PREFIX):] if arxiv and not withdrawn else None
    return {
        "doi": attrs.get("doi") or doi,
        "input_doi": doi,
        "registry": "DataCite",
        "title": clean_text(((attrs.get("titles") or [{}])[0] or {}).get("title")),
        "journal": clean_text((attrs.get("container") or {}).get("title")),
        "publisher": clean_text(attrs.get("publisher")),
        "year": attrs.get("publicationYear"),
        "type": "preprint" if preprint else kind,
        "preprint": preprint,
        "version": attrs.get("version"),
        "comment": texts.get("Other", ""),
        "withdrawn_text": bool(withdrawn_text),
        "cited_by": None,   # DataCite sayğacı Crossref sitatlarını tam görmür (məşhur məqalədə də cəmi onlarla), ona görə göstərilmir
        "status": label,
        "status_code": code,
        "notices": notices,
        "warnings": warnings,
        "relations": relations,
        "published": published,
        "oa": {"is_oa": True if arxiv else None, "url_for_pdf": pdf, "url": attrs.get("url"),
               "host_type": "repository" if arxiv else None, "license": None, "version": None, "best_oa_location": None},
    }


def fetch_paper(doi, email=None):
    if email is None:
        email = unpaywall_email()
    if is_arxiv(doi):
        return fetch_datacite(doi, email)
    warnings = []
    try:
        work = _fetch_json(work_url(doi, email), email)
    except PaperLookupError as e:
        if e.status != 404:
            raise
        try:
            return fetch_datacite(doi, email)
        except PaperLookupError as e2:
            raise PaperLookupError("Crossref: %s; DataCite: %s" % (e, e2), e2.status)
    msg = work.get("message") if isinstance(work, dict) else None
    if not isinstance(msg, dict):
        raise PaperLookupError("Crossref cavabı gözlənilən deyil: %s" % doi)
    try:
        query = _fetch_json(notices_url(doi, email), email)
        if not isinstance(query, dict):
            raise PaperLookupError("Crossref cavabı gözlənilən deyil: %s" % doi)
    except Exception as e:
        warnings.append("Crossref updates sorğusu uğursuz: %s" % e)
        query = None
    try:
        unpaywall = _fetch_json(unpaywall_url(doi, email), email)
        if not isinstance(unpaywall, dict):
            raise PaperLookupError("Unpaywall cavabı gözlənilən deyil: %s" % doi)
    except Exception as e:
        warnings.append("Unpaywall sorğusu uğursuz: %s" % e)
        unpaywall = {}
    notices = collect_notices(doi, msg, query)
    code, label, _ = classify(notices)
    best = unpaywall.get("best_oa_location")
    if not isinstance(best, dict):
        best = None

    def bv(key):
        return best.get(key) if best else None

    oa = {
        "is_oa": bool(unpaywall.get("is_oa")),
        "url_for_pdf": bv("url_for_pdf"),
        "url": bv("url"),
        "host_type": bv("host_type"),
        "license": bv("license"),
        "version": bv("version"),
        "best_oa_location": ({
            "url_for_pdf": bv("url_for_pdf"),
            "url": bv("url"),
            "host_type": bv("host_type"),
            "license": bv("license"),
            "version": bv("version"),
        } if best else None),
    }
    return {
        "doi": msg.get("DOI") or doi,
        "input_doi": doi,
        "registry": "Crossref",
        "title": clean_text(msg.get("title")),
        "journal": clean_text(msg.get("container-title")),
        "year": crossref_year(msg),
        "type": msg.get("type"),
        "cited_by": msg.get("is-referenced-by-count"),
        "status": label,
        "status_code": code,
        "notices": notices,
        "warnings": warnings,
        "oa": oa,
    }


def print_human(result):
    print("DOI: %s" % result["doi"])
    print("Reyestr: %s%s" % (result["registry"], " (%s)" % result["publisher"] if result.get("publisher") else ""))
    print("Başlıq: %s" % (result["title"] or "-"))
    print("Jurnal: %s" % (result["journal"] or "-"))
    print("İl: %s" % (result["year"] if result["year"] is not None else "-"))
    print("Növ: %s" % (result["type"] or "-"))
    print("Sitat sayı: %s" % (result["cited_by"] if result["cited_by"] is not None else "-"))
    if result.get("version"):
        print("Son versiya: %s" % result["version"])
    if result.get("comment"):
        print("Müəllif şərhi: %s" % result["comment"])
    print("Status: %s" % result["status"])
    published = result.get("published") or []
    if result.get("preprint"):
        print("PREPRINT: bu mətn resenziyadan keçməyib, hesabatda preprint kimi göstər%s" %
              ("; mümkünsə rəqəmi jurnal versiyasından götür"
               if any(p.get("journal_version") and p["status_code"] in ("clean", "correction") for p in published) else ""))
    elif result["registry"] == "DataCite":
        print("QEYD: DataCite geri çağırma bildirişi toplamır; TƏMİZ yalnız o deməkdir ki, yazıda çıxarılma qeydi yoxdur")
    if result.get("withdrawn_text"):
        print("QEYD: müəllifin mətnində \"withdrawn\" yazılıb, amma arXiv son versiyanı çıxarılmış saymır (şərh köhnə ola bilər); "
              "istifadə etməzdən əvvəl versiya tarixçəsinə bax: %s" % result["oa"]["url"])
    for paper in published:
        label = "Əlaqəli DOI" if "journal_version" not in paper else "Jurnal versiyası" if paper["journal_version"] else "Başqa nüsxə (resenziyadan keçdiyi təsdiqlənmir)"
        print("%s: %s | %s | %s" % (label, paper["doi"], paper.get("journal") or "-", paper.get("status") or "YOXLANMADI"))
    relations = result.get("relations") or []
    for rel in relations[:10]:
        print("Əlaqə: %s %s" % (rel["type"] or "-", rel["id"]))
    if len(relations) > 10:
        print("Əlaqə: ... və daha %d (hamısı --json ilə)" % (len(relations) - 10))
    for warning in result.get("warnings") or []:
        print("XƏBƏRDARLIQ: %s" % warning)
    if result["notices"]:
        print("Xəbərdarlıqlar:")
        for notice in result["notices"]:
            line = "  - %s | %s | %s" % (notice["type"], notice["date"] or "-", notice["doi"] or "-")
            if notice.get("title"):
                line += " | " + notice["title"]
            print(line)
    oa = result["oa"]
    print("Açıq giriş (OA): %s" % ("bilinmir" if oa["is_oa"] is None else "bəli" if oa["is_oa"] else "xeyr"))
    if oa.get("url_for_pdf"):
        print("  PDF: %s" % oa["url_for_pdf"])
    if oa.get("url"):
        print("  URL: %s" % oa["url"])
    if oa.get("host_type"):
        print("  Host: %s" % oa["host_type"])
    if oa.get("license"):
        print("  Lisenziya: %s" % oa["license"])
    if oa.get("version"):
        print("  Versiya: %s" % oa["version"])
    print()


def main(argv=None):
    parser = argparse.ArgumentParser(description="Elmi məqaləni geri çağırma və açıq tam mətn üçün yoxla")
    parser.add_argument("inputs", nargs="+", help="DOI, DOI olan URL və ya arxiv.org linki")
    parser.add_argument("--json", action="store_true", help="JSON siyahısı çap et")
    args = parser.parse_args(argv)
    try:
        dois = extract_dois(args.inputs)
    except PaperLookupError as e:
        print("XƏTA: %s" % e, file=sys.stderr)
        return 1
    email = unpaywall_email()
    results = []
    errors = []
    severe = False
    has_warnings = False
    for doi in dois:
        try:
            result = fetch_paper(doi, email)
        except PaperLookupError as e:
            errors.append({"input_doi": doi, "error": str(e)})
            if not args.json:
                print("DOI: %s\nXƏTA: %s\n" % (doi, e))
            continue
        results.append(result)
        if result["status_code"] in ("retracted", "concern"):
            severe = True
        if result.get("warnings"):
            has_warnings = True
        if not args.json:
            print_human(result)
    if args.json:
        print(json.dumps(results + errors, ensure_ascii=False, indent=2))
    if errors:
        return 1
    if severe:
        return 2
    return 1 if has_warnings else 0


if __name__ == "__main__":
    sys.exit(main())
