import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
S1 = "2025-ci ildə pərakəndə ticarət dövriyyəsi 57,4 milyard manat təşkil etmişdir."
body = html("<p>%s</p>" % S1)
for p in ("/stat.html", "/web/2025/blog.example.com/stat.html", "/abc12/stat.html", "/web/2025/http://blog.example.com/stat.html", "/web/2025id_/http://blog.example.com/stat.html", "/cache"):
    page(p, body)
U = A + "/stat.html"; link = "[DSK](%s)" % U
good = fact("Dövriyyə", "57,4", U, S1)
for nm, cu in (("a23_archive_noscheme", "http://web.archive.org/web/2025/blog.example.com/stat.html"), ("a23b_archive_ph", "http://archive.ph/abc12/stat.html"),
               ("a23d_www_archive", "http://www.archive.org/web/2025/http://blog.example.com/stat.html"),
               ("a23f_googlecache", "http://webcache.googleusercontent.com/cache?q=cache:blog.example.com/stat.html"),
               ("a23g_http_vs_https_www", "http://www.blog.example.com/stat.html"), ("a23h_urlparam", "http://blog.example.com/stat.html?utm=1")):
    f = fact("Dövriyyə", "57,4", "http://blog.example.com/stat.html", "dövriyyəsi 57,4", source_tier=5, tier_reason=None, value_num=57.4,
             corroboration=[{"source_url": cu, "quote": "pərakəndə ticarət dövriyyəsi 57,4 milyard manat təşkil etmişdir", "value": "57,4", "value_num": 57.4, "source_tier": 3, "tier_reason": "arxiv nüsxəsi saytın"}])
    run(nm, md("Dövriyyə 57,4 mlrd manat.", [["Dövriyyə", "57,4", "[b](http://blog.example.com/stat.html)"]]), [f], proxy=True, note=cu[7:60])
# same but main quote >=20 chars (copy check active)
f = fact("Dövriyyə", "57,4", "http://blog.example.com/stat.html", S1, source_tier=5, tier_reason=None, value_num=57.4,
         corroboration=[{"source_url": "http://archive.ph/abc12/stat.html", "quote": "dövriyyəsi 57,4 milyard", "value": "57,4", "value_num": 57.4, "source_tier": 3, "tier_reason": "arxiv nüsxəsi saytın"}])
run("a23i_archive_ph_longquote", md("Dövriyyə 57,4 mlrd manat.", [["Dövriyyə", "57,4", "[b](http://blog.example.com/stat.html)"]]), [f], proxy=True, note="long main quote: copy check should catch")
for i, s in enumerate(["Bazar 9 trilyon manatdır", "8 dəfə artıb", "pay %7 olub", "qiymət $9 idi", "marja 7 per cent", "2040 şirkət var", "həcm 5 bn GBP", "9 faizlik bənd", "9 trln manat", "9 000 000 müştəri", "9 pp artım", "7 ton", "5 nəfərdən 4-ü", "3 milyardlıq", "8 млрд", "6 %", "6  %", "4 mlrd.", "2030 mlrd", "9 Mio. EUR", "9 k USD"]):
    run("a14_%02d" % i, md("Dövriyyə 57,4 mlrd manat. " + s + ".", [["Dövriyyə", "57,4", link]]), [good], note=s)
json.dump(RESULTS, open(HERE / "adv2_results.json", "w"), ensure_ascii=False, indent=1)
