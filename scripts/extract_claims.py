#!/usr/bin/env python3
"""reports/<ad>.src.md -> reports/<ad>.claims.json: tokenli hər cümlə bir iddia.

İstifadə: python3 extract_claims.py reports/<ad>.src.md

Hər cümlə (bölmənin mətni; {{key_table}}/{{hypotheses}}/{{angles}}/{{gaps}}/{{caveats}} və
əl ilə yazılmış cədvəl sətirləri buraxılır) {"cid", "sentence", "findings",
"evidence"} olur: sentence tokenlərin render olunmuş mətni, evidence isə
həmin tapıntıların judge-un görəcəyi sahələridir. Cümlə bölgüsü onluq
ayırıcılara (57,4 / 57.4 / 1.234.567,89), qısaltmalara (mln., mlrd., məs.,
və s.) və {{...}} tokenlərinin içindəki nöqtələrə görə bölünmür.

Hər evidence-ə arxiv səhifəsindən (research-data/pages, verify_report-un
snapshot açarları ilə) `page_context` də əlavə olunur: başlıq, ən yaxın
əvvəlki başlıq, varsa cədvəlin başlıq sətri və sitatın ətrafındakı mətn.
Snapshot yoxdursa (və ya sitat snapshotda tapılmırsa) page_context null,
page_context_missing true olur. Çıxarış deterministikdir: eyni snapshot +
eyni tapıntı həmişə eyni konteksti verir (köhnəlmə yoxlaması və qəbz buna
söykənir).
"""
import gzip
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_report as _V  # noqa: E402  (snapshot arxivi + CELL/mətn köməkçiləri yenidən istifadə olunur)

FINDING_TOKEN_RE = re.compile(r"\{\{\s*(?:f|fu)\s*:\s*([\w.-]+)\s*\}\}")
ANY_TOKEN_RE = re.compile(r"\{\{\s*(f|fu|n|y)\s*:\s*([^{}]*?)\s*\}\}|\{\{\s*(key_table|hypotheses|angles|gaps|caveats)(?:\s*:\s*\w+)?\s*\}\}")
DIRECTIVE_ONLY_RE = re.compile(r"^\s*\{\{\s*(key_table|hypotheses|angles|gaps|caveats)(?:\s*:\s*\w+)?\s*\}\}\s*$")
DIRECTIVE_RE = re.compile(r"\{\{\s*(key_table|hypotheses|angles|gaps|caveats)(?:\s*:\s*\w+)?\s*\}\}")
EVIDENCE_FIELDS = ("indicator", "value", "unit", "period", "country", "quote", "source_url")
CONTEXT_CHARS = 400   # sitatın hər tərəfindən səhifə mətnindən götürülən kontekst uzunluğu

# Nöqtəsi cümlə sonu olmayan qısaltmalar (nöqtəsiz, kiçik hərflə). Tək hərfli
# qısaltmalar ayrıca qorunur ("və s.", baş hərflər: "A. ...").
ABBREVIATIONS = {
    "mln", "mlrd", "trln", "min", "məs", "örn", "vb", "vs", "vss", "sn", "no", "nr",
    "etc", "eg", "ie", "dr", "mr", "mrs", "ms", "prof", "sr", "jr", "st", "fig",
    "approx", "ca", "al", "jan", "feb", "mar", "apr", "jun", "jul", "aug", "sep",
    "sept", "oct", "nov", "dec", "mm", "cm", "km", "kg", "gr", "pp",
    "td", "tp", "te", "млн", "млрд", "тыс", "руб", "стр", "пр",
}
_DOT = "\x01"       # qorunan nöqtə (qısaltma/onluq)
_ELLIPSIS = "\x02"  # üçnöqtə cümlə sonu işarəsi kimi


