"""evidence.py: fakt tapılan anda yoxlanır, heç nə silinmir, link itmir, xəbərdarlıqlar bloklamır."""
import contextlib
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
    assert "bazar7" in out.split("işlənməyən")[1], "istifadə olunmayan fakt göstərilmir"
    assert "4 faktdan 2-i" in md and "Səhv hesab" in (d / "evidence.md").read_text(encoding="utf-8")
    src.write_text("x [[yoxdur9]]", encoding="utf-8")
    assert run(E.cmd_render, src, "az")[0] == 1
    # ağır yoxlamanın hook-u bu qovluğa qarışmır
    assert not H.report_for(d / "report.md") and not H.research_workspace(t) and not H.find_targets({"tool_name": "Bash", "cwd": t, "tool_input": {"command": "x"}})
    assert E.V.snap_dir_for(Path(t)) == Path(t).resolve() / "research" / ".pages"
    os.chdir("/")
assert E.close("1,9", 1.887) and not E.close("2,1", 1.887) and E.close("145", 144.9) and E.close("4 522", 4522)
print("test_evidence: OK")
