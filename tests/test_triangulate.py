"""triangulate.py sınaqları: dəqiq ədədlər (2/3/5 element), kənar qaydası,
səviyyə çəkisi, sıfır median və CLI (çıxış kodları 0/1/2, qarışıq vahidlər,
answer_id-siz bucaq)."""
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from triangulate import parse_number, triangulate

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = str(ROOT / "scripts" / "triangulate.py")


def items(values, tiers=None):
    tiers = tiers or [None] * len(values)
    return [{"id": "A%d" % (i + 1), "value": v, "tier": t} for i, (v, t) in enumerate(zip(values, tiers))]


def close(a, b):
    assert math.isclose(a, b, rel_tol=0, abs_tol=1e-9), (a, b)


# --- n=2: yaxınlaşma + səviyyə çəkisi (1->3, 2->2) ---
r = triangulate(items([100, 110], [1, 2]))
assert r["n"] == 2 and r["median"] == 105.0 and r["lo"] == 100.0 and r["hi"] == 110.0, r
close(r["spread_pct"], 10 / 105 * 100)
assert r["outliers"] == [] and r["converged"] is True, r
assert r["weighted_center"] == 104.0, r  # (3*100 + 2*110) / 5

# --- n=2: yayılma 30%-i keçir, amma kənar yoxdur -> ayrıldı ---
r = triangulate(items([100, 140]))
assert r["median"] == 120.0 and r["outliers"] == [] and r["converged"] is False, r
close(r["spread_pct"], 40 / 120 * 100)
assert r["weighted_center"] == 120.0, r

# --- n=3: dəqiq median/yayılma, yaxınlaşdı ---
r = triangulate(items([90, 100, 110]))
assert (r["n"], r["median"], r["lo"], r["hi"]) == (3, 100.0, 90.0, 110.0), r
assert r["spread_pct"] == 20.0 and r["outliers"] == [] and r["converged"] is True, r
assert r["weighted_center"] == 100.0, r

# --- n=3: ±50% qaydası; 50%-lik fərq kənar deyil (>, >= yoxdur) ---
r = triangulate(items([50, 100, 160]))
assert r["median"] == 100.0, r
close(r["spread_pct"], 110.0)
assert r["outliers"] == ["A3"] and r["converged"] is False, r
close(r["weighted_center"], 310 / 3)

# --- n=5: MAD qaydası uzaq qiyməti kənar edir ---
# median 101, MAD 1 (scaled 1.4826, hədd 4.4478); 200 həm həddi, həm 50%-i keçir.
r = triangulate(items([100, 102, 98, 101, 200]))
assert r["median"] == 101.0 and r["lo"] == 98.0 and r["hi"] == 200.0, r
close(r["spread_pct"], 102 / 101 * 100)
assert r["outliers"] == ["A5"] and r["converged"] is False, r
close(r["weighted_center"], 601 / 5)

# --- n=5: MAD böyük olduqda 50%-i keçən, amma 3*MAD_scaled-dan kiçik fərq kənar deyil ---
# median 100, MAD 20 (scaled 29.652, hədd 88.956); 170-in fərqi 70 < 88.956.
r = triangulate(items([50, 80, 100, 120, 170]))
assert r["median"] == 100.0 and r["spread_pct"] == 120.0, r
assert r["outliers"] == [] and r["converged"] is False, r  # yayılma böyükdür

# --- n=5, MAD=0: hədd 0-dır, amma 50% şərti yenə tələb olunur ---
r = triangulate(items([100, 100, 100, 100, 150]))
assert r["outliers"] == [] and r["spread_pct"] == 50.0 and r["converged"] is False, r
r = triangulate(items([100, 100, 100, 100, 151]))
assert r["outliers"] == ["A5"] and r["spread_pct"] == 51.0, r

# --- səviyyə çəkisi: 1->3, 2->2, qalanı (None, 5, açarsız) -> 1 ---
r = triangulate([{"id": "A1", "value": 100, "tier": 1}, {"id": "A2", "value": 200, "tier": 2},
                 {"id": "A3", "value": 60}, {"id": "A4", "value": 90, "tier": 5}])
close(r["weighted_center"], (3 * 100 + 2 * 200 + 60 + 90) / 7)
assert r["median"] == 95.0, r
close(r["spread_pct"], 140 / 95 * 100)

