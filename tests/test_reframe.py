"""reframe.py: növə görə standart bucaqlar, şablon suallar, --out qorunması, dillər."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import reframe as R

S = str(ROOT / "scripts" / "reframe.py")
Q = "Bakıda qəhvə bazarı nə qədərdir?"


def run(args, cwd):
    return subprocess.run([sys.executable, S] + args, capture_output=True, text=True, cwd=cwd)


# 1) Məcburi növlər: >= 4 bucaq, >= 3 müxtəlif yanaşma, inverse/stakeholder var
for t in ("market", "company", "tech_recommendation", "policy"):
    sk = R.make_skeleton(Q, t, "az")
    assert len(sk["angles"]) >= 4, (t, sk["angles"])
    approaches = [a["approach"] for a in sk["angles"]]
    assert len(set(approaches)) >= 3, (t, approaches)
    assert "inverse" in approaches or "stakeholder" in approaches, (t, approaches)
    assert all(a in R.APPROACHES for a in approaches), (t, approaches)

# 2) Bütün növlərdə standart dəst qaydanı pozmur (4-6 bucaq, inverse/stakeholder daxil)
for t, approaches in R.DEFAULTS_BY_TYPE.items():
    assert 4 <= len(approaches) <= 6, (t, approaches)
    assert len(set(approaches)) == len(approaches), (t, approaches)
    assert "inverse" in approaches or "stakeholder" in approaches, (t, approaches)

# 3) Skelet forması: müqavilə sahələri, boş tapıntılar, not_found, boş raundlar
sk = R.make_skeleton(Q, "market", "az")
assert sk["question"] == Q
assert sk["rounds"] == []
assert sk["triangulation"] == {"converged": False, "explanation": ""}
assert [a["id"] for a in sk["angles"]] == ["A%d" % i for i in range(1, len(sk["angles"]) + 1)]
for a in sk["angles"]:
    assert a["findings"] == [], a
    assert a["status"] == "not_found", a
    assert a["note"] == "hələ araşdırılmayıb", a

# 4) Yenidən qurulmuş suallar orijinaldan və bir-birindən fərqlidir, orijinalı ehtiva edir
qs = [a["question"] for a in sk["angles"]]
assert all(q != Q for q in qs), qs
assert len(set(qs)) == len(qs), qs
assert all(Q in q for q in qs), qs

# 5) Şablonlar: hər yanaşma × hər dil, hamısı müxtəlif və orijinaldan fərqli
for lang in ("az", "en", "ru", "tr"):
    seen = set()
    for approach in R.APPROACHES:
        r = R.reframed_question(Q, approach, lang)
        assert r != Q and Q in r and r not in seen, (lang, approach, r)
        seen.add(r)
print("reframe defaults/templates: OK")

# 6) Axtarış nümunələri: hər bucaq üçün 3 (2 seçilmiş dildə + ingiliscə)
for lang in ("az", "en", "ru", "tr"):
    for approach in R.APPROACHES:
        pats = R.suggested_queries(Q, approach, lang)
        assert len(pats) == 3 and len(set(pats)) == 3, (lang, approach, pats)
        assert all(p.strip() for p in pats), (lang, approach, pats)
az_pats = R.suggested_queries(Q, "top_down", "az")
assert any(p.startswith("aggregate statistics share") for p in az_pats), az_pats
assert any("ümumi statistika" in p for p in az_pats), az_pats

with tempfile.TemporaryDirectory() as td:
    td = Path(td)
    out = td / "reports" / "x.angles.json"

    # 7) --out yazır, stdout-da hər bucaq üçün nümunələr var
    r = run([Q, "--type", "market", "--out", str(out)], td)
    assert r.returncode == 0, r.stderr
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["question"] == Q and len(data["angles"]) >= 4
    assert r.stdout.count("  - ") == 3 * len(data["angles"]), r.stdout
    assert "aggregate statistics share" in r.stdout, r.stdout

    # 8) Mövcud faylın üzərinə --force-suz yazmır (məzmun dəyişmir, kod != 0)
    before = out.read_text(encoding="utf-8")
    r = run(["tamamilə başqa sual", "--type", "company", "--out", str(out)], td)
    assert r.returncode != 0, r.stdout
    assert out.read_text(encoding="utf-8") == before
    assert "force" in r.stderr.lower(), r.stderr

    # 9) --force ilə üzərinə yazır
    r = run(["tamamilə başqa sual", "--type", "company", "--out", str(out), "--force"], td)
    assert r.returncode == 0, r.stderr
    assert json.loads(out.read_text(encoding="utf-8"))["question"] == "tamamilə başqa sual"

    # 10) az/en/ru (və tr) çıxışı: yenidən qurulmuş suallar həmin dildə şablonla başlayır
    marks = {"az": "cavab axtar:", "en": "Answer", "ru": "Ответь", "tr": "cevap ara"}
    for lang, mark in marks.items():
        p = run([Q, "--type", "policy", "--lang", lang], td)
        assert p.returncode == 0, (lang, p.stderr)
        got = json.loads(p.stdout)  # stdout təmiz JSON-dur, nümunələr stderr-dədir
        assert all(mark in a["question"] for a in got["angles"]), (lang, got["angles"])
        assert "axtarış nümunələri" in p.stderr and "[YENİDƏN YAZ]" in p.stderr, (lang, p.stderr[:200])

    # 11) Tanınmayan növ / boş sual rədd olunur
    assert run([Q, "--type", "markt"], td).returncode != 0
    assert run(["", "--type", "market"], td).returncode != 0
    assert run([Q, "--type", "market", "--lang", "de"], td).returncode != 0

    # 12) Vergüllü növ siyahısı (SKILL: qarışıq sual "type": ["market", "legal"]):
    # standart dəstlərin birliyi, ilk görünmə sırası ilə; inverse/stakeholder mütləqdir
    union = R.DEFAULTS_BY_TYPE["market"] + [a for a in R.DEFAULTS_BY_TYPE["legal"]
                                             if a not in R.DEFAULTS_BY_TYPE["market"]]
    sk2 = R.make_skeleton(Q, "market,legal", "az")
    got2 = [a["approach"] for a in sk2["angles"]]
    assert got2 == union, got2
    assert len(set(got2)) == len(got2) and ("inverse" in got2 or "stakeholder" in got2), got2
    assert [a["id"] for a in sk2["angles"]] == ["A%d" % i for i in range(1, len(got2) + 1)], got2
    assert R.make_skeleton(Q, ["legal", "market"], "az")["angles"][0]["approach"] == "definitional"
    assert [a["approach"] for a in R.make_skeleton(Q, "market, market", "az")["angles"]] == \
        R.DEFAULTS_BY_TYPE["market"]
    for bad_type in ("market,markt", "market,,legal", ",market", ""):
        try:
            R.make_skeleton(Q, bad_type, "az")
            raise AssertionError("qəbul olundu: %r" % bad_type)
        except ValueError:
            pass
    p = run([Q, "--type", "market,legal"], td)
    assert p.returncode == 0, p.stderr
    got_cli = json.loads(p.stdout)
    assert [a["approach"] for a in got_cli["angles"]] == union, got_cli
    assert run([Q, "--type", "market,markt"], td).returncode != 0
    assert run([Q, "--type", "market,,legal"], td).returncode != 0

print("reframe CLI: OK")
print("reframe tests: OK")
