#!/usr/bin/env python3
"""Növbəti raund planlayıcısı: boşluqlar və tək-domen bölmələri üçün təkliflər.

İstifadə: python3 scripts/next_round.py reports/<ad> [--json] [--log yol]
Stem <ad>.coverage.json, <ad>.findings.json, varsa <ad>.angles.json və
<ad>.brief.json fayllarını, research-data/search-log.jsonl jurnalını
(search_log köməkçiləri ilə) və research-data/sources/<ISO2>.md ölkə xəritələrini
oxuyur. Hər partial/not_found bölmə — və tapıntıları tək registrable domendən
gələn found bölmə — üçün çap edir: artıq sınanmış və hələ sınanmamış dillər
(ölkə dili, en, ru), xəritədə olub hələ istifadə olunmamış rəsmi saytlar, ayrılan
yanaşmalar üçün təkrar yoxlama, 2–4 konkret təklif sorğusu (dili işarəli) və
bölmənin doyma vəziyyəti.

Bölmə–tapıntı bağı: tapıntıdakı "section" sahəsi və ya əhatə bəndindəki
finding_ids/findings siyahısı. Bağ yoxdursa, tək-domen bayrağı yalnız
partial/not_found bölmələrə bütün fakt tapıntılarının domeni ilə şamil edilir.

Çıxış kodu həmişə 0-dır (məsləhət xarakterlidir, heç vaxt rədd etmir).
Hamısı deterministikdir: LLM yoxdur, şablon sorğular fiks qaydalarladır.
"""
import argparse
import json
import re
import sys
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import search_log as SL  # noqa: E402
import readings as RD  # noqa: E402

# ISO2 -> ölkə dili (dil kodları). Naməlum ölkə üçün yalnız en/ru nəzərə alınır.
COUNTRY_LANGS = {
    "AZ": ["az"], "TR": ["tr"], "GE": ["ka"], "AM": ["hy"], "RU": ["ru"],
    "BY": ["be"], "UA": ["uk"], "KZ": ["kk"], "KG": ["ky"], "TJ": ["tg"],
    "UZ": ["uz"], "TM": ["tk"], "MD": ["ro"], "PL": ["pl"], "DE": ["de"],
    "FR": ["fr"], "IT": ["it"], "ES": ["es"], "PT": ["pt"], "GB": ["en"],
    "US": ["en"], "CA": ["en", "fr"], "CN": ["zh"], "JP": ["ja"], "KR": ["ko"],
    "IN": ["hi"], "BR": ["pt"], "MX": ["es"], "AR": ["es"], "CL": ["es"],
    "CO": ["es"], "AE": ["ar"], "SA": ["ar"], "EG": ["ar"], "QA": ["ar"],
    "IL": ["he"], "IR": ["fa"], "PK": ["ur"], "ID": ["id"], "MY": ["ms"],
    "VN": ["vi"], "TH": ["th"], "PH": ["tl"], "AU": ["en"], "NZ": ["en"],
    "ZA": ["en"], "NG": ["en"], "KE": ["sw"], "ET": ["am"], "GR": ["el"],
    "NL": ["nl"], "SE": ["sv"], "NO": ["no"], "FI": ["fi"], "DK": ["da"],
    "CZ": ["cs"], "SK": ["sk"], "HU": ["hu"], "RO": ["ro"], "BG": ["bg"],
    "HR": ["hr"], "RS": ["sr"], "SI": ["sl"], "LT": ["lt"], "LV": ["lv"],
    "EE": ["et"], "IS": ["is"], "IE": ["en"], "AT": ["de"], "CH": ["de"],
    "BE": ["nl"],
}
FALLBACK_LANGS = ("en", "ru")
# verify_report.registrable ilə eyni məntiq (last-two, ikinci səviyyə sonluqlarında last-three).
SECOND_LEVEL = {"co", "com", "gov", "org", "net", "edu", "ac", "gob", "gouv", "go", "or", "ne", "gen", "bel",
                "ltd", "plc", "sch", "mil", "nic", "int", "res", "biz", "info", "gv", "govt", "nom", "web",
                "k12", "police", "med", "mod", "nhs"}
SHARED_HOSTS = ("blogspot.com", "github.io", "gitlab.io", "wordpress.com", "substack.com", "medium.com",
                "tumblr.com", "netlify.app", "vercel.app", "pages.dev", "herokuapp.com", "azurewebsites.net",
                "web.app", "firebaseapp.com", "appspot.com", "wixsite.com", "weebly.com", "livejournal.com")
_SUFFIXES = (".coverage.json", ".findings.json", ".angles.json", ".brief.json", ".readings.json",
             ".quality.md", ".verified.json", ".src.md", ".md")
