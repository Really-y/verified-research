"""evidence.py: fakt tapılan anda yoxlanır, heç nə silinmir, link itmir, xəbərdarlıqlar bloklamır."""
import contextlib
import gzip
import io
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.dont_write_bytecode = True
import evidence as E  # noqa: E402
import hook_verify as H  # noqa: E402

PAGES = {
    "https://a.kz/top(1)": (200, "Рынок составил 667,7 млрд тенге. Зерде Фарма – доля 11,64%, 471 аптека. Всего 4 522 сетевые аптеки.", "", ""),
    "https://b.kz/x": (403, "", "", ""),
}
E.V.fetch_snap = lambda u, headers=None, render=False: PAGES[u]


def run(f, *a):
    b = io.StringIO()
    with contextlib.redirect_stdout(b):
        rc = f(*a)
    return rc, b.getvalue()


A, B = "https://a.kz/top(1)", "https://b.kz/x"
with tempfile.TemporaryDirectory() as t:
    os.chdir(t)
    d = Path("research/kz"); (d / "ev").mkdir(parents=True)
    p = d / "ev" / "bazar-1.json"
    p.write_text(json.dumps([
        {"claim": "Bazar 2025", "value": "667,7", "unit": "mlrd tenge", "period": "2025", "url": A, "quote": "составил 667,7 млрд тенге", "source": "Vi-ORTIS"},
        {"claim": "Zerde payı", "value": "11,64%", "url": A, "quote": "доля 11,64%"},
        {"claim": "Zerde aptek", "value": "471", "url": A, "quote": "Zerde has 471 pharmacies"},          # tərcümə olunmuş sitat
        {"claim": "Onlayn pay", "value": "12,2%", "url": B, "quote": "12,2%"},                              # bloklanan səhifə
        {"claim": "Zerde aptekinə dövriyyə", "kind": "calc", "value": "165", "unit": "mln tenge", "formula": "bazar1 * bazar2 / 100 / bazar3 * 1000"},
        {"claim": "Səhv hesab", "kind": "calc", "value": "200", "formula": "bazar1 * bazar2 / 100"},
        {"claim": "Şəbəkə aptekləri", "value": "4 522", "url": A, "quote": "Всего 4 522 сетевые аптеки"},
    ], ensure_ascii=False), encoding="utf-8")
    rc, out = run(E.cmd_verify, p)
    st = {r["id"]: r["status"] for r in E.load(p)}
    assert rc == 0 and st == {"bazar1": "ok", "bazar2": "ok", "bazar3": "quote_missing", "bazar4": "unreachable",
                              "bazar5": "calc_ok", "bazar6": "calc_bad", "bazar7": "ok"}, st
    assert "471 аптека" in out, "düzgün sitatın yeri göstərilmir"
    # yenidən işlədəndə id-lər sabit qalır, yeni sətir növbəti nömrəni alır, uğursuz fakt silinmir
    rows = E.load(p); rows[2]["quote"] = "471 аптека"; rows.insert(0, {"claim": "yeni", "value": "471", "url": A, "quote": "471 аптека"})
    p.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
    run(E.cmd_verify, p)
    rows = E.load(p)
    assert [r["id"] for r in rows] == ["bazar8"] + ["bazar%d" % i for i in range(1, 8)] and rows[3]["status"] == "ok"

    p2 = d / "ev" / "bazar-2.json"
    p2.write_text(json.dumps([{"claim": "ikinci fayl", "value": "471", "url": A, "quote": "471 аптека"}]), encoding="utf-8")
    run(E.cmd_verify, p2)
    assert E.load(p2)[0]["id"] == "bazar9", "eyni adlı ikinci fayl id-ləri təkrarlayır"
    p2.unlink()

    src = d / "report.src.md"
    src.write_text("# Başlıq 55\n\nBazar 667,7 mlrd tenge [[bazar1]]. Onlayn pay 12,2% [[bazar4]]. Artım 14,7% olub. Pay 13% [[bazar2]].\n\n"
                   "| Şəbəkə | Pay [[bazar2]] | Dövriyyə |\n|---|---|---|\n| Zerde | 11,64% | 165 mln [[bazar5]] |\n\n"
                   "Plan: 50 aptek [[own]]. 2025-ci ildə 3 addım.\n", encoding="utf-8")
    rc, out = run(E.cmd_render, src, "az")
    md = (d / "report.md").read_text(encoding="utf-8")
    assert rc == 0
    assert "667,7 mlrd tenge [[1]](https://a.kz/top%281%29)." in md and "12,2% [[2]](https://b.kz/x)°" in md, md
    assert "165 mln (hesab: [[1]](https://a.kz/top%281%29))" in md and "[[own]]" not in md and "1. [Vi-ORTIS](" in md, md
    assert "LİNKSİZ RƏQƏM" in out and "14,7" in out and "50 |" not in out and "55" not in out, out
    assert "UYĞUN GƏLMİR" in out and "13 |" in out and "11,64 |" not in out, out
    assert "bazar7" in out.split("HESABATA DÜŞMƏYƏN")[1], "istifadə olunmayan fakt göstərilmir"
    assert "4 faktdan 2-i" in md and "Səhv hesab" in (d / "evidence.md").read_text(encoding="utf-8")
    src.write_text("x [[yoxdur9]]", encoding="utf-8")
    assert run(E.cmd_render, src, "az")[0] == 1
    # ağır yoxlamanın hook-u bu qovluğa qarışmır
    assert not H.report_for(d / "report.md") and not H.research_workspace(t) and not H.find_targets({"tool_name": "Bash", "cwd": t, "tool_input": {"command": "x"}})
    assert E.V.snap_dir_for(Path(t)) == Path(t).resolve() / "research" / ".pages"

    # quru sınaqda tapılan yanlış təsdiqlər (miqyas, il, claim-də gizlənən rəqəm) və yanlış həyəcanlar
    PAGES["https://c.uz/"] = (200, "Ўзбекистонда 24,1 млн тонна цемент ишлаб чиқарилди. Экспорт 488,740 tons of cement in 2024. Склад 578,2.", "", "")
    C = "https://c.uz/"
    d = Path("research/uz"); (d / "ev").mkdir(parents=True); p = d / "ev" / "s.json"
    base = lambda **k: dict({"claim": "x", "url": C, "period": "", "unit": ""}, **k)
    p.write_text(json.dumps([
        base(value="24,1", unit="mlrd ton", quote="24,1 млн тонна цемент"),
        base(value="24,1", unit="mln ton", quote="24,1 млн тонна цемент", claim="İstehsal; dövlətin payı 65%"),
        base(value="488 740", unit="ton", period="2023", quote="488,740 tons of cement in 2024"),
        base(kind="calc", value="7,4", formula="s2 - 31.5"), base(kind="calc", value="12", formula="s6 + 12"),
        base(value="yeddi", quote="ишлаб чиқарилди"), base(value="12,2", url=B, quote="12,2"), base(kind="calc", value="24,4", formula="s7 * 2"),
        base(value="578,2", quote="578,2")], ensure_ascii=False), encoding="utf-8")
    _, out = run(E.cmd_verify, p)
    st = {r["id"]: r["status"] for r in E.load_all(d).values()}
    assert st == {"s1": "scale_mismatch", "s2": "ok", "s3": "ok", "s4": "calc_ok", "s5": "calc_bad", "s6": "ok", "s7": "unreachable", "s8": "calc_weak", "s9": "ok"}, st
    assert "s2 ⚠" in out and "65" in out and "s3 ⚠" in out and "sitatdakı il 2024" in out and "s9 ⚠" in out, out
    rows = E.load_all(d)
    a = lambda t: [len(x) for x in E.audit(t, rows)]
    assert a("İstehsal 24,1 mln ton [[s2]]. Yəni 24 100 min ton [[s2]].") == [0, 0]
    assert a("İstehsal 24,1 mlrd ton [[s2]].") == [0, 1] and a("Pay 65% [[s2]].") == [0, 1], "miqyas və ya claim-dəki rəqəm keçdi"
    assert a("2019-cu ildə 488 740 ton [[s3]].") == [0, 1] and a("2024-cü ildə 488,7 min ton [[s3]].") == [0, 0]
    assert a("Orada 12 min nəfər işləyir.") == [1, 0] and a("Orada 7 zavod var.") == [0, 0]
    assert a("Vəziyyət: 29 dekabr 2026, December 29, 2026, 29.12.2026, №1586.") == [0, 0] and a("Cərimə 2000 GEL-dir.") == [1, 0], "tarix və ya məbləğ səhv oxunur"
    assert a("ISO/IEC 18013-5, RFC 9110 və NIST SP 800-63B-4 işlənir.") == [0, 0], "standart nömrəsi rəqəm iddiası sayılır"
    assert a("Orada 14 mart küçəsində 350 ev var.") == [1, 0]
    run(E.cmd_context, d)
    ck = {c["id"]: c for c in json.loads((d / "check.json").read_text(encoding="utf-8"))}
    assert set(ck) == {"s2", "s3", "s6", "s9"} and "экспорт" in ck["s2"]["around"], ck
    (d / "doubt.json").write_text(json.dumps({"s3": "başqa ölkə", "s2": "başqa göstərici"}), encoding="utf-8")
    r2 = E.load(p); r2[1]["claim"] = "düzəldildi"; p.write_text(json.dumps(r2, ensure_ascii=False), encoding="utf-8")
    now = E.load_all(d)
    assert now["s3"]["status"] == "doubt" and now["s2"]["status"] == "ok", "şübhə işləmir və ya düzəldilmiş sətirdə qalır"
    assert E.V.snap_dir_for(Path(tempfile.mkdtemp())).parts[-2:] == ("research", ".pages"), "ilk axtarış research-data/ yaradır"
    (d / "report.src.md").write_text("Giriş.\nEksport 488,7 min ton [[s3, own]].\n", encoding="utf-8")
    run(E.cmd_wording, d)
    w = json.loads((d / "wording.json").read_text(encoding="utf-8"))
    assert len(w) == 1 and [f["id"] for f in w[0]["facts"]] == ["s3"] and "488,740" in w[0]["facts"][0]["quote"], w
    # plan və sintez qapısı: boş bənd, çatmayan növ, bir səhifəyə söykənən nəticə tutulur; tam olanda keçir
    J = lambda n, v: (d / n).write_text(json.dumps(v), encoding="utf-8")
    assert run(E.cmd_gate, d)[0] == 1
    J("plan.json", [{"item": "boş", "kind": "figure"}, {"item": "r", "kind": "rival", "facts": ["s2"]}, {"item": "yox", "kind": "cause", "facts": ["zz9"]}])
    rc, out = run(E.cmd_gate, d)
    assert rc == 1 and "boş | təsdiqlənmiş" in out and "rival üçün result" in out and "rival sınanmayıb" in out and "zz9" in out and "risk bəndi 0" in out and "yenilənməyib" in out and "sintez.json yoxdur" in out, out
    J("plan.json", [{"item": "a", "kind": "cause", "searched": ["x", "y"]}] * 2 + [{"item": "b", "kind": "risk", "skip": "aid deyil"}] + [{"item": "q", "kind": "figure", "facts": ["s2"], "by": "skeptic"}] * 2 + [{"item": "y", "kind": "figure", "facts": ["s2"], "by": "after_findings"}] + [{"item": "c", "kind": "rival", "facts": ["s2"], "result": "rejected", "killer": "k", "searched": ["q"]}] * 2 + [{"item": "yol", "kind": "route", "facts": ["s2"], "agents": []}] * 4)
    S = dict(conclusion="n", facts=["s2", "s6"], cause="c", conflict="k", verdict="h", changes_if="i")
    J("sintez.json", [S] * 3)
    rc, out = run(E.cmd_gate, d)
    assert rc == 1 and "bir səhifədəndir" in out and out.count("yol sınanmayıb") == 4 and out.count("PLAN") == 4, out
    pr = json.loads((d / "plan.json").read_text(encoding="utf-8")); J("plan.json", [x for x in pr if x["kind"] != "route"]); assert "route bəndi 0" in run(E.cmd_gate, d)[1]
    J("plan.json", [dict(x, result="weak") if x["kind"] == "route" else x for x in pr])
    e2 = [dict(x, voice="official") for x in json.loads(p.read_text(encoding="utf-8"))] + [base(claim="başqa səhifə", value="471", url=A, quote="471 аптека", voice="independent")]
    p.write_text(json.dumps(e2, ensure_ascii=False), encoding="utf-8"); run(E.cmd_verify, p)
    new = [r["id"] for r in E.load(p) if r["claim"] == "başqa səhifə"][0]
    J("sintez.json", [dict(S, facts=["s2", new])] * 3)
    J("challenge.json", [])
    assert run(E.cmd_gate, d)[0] == 0, run(E.cmd_gate, d)[1]
    pl = json.loads((d / "plan.json").read_text(encoding="utf-8")); K = lambda f: J("plan.json", [dict(x, result="kept", facts=f) if x["kind"] == "rival" else x for x in pl])
    K(["s2"]); assert "müsbət sübutu lazımdır" in run(E.cmd_gate, d)[1], "bir mənbə ilə kept keçir"
    K(["s2", new]); assert run(E.cmd_gate, d)[0] == 0, run(E.cmd_gate, d)[1]
    PAGES[A] = (200, PAGES[A][1] + " Keep it cold. Do not use extension cords, battery packs, or surge protectors. Battery life is long.", "", "")
    _, out = run(E.cmd_against, d, ["battery"])
    assert "Do not use extension cords" in out and "Battery life" not in out and "cəmi 1 cümlə" in out, out
    os.chdir("/")
