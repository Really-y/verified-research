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


def terms(q):
    q = str(q).replace("İ", "I").replace("\u0307", "").lower()
    return list(dict.fromkeys(w for w in re.findall(r"\w+", q) if len(w) > 1))[:24]


def fts_query(q):
    return " OR ".join('"%s"' % w for w in terms(q))


def doc_freq(db, words):
    """Hər sözün neçə keçiddə olduğu: nadir sözlər sorğunun mövzusunu müəyyən edir."""
    out = {}
    for w in words:
        try:
            out[w] = db.execute("select count(*) from passages where passages match ?", ('"%s"' % w,)).fetchone()[0]
        except sqlite3.OperationalError:
            out[w] = 0
    return out


def tier_of(domain, trusted):
    t = V.known_tier(domain, trusted)
    if t is None and V.is_official(domain):
        t = 1
    return t


def search(db, query, section=None, k=30, per_doc=2, per_domain=6):
    trusted = V.load_trusted()
    words = terms(query)
    if not words:
        return []
    total = db.execute("select count(*) from passages").fetchone()[0] or 1
    df = doc_freq(db, words)
    # çox yayılmış sözlər (keçidlərin 30%-dən çoxu) mövzunu müəyyən etmir; tapılmayanlar da çıxır
    content = sorted([w for w in words if 0 < df[w] <= 0.3 * total], key=lambda w: df[w])
    # ən nadir 2 söz MƏCBURİ (AND): "GCC tariff nuts" sorğusunda "nuts" olmayan tarif səhifələri öndə çıxmasın
    must = content[:2]
    fq = " AND ".join('"%s"' % w for w in must) if len(must) == 2 else fts_query(query)
    if must and len(must) == 2:
        n_must = db.execute("select count(*) from passages where passages match ?", (fq,)).fetchone()[0]
        if n_must < min(k, 5):   # çox azdırsa, bütün sözlər seçimli (bir nadir söz axtarışı ələ keçirməsin)
            fq = fts_query(" ".join(content or words))
    sql = ("select bm25(passages) as s, p.text, d.url, d.domain, d.title, d.kind, p.n from passages p "
           "join docs d on d.id = p.doc_id where passages match ? %s order by s limit ?")
    args = [fq]
    extra = ""
    if section:
        extra = "and d.url in (select url from cand where section = ?)"
        args.append(section)
    args[0] = fq
    rows = db.execute(sql % extra, args + [k * 12]).fetchall()
    scored = []
    want = set(content or words)
    for s, text, url, domain, title, kind, n in rows:
        tier = tier_of(domain, trusted)
        low = V.norm_text(text)
        hit = sum(1 for w in want if w in low) / max(len(want), 1)
        # mövzu (sorğu sözlərinin payı) əsasdır; mənbə səviyyəsi yalnız kiçik düzəlişdir
        score = -s * (0.4 + hit) * (0.85 + 0.15 * TIER_W.get(tier, 0.55)) * (1.1 if V.raw_numbers(text) else 1.0)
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


def variants(value):
    """Mənbədə başqa yazılış: yuvarlaqlaşdırılmış və vahidi dəyişdirilmiş (1399043.46 -> 1 399 043, 1 399, 1,4 mln)."""
    out = [str(value)]
    c = V.canon(str(value))
    if len(c) != 1:
        return out
    x = float(next(iter(c)))
    for scale in (1, 1e3, 1e6, 1e9):
        y = x / scale
        if y < 1:
            continue
        for nd in (0, 1, 2):
            r = round(y, nd)
            if nd and r == int(r):
                continue
            txt = ("%." + str(nd) + "f") % r
            sig = re.sub(r"\D", "", txt).lstrip("0")
            orig = re.sub(r"\D", "", next(iter(c))).lstrip("0")
            # ən azı 3 əhəmiyyətli rəqəm və ilk 2 rəqəm eyni ("99800" -> "100" variantı atılır)
            if (len(sig) >= 4 or ("." in txt and len(sig) >= 3)) and sig[:2] == orig[:2]:
                out.append(txt)
    # eyni dəqiq dəyərin başqa yazılışları: 1399043.46 = 1 399 043,46 = 1,399,043.46
    ip, _, fr = next(iter(c)).partition(".")
    grp = "{:,}".format(int(ip)) if ip.isdigit() else ip
    for sep, dec in ((" ", ","), (",", "."), (".", ",")):
        out.append(grp.replace(",", sep) + (dec + fr if fr else ""))
    return list(dict.fromkeys(out))


