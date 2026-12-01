#!/usr/bin/env python3
"""Korpusda axtarış: harvest.py-nin topladığı sənədlərdən ən uyğun keçidləri verir.

  python3 corpus_search.py search "mineral water export 2025" --section trade -k 30
  python3 corpus_search.py corroborate "172 163.5" --exclude geostat.ge     # eyni rəqəm başqa domendə
  python3 corpus_search.py stats

Hər keçid URL-i ilə birlikdə gəlir. Sitatı hesabata yazmazdan əvvəl fetch_text.py ilə canlı səhifədə yoxla:
korpus keşdir, yoxlama skripti isə canlı mənbəyə baxır.
"""
import argparse
import json
import re
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import verify_report as V  # noqa: E402

TIER_W = {1: 1.0, 2: 0.9, 3: 0.7, 4: 0.6, 5: 0.5, 6: 0.3, None: 0.55}


def fts_query(q):
    words = [w for w in re.findall(r"\w+", q.lower()) if len(w) > 1]
    return " OR ".join('"%s"' % w for w in words[:24])


def tier_of(domain, trusted):
    t = V.known_tier(domain, trusted)
    if t is None and V.OFFICIAL_RE.search(domain):
        t = 1
    return t


def search(db, query, section=None, k=30, per_doc=2, per_domain=6):
    trusted = V.load_trusted()
    fq = fts_query(query)
    if not fq:
        return []
    sql = ("select bm25(passages) as s, p.text, d.url, d.domain, d.title, d.kind, p.n from passages p "
           "join docs d on d.id = p.doc_id where passages match ? %s order by s limit ?")
    args = [fq]
    extra = ""
    if section:
        extra = "and d.url in (select url from cand where section = ?)"
        args.append(section)
    rows = db.execute(sql % extra, args + [k * 12]).fetchall()
    has_num = bool(V.raw_numbers(query))
    scored = []
    for s, text, url, domain, title, kind, n in rows:
        tier = tier_of(domain, trusted)
        score = -s * TIER_W.get(tier, 0.55) * (1.25 if V.raw_numbers(text) else 1.0 if not has_num else 0.8)
        scored.append((score, tier, url, domain, title, kind, n, text))
    scored.sort(key=lambda x: -x[0])
    out, per_d, per_u, sigs = [], {}, {}, set()
    for score, tier, url, domain, title, kind, n, text in scored:
        if per_u.get(url, 0) >= per_doc or per_d.get(domain, 0) >= per_domain:
            continue
        sig = re.sub(r"[\W_]+", "", V.norm_text(text))[100:260]   # eyni mətni təkrarlayan saytlar bir dəfə göstərilir
        if len(sig) > 80 and sig in sigs:
            continue
        sigs.add(sig)
        per_u[url] = per_u.get(url, 0) + 1
        per_d[domain] = per_d.get(domain, 0) + 1
        out.append({"score": round(score, 2), "tier": tier, "url": url, "domain": domain, "title": title,
                    "kind": kind, "passage": n, "text": text})
        if len(out) >= k:
            break
    return out


def corroborate(db, value, exclude=None, limit=20):
    """Eyni rəqəmin keçdiyi başqa domenlər. Köçürmə ola bilər: müstəqilliyi fact-checker yoxlayır."""
    digits = re.findall(r"\d+", V.to_ascii(value))
    if len("".join(digits)) < 4:
        raise SystemExit("dəyər çox qısadır (%s): ən azı 4 rəqəmli, fərqləndirici dəyər ver; qısa ədədlər təsadüfən uyğun gəlir" % value)
    fq = " AND ".join('"%s"' % d for d in digits)
    rows = db.execute("select p.text, d.url, d.domain from passages p join docs d on d.id = p.doc_id "
                      "where passages match ? limit 400", (fq,)).fetchall()
    ex = V.registrable(exclude.split(":")[0]) if exclude else None
    out, seen, ctxs = [], set(), []
    for text, url, domain in rows:
        reg = V.registrable(domain.split(":")[0])
        if reg == ex or reg in seen or not V.value_in(value, text):
            continue
        seen.add(reg)
        i = V.norm_text(text).find(digits[0])
        ctx = text[max(0, i - 200):i + 250]
        copy_of = next((o["domain"] for o, c in zip(out, ctxs) if V.copied_quote(c[120:330], ctx[120:330])), None)
        ctxs.append(ctx)
        out.append({"domain": domain, "url": url, "tier": tier_of(domain, V.load_trusted()), "context": ctx,
                    "same_wording_as": copy_of})   # eyni ifadə: çox güman eyni press-relizin surəti, müstəqil deyil
        if len(out) >= limit:
            break
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=["search", "corroborate", "stats"])
    ap.add_argument("text", nargs="?")
    ap.add_argument("--section")
    ap.add_argument("-k", type=int, default=30)
    ap.add_argument("--exclude", help="corroborate: əsas mənbənin domeni")
    ap.add_argument("--db", default="research-data/corpus.db")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if not Path(a.db).exists():
        sys.exit("korpus yoxdur: %s. Əvvəlcə harvest.py işlət" % a.db)
    db = sqlite3.connect(a.db)
    if a.cmd == "stats":
        import harvest
        print(json.dumps(harvest.stats(db), ensure_ascii=False, indent=1))
        return
    if not a.text:
        sys.exit("mətn lazımdır")
    res = search(db, a.text, a.section, a.k) if a.cmd == "search" else corroborate(db, a.text, a.exclude)
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=1))
        return
    print("%d nəticə" % len(res))
    for r in res:
        if a.cmd == "search":
            print("\n[%s] səviyyə %s | %s%s\n%s\n%s" % (r["score"], r["tier"] or "?", r["url"],
                  "  (API abstraktı: sitatı nəşr səhifəsində yoxla)" if r["kind"] == "api-abstract" else "", r["title"], r["text"]))
        else:
            print("\nsəviyyə %s | %s%s\n…%s…" % (r["tier"] or "?", r["url"],
                  "  (ifadə %s ilə eynidir: surət ola bilər)" % r["same_wording_as"] if r["same_wording_as"] else "", r["context"]))


if __name__ == "__main__":
    main()