assert E.close("1,9", 1.887) and not E.close("2,1", 1.887) and E.close("145", 144.9) and E.close("4 522", 4522)
# cədvəl: HTML-də colspan/rowspan və boş xana sütunu sürüşdürmür; PDF-də sütun yeri saxlanır
import table_view as T  # noqa: E402
HT = """<table><caption>CFI 2024</caption><tr><th rowspan=2>Description</th><th colspan=2>Current year</th><th>Since 2018</th></tr>
<tr><th>Direct investment</th><th>On behalf of clients</th><th>Direct investment</th></tr>
<tr><td>Farms mapped</td><td>9,561</td><td>121,280</td><td></td></tr><tr><td>Hectares</td><td></td><td>336,531</td><td>5</td></tr></table>"""
v = T.html_view(HT, "121 280".replace(" ", ","))
assert "Current year / On behalf of clients = 121,280" in v and "Since 2018 / Direct investment = (boş)" in v and "[CFI 2024]" in v, v
assert "Current year / Direct investment = (boş)" in T.html_view(HT, "336,531") and T.html_view(HT, "777") == ""
try:
    from reportlab.pdfgen import canvas
    b = io.BytesIO(); c = canvas.Canvas(b)
    for x, y, s in ((50, 700, "Country A"), (50, 660, "Item"), (200, 660, "Direct"), (300, 660, "Clients"), (400, 660, "Total"), (50, 640, "Farms"), (300, 640, "121,280")):
        c.drawString(x, y, s)
    c.save(); lines = T.pdf_view(b.getvalue(), "121,280").splitlines()
    h, r = next(x for x in lines if "Clients" in x), next(x for x in lines if "121,280" in x)
    assert "Country A" in "".join(lines) and abs(h.index("Clients") - r.index("121,280")) <= 3 and h.index("Direct") < r.index("121,280") - 5, lines