_URL_RE = re.compile(r"https?://[^\s|<>`\"')\]]+")


def stem_of(arg):
    """reports/<ad>.md / .coverage.json və s. -> reports/<ad> kökü."""
    p = Path(str(arg))
    name = p.name
    changed = True
    while changed:
        changed = False
        for suf in _SUFFIXES:
            if name.lower().endswith(suf) and len(name) > len(suf):
                name = name[: -len(suf)]
                changed = True
                break
    return p.with_name(name)


def _load_json(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except Exception:
        return None


def _str_list(v):
    if isinstance(v, str):
        v = [v]
    if not isinstance(v, list):
        return []
    out = []
    for x in v:
        if isinstance(x, dict):
            x = x.get("id")
        s = str(x).strip() if x not in (None, "") else ""
        if s:
            out.append(s)
    return out


def findings_list(data):
    if isinstance(data, list):
        return [f for f in data if isinstance(f, dict)]
    if isinstance(data, dict):
        if isinstance(data.get("findings"), list):
            return [f for f in data["findings"] if isinstance(f, dict)]
        return [data]
    return []


def coverage_items(data):
    if isinstance(data, dict) and isinstance(data.get("items"), dict):
        return data["items"]
    return {}


def angles_list(data):
    if isinstance(data, list):
        return [a for a in data if isinstance(a, dict)]
    if isinstance(data, dict) and isinstance(data.get("angles"), list):
        return [a for a in data["angles"] if isinstance(a, dict)]
    return []


def host_of(url):
    try:
        return (urllib.parse.urlsplit(str(url or "")).hostname or "").strip().lower()
    except ValueError:
        return ""


def origin_host(url):
    """verify_report.origin_host ilə eyni: arxiv/proksi orijinal hosta açılır."""
    u = str(url or "").split("#")[0]
    m = re.match(r"(?i)https?://(?:www\.)?(?:web\.)?archive\.org/web/[^/]+/(?:https?://)?([^/?#]+)", u)
    if m:
        return m.group(1).lower()
    h = host_of(u)
    if h.endswith(".translate.goog"):
        return h[: -len(".translate.goog")].replace("--", "\x00").replace("-", ".").replace("\x00", "-")
    return h


def registrable(host):
    """verify_report.registrable ilə eyni sadələşdirilmiş Public Suffix məntiqi."""
    host = (host or "").strip().lower()
    if not host or re.fullmatch(r"[\d.]+", host) or "." not in host:
        return host
    for sh in SHARED_HOSTS:
        if host.endswith("." + sh):
            return host[: -len(sh) - 1].split(".")[-1] + "." + sh
    p = host.split(".")
    if len(p) >= 3 and len(p[-1]) == 2 and p[-2] in SECOND_LEVEL:
        return ".".join(p[-3:])
    return ".".join(p[-2:])


def _is_fact(f):
    return isinstance(f, dict) and f.get("type") != "estimate"


def fact_domains(flist):
    out = set()
    for f in flist or []:
        if _is_fact(f):
            reg = registrable(origin_host(f.get("source_url") if isinstance(f.get("source_url"), str) else ""))
            if reg:
                out.add(reg)
    return out


def finding_domains(f):
    if not _is_fact(f):
        return set()
    reg = registrable(origin_host(f.get("source_url") if isinstance(f.get("source_url"), str) else ""))
    return {reg} if reg else set()


def linked_findings(section, item, findings):
    ids = set(_str_list(item.get("finding_ids")) + _str_list(item.get("findings"))) if isinstance(item, dict) else set()
    out = []
    for f in findings or []:
        if not isinstance(f, dict):
            continue
        sec = str(f.get("section") or "").strip()
        fid = str(f.get("id") or "").strip()
        if (sec and sec == section) or (fid and fid in ids):
            out.append(f)
    return out


def linked_ids(section, item, findings):
    return {str(f.get("id")).strip() for f in linked_findings(section, item, findings)
            if str(f.get("id") or "").strip()}


def country_codes(findings, brief):
    """Hədəf ölkələr: brief-dəki ölkə(lər), yoxdursa tapıntıların ən azı 20%-ni təşkil edən ölkələr
    (real sessiya: GE 99, AZ 6, AM 3 tapıntı; müqayisə üçün götürülən AM-ın erməni dili təklif olunurdu)."""
    codes = set()
    cnt = {}
    for f in findings or []:
        c = str(f.get("country") or "").strip().upper() if isinstance(f, dict) else ""
        if re.fullmatch(r"[A-Z]{2}", c):
            cnt[c] = cnt.get(c, 0) + 1
    total = sum(cnt.values())
    codes = {c for c, n in cnt.items() if n >= 0.2 * total}
    if isinstance(brief, dict):
        bc = {c.strip().upper() for c in _str_list(brief.get("country")) + _str_list(brief.get("countries"))
              if re.fullmatch(r"[A-Za-z]{2}", c.strip())}
        if bc:
            return sorted(bc)
    if not codes and isinstance(brief, dict):
        for c in _str_list(brief.get("country")) + _str_list(brief.get("countries")):
            c2 = c.strip().upper()
            if re.fullmatch(r"[A-Z]{2}", c2):
                codes.add(c2)
    return sorted(codes)


def expected_languages(codes):
    out = []
    for cc in codes or []:
        for lang in COUNTRY_LANGS.get(cc, []):
            if lang not in out:
                out.append(lang)
    for lang in FALLBACK_LANGS:
        if lang not in out:
            out.append(lang)
    return out


def entry_languages(entry):
    langs = set(SL.languages_of(entry))
    if not langs:
        qs = SL.queries_of(entry)
        if qs:
            langs.add(SL.detect_language(qs))
    return langs


def section_entries(section, item, entries, by_sid):
    refs = _str_list(item.get("searched_refs")) if isinstance(item, dict) else []
    matched = [by_sid[r] for r in refs if r in by_sid]
    if matched:
        return matched
    tokens = [t for t in re.split(r"[^a-z0-9]+", str(section).lower()) if len(t) >= 3]
    if not tokens:
        return []
    out = []
    for e in entries or []:
        text = " ".join(SL.queries_of(e)).casefold()
        if any(t in text for t in tokens):
            out.append(e)
    return out


def searched_languages(item, sec_entries):
    langs = set()
    if isinstance(item, dict):
        langs |= {x.strip().lower() for x in _str_list(item.get("languages")) if x.strip()}
    for e in sec_entries or []:
        langs |= entry_languages(e)
    return sorted(langs)


def used_host_sets(findings, entries):
    hosts, regs = set(), set()
    urls = []
    for f in findings or []:
        if isinstance(f, dict):
            if isinstance(f.get("source_url"), str):
                urls.append(f["source_url"])
            for c in f.get("corroboration") if isinstance(f.get("corroboration"), list) else []:
                if isinstance(c, dict) and isinstance(c.get("source_url"), str):
                    urls.append(c["source_url"])
    for e in entries or []:
        if isinstance(e, dict):
            for u in e.get("top_urls") or []:
                urls.append(str(u))
            for d in e.get("domains") or []:
                h = str(d).strip().lower().removeprefix("www.")
                if h:
                    hosts.add(h)
                    regs.add(registrable(h))
    for u in urls:
        h = origin_host(u)
        if h:
            hosts.add(h)
            regs.add(registrable(h))
    return hosts, regs


def parse_country_map(path):
    """Ölkə xəritəsindəki URL-lər: (qurum, url, host, registrable), ilk görünüş sırası ilə."""
    try:
        text = Path(path).read_text(encoding="utf-8")
    except OSError:
        return []
    out, seen = [], set()
    tier_col = status_col = None
    for line in text.splitlines():
        institution = ""
        skip = False
        if line.strip().startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            plain = [re.sub(r"[*_`]", "", c).strip() for c in cells]
            if cells and all(re.fullmatch(r":?-{2,}:?", c) for c in cells):
                continue
            low = [c.lower() for c in plain]
            if any(re.fullmatch(r"səviyyə|tier|level|уровень|seviye", c) for c in low):   # başlıq sətri: sütunları tanı
                tier_col = next(i for i, c in enumerate(low) if re.fullmatch(r"səviyyə|tier|level|уровень|seviye", c))
                status_col = next((i for i, c in enumerate(low) if re.fullmatch(r"status|vəziyyət|статус|durum", c)), None)
                continue
            institution = cells[0]
            # yalnız rəsmi (1–2-ci səviyyə) və əlçatan saytlar: elan saytları (tap.az, boss.az) və 403 verənlər təklif olunmur.
            # Səviyyə və status yalnız öz sütunlarından oxunur (müstəqil rəy: data xanasındakı "3" səviyyə sayılırdı,
            # URL-dəki "blocks" sözü saytı atırdı).
            if tier_col is not None and tier_col < len(plain) and re.fullmatch(r"[1-6]", plain[tier_col]):
                skip = int(plain[tier_col]) > 2
            if status_col is not None and status_col < len(plain) and \
                    re.match(r"(?i)\s*(?:əlçatmaz|unreachable|blocked|SSL sertifikatı yoxlanmır)", plain[status_col]):
                skip = True
        for raw in _URL_RE.findall(line):
            url = raw.rstrip(".,;")
            host = origin_host(url)
            if not host or host in seen:
                continue
            seen.add(host)   # atılan sayt da yadda qalır: cədvəldən sonrakı mətndə yenidən görünəndə qayıtmasın
            if skip:
                continue
            out.append({"institution": institution, "url": url, "host": host,
                        "registrable": registrable(host)})
    return out


def unused_official_sites(codes, work_root, used_hosts, used_regs):
    out, seen_hosts = [], set()
    plugin_dir = Path(__file__).resolve().parent.parent / "skills" / "source-map" / "references" / "countries"
    for cc in codes or []:
        candidates = [Path(work_root) / "research-data" / "sources" / ("%s.md" % cc),
                      plugin_dir / ("%s.md" % cc)]
        path = next((p for p in candidates if p.exists()), None)
        if path is None:
            out.append({"country": cc, "institution": "", "url": "", "host": "", "registrable": "", "no_map": True})
            continue
        for e in parse_country_map(path):
            if e["host"] in seen_hosts:
                continue
            if e["host"] in used_hosts or e["registrable"] in used_regs:
                continue
            seen_hosts.add(e["host"])
            out.append({"country": cc, "institution": e["institution"], "url": e["url"],
                        "host": e["host"], "registrable": e["registrable"]})
    return out


def diverging_angle_ids(angles_data, findings):
    """Ayrılan yanaşma id-ləri (angles sırası ilə): yenidən hesab (verify köməkçiləri) + saxlanan məlumat."""
    alist = angles_list(angles_data)
    if not alist:
        return []
    ids = set()
    try:
        import verify_report as V  # noqa: PLC0415  (sonradan: ağır modul yalnız bucaqlar varsa lazımdır)
        items, mixed, _meta = V._angle_answer_items(alist, findings or [])
        if items and not mixed:
            tri = V._triangulate_items(items)
            if isinstance(tri, dict):
                outliers = [str(x) for x in (tri.get("outliers") or [])]
                if outliers:
                    ids.update(outliers)
                else:
                    spread = tri.get("spread_pct")
                    if isinstance(spread, (int, float)) and not isinstance(spread, bool) and spread > 30:
                        ids.update(str(it.get("id")) for it in items if str(it.get("id") or "").strip())
    except Exception:
        pass
    tri_obj = angles_data.get("triangulation") if isinstance(angles_data, dict) else None
    if isinstance(tri_obj, dict):
        for key in ("outliers", "diverging", "divergent"):
            v = tri_obj.get(key)
            if isinstance(v, list):
                ids.update(str(x).strip() for x in v if str(x).strip())
        if tri_obj.get("converged") is False:
            expl = str(tri_obj.get("explanation") or "")
            for a in alist:
                aid = str(a.get("id") or "").strip()
                if aid and re.search(r"(?<![\w-])" + re.escape(aid) + r"(?![\w-])", expl):
                    ids.add(aid)
    ordered = [str(a.get("id") or "").strip() for a in alist]
    out = [x for x in ordered if x in ids]
    out += sorted(x for x in ids if x not in ordered)
    return out


def angle_detail(angles_data, angle_id):
    for a in angles_list(angles_data):
        if str(a.get("id") or "").strip() == angle_id:
            return {"id": angle_id, "approach": str(a.get("approach") or "").strip(),
                    "question": str(a.get("question") or "").strip(),
                    "section": str(a.get("section") or "").strip()}
    return {"id": angle_id, "approach": "", "question": "", "section": ""}


def angle_linked_to_section(detail, angle_obj, section, sec_linked_ids, findings_by_id):
    if detail.get("section") and detail["section"] == section:
        return True
    if not isinstance(angle_obj, dict):
        return False
    if str(angle_obj.get("section") or "").strip() == section:
        return True
    ans = str(angle_obj.get("answer_id") or "").strip()
    f = findings_by_id.get(ans)
    if f is not None and str(f.get("section") or "").strip() == section:
        return True
    for fid in _str_list(angle_obj.get("findings")):
        if fid in sec_linked_ids:
            return True
        ff = findings_by_id.get(fid)
        if ff is not None and str(ff.get("section") or "").strip() == section:
            return True
    return False


def saturation_info(entries):
    if not entries:
        return None
    info = SL.summarize(entries)
    text = SL.SATURATION_LINE if info.get("saturated") else SL.NO_SATURATION_LINE
    rounds = info.get("rounds") or []
    return {"saturated": bool(info.get("saturated")), "text": text,
            "rounds": len(rounds),
            "last_new_domains": rounds[-1]["new_domains"] if rounds else None}


def _clean_q(text):
    return re.sub(r"\s+", " ", str(text or "")).strip()


def _template(lang, kind, label, cc, host=None):
    if kind == "site" and host:
        return _clean_q("site:%s %s" % (host, label))
    cc_s = str(cc or "")
    if lang == "az":
        q = {"official": "%s rəsmi statistika %s" % (label, cc_s),
             "alternative": "%s %s alternativ mənbə" % (label, cc_s)}[kind]
    elif lang == "ru":
        q = {"official": "%s %s официальная статистика" % (label, cc_s),
             "alternative": "%s %s альтернативный источник" % (label, cc_s)}[kind]
    elif lang == "tr":
        q = {"official": "%s %s resmî istatistik" % (label, cc_s),
             "alternative": "%s %s alternatif kaynak" % (label, cc_s)}[kind]
    elif lang == "en":
        q = {"official": "%s %s official statistics" % (label, cc_s),
             "alternative": "%s %s alternative source" % (label, cc_s)}[kind]
    else:
        q = ("%s %s" % (label, cc_s)).strip()
        if kind == "alternative":
            q = (q + " alternative source").strip()
    return _clean_q(q)


_TYPE_SKILLS = {"market": ["market-research"], "marketing": ["marketing-research"],
                "global_regional": ["global-regional-research"], "target_markets": ["target-markets"],
                "business": ["business-analysis"], "technical": ["tech-recommendation"]}


def section_label(section, item, brief, cov_type=None):
    """Sorğu mətni üçün bölmənin sualı: coverage bəndindəki question/description, brief-in critical_unknowns-da
    həmin bölməyə aid sual, yoxdursa açar ("market_size" -> "market size")."""
    for k in ("question", "description", "label", "title"):
        v = item.get(k) if isinstance(item, dict) else None
        if isinstance(v, str) and v.strip():
            return _clean_q(v)[:120]
    unknowns = brief.get("critical_unknowns") if isinstance(brief, dict) else None
    for u in unknowns if isinstance(unknowns, list) else []:
        if isinstance(u, dict) and str(u.get("section") or "").strip() == section and isinstance(u.get("question"), str):
            return _clean_q(u["question"])[:120]
    labels = _DIM_LABELS()
    types = cov_type if isinstance(cov_type, list) else [cov_type]
    for t in types:
        for sk in _TYPE_SKILLS.get(str(t or ""), []):
            if section in labels.get(sk, {}):
                return labels[sk][section]
    for t in types:   # növə aid skill yoxdursa: ölçü bu növün açarıdırsa istənilən "Açar" cədvəlindən
        if str(t or "") in _TYPE_SKILLS:
            continue
        for sk in sorted(labels):
            if section in labels[sk]:
                return labels[sk][section]
    return _clean_q(str(section).replace("_", " "))


_DIM_CACHE = {}


def _DIM_LABELS():
    """Əhatə ölçülərinin təsviri skill cədvəllərindən: | `entry_barriers` | Kapital, icazələr, ... |"""
    if "m" not in _DIM_CACHE:
        m = {}
        root = Path(__file__).resolve().parent.parent / "skills"
        for f in sorted(root.glob("*/SKILL.md")):
            try:
                text = f.read_text(encoding="utf-8")
            except OSError:
                continue
            labels, in_table = {}, False
            for line in text.splitlines():   # yalnız "| Açar | ..." başlıqlı əhatə cədvəlləri (yanaşma cədvəli yox)
                if re.match(r"^\|\s*(?:Açar|Key)\s*\|", line):
                    in_table = True
                    continue
                if not line.startswith("|"):
                    in_table = False
                    continue
                row = re.match(r"^\|\s*`([a-z_]+)`\s*\|\s*([^|`]+?)\s*\|", line)
                if in_table and row:
                    labels.setdefault(row.group(1), _clean_q(row.group(2))[:80])
            if labels:
                m[f.parent.name] = labels
        _DIM_CACHE["m"] = m
    return _DIM_CACHE["m"]


def suggested_queries(section, untried, expected, unused, single_domain, diverging, cc, label=None):
    """2–4 şablon sorğu (deterministik, hər biri dilli)."""
    label = label or _clean_q(str(section).replace("_", " "))
    unused = [u for u in (unused or []) if u.get("host")]
    queries, seen = [], set()

    def add(query, lang, reason):
        q = _clean_q(query)
        if not q or (q, lang) in seen:
            return
        seen.add((q, lang))
        queries.append({"query": q, "lang": lang, "reason": reason})

    first_untried = untried[0] if untried else None
    fallback_lang = first_untried or (expected[0] if expected else "en")
    if unused:
        site = unused[0]
        add(_template(fallback_lang, "site", label, cc, site.get("host")),
            fallback_lang, "istifadə olunmamış rəsmi sayt: %s" % (site.get("institution") or site.get("host") or ""))
    # Ayrılan yanaşma təkrar yoxlaması həddə düşməsin deyə untried sorğularından əvvəl gəlir.
    for d in diverging or []:
        qtext = _clean_q(d.get("question") or "")
        if not qtext:
            qtext = _template(fallback_lang, "official", label, cc)
        elif len(qtext) > 140:
            qtext = qtext[:140].rstrip()
        add(qtext, fallback_lang, "ayrılan yanaşma %s təkrar yoxlaması" % (d.get("id") or ""))
    for lang in untried[:2]:
        add(_template(lang, "official", label, cc), lang, "hələ sınanmamış dil")
    if single_domain:
        add(_template(fallback_lang, "alternative", label, cc), fallback_lang,
            "tək domendən kənar müstəqil mənbə")
    pad_langs = [x for x in (list(expected) + ["en", "ru"]) if x]
    pi = 0
    while len(queries) < 2:
        lang = pad_langs[pi % len(pad_langs)] if pad_langs else "en"
        kinds = ("official", "alternative")
        add(_template(lang, kinds[pi % len(kinds)], label, cc), lang, "ikinci yoxlama")
        pi += 1
        if pi > 8:
            break
    return queries[:4]


def open_readings(doc):
    """Araşdırılan, amma cavabı natamam olan yorumlar və onlar üçün hələ sınanmamış sorğu növləri."""
    out = []
    for r in RD.researched(doc) if isinstance(doc, dict) else []:
        if r.get("status") == "answered":
            continue
        used = {RD.s(q.get("kind")) for q in RD.dicts(r.get("queries"))}
        out.append({"id": RD.s(r.get("id")), "reading": RD.s(r.get("reading")), "status": RD.s(r.get("status")) or "—",
                    "terms": RD.ids(r.get("terms")), "untried_kinds": [k for k in RD.QUERY_KINDS if k not in used]})
    return out


def build_plan(stem_arg, log_override=None):
    stem = stem_of(stem_arg)
    coverage = _load_json(str(stem) + ".coverage.json")
    items = coverage_items(coverage if isinstance(coverage, dict) else {})
    findings = findings_list(_load_json(str(stem) + ".findings.json"))
    angles_data = _load_json(str(stem) + ".angles.json")
    brief = _load_json(str(stem) + ".brief.json")
    if not isinstance(brief, dict):
        brief = {}
    log_path = Path(log_override) if log_override else SL.resolve_log_path(str(stem))
    entries = []
    if log_path is not None:
        try:
            entries = SL.read_log(log_path)
        except Exception:
            entries = []
    entries = [e for e in entries if isinstance(e, dict)]
    by_sid = {str(e.get("sid")): e for e in entries if str(e.get("sid") or "").strip()}
    codes = country_codes(findings, brief)
    expected = expected_languages(codes)
    cc_label = ", ".join(codes) or "—"
    country_langs = []
    for cc in codes:
        for lang in COUNTRY_LANGS.get(cc, []):
            if lang not in country_langs:
                country_langs.append(lang)
    used_hosts, used_regs = used_host_sets(findings, entries)
    work_root = SL.work_root_for(str(stem))
    unused = unused_official_sites(codes, work_root, used_hosts, used_regs)
    global_sat = saturation_info(entries)
    all_log_langs = sorted({lang for e in entries for lang in entry_languages(e)})
    global_untried = [x for x in expected if x not in all_log_langs]

    div_ids = diverging_angle_ids(angles_data if isinstance(angles_data, (dict, list)) else {}, findings)
    div_details = {aid: angle_detail(angles_data if isinstance(angles_data, (dict, list)) else {}, aid)
                   for aid in div_ids}
    angle_objs = {str(a.get("id") or "").strip(): a for a in angles_list(angles_data)}
    findings_by_id = {str(f.get("id") or "").strip(): f for f in findings
                      if isinstance(f, dict) and str(f.get("id") or "").strip()}

    global_doms = fact_domains(findings)
    global_single = len(global_doms) == 1 and any(_is_fact(f) and finding_domains(f) for f in findings)

    sections = []
    section_div_linked = set()
    for sec in sorted(items):
        item = items.get(sec) if isinstance(items.get(sec), dict) else {}
        status = str(item.get("status") or "").strip()
        linked = linked_findings(sec, item, findings)
        linked_facts = [f for f in linked if _is_fact(f)]
        linked_doms = fact_domains(linked_facts)
        is_gap = status in ("partial", "not_found")
        single_linked = len(linked_doms) == 1
        if not is_gap and not single_linked:
            continue
        single = bool(single_linked if linked_facts else (global_single and is_gap))
        show_doms = sorted(linked_doms) if linked_facts else sorted(global_doms)
        sec_entries = section_entries(sec, item, entries, by_sid)
        searched = searched_languages(item, sec_entries)
        untried = [x for x in expected if x not in searched]
        sat = saturation_info(sec_entries)
        sec_ids = linked_ids(sec, item, findings)
        sec_div = []
        for aid in div_ids:
            if angle_linked_to_section(div_details[aid], angle_objs.get(aid), sec, sec_ids, findings_by_id):
                sec_div.append(div_details[aid])
                section_div_linked.add(aid)
        cc_first = codes[0] if codes else ""
        queries = suggested_queries(sec, untried, expected, unused, single, sec_div, cc_first,
                                    section_label(sec, item, brief, coverage.get("type") if isinstance(coverage, dict) else None))
        sections.append({
            "section": sec,
            "status": status or "—",
            "languages_searched": searched,
            "languages_untried": untried,
            "single_domain": bool(single),
            "domains": show_doms,
            "domains_scope": "section" if linked_facts else "all",
            "findings_count": len(linked_facts),
            "saturation": sat,
            "diverging_angles": [d["id"] for d in sec_div],
            "unused_official_sites": [u for u in unused if u.get("host")],
            "queries": queries,
        })

    rechecks = []
    for aid in div_ids:
        if aid in section_div_linked:
            continue
        d = div_details[aid]
        lang = global_untried[0] if global_untried else (expected[0] if expected else "en")
        qtext = _clean_q(d.get("question") or "")
        if len(qtext) > 140:
            qtext = qtext[:140].rstrip()
        if qtext:
            rechecks.append({"id": aid, "approach": d.get("approach", ""), "question": d.get("question", ""),
                             "query": qtext, "lang": lang})

    return {
        "stem": str(stem),
        "coverage_found": isinstance(coverage, dict),
        "countries": codes,
        "country_languages": country_langs,
        "languages_expected": expected,
        "log_found": bool(entries),
        "saturation_global": global_sat,
        "unused_official_sites": unused,
        "diverging_angles": div_ids,
        "diverging_rechecks": rechecks,
        "sections": sections,
        "open_readings": open_readings(_load_json(str(stem) + ".readings.json")),
    }


def _sat_text(sat):
    if sat is None:
        return "məlumat yoxdur"
    txt = sat.get("text") or ""
    last = sat.get("last_new_domains")
    if last is not None:
        txt = "%s (son raund: %s yeni domen)" % (txt, last)
    return txt


def render_markdown(plan):
    name = Path(plan.get("stem") or "").name or str(plan.get("stem") or "")
    lines = ["# Növbəti raund planı: %s" % name, ""]
    if not plan.get("coverage_found"):
        lines.append("Əhatə faylı tapılmadı (%s.coverage.json); plan yalnız mövcud məlumatla quruldu." % name)
        lines.append("")
    lines.append("- Ölkələr: %s (ölkə dilləri: %s)" % (", ".join(plan.get("countries") or []) or "—",
                                                       ", ".join(plan.get("country_languages") or []) or "—"))
    lines.append("- Gözlənilən axtarış dilləri: %s" % (", ".join(plan.get("languages_expected") or []) or "—"))
    if plan.get("log_found"):
        lines.append("- Qlobal doyma: %s" % _sat_text(plan.get("saturation_global")))
    else:
        lines.append("- Qlobal doyma: jurnal tapılmadı")
    unused = [u for u in plan.get("unused_official_sites") or [] if u.get("host")]
    for u in plan.get("unused_official_sites") or []:
        if u.get("no_map"):
            lines.append("- %s üçün ölkə xəritəsi yoxdur: rəsmi mənbələri tap və research-data/sources/%s.md-yə yaz "
                         "(qaralama: python3 \"${CLAUDE_PLUGIN_ROOT}/scripts/country_sources.py\" %s)" % (u["country"], u["country"], u["country"]))
    if unused:
        lines.append("- İstifadə olunmamış rəsmi saytlar: %d" % len(unused))
        for s in unused:
            label = s.get("institution") or s.get("host") or ""
            cc = (" [%s]" % s["country"]) if s.get("country") else ""
            lines.append("  - %s%s — %s" % (label, cc, s.get("url") or s.get("host") or ""))
    else:
        lines.append("- İstifadə olunmamış rəsmi sayt: yoxdur (xəritədəki saytların hamısı tapıntılarda və ya jurnalda var)")
    div = plan.get("diverging_angles") or []
    lines.append("- Ayrılan yanaşmalar: %s" % (", ".join(div) if div else "yoxdur"))
    lines.append("")
    for r in plan.get("open_readings") or []:
        lines.append("- Yarımçıq yorum %s (%s): %s. Sınanmamış sorğu növləri: %s%s" % (
            r["id"], r["status"], r["reading"], ", ".join(r["untried_kinds"]) or "yoxdur (bir raunddan sonra dayan)",
            ("; terminlər: " + ", ".join(r["terms"])) if r["terms"] else ""))
    rechecks = plan.get("diverging_rechecks") or []
    if rechecks:
        lines.append("## Ayrılan yanaşmalar — təkrar yoxlama sorğuları")
        lines.append("")
        for r in rechecks:
            lines.append("- [%s] %s (%s) — %s" % (r.get("lang") or "en", r.get("query") or "",
                                                  "ayrılan yanaşma %s" % (r.get("id") or ""),
                                                  "təkrar yoxlama"))
        lines.append("")
    sections = plan.get("sections") or []
    if not sections:
        lines.append("Boşluq (partial/not_found) və ya tək-domen bölməsi yoxdur; növbəti raunda ehtiyac görünmür.")
        lines.append("")
        return "\n".join(lines)
    for s in sections:
        lines.append("## %s (%s)" % (s.get("section") or "", s.get("status") or "—"))
        lines.append("")
        lines.append("- Axtarılan dillər: %s" % (", ".join(s.get("languages_searched") or []) or "—"))
        lines.append("- Sınanmamış dillər: %s" % (", ".join(s.get("languages_untried") or []) or "yoxdur"))
        doms = s.get("domains") or []
        if s.get("single_domain") and doms:
            lines.append("- Tək domen: %s (bütün əlaqəli tapıntılar bu domendəndir)" % doms[0])
        elif doms and s.get("domains_scope") == "all":
            lines.append("- Domenlər: bölməyə bağlı tapıntı yoxdur (tapıntıya \"section\" və ya əhatədə finding_ids yazılmayıb); bütün hesabatda %d domen" % len(doms))
        elif doms:
            lines.append("- Domenlər: %s" % ", ".join(doms))
        else:
            lines.append("- Domenlər: tapıntı yoxdur")
        lines.append("- Doyma: %s" % _sat_text(s.get("saturation")))
        sunused = s.get("unused_official_sites") or []
        if sunused:
            lines.append("- İstifadə olunmamış rəsmi saytlar:")
            for u in sunused:
                lines.append("  - %s — %s" % (u.get("institution") or u.get("host") or "", u.get("url") or ""))
        sdiv = s.get("diverging_angles") or []
        if sdiv:
            lines.append("- Ayrılan yanaşmalar: %s" % ", ".join(sdiv))
        lines.append("- Təklif olunan sorğular (şablondur: mövzunu göstərilən dilə tərcümə et, ölkə kodu əvəzinə ölkənin adını yaz):")
        for q in s.get("queries") or []:
            lines.append("  - [%s] %s (%s)" % (q.get("lang") or "en", q.get("query") or "", q.get("reason") or ""))
        lines.append("")
    return "\n".join(lines)


def _empty_plan(stem_arg, error=""):
    stem = stem_of(stem_arg)
    plan = {
        "stem": str(stem),
        "coverage_found": False,
        "countries": [],
        "country_languages": [],
        "languages_expected": list(FALLBACK_LANGS),
        "log_found": False,
        "saturation_global": None,
        "unused_official_sites": [],
        "diverging_angles": [],
        "diverging_rechecks": [],
        "sections": [],
    }
    if error:
        plan["error"] = error
    return plan


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Növbəti raund planlayıcısı: boşluqlar üçün dillər, rəsmi saytlar və sorğular (məsləhət).")
    ap.add_argument("report", help="reports/<ad> (stem; .md və ya .coverage.json yolu da olar)")
    ap.add_argument("--json", action="store_true", help="maşın çıxışı (JSON)")
    ap.add_argument("--log", help="axtarış jurnalı yolu (defolt: research-data/search-log.jsonl)")
    a = ap.parse_args(argv)
    try:
        plan = build_plan(a.report, a.log)
    except Exception as e:  # məsləhət aləti heç vaxt uğursuzluq vermir
        plan = _empty_plan(a.report, str(e))
    if a.json:
        print(json.dumps(plan, ensure_ascii=False, indent=2))
    else:
        print(render_markdown(plan))
    return 0


if __name__ == "__main__":
    sys.exit(main())