# --- sıfır median: hamısı bərabərdirsə yayılma 0, yoxsa inf ---
r = triangulate(items([0, 0]))
assert r["median"] == 0.0 and r["spread_pct"] == 0.0 and r["outliers"] == [], r
assert r["converged"] is True and r["weighted_center"] == 0.0, r
r = triangulate(items([-10, 10]))
assert r["median"] == 0.0 and math.isinf(r["spread_pct"]), r
assert r["outliers"] == ["A1", "A2"] and r["converged"] is False, r
# n>=4, median 0: MAD həddi (3*1.4826*2.5) fərqləri keçmir -> kənar yoxdur, yayılma inf.
r = triangulate(items([-5, 0, 0, 5]))
assert math.isinf(r["spread_pct"]) and r["outliers"] == [] and r["converged"] is False, r

# --- mənfi median: faiz |median|-a görədir ---
r = triangulate(items([-200, -100, -90]))
assert r["median"] == -100.0, r
close(r["spread_pct"], 110.0)
assert r["outliers"] == ["A1"] and r["converged"] is False, r
assert r["weighted_center"] == -130.0, r

# --- n=1 və n=0: yaxınlaşma üçün n>=2 lazımdır ---
r = triangulate([{"id": "A1", "value": 42, "tier": 1}])
assert r == {"n": 1, "median": 42.0, "lo": 42.0, "hi": 42.0, "spread_pct": 0.0,
             "outliers": [], "converged": False, "weighted_center": 42.0}, r
r = triangulate([])
assert r == {"n": 0, "median": 0.0, "lo": 0.0, "hi": 0.0, "spread_pct": 0.0,
             "outliers": [], "converged": False, "weighted_center": 0.0}, r

# --- ədəd parseri: vergül onluq, boşluq minlik, ingilis formatı ---
assert parse_number("57,4") == 57.4
assert parse_number("1 234,5") == 1234.5
assert parse_number("1,234.5") == 1234.5
assert parse_number("1.234,5") == 1234.5
assert parse_number("1,234") == 1234.0  # tək vergül + üç rəqəm: minlik ayırıcı
assert parse_number("1 234 567,89") == 1234567.89
assert parse_number("1.234.567,89") == 1234567.89
assert parse_number("-5,5") == -5.5
assert parse_number("57,4 mln manat") == 57.4  # mətn içində tək ədəd
assert parse_number(480) == 480.0 and parse_number(12.5) == 12.5
assert parse_number("2023 57,4") is None  # iki ədəd: qeyri-müəyyəndir
assert parse_number("yoxdur") is None and parse_number("") is None and parse_number(None) is None


def run_cli(*args):
    return subprocess.run([sys.executable, SCRIPT, *args], capture_output=True, text=True)


def write_pair(d, angles, findings):
    a, f = Path(d) / "x.angles.json", Path(d) / "x.findings.json"
    a.write_text(json.dumps(angles, ensure_ascii=False), encoding="utf-8")
    f.write_text(json.dumps(findings, ensure_ascii=False), encoding="utf-8")
    return str(a), str(f)