def _protect_dots(s):
    """Cümlə sonu olmayan nöqtələri \\x01-ə çevir; ...-i \\x02 et."""
    s = s.replace("...", _ELLIPSIS).replace("…", _ELLIPSIS)
    out = list(s)
    # \\x02 ətrafındakı nöqtələr ayrıca işlənmir (ellipsis artıq bir işarədir)
    i = 0
    while i < len(s):
        if s[i] != ".":
            i += 1
            continue
        prev = s[i - 1] if i else ""
        nxt = s[i + 1] if i + 1 < len(s) else ""
        if prev.isdigit() and nxt.isdigit():
            out[i] = _DOT
            i += 1
            continue
        m = re.search(r"([^\W\d_]+(?:\.[^\W\d_]+)*)$", s[:i], re.UNICODE)
        word = m.group(1).lower() if m else ""
        bare = word.replace(".", "")
        seg = bare.split(".")[-1] if "." in word else word
        after = s[i + 1:].lstrip()
        if (bare in ABBREVIATIONS or seg in ABBREVIATIONS or len(seg) == 1
                or (after and after[0].islower())):
            out[i] = _DOT
        i += 1
    return "".join(out)


def split_sentences(text):
    """Mətn blokunu cümlələrə bölür (tokenlər toxunulmaz qalır, \\x01/\\x02 bərpa olunur)."""
    tokens = []

    def stash(m):
        tokens.append(m.group())
        return "\x00%d\x00" % (len(tokens) - 1)

    s = re.sub(r"\{\{[^{}]*\}\}", stash, " ".join(str(text).split()))
    s = _protect_dots(s)
    parts, start, i = [], 0, 0
    while i < len(s):
        if s[i] in ".!?" or s[i] == _ELLIPSIS:
            j = i + 1
            while j < len(s) and s[j] in "\"”»'’)]":
                j += 1
            if j >= len(s) or s[j].isspace():
                parts.append(s[start:j])
                start = j
                while start < len(s) and s[start].isspace():
                    start += 1
                i = start
                continue
        i += 1
    if s[start:].strip():
        parts.append(s[start:])
    out = []
    for p in parts:
        p = p.strip().replace(_DOT, ".").replace(_ELLIPSIS, "...")
        p = re.sub(r"\x00(\d+)\x00", lambda m: tokens[int(m.group(1))], p)
        p = re.sub(r"\s+", " ", p).strip()
        if p:
            out.append(p)
    return out


def _has_fact(s):
    return bool(FINDING_TOKEN_RE.search(s))


def _table_cells(row):
    row = row.strip()
    if row.startswith("|"):
        row = row[1:]
    if row.endswith("|"):
        row = row[:-1]
    return [c.strip() for c in row.split("|")]


def body_blocks(text):
    """Hesabat mətnini məntiqi bloklara ayırır: başlıq/cədvəl/direktiv sətirləri atlanır,
    abzas sətirləri birləşir, hər siyahı bəndi öz bloku olur.

    Fakt tokeni ({{f:}}/{{fu:}}) olan sətir HEÇ VAXT atlanmır: başlıq öz bloku olur,
    cədvəl sətri "Başlıq: xana; ..." şəklində blok olur, kod bloku içindəki və istinad
    sətrinə bənzəyən sətirlər də yoxlanır (əks halda iddia hakimdən yayına bilər)."""
    text = str(text)
    # kod blokları: fakt tokeni yoxdursa atılır, varsa məzmunu adi mətn kimi qalır
    def _fence(m):
        body = m.group(0)
        return body.strip("`~") if _has_fact(body) else " "
    text = re.sub(r"(?s)```.*?```", _fence, text)
    text = re.sub(r"(?s)~~~.*?~~~", _fence, text)
    text = re.sub(r"<!--.*?-->", lambda m: m.group(0)[4:-3] if _has_fact(m.group(0)) else " ", text, flags=re.S)
    blocks, buf = [], []
    header = None

    def flush():
        if buf:
            blocks.append(" ".join(buf))
            buf.clear()

    for ln in text.splitlines():
        st = re.sub(r"<[^>]+>", " ", ln).strip() if re.search(r"</?[A-Za-z]", ln) and "{{" not in ln.split("<", 1)[0] else ln.strip()
        if not st:
            flush()
            header = None
            continue
        if st.startswith("|"):
            flush()
            cells = _table_cells(st)
            if all(re.fullmatch(r":?-{2,}:?", c or "--") for c in cells):
                continue                      # ayırıcı sətir
            if header is None:
                header = cells
                if _has_fact(st):
                    blocks.append("; ".join(c for c in cells if c))
                continue
            if _has_fact(st):
                parts = []
                for i, c in enumerate(cells):
                    if not c:
                        continue
                    h = header[i] if i < len(header) and header[i] and not _has_fact(header[i]) else ""
                    parts.append(f"{h}: {c}" if h else c)
                blocks.append("; ".join(parts))
            continue
        header = None
        if st.startswith("#"):
            flush()
            if _has_fact(st):
                blocks.append(st.lstrip("#").strip())
            continue
        if re.fullmatch(r"[-*_]{3,}", st):
            flush()
            continue
        if re.match(r"^\[[^\]]+\]:\s*https?://", st) and not _has_fact(st):   # istinad sətri
            flush()
            continue
        if DIRECTIVE_ONLY_RE.match(st):
            flush()
            continue
        st = DIRECTIVE_RE.sub(" ", st)
        if not st.strip():
            flush()
            continue
        m = re.match(r"^(?:[-*+•]|\d+[.)])\s+(.*)$", st)
        if m:
            flush()
            blocks.append(m.group(1))
            continue
        buf.append(st)
    flush()
    return blocks


