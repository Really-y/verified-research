#!/usr/bin/env python3
"""Mənbə səhifəsinin mətnini yoxlama skriptinin gördüyü kimi çap edir (HTML, PDF, JSON).

Hərfi sitatı buradan köçür: verify_report.py sitatı eyni mətndə axtarır. WebFetch səhifəni
xülasə edir, ona görə ondan götürülən sitat çox vaxt yoxlamadan keçmir.

İstifadə: fetch_text.py URL [--grep söz] [--context 200]
Səhifə mətnini research-data/pages/ arxivinə yazır (yoxlama skripti oradan oxuyur). Çıxış kodu: 0 uğurlu, 1 səhifə açılmadı.
"""
import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import verify_report as V  # noqa: E402
from verify_report import looks_js_only  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("url")
    ap.add_argument("--grep", action="append", help="yalnız bu sözün ətrafını göstər (registrsiz); bir neçə dəfə vermək olar")
    ap.add_argument("--hits", type=int, default=8, help="hər söz üçün maksimum uyğunluq")
    ap.add_argument("--context", type=int, default=200)
    ap.add_argument("--max", type=int, default=20000, help="maksimum simvol")
    ap.add_argument("--live", action="store_true", help="arxivə baxmadan yenidən yüklə")
    a = ap.parse_args()
    V.SNAP_DIR, V.LIVE = V.snap_dir_for(Path.cwd()), a.live   # yoxlama skripti eyni arxivdən oxuyur
    status, text, note, raw = V.fetch_snap(a.url)
    if a.url in V.SNAP_USED:
        print("(arxivdən: %s; təzə yükləmək üçün --live)" % V.SNAP_USED[a.url])
    if status != 200 or note:
        print("AÇILMADI: %s %s" % (status, note))
        return 1
    text = re.sub(r"[ \t\r\f\v]+", " ", text)
    text = re.sub(r"\n\s*\n+", "\n", text).strip()
    if looks_js_only(raw, text):
        print("XƏBƏRDARLIQ: səhifə JavaScript ilə yüklənir; sitat yoxlanılmaya bilər. Statik səhifə, PDF və ya API axtar.")
    if a.grep:   # bir yükləmədə bir neçə söz (xərc: hər söz üçün ayrıca çağırış kontekstə səhifəni təkrar gətirirdi)
        for g in a.grep:
            hits = [m.start() for m in re.finditer(re.escape(g), text, re.I)]
            print("%d uyğunluq: %s%s" % (len(hits), g, "" if len(hits) <= a.hits else " (ilk %d göstərilir)" % a.hits))
            for h in hits[:a.hits]:
                print("…" + text[max(0, h - a.context):h + a.context].replace("\n", " ") + "…\n")
        return 0
    print(text[:a.max])
    if len(text) > a.max:
        print("\n[... %d simvoldan %d göstərildi; --grep işlət]" % (len(text), a.max))
    return 0


if __name__ == "__main__":
    sys.exit(main())