def corroborate(db, value, exclude=None, limit=20, context=None):
    """Eyni rəqəmin (və ya yuvarlaqlaşdırılmış/miqyası dəyişdirilmiş variantının) keçdiyi başqa domenlər.
    context: göstəricini təsvir edən sözlər; keçiddə ən azı biri olmalıdır (təsadüfi uyğunluğu süzür).
    Köçürmə ola bilər: müstəqilliyi fact-checker yoxlayır."""
    if len("".join(re.findall(r"\d+", V.to_ascii(value)))) < 4:
        raise SystemExit("dəyər çox qısadır (%s): ən azı 4 rəqəmli, fərqləndirici dəyər ver; qısa ədədlər təsadüfən uyğun gəlir" % value)
    ctx = [w for w in re.findall(r"\w+", (context or "").lower()) if len(w) > 2]
    if exclude and "://" in exclude:
        exclude = V.origin_host(exclude)
    ex = V.registrable(exclude.split(":")[0]) if exclude else None
    out, seen, ctxs = [], set(), []
    trusted = V.load_trusted()
    for var in variants(value):
        digits = re.findall(r"\d+", V.to_ascii(var))
        if not digits or len("".join(digits)) < 3 or (var != str(value) and not ctx):
            continue   # yuvarlaqlaşdırılmış variant yalnız kontekst sözləri ilə axtarılır
        fq = " AND ".join('"%s"' % d for d in digits)
        if ctx:
            fq += " AND (" + " OR ".join('"%s"' % w for w in ctx) + ")"
        try:
            rows = db.execute("select p.text, d.url, d.domain from passages p join docs d on d.id = p.doc_id "
                              "where passages match ? limit 400", (fq,)).fetchall()
        except sqlite3.OperationalError:
            continue
        for text, url, domain in rows:
            reg = V.registrable(V.origin_host(url).split(":")[0])   # arxiv surəti orijinal saytın özüdür
            if reg == ex or reg in seen or not V.value_in(var, text):
                continue
            if var != str(value):
                # yuvarlaqlaşdırılmış variant: rəqəmin yanında (±120 simvol) kontekstin ən azı 2 fərqli sözü olmalıdır
                low = V.norm_text(text)
                pat = r"[ .,\u00a0]?".join(re.escape(ch) for ch in re.sub(r"\D", "", var))   # 172.2 = 172,2 = 172 2
                pos = [m.start() for m in re.finditer(r"(?<!\d)" + pat + r"(?!\d)", V.to_ascii(low))]
                need = min(2, len(set(ctx)))
                if not any(len({w for w in ctx if w in low[max(0, q - 120):q + 120]}) >= need for q in pos):
                    continue
            seen.add(reg)
            i = V.norm_text(text).find(digits[0])
            cx = text[max(0, i - 200):i + 250]
            copy_of = next((o["domain"] for o, c in zip(out, ctxs) if V.copied_quote(c[120:330], cx[120:330])), None)
            ctxs.append(cx)
            out.append({"domain": domain, "url": url, "tier": tier_of(domain, trusted), "matched": var,
                        "rounded": var != str(value), "context": cx, "same_wording_as": copy_of})
            if len(out) >= limit:
                return out
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=["search", "corroborate", "stats"])
    ap.add_argument("text", nargs="?")
    ap.add_argument("--section")
    ap.add_argument("-k", type=int, default=30)
    ap.add_argument("--exclude", help="corroborate: əsas mənbənin domeni")
    ap.add_argument("--context", help="corroborate: göstəricinin sözləri, bir neçə dildə (məs. \"hazelnut fındıq фундук UAE\")")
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
    res = search(db, a.text, a.section, a.k) if a.cmd == "search" else corroborate(db, a.text, a.exclude, context=a.context)
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=1))
        return
    print("%d nəticə" % len(res))
    for r in res:
        if a.cmd == "search":
            print("\n[%s] səviyyə %s | %s%s\n%s\n%s" % (r["score"], r["tier"] or "?", r["url"],
                  "  (API abstraktı: sitatı nəşr səhifəsində yoxla)" if r["kind"] == "api-abstract" else "", r["title"], r["text"]))
        else:
            print("\nsəviyyə %s | %s%s%s\n…%s…" % (r["tier"] or "?", r["url"],
                  "  (yuvarlaqlaşdırılmış: %s)" % r["matched"] if r["rounded"] else "",
                  "  (ifadə %s ilə eynidir: surət ola bilər)" % r["same_wording_as"] if r["same_wording_as"] else "", r["context"]))


if __name__ == "__main__":
    main()