def split_report_sentences(src_text):
    """src.md mətnindən bütün cümlələr (tokenlərlə birlikdə, sətir ardıcıllığında)."""
    out = []
    for block in body_blocks(src_text):
        out.extend(split_sentences(block))
    return out


def _finding_unit(f):
    u = str((f or {}).get("unit") or "").strip()
    return u


def render_sentence(sentence, by_id):
    """Tokenləri render olunmuş mətnlə əvəz edir ({{f:}} dəyər, {{fu:}} dəyər+vahid)."""
    def sub(m):
        if m.group(3):   # key_table və s. direktivlər cümlədə olmur
            return ""
        kind, arg = m.group(1), m.group(2).strip()
        if kind in ("n", "y"):
            return arg
        f = by_id.get(arg)
        if f is None:
            return m.group()   # bilinməyən id: token görünən qalır (check_src ayrıca rədd edəcək)
        v = str(f.get("value", ""))
        if kind == "fu":
            u = _finding_unit(f)
            return v + ("" if not u else ("%" if u == "%" else " " + u))
        return v
    rendered = ANY_TOKEN_RE.sub(sub, sentence)
    return re.sub(r"\s+", " ", rendered).strip()


def _resolve_snap_dir(snap_dir):
    """Arxiv qovluğu: açıq verilibsə o; yoxsa verify_report-un SNAP_DIR-i (verify()/fetch_text onu təyin edir)."""
    if snap_dir is not None:
        return Path(snap_dir)
    return _V.SNAP_DIR


def _load_snapshot(snap_dir, url, render_js):
    """URL-in arxiv snapshotını oxuyur (şəbəkəyə getmir; tapıntı renderdirsə render açarı əvvəl sınanır)."""
    if not snap_dir or not url:
        return None
    renders = (True, False) if render_js else (False, True)
    old = _V.SNAP_DIR
    try:
        _V.SNAP_DIR = Path(snap_dir)
        paths = [_V.snap_path(url, r) for r in renders]
    finally:
        _V.SNAP_DIR = old
    for p in paths:
        try:
            d = json.loads(gzip.decompress(p.read_bytes()))
        except Exception:
            continue
        if isinstance(d, dict) and isinstance(d.get("text"), str) and d.get("status", 200) == 200:
            return d
    return None


def _clean_parts(parts):
    return re.sub(r"\s+", " ", "".join(parts)).strip()