except ImportError:
    print("(reportlab yoxdur: PDF cədvəl sınağı buraxıldı)")
row = lambda q, **k: dict(quote=q, value="121,280", claim="x", **k)
assert E.in_table(row("# of farms mapped: Total Active 16,267 9,561 121,280")) and any("--table" in x for x in E.warnings(row("Total Active 16,267 9,561 121,280")))
assert not any("--table" in x for x in E.warnings(row("Total Active 16,267 9,561 121,280", column="On behalf of clients")))
with tempfile.TemporaryDirectory() as t2:   # cədvəl şübhəsi yalnız ifadə dəyişəndə bağlanmır, sütun yazılanda bağlanır
    d2 = Path(t2) / "x"; (d2 / "ev").mkdir(parents=True)
    f = dict(row("Total Active 16,267 9,561 121,280"), id="t1", status="ok", url="u")
    put = lambda **k: (d2 / "ev" / "t.json").write_text(json.dumps([dict(f, **k)]), encoding="utf-8")
    (d2 / "check.json").write_text(json.dumps([{"id": "t1", "sig": E.sig(f)}]), encoding="utf-8"); (d2 / "doubt.json").write_text('{"t1": "sütun"}', encoding="utf-8")
    st = lambda: E.load_all(d2)["t1"]["status"]
    put(); assert st() == "doubt"
    put(claim="başqa ifadə"); assert st() == "doubt"
    put(claim="başqa ifadə", column="On behalf of clients"); assert st() == "ok"
