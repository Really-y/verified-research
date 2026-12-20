"""brainstorm.py: texnikalar, sualla doldurulmuş sorğular, boş skelet, --out qorunması, dillər."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import brainstorm as B

S = str(ROOT / "scripts" / "brainstorm.py")
Q = "Bakıda qəhvə bazarı nə qədərdir?"

EXPECTED_TECHNIQUES = {"5w1h", "five_whys", "premortem", "inversion", "first_principles",
                       "analogy", "stakeholder_map", "assumption_check"}
EXPECTED_KINDS = {"subquestion", "hypothesis", "angle", "risk", "data_source",
                  "stakeholder", "counter", "assumption"}


def run(args, cwd):
    return subprocess.run([sys.executable, S] + args, capture_output=True, text=True, cwd=cwd)


# 1) Texnika və növ siyahıları müqavilədəki kimidir
assert set(B.TECHNIQUES) == EXPECTED_TECHNIQUES, B.TECHNIQUES
assert set(B.KINDS) == EXPECTED_KINDS, B.KINDS

# 2) Hər texnika × hər dil: 2-4 konkret sorğu, doldurulmuş, təkrarı yox
for lang in ("az", "en", "ru"):
    for technique in B.TECHNIQUES:
        ps = B.prompts_for(technique, Q, lang)
        assert 2 <= len(ps) <= 4, (lang, technique, ps)
        assert len(set(ps)) == len(ps), (lang, technique, ps)
        assert all(p.strip() and "{q}" not in p for p in ps), (lang, technique, ps)

# 3) Sorğu vərəqi: bütün texnikalar başlıq kimi var, sual doldurulub
for lang in ("az", "en", "ru"):
    q = Q if lang == "az" else ("How big is the Baku coffee market?" if lang == "en"
                                else "Каков объём рынка кофе в Баку?")
    sheet = B.prompt_sheet(q, "market", lang)
    for technique in B.TECHNIQUES:
        assert "[%s]" % technique in sheet, (lang, technique, sheet[:400])
    assert q in sheet, (lang, sheet[:400])
    assert "60%" in sheet, (lang, sheet[:800])   # vərəq seçim həddini (<=60% selected) deyir
    # vərəqdə hər texnika üçün 2-4 sətir sorğu var
    for technique in B.TECHNIQUES:
        block = sheet.split("[%s]" % technique, 1)[1].split("##", 1)[0]
        n = sum(1 for ln in block.splitlines() if ln.startswith("- "))
        assert 2 <= n <= 4, (lang, technique, n, block)

# 4) Nümunə sorğular azca mətnində var (five_whys, premortem, first_principles)
az_sheet = B.prompt_sheet(Q, "market", "az")
assert "Niyə (Bakıda qəhvə bazarı nə qədərdir?) belədir?" in az_sheet, az_sheet
assert "Tutaq ki, bu araşdırmanın nəticəsi 1 il sonra səhv çıxdı" in az_sheet, az_sheet
assert "Bu rəqəm hansı əsas komponentlərin hasilidir?" in az_sheet, az_sheet
# vərəq keyfiyyət qaydalarını deyir: >=5 hərfli söz, fərqli ideyalar, why >=4 söz, selected <=60%
assert "ən azı 5 hərfli söz" in az_sheet, az_sheet[:800]
assert "ən azı 4 söz" in az_sheet, az_sheet[:800]
assert "60%" in az_sheet, az_sheet[:800]
assert "60%" in B.prompt_sheet("How big is it?", "market", "en")
assert "60%" in B.prompt_sheet("Каков объём?", "market", "ru")
print("brainstorm techniques/prompts: OK")

# 5) Skelet boşdur: ideya yoxdur, yalnız question + ideas
sk = B.make_skeleton(Q, "market", "az")
assert sk == {"question": Q, "ideas": []}, sk
print("brainstorm skeleton: OK")

with tempfile.TemporaryDirectory() as td:
    td = Path(td)
    out = td / "reports" / "x.brainstorm.json"

    # 6) --out-suz: sorğu vərəqi stdout-a çap olunur
    r = run([Q, "--type", "market"], td)
    assert r.returncode == 0, r.stderr
    assert "[five_whys]" in r.stdout and Q in r.stdout, r.stdout[:400]

    # 7) --out yazır, stdout-da sorğu vərəqi qalır
    r = run([Q, "--type", "market", "--out", str(out)], td)
    assert r.returncode == 0, r.stderr
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data == {"question": Q, "ideas": []}, data
    assert "[premortem]" in r.stdout, r.stdout[:400]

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

    # 10) en/ru çıxışı həmin dildədir
    for lang in ("en", "ru"):
        p = run([Q, "--type", "policy", "--lang", lang], td)
        assert p.returncode == 0, (lang, p.stderr)
        assert "[five_whys]" in p.stdout and "##" in p.stdout, (lang, p.stdout[:200])

    # 11) Tanınmayan növ / dil / boş sual rədd olunur
    assert run([Q, "--type", "markt"], td).returncode != 0
    assert run(["", "--type", "market"], td).returncode != 0
    assert run([Q, "--type", "market", "--lang", "de"], td).returncode != 0
    assert run([Q], td).returncode != 0

print("brainstorm CLI: OK")
print("brainstorm tests: OK")