class _StructureParser(HTMLParser):
    """Snapshot xam HTML-dirsa: <title>, h1-h6 başlıqları və cədvəllər (sətir->xana mətnləri)."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title_parts = []
        self.in_title = False
        self.headings = []
        self._heading_parts = None
        self.tables = []          # hər cədvəl: sətirlər, hər sətir [(mətn, th-dir?)]
        self._tables = []         # açıq cədvəllər: {"rows", "row", "cell": [parts, th]}

    def _close_cell(self):
        if self._tables and self._tables[-1]["cell"] is not None:
            parts, th = self._tables[-1]["cell"]
            if self._tables[-1]["row"] is None:
                self._tables[-1]["row"] = []
            self._tables[-1]["row"].append((_clean_parts(parts), th))
            self._tables[-1]["cell"] = None

    def _close_row(self):
        self._close_cell()
        if self._tables and self._tables[-1]["row"] is not None:
            self._tables[-1]["rows"].append(self._tables[-1]["row"])
            self._tables[-1]["row"] = None

    def _close_heading(self):
        if self._heading_parts is not None:
            t = _clean_parts(self._heading_parts)
            if t:
                self.headings.append(t)
            self._heading_parts = None

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag == "title":
            self.in_title = True
        elif tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self._close_heading()
            self._heading_parts = []
        elif tag == "table":
            self._tables.append({"rows": [], "row": None, "cell": None})
        elif self._tables:
            if tag == "tr":
                self._close_row()
                self._tables[-1]["row"] = []
            elif tag in ("td", "th"):
                if self._tables[-1]["row"] is None:
                    self._tables[-1]["row"] = []
                self._close_cell()
                self._tables[-1]["cell"] = ([], tag == "th")
            elif tag == "br":
                for cap in (self._heading_parts, (self._tables[-1]["cell"] or [None])[0]):
                    if cap is not None:
                        cap.append(" ")

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag == "title":
            self.in_title = False
        elif tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self._close_heading()
        elif self._tables:
            if tag == "table":
                self._close_row()
                t = self._tables.pop()
                if t["rows"]:
                    self.tables.append(t["rows"])
            elif tag == "tr":
                self._close_row()
            elif tag in ("td", "th"):
                self._close_cell()

    def handle_data(self, data):
        if self.in_title:
            self.title_parts.append(data)
        if self._heading_parts is not None:
            self._heading_parts.append(data)
        if self._tables and self._tables[-1]["cell"] is not None:
            self._tables[-1]["cell"][0].append(data)

    def finish(self):
        self._close_heading()
        while self._tables:
            self._close_row()
            t = self._tables.pop()
            if t["rows"]:
                self.tables.insert(0, t["rows"])


def _page_structure(text, raw):
    """(title, başlıqlar, cədvəllər). HTML-dirsə xamdan; yoxsa mətn sətirlərindən (XLSX '## vərəq')."""
    if isinstance(raw, str) and re.search(r"(?i)<\s*(html|head|body|table|h[1-6]|title)\b", raw):
        p = _StructureParser()
        try:
            p.feed(raw)
            p.close()
        except Exception:
            pass
        p.finish()
        title = _clean_parts(p.title_parts) or None
        return title, p.headings, p.tables
    headings = []
    for ln in str(text).splitlines():
        s = ln.strip()
        if s.startswith("#"):
            h = s.lstrip("#").strip()
            if h:
                headings.append(h)
    return None, headings, []


def _space_version(t_cells):
    """CELL-i boşluğa çevirib boşluqları yığır; hər çıxış simvolu üçün mənbə indeksi qaytarır."""
    out, mp, pending = [], [], None
    for i, ch in enumerate(t_cells):
        if ch == _V.CELL or ch.isspace():
            if out and pending is None:
                pending = i
            continue
        if pending is not None:
            out.append(" ")
            mp.append(pending)
            pending = None
        out.append(ch)
        mp.append(i)
    return "".join(out), mp


def _glue_version(t_space):
    """_glue_letters-in xəritəli variantı: hərf-arası boşluqlar atılır, indekslər saxlanır (PDF mətnləri üçün)."""
    out, mp, i = [], [], 0
    while i < len(t_space):
        if t_space[i].isspace():
            j = i
            while j < len(t_space) and t_space[j].isspace():
                j += 1
            prev = out[-1] if out else ""
            nxt = t_space[j] if j < len(t_space) else ""
            if not (prev and nxt and prev.isalpha() and nxt.isalpha()):
                out.append(" ")
                mp.append(i)
            i = j
            continue
        out.append(t_space[i])
        mp.append(i)
        i += 1
    return "".join(out), mp


def _quote_span(quote, text):
    """Sitatın snapshot mətnindəki (start, end) aralığı; _cells koordinatlarında. Tapılmasa None."""
    if not quote or not text:
        return None
    t_cells = _V._cells(text)
    # 1) xana sərhədləri ilə: sitatdakı boşluq səhifədə CELL ola bilər (verify_report-un cellsep yolu)
    t_x = t_cells.replace(_V.CELL, "\x1f")
    q_x = re.sub(r" {2,}", " ", _V._quote_norm(quote).replace(_V.CELL, "\x1f")).strip("\x1f ")
    m = _V._bounded_in(q_x, t_x, cellsep=True, ret=True) if q_x else None
    if m:
        return m.start(), m.end(), t_cells
    # 2) CELL-lər boşluq kimi
    t_space, smap = _space_version(t_cells)
    q_space = re.sub(r" {2,}", " ", _V._quote_norm(quote).replace(_V.CELL, " ")).strip()
    m = _V._bounded_in(q_space, t_space, ret=True) if q_space else None
    if m:
        return smap[m.start()], smap[m.end() - 1] + 1, t_cells
    # 3) PDF: sözlərin içinə boşluq düşmüş ola bilər
    t_glue, gmap = _glue_version(t_space)
    m = _V._bounded_in(_V._glue_letters(q_space), t_glue, words=False, ret=True) if q_space else None
    if m:
        s_sp, e_sp = gmap[m.start()], gmap[m.end() - 1] + 1
        return smap[s_sp], smap[e_sp - 1] + 1, t_cells
    return None


def _display(s):
    return re.sub(r"\s+", " ", s.replace(_V.CELL, " | ")).strip()


def _nearest_heading(headings, t_cells, start):
    """Sitatdan əvvəlki ən yaxın başlıq: əvvəlcə başlıq blokuna bərabər seqment, sonra mətn keçişi."""
    if not headings:
        return None
    segs = t_cells.split(_V.CELL)
    idx = t_cells[:start].count(_V.CELL)
    by_norm = {}
    for h in headings:
        by_norm.setdefault(_V.norm_text(h), h)
    for seg in reversed(segs[:idx]):
        if seg in by_norm:
            return by_norm[seg]
    best, best_pos = None, -1
    for h in headings:
        hn = _V.norm_text(h)
        if not hn:
            continue
        pos = t_cells.rfind(hn, 0, start)
        if pos > best_pos:
            best, best_pos = h, pos
    return best


def _table_header_row(tables, quote, t_cells, start, end, text):
    """Sitat hansı cədvəl sətirindədirsə, həmin cədvəlin başlıq sətri ("xana | xana")."""
    q = _V.norm_text(str(quote or "").replace(_V.CELL, " "))
    if not q or not tables:
        return None
    matches = []
    for table in tables:
        hdr = next((i for i, r in enumerate(table) if any(th for _, th in r)), 0)
        for ri, row in enumerate(table):
            row_space = _V.norm_text(" ".join(c for c, _ in row))
            if row_space and _V._bounded_in(q, row_space, ret=True):
                matches.append((table, hdr, row))
    if not matches:
        return None
    chosen = matches[0]
    for cand in matches:   # bir neçə uyğunluq varsa sitatın həqiqi yerini əhatə edən sətri seç
        row_cells = _V.CELL.join(_V.norm_text(c) for c, _ in cand[2])
        pos = t_cells.find(row_cells)
        while pos >= 0:
            if pos <= start < pos + len(row_cells):
                chosen = cand
                break
            pos = t_cells.find(row_cells, pos + 1)
        else:
            continue
        break
    hdr_text = " | ".join(c for c, _ in chosen[0][chosen[1]]).strip(" |")
    return hdr_text or None


def _xlsx_header_row(text, quote):
    """HTML olmayan snapshotda (XLSX) sətirlər cədvəldir: sitatın sətirindən əvvəlki ilk sətir başlıqdır."""
    q = _V.norm_text(str(quote or "").replace(_V.CELL, " "))
    if not q or _V.CELL not in str(text):
        return None
    lines = str(text).splitlines()
    qi = next((i for i, ln in enumerate(lines)
               if _V._bounded_in(q, _V.norm_text(ln.replace(_V.CELL, " ")), ret=True)), None)
    if qi is None:
        return None
    start = 0
    for i in range(qi, -1, -1):
        if lines[i].strip().startswith("#"):
            start = i + 1
            break
    for i in range(start, qi + 1):
        cells = [c.strip() for c in lines[i].split(_V.CELL)]
        if len(cells) > 1 and any(cells):
            return " | ".join(cells).strip(" |") or None
    return None


def _page_context(finding, snap_dir, cache):
    """Tapıntının arxiv səhifəsindəki konteksti; snapshot/sitat yoxdursa None (şərt: judge ehtiyatlı olsun)."""
    url, quote = finding.get("source_url"), finding.get("quote")
    if not url or not quote:
        return None
    key = (str(url), finding.get("render") == "js")
    if key not in cache:
        snap = _load_snapshot(snap_dir, url, key[1])
        cache[key] = None if snap is None else (snap.get("text") or "", snap.get("raw") or "")
    prep = cache[key]
    if prep is None:
        return None
    text, raw = prep
    span = _quote_span(quote, text)
    if span is None:
        return None
    start, end, t_cells = span
    title, headings, tables = _page_structure(text, raw)
    is_html = isinstance(raw, str) and re.search(r"(?i)<\s*(html|head|body|table|h[1-6]|title)\b", raw)
    header = _table_header_row(tables, quote, t_cells, start, end, text)
    if header is None and not is_html:   # HTML-də cədvəl yoxdursa sətir-version fallback tətbiq olunmur
        header = _xlsx_header_row(text, quote)
    before = _display(t_cells[max(0, start - CONTEXT_CHARS):start])[-CONTEXT_CHARS:].strip(" |")
    after = _display(t_cells[end:end + CONTEXT_CHARS])[:CONTEXT_CHARS].strip(" |")
    return {"title": title,
            "heading": _nearest_heading(headings, t_cells, start),
            "table_header_row": header,
            "before": before, "after": after}


def extract_claims(src_text, findings, snap_dir=None):
    """{{f:id}}/{{fu:id}} olan hər cümlə -> claim siyahısı [{cid, sentence, findings, evidence}].

    snap_dir açıq verilməsə verify_report.SNAP_DIR işlənir (verify içindən çağırıldıqda o təyin olunub);
    heç biri yoxdursa bütün evidence-lərdə page_context_missing olur."""
    findings = findings if isinstance(findings, list) else []
    by_id = {str(f.get("id")): f for f in findings if isinstance(f, dict) and f.get("id") not in (None, "")}
    resolved_snap = _resolve_snap_dir(snap_dir)
    snap_cache = {}
    claims = []
    for sent in split_report_sentences(src_text):
        ids = []
        for fid in FINDING_TOKEN_RE.findall(sent):
            if str(fid) not in ids:
                ids.append(str(fid))
        if not ids:
            continue
        evidence = []
        for fid in ids:
            f = by_id.get(fid)
            ev = {"id": fid}
            for k in EVIDENCE_FIELDS:
                ev[k] = f.get(k) if isinstance(f, dict) else None
            try:
                ctx = _page_context(f, resolved_snap, snap_cache) if isinstance(f, dict) else None
            except Exception:
                ctx = None
            ev["page_context"] = ctx
            ev["page_context_missing"] = ctx is None
            evidence.append(ev)
        claims.append({"cid": "C%d" % (len(claims) + 1),
                       "sentence": render_sentence(sent, by_id),
                       "findings": ids, "evidence": evidence})
    return claims


def claims_document(src_text, findings, snap_dir=None):
    import verdicts
    claims = extract_claims(src_text, findings, snap_dir=snap_dir)
    return {"batch": verdicts.batch_of(claims), "claims": claims}


def main():
    if len(sys.argv) != 2 or not sys.argv[1].endswith(".src.md"):
        print("İstifadə: extract_claims.py reports/<ad>.src.md")
        return 2
    src = Path(sys.argv[1])
    stem = src.name[:-len(".src.md")]
    fp = src.with_name(stem + ".findings.json")
    try:
        findings = json.loads(fp.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        print("✘ findings.json oxunmadı: %s" % e)
        return 1
    if not isinstance(findings, list):
        print("✘ findings.json siyahı olmalıdır")
        return 1
    try:
        src_text = src.read_text(encoding="utf-8")
    except OSError as e:
        print("✘ src.md oxunmadı: %s" % e)
        return 1
    dst = src.with_name(stem + ".claims.json")
    doc = claims_document(src_text, findings, snap_dir=_V.snap_dir_for(src))
    dst.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    print("yazıldı: %s (%d iddia)" % (dst, len(doc["claims"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