assert not E.in_table(row("ratified on August 18, 1920, the 19th amendment granted women the right to vote")) and not E.in_table(row('"date":"22-12-2026","nav":"20.33190"'))
long = "söz " * 130
S = "## A\n" + long + "[[a1]] [[a2]] [[a3]]\n## B\n" + long + "[[b1]] [[b2]] [[b3]]\n## C\nqısa [[b1]] [[b2]] [[b3]]\n"
assert [h for h, _ in E.idle_sections(S, [{"facts": ["a2"]}])] == ["B"]
for u, w in (("https://en.wikipedia.org/wiki/X", 1), ("https://forums.developer.nvidia.com/t/1", 1), ("https://x.com.az/blog/a", 1), ("https://stat.gov.kz/a", 0), ("https://notreddit.com/a", 0), ("https://bloggers-law.org/a", 0)):
    assert bool(E.WEAK_RE.search(u)) == bool(w), u
vr = {i: dict(id=i, url="https://%s.com/x" % i, voice=v) for i, v in (("c1", "self"), ("c2", "repeat"), ("i1", "independent"), ("n1", None))}
vg = lambda f, **k: E.voice_gaps([dict(conclusion="n", facts=f, **k)], vr)
assert "öz sözünə" in vg(["c1", "c2"])[0] and not vg(["c1", "c2"], self_reported="şirkət") and not vg(["c1", "i1"]) and "n1" in vg(["c1", "n1"])[0]
bv = E.bare_verdicts("## Beans, not capacity, are the real bottleneck\nOutput fell 5% [[a1]]. Price is therefore the main driver of contracts. Short one.\n| a | b c d e f g |\n## Boş bölmə\nBurada heç bir istinad yoxdur, ona görə keçilir.\n")
assert [x for x, _ in bv] == ["Beans, not capacity, are the real bottleneck", "Price is therefore the main driver of contracts."] and bv[0][1] == ["a1"], bv
with tempfile.TemporaryDirectory() as t4:   # yanlış "tapılmadı" və itən xəbərdarlıq: cavab sitat gətirilməyən saxlanmış səhifədədir
    d4 = Path(t4) / "research" / "x"; (d4 / "ev").mkdir(parents=True); (d4.parent / ".pages").mkdir()
    for n, u, x in (("a", "https://n.ch/1", "Child labour story about cocoa farms. ECOM is Lindt official supplier of Ghanaian cocoa beans. Other text follows here."),
                    ("b", "https://l.gov/2", "Drugx tablets label. Drugx is contraindicated in: acute hepatitis; severe kidney failure. Patients should be warned of the risk of hepatic injury. Do not stop abruptly, reduce gradually."),
                    ("c", "https://o.com/3", "Another medicine carries a risk of hepatic injury in some patients.")):
        (d4.parent / ".pages" / (n + ".json.gz")).write_bytes(gzip.compress(json.dumps(dict(url=u, text=x)).encode()))
    w4 = lambda n, v: (d4 / n).write_text(v if isinstance(v, str) else json.dumps(v), encoding="utf-8")
    w4("report.src.md", "## Lindt\nNo supplier names found for this brand. Riski yoxdur və qiymət sabitdir.\n| Lindt | Təchizatçı tapılmadı |\n")
    _, out = run(E.cmd_absent, d4); assert "cümləsi: 2" in out and "Riski" not in out, out
    w4("absent.json", [dict(text="supplier names found", all=["lindt"], any=["supplier"]), dict(text="Təchizatçı tapılmadı", all=["lindt"], any=["supplier"], verdict="changed")])
    _, out = run(E.cmd_absent, d4); assert "cümləsi: 1" in out and "ECOM is Lindt" in (d4 / "absent.md").read_text(encoding="utf-8"), out
    w4("plan.json", [dict(item="r", kind="route", agents=["drugx|dgx"])]); run(E.cmd_risks, d4); m4 = (d4 / "risks.md").read_text(encoding="utf-8")
    assert "severe kidney failure" in m4 and "warned of the risk of hepatic injury" in m4 and "abruptly" in m4 and "o.com" not in m4 and "etiketi" in m4, m4
print("test_evidence: OK")