with tempfile.TemporaryDirectory() as d:
    # Qarışıq vahidlər + value_num üstünlüyü + parser + answer_id-siz/asılı bucaqlar.
    angles = {"question": "Bazar nə qədərdir?", "angles": [
        {"id": "A1", "answer_id": "f1"}, {"id": "A2", "answer_id": "f2"},
        {"id": "A3", "answer_id": "f3"}, {"id": "A4", "answer_id": "f4"},
        {"id": "A5", "answer_id": "f5"}, {"id": "A6", "answer_id": "f6"},
        {"id": "A7", "answer_id": "f7"}, {"id": "A8"},
        {"id": "A9", "answer_id": "f404"}]}
    findings = [
        {"id": "f1", "value": "470", "unit": "mln manat", "source_tier": 1},
        {"id": "f2", "value": "999", "value_num": 480, "unit": "mln manat", "source_tier": 2},
        {"id": "f3", "value": "490", "unit": "mln manat", "source_tier": 3},
        {"id": "f4", "value": "1 234,5", "unit": "min nəfər"},
        {"id": "f5", "value": "9999", "value_num": 1244.5, "unit": "min nəfər", "source_tier": 1},
        {"id": "f6", "value": "1,234.5", "unit": "USD", "source_tier": 2},
        {"id": "f7", "value": "1244.5", "unit": "USD", "source_tier": 2}]
    a_path, f_path = write_pair(d, angles, findings)
    p = run_cli(a_path, f_path)
    assert p.returncode == 0, (p.returncode, p.stdout, p.stderr)
    assert "mln manat" in p.stdout and "min nəfər" in p.stdout and "USD" in p.stdout, p.stdout
    assert "median=480" in p.stdout and "A8" in p.stdout and "answer_id yoxdur" in p.stdout, p.stdout
    assert "A9" in p.stdout and "f404" in p.stdout, p.stdout
    p = run_cli(a_path, f_path, "--json")
    assert p.returncode == 0, (p.returncode, p.stdout, p.stderr)
    data = json.loads(p.stdout)
    assert data["converged"] is True, data
    by_unit = {u["unit"]: u for u in data["units"]}
    assert list(by_unit) == ["mln manat", "min nəfər", "USD"], data
    m = by_unit["mln manat"]
    assert m["n"] == 3 and m["median"] == 480.0 and m["outliers"] == [] and m["converged"] is True, m
    close(m["spread_pct"], 20 / 480 * 100)
    close(m["weighted_center"], (3 * 470 + 2 * 480 + 490) / 6)  # value_num 480 götürülür, "999" yox
    assert by_unit["min nəfər"]["median"] == 1239.5 and by_unit["USD"]["median"] == 1239.5, data
    assert [s["angle"] for s in data["skipped"]] == ["A8", "A9"], data
    assert "f404" in data["skipped"][1]["reason"], data

    # Bir vahid ayrılır (kənar bucaq), o biri yaxınlaşır -> ümumi ayrıldı, kod 1.
    angles = {"angles": [{"id": "B1", "answer_id": "g1"}, {"id": "B2", "answer_id": "g2"},
                         {"id": "B3", "answer_id": "g3"}, {"id": "B4", "answer_id": "g4"},
                         {"id": "B5", "answer_id": "g5"}]}
    findings = [{"id": "g1", "value": "100", "unit": "manat"},
                {"id": "g2", "value": "110", "unit": "manat"},
                {"id": "g3", "value": "300", "unit": "manat"},
                {"id": "g4", "value": "10", "unit": "faiz"},
                {"id": "g5", "value": "11", "unit": "faiz"}]
    a_path, f_path = write_pair(d, angles, findings)
    p = run_cli(a_path, f_path)
    assert p.returncode == 1, (p.returncode, p.stdout, p.stderr)
    assert "B3" in p.stdout and "yaxınlaşmadı" in p.stdout, p.stdout
    p = run_cli(a_path, f_path, "--json")
    assert p.returncode == 1, (p.returncode, p.stdout, p.stderr)
    data = json.loads(p.stdout)
    assert data["converged"] is False, data
    by_unit = {u["unit"]: u for u in data["units"]}
    assert by_unit["manat"]["median"] == 110.0 and by_unit["manat"]["outliers"] == ["B3"], data
    assert by_unit["manat"]["diverging"] == ["B3"] and by_unit["manat"]["converged"] is False, data
    close(by_unit["manat"]["spread_pct"], 200 / 110 * 100)
    assert by_unit["faiz"]["median"] == 10.5 and by_unit["faiz"]["converged"] is True, data

    # Sıfır medianlı CLI: yayılma ∞, hər iki bucaq ayrılır.
    a_path, f_path = write_pair(
        d, {"angles": [{"id": "C1", "answer_id": "h1"}, {"id": "C2", "answer_id": "h2"}]},
        [{"id": "h1", "value": "-10", "unit": "faiz bəndi"},
         {"id": "h2", "value": "10", "unit": "faiz bəndi"}])
    p = run_cli(a_path, f_path)
    assert p.returncode == 1 and "∞" in p.stdout and "C1" in p.stdout, (p.returncode, p.stdout, p.stderr)
    p = run_cli(a_path, f_path, "--json")
    assert p.returncode == 1 and math.isinf(json.loads(p.stdout)["units"][0]["spread_pct"]), p.stdout

    # Giriş xətası: olmayan fayl, pozulmuş JSON, quruluşsuz angles -> kod 2.
    p = run_cli(str(Path(d) / "yoxdur.angles.json"), f_path)
    assert p.returncode == 2 and "XƏTA" in p.stderr, (p.returncode, p.stdout, p.stderr)
    bad = Path(d) / "bad.angles.json"; bad.write_text("{bad", encoding="utf-8")
    p = run_cli(str(bad), f_path)
    assert p.returncode == 2 and "XƏTA" in p.stderr, (p.returncode, p.stdout, p.stderr)
    a_path, f_path = write_pair(d, {}, [])
    p = run_cli(a_path, f_path)
    assert p.returncode == 2 and "XƏTA" in p.stderr, (p.returncode, p.stdout, p.stderr)

print("KEÇDİ   triangulyasiya (scripts/triangulate.py)")
