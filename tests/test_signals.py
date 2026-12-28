"""Bloklamayan siqnallar (scripts/signals.py): itmiş faktlar, "ən ..." iddiaları, yekun sətri.
Hər siqnal üçün xəbərdarlıq verməli olan hal və susmalı olan hallar; nəticə (keçdi / keçmədi) dəyişməməlidir."""
import io
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
os.environ.pop("VERIFY_LEGACY_MD", None)
os.environ["VERIFIED_RESEARCH_KB"] = "off"
import hook_verify as H  # noqa: E402
import signals as S  # noqa: E402
import verify_report as V  # noqa: E402


def f(i, ind, val, unit="", period="2025", **kw):
    return dict({"id": i, "indicator": ind, "value": val, "unit": unit, "period": period, "type": "fact"}, **kw)


# --- 1. itmiş faktlar
def render(rep, src, findings, name="r"):
    (rep / (name + ".src.md")).write_text(src, encoding="utf-8")
    (rep / (name + ".findings.json")).write_text(json.dumps(findings, ensure_ascii=False), encoding="utf-8")
    p = subprocess.run([sys.executable, str(ROOT / "scripts" / "render_report.py"), str(rep / (name + ".src.md"))],
                       capture_output=True, text=True)
    return p.returncode


A = f("a", "Bazar həcmi", "57,4", "mlrd manat", key=True)
B = f("b", "Müflis olan şirkətlər", "312", "şirkət")
C = f("c", "İdxal payı", "41", "%")
FULL = "# R\n\n## Əsas rəqəmlər\n{{key_table}}\n\nMüflis: {{f:b}}. İdxal {{fu:c}}.\n"
with tempfile.TemporaryDirectory() as td:
    rep = Path(td) / "reports"
    rep.mkdir()
    lost = lambda src, fs, cov=None, name="r": S.lost_facts(rep / name, src, fs, cov)
    assert render(rep, FULL, [A, B, C]) == 0
    assert set(S.read_history(rep / "r")) == {"a", "b", "c"}
    assert lost(FULL, [A, B, C]) == []
    h0 = H.report_state_hash(rep / "r.md")
    no_b = FULL.replace("Müflis: {{f:b}}. ", "")
    # xəbərdarlıq: mətndən çıxarılıb / tapıntı da silinib (adı və dəyəri tarixçədən) / cədvəldən düşüb / şərhdə gizlədilib
    for src, fs, want in ((no_b, [A, B, C], "istinad edilmir"), (no_b, [A, C], "silinib"),
                          (FULL.replace("{{f:b}}", "<!-- {{f:b}} -->"), [A, B, C], "istinad edilmir")):
        got = lost(src, fs)
        assert len(got) == 1 and "Müflis olan şirkətlər (b) = 312" in got[0][0] and want in got[0][0] and got[0][1] == "", got
    assert "57,4" in lost(FULL, [dict(A, key=False), B, C])[0][0]
    # səbəb coverage.json-da: göstərilir; boş və ya bir sözlük səbəb sayılmır
    assert lost(no_b, [A, C], {"dropped": {"b": "Mənbə rəqəmi geri götürüb, yenisi yoxdur"}})[0][1].startswith("Mənbə")
    assert lost(no_b, [A, C], {"dropped": {"b": "yox"}})[0][1] == "" and lost(no_b, [A, C], {"dropped": []})[0][1] == ""
    # susur: supersedes (köhnə tapıntı silinsə də), yalnız id dəyişib, {{caveats}} ilə göstərilir
    new = f("b2", "Müflis olan şirkətlər", "298", "şirkət", supersedes="b")
    assert lost(FULL.replace("{{f:b}}", "{{f:b2}}"), [A, new, C]) == []
    assert lost(FULL.replace("{{f:b}}", "{{f:x}}"), [A, dict(B, id="x"), C]) == []
    assert lost(FULL.replace("{{key_table}}", "{{caveats}}"), [A, B, C]) == []
    assert lost(FULL.replace("{{f:b}}", "{{f:x}}"), [A, dict(B, id="x", period="2025-ci il"), C]) == []
    assert len(lost(FULL.replace("{{f:b}}", "{{f:x}}"), [A, dict(B, id="x", period="2025-01"), C])) == 1   # başqa dövr, başqa fakt
    # supersedes zənciri: b silinib, c onu əvəz edir; a da itmiş sayılmır. Zəncirin sonu itəndə yalnız o deyilir
    ch = [f("a", "Say", "1 234"), f("b", "Say", "1 300", supersedes="a"), f("c", "Say", "1 400", supersedes="b")]
    for c in ch[:2]:
        S.record_history(rep / "zəncir", "{{f:%s}}" % c["id"], [c])
    assert lost("{{f:c}}", ch[2:], name="zəncir") == []
    assert [t.split(" = ")[0] for t, _ in lost("", [], name="zəncir")] == ["Say (b)"]
    S.record_history(rep / "yazı", "{{f:a}}", ch[:1])
    assert lost("{{f:x}}", [f("x", "Say", "1,234")], name="yazı") == []
    # {{caveats}}-dən ikinci mənbə tapıldığına görə çıxan rəqəm itmiş deyil
    S.record_history(rep / "qeyd", "{{caveats}}", [A])
    assert lost("{{caveats}}", [dict(A, corroboration=[{"source_url": "https://b.az/x", "value": "57,4"}])], name="qeyd") == []
    # uğursuz render tarixçəyə yazmır; sonrakı uğurlu render köhnəni unutmur
    assert render(rep, FULL + "{{f:yoxdur}}\n", [A, B, C]) == 1 and "yoxdur" not in S.read_history(rep / "r")
    assert render(rep, no_b, [A, C]) == 0 and len(lost(no_b, [A, C])) == 1
    # köçürülmüş hesabatın tarixçəsi yoxdur: yanlış xəbərdarlıq da yoxdur; pozuq tarixçə çökdürmür
    assert lost(no_b, [A, C], name="kopya") == []
    S.history_path(rep / "pozuq").write_text("{", encoding="utf-8")
    assert lost(no_b, [A, C], name="pozuq") == []
    # hook: tarixçə faylı hash-ı dəyişmir, yan fayl sayılmır, yoxlanacaq hesabat kimi tapılmır
    assert render(rep, FULL, [A, B, C]) == 0
    assert H.report_state_hash(rep / "r.md") == h0
    hp = S.history_path(rep / "r")
    h1, r1 = H.report_state_hash(rep / "r.md"), V.report_hash(rep / "r.md")
    hp.write_text(json.dumps({"cited": {"z": {"indicator": "Z", "value": "1"}}}), encoding="utf-8")
    assert (H.report_state_hash(rep / "r.md"), V.report_hash(rep / "r.md")) == (h1, r1)
    assert H.report_for(hp) is None and not any(hp.name.endswith(s) for s in V.SIDECARS)
print("itmiş faktlar: OK")

# --- 2. üstünlük dərəcəsi
cve = lambda i, code, val, period="2025", **kw: f(i, "MySQL %s CVSS balı" % code, val, "", period, **kw)
CVES = [cve("x", "CVE-2025-21542", "8.8", "2025-01"), cve("y", "CVE-2025-6965", "9.1", "2025-07")]
P = f("p", "Latte qiyməti", "7", "manat", country="AZ")


def warns(src, findings):
    return S.superlative_warnings(src, findings)


def one(src, findings, val):
    got = warns(src, findings)
    assert len(got) == 1 and val in got[0], (src, got)


def silent(src, findings):
    assert warns(src, findings) == [], (src, warns(src, findings))


for s in ("Ən yüksək MySQL CVE balı {{f:x}}-dir.", "**Ən yüksək CVSS balı:** {{f:x}} ({{n:CVE-2025-21542}}).",
          "The highest CVE score is {{f:x}}.", "Максимальный CVSS составляет {{f:x}}.",
          "MySQL için en yüksek CVSS puanı {{f:x}}.", "Bütün MySQL CVE-ləri arasında ən yüksək bal {{f:x}}-dir.",
          "MySQL CVE balı {{f:x}} ilə ən yüksəkdir.", "Maksimum CVSS balı {{f:x}}, orta bal {{f:q}}-dir."):
    one("# R\n\n" + s + "\n", CVES + [cve("q", "CVE-2025-11111", "5.0")], "9.1")
one("Ən aşağı CVSS balı {{f:y}}.", CVES, "8.8")                                   # əks istiqamət
one("Ən yüksək CVSS balı {{f:x}}.", [CVES[0], cve("y", "CVE-2024-21096", "9.1", "2024")], "9.1")   # il deyilmir: kodların hamısı
one("Ən yüksək qiymət {{fu:p}}.", [P, dict(P, id="p2", value="9")], "9 manat")
one("Ən böyük idxal {{fu:m}}.", [f("m", "Bal idxalı", "2,1", "mlrd manat"), f("n", "Bal idxalı", "2 900", "mln manat")], "2 900")   # miqyas
y23, y24 = f("i23", "İnflyasiya", "8,8", "%", "2023"), f("i21", "İnflyasiya", "9,1", "%", "2021")
one("{{y:2019–2024}}-cü illərdə ən yüksək inflyasiya {{fu:i23}} olub.", [y23, y24], "9,1%")
one("İnflyasiya {{y:2023}}-cü ildə rekord səviyyəyə çatıb: {{fu:i23}}.", [y23, y24], "9,1%")
de, fr = f("de", "Bal idxalı", "90", "min ton", country="DE"), f("fr", "Bal idxalı", "120", "min ton", country="FR")
one("Dünyada ən böyük bal idxalı {{fu:de}} ilə Almaniyadadır.", [de, fr], "120")

for s in ("CVSS balı {{f:x}}-dir.",                                               # üstünlük iddiası yoxdur
          "Ən yüksək CVE ballarından biri {{f:x}}-dir.", "One of the highest CVE scores is {{f:x}}.",
          "Один из самых высоких баллов CVSS: {{f:x}}.", "En yüksek CVE puanlarından biri {{f:x}}.",
          "Most CVEs score {{f:x}} or lower.", "Most of the CVE scores are near {{f:x}}.",
          "Ən azı bir CVE balı {{f:x}}-dir.", "CVE balı ən çox {{f:x}} ola bilər.", "CVE balı ən çox {{f:x}}-dir.",
          "İkinci ən yüksək CVE balı {{f:x}}-dir.", "The second highest CVE score is {{f:x}}.",
          "Ən yüksək CVE balı {{f:x}} deyil.", "Əvvəlki ən yüksək CVE balı {{f:x}} idi.",
          "Ən yüksək CVE balları {{f:y}} və {{f:x}}-dir.",                           # hər ikisi göstərilib
          "İstismar olunan boşluqlar arasında ən yüksək CVE balı {{f:x}}-dir.",      # məhdudiyyət tapıntıda görünmür
          "{{n:MySQL 8.4}} üçün ən yüksək CVE balı {{f:x}}-dir.",
          "Ən böyük serverdə CVE balı {{f:x}}-dir.",                                 # "böyük" serverə aiddir
          "| Ən yüksək CVE balı | Mənbə |\n|---|---|\n| {{f:x}} | NVD |"):
    silent("# R\n\n" + s + "\n", CVES)
silent("Ən yüksək CVSS balı {{f:y}}.", CVES)                                      # iddia doğrudur
silent("{{y:2025}}-ci ildə ən yüksək CVSS balı {{f:x}}.", [CVES[0], cve("y", "CVE-2024-21096", "9.1", "2024")])
silent("## Boşluqlar, {{y:2025}}\n\nƏn yüksək CVSS balı {{f:x}}.", [CVES[0], cve("y", "CVE-2024-21096", "9.1", "2024")])
silent("Ən yüksək CVSS balı {{f:x}}.", [CVES[0], dict(CVES[1], supersedes=None), f("z", "S", "1", supersedes="y")])
for other in (dict(P, value="9", country="GE"), dict(P, value="9", period="2024"), dict(P, value="9", unit="USD"),
              dict(P, value="9", unit="%"), dict(P, value="9", period="mart 2025"), dict(P, value="9", type="estimate"),
              dict(P, value="9", indicator="Latte 0,5 l qiyməti"), dict(P, value="9", indicator="Topdan latte qiyməti"),
              dict(P, value="7,01"), dict(P, value="6–9")):
    silent("Ən yüksək qiymət {{fu:p}}.", [P, dict(other, id="p2")])
silent("Ən böyük bankda faiz {{fu:k}}.", [f("k", "Bank faizi", "12", "%"), f("k2", "Bank faizi", "15", "%")])
silent("Ən yüksək işsizlik {{fu:u}}.", [f("u", "İşsizlik, 15–24 yaş", "12", "%"), f("u2", "İşsizlik, 25–64 yaş", "15", "%")])
silent("Ən yüksək inflyasiya {{fu:i23}} olub.", [y23, y24])                       # dövrü demir: başqa il ziddiyyət deyil
silent("{{y:2022–2024}}-cü illərdə ən yüksək inflyasiya {{fu:i23}} olub.", [y23, y24])
silent("Rekord inflyasiya {{y:2023}}-cü ildə olub: {{fu:i23}}.", [y23, dict(y24, period="2024")])   # rekord sonra qırılıb
silent("Ən böyük bal idxalı {{fu:de}} ilə Almaniyadadır.", [de, fr])              # dünya üzrə iddia etmir
silent("Avropa ölkələri arasında ən böyük bal idxalı {{fu:de}}-dur.", [de, dict(fr, country="CN")])
silent("Ən böyük azalma {{fu:d}} olub.", [f("d", "Satışın azalması", "-12", "%"), f("d2", "Satışın azalması", "-5", "%")])

# ay və rüb: cümlədə, {{y:}} içində və ya başlıqda yazılıbsa, başqa ayın tapıntısı ziddiyyət deyil
jan2 = [CVES[0], dict(CVES[1], period="2025-01")]
for s in ("{{y:2025}}-ci ilin yanvarında ən yüksək CVSS balı {{f:x}} olub.", "The highest CVSS score in {{y:January 2025}} is {{f:x}}.",
          "## Yanvar {{y:2025}}\n\nƏn yüksək CVSS balı {{f:x}}-dir."):
    silent(s, CVES)
    one(s, jan2, "9.1")
silent("The highest CVSS score in {{y:Q1 2025}} is {{f:x}}.", CVES)
silent("In the {{y:January 2025}} Critical Patch Update the highest CVSS score is {{f:x}}.", CVES)
# miqyas dəyərin içində yazılıb; mənfi dəyər; ingilis minlik yazılışı
pair = lambda ind, a, au, b, bu, **kw: [f("a", ind, a, au, **kw), f("b", ind, b, bu, **kw)]
silent("Ən böyük idxal {{f:a}} manatdır.", pair("Bal idxalı", "2,1 mlrd", "manat", "900", "mln manat"))
silent("The largest honey imports are {{f:a}}.", pair("Honey imports", "$57.4 billion", "USD", "900", "million USD"))
one("The largest honey imports are {{f:a}}.", pair("Honey imports", "$900 million", "", "57.4", "billion USD"), "57.4")
silent("Ən yüksək satış artımı {{f:a}} olub.", pair("Satış artımı", "-5", "%", "-12", "%"))
one("The largest honey imports are {{fu:a}}.", pair("Honey imports", "90,500", "tonnes", "201,300", "tonnes"), "201,300")
silent("The largest honey imports are {{fu:a}}.", pair("Honey imports", "90,500", "tonnes", "201", "tonnes"))   # 90,5 və ya 90 500
# ölkə qrupu ilə məhdudlaşan iddia bütün dünyaya açılmır
hon = [f("a", "Honey imports", "90500", "tonnes", country="DE"), f("b", "Honey imports", "201300", "tonnes", country="US")]
one("The world's largest honey imports are {{fu:a}} in Germany.", hon, "201300")
for s in ("in EU countries", "of EU member countries", "in European countries", "in high-income countries", "of import-dependent countries"):
    silent("The largest honey imports %s are {{fu:a}}." % s, hon)
silent("Самый большой импорт мёда из стран ЕС: {{fu:a}}.", [dict(x, indicator="Импорт мёда") for x in hon])
# eyni ölkənin ikinci mənbəsi rəqib deyil, başqa ölkə rəqibdir
inf = [f(i, "İllik inflyasiya", v, "%", country=c) for i, v, c in (("a", "5,6", "AZ"), ("b", "5,8", "AZ"), ("c", "3,9", "GE"))]
for s in ("Bu ölkələr arasında ən yüksək illik inflyasiya {{fu:a}}-dir.", "Cənubi Qafqazda ən yüksək inflyasiya {{fu:a}} ilə Azərbaycandadır."):
    silent(s, inf)
one("Bu ölkələr arasında ən yüksək illik inflyasiya {{fu:a}}-dir.", inf + [f("d", "İllik inflyasiya", "5,9", "%", country="TR")], "5,9%")
# cümlədəki tanınmayan söz məhdudiyyət ola bilər
sal = pair("Orta aylıq əməkhaqqı", "1 071", "manat", "1 180", "manat", country="AZ")
one("Azərbaycanda ən yüksək orta aylıq əməkhaqqı {{fu:a}}-dır ([DSK](https://stat.gov.az/x_(1))).", sal, "1 180")
for s in ("Dövlət sektorunda ən yüksək orta aylıq əməkhaqqı {{fu:a}}-dır.", "[Neft sektoru](https://a.az/x) üzrə ən yüksək əməkhaqqı {{fu:a}}-dır.",
          "Dövlət sektoru ayrıca hesablanıb, ən yüksək orta aylıq əməkhaqqı {{fu:a}}-dır.", "Ən yüksək orta aylıq əməkhaqqı {{fu:a}} olan şirkət bağlanıb.",
          "Son {{n:5}} ilin ən yüksək orta aylıq əməkhaqqı {{fu:a}}-dır."):
    silent(s, sal)
silent("Ən yüksək CVSS balı {{f:x}}-dir ({{n:CVE-2025-99999}} çıxılmaqla).", CVES)
silent("The highest international interest rate is {{fu:a}}.", pair("Interest rate", "12", "%", "15", "%"))
# açıq il aralığı və rekord
for ind, ss in (("Annual inflation", ("The highest inflation between {{y:2019}} and {{y:2024}} was {{fu:i23}}.", "Annual inflation hit a record high of {{fu:i23}}.")),
                ("İnflyasiya", ("{{y:2019}}-cu ildən {{y:2024}}-cü ilə qədər ən yüksək inflyasiya {{fu:i23}} olub.", "İnflyasiya tarixi maksimuma çatıb: {{fu:i23}}.",
                                "{{y:2019}}-cu ildən bəri ən yüksək inflyasiya {{y:2023}}-cü ildə {{fu:i23}} olub.")),
                ("Инфляция", ("Инфляция в {{y:2023}} году достигла исторического максимума: {{fu:i23}}.",))):
    for s in ss:
        one(s, [dict(y23, indicator=ind), dict(y24, indicator=ind)], "9,1%")
silent("In {{y:2020}} and {{y:2024}} the highest inflation was {{fu:i23}}.", [dict(y23, indicator="Inflation"), dict(y24, indicator="Inflation")])
print("üstünlük dərəcəsi: OK")

# --- təkrar yoxlamanın tapdıqları
# "minimum əməkhaqqı" göstəricinin adıdır, "ən aşağı" iddiası deyil
wage = lambda ind: [f("a", ind, "400", "manat", "2025", country="AZ"), f("b", ind, "250", "manat", "2020", country="AZ")]
silent("{{y:2020}}-ci ildən bəri minimum aylıq əməkhaqqı {{fu:a}} olub.", wage("Minimum aylıq əməkhaqqı"))
silent("Between {{y:2020}} and {{y:2025}} the minimum wage reached {{fu:a}}.", wage("Minimum wage"))
silent("Минимальная зарплата с {{y:2020}} по {{y:2025}} год достигла {{fu:a}}.", wage("Минимальная зарплата"))
# "rəqəmsal" məhdudiyyətdir, "rəqəm" deyil
silent("Rəqəmsal kreditlər üzrə ən yüksək kredit faizi {{fu:a}}-dir.", pair("Kredit faizi", "19", "%", "29", "%", country="AZ"))
# sərhəd dəqiq rəqəm deyil
for v in (">10 000", "10,000+"):
    silent("Ən böyük abunəçi sayı {{fu:a}}-dir.", pair("Abunəçi sayı", v, "nəfər", "12 000", "nəfər"))
# eyni ay müxtəlif yazılışda; başqa ay yenə susur
for px, py, hit in (("2025-01-21", "2025-01-22", 1), ("2025-01", "2025-01-21", 1), ("yanvar 2025", "2025-01", 1), ("21.01.2025", "January 2025", 1),
                    ("2025-01-21", "2025-02-21", 0)):
    for s in ("{{y:2025}}-ci ilin yanvarında ən yüksək CVSS balı {{f:x}} olub.", "{{y:Yanvar 2025}} yeniləməsində ən yüksək CVSS balı {{f:x}}-dir."):
        fs = [dict(CVES[0], period=px), dict(CVES[1], period=py)]
        one(s, fs, "9.1") if hit else silent(s, fs)
usd = [f("a", "USD məzənnəsi", "1,70", "manat", "2025-01-21", country="AZ"), f("b", "USD məzənnəsi", "1,95", "manat", "2025-01-22", country="AZ")]
silent("{{y:2025-01-21}} tarixində ən yüksək USD məzənnəsi {{fu:a}} olub.", usd)      # dəqiq gün yazılıb
# yığılan dövrlər: hamısı yanvardan başlayır, amma eyni dövr deyil
for p1, p2 in (("yanvar-mart 2025", "yanvar-iyun 2025"), ("2025-01/2025-03", "2025-01/2025-06"), ("yanvar 2025", "yanvar-mart 2025")):
    silent("{{y:Yanvar-mart 2025}} dövründə ixrac {{fu:a}} ilə rekord həddə çatıb.",
           [f("a", "İxrac", "7,1", "mlrd USD", p1, country="AZ"), f("b", "İxrac", "13,9", "mlrd USD", p2, country="AZ")])
one("Maksimum CVSS balı {{f:a}}-dir.", pair("Ən yüksək CVSS balı", "8.8", "", "9.8", ""), "9.8")   # adda min/max yoxdur: iddiadır
# ölkəsi yazılmayan yaxın rəqəmlər ayrı obyekt ola bilər
one("Ən yüksək CVSS balı {{f:a}}-dir.", pair("MySQL boşluğunun CVSS balı", "8.8", "", "9.1", ""), "9.1")
# itmiş fakt: ölkə və vahid də eyni olmalıdır, dövrün yazılışı isə fərqlənə bilər
with tempfile.TemporaryDirectory() as td:
    def after(old, new):
        stem = Path(td) / "h"
        S.history_path(stem).unlink(missing_ok=True)
        S.record_history(stem, "".join("{{f:%s}}" % x["id"] for x in old), old)
        return S.lost_facts(stem, "".join("{{f:%s}}" % x["id"] for x in new), new)
    az, ge = (f(c, "İllik göstərici", "5,6", "%", country=c) for c in ("AZ", "GE"))
    assert "(GE)" in after([az, ge], [az])[0][0]
    m = f("m", "Bazar", "12", "mln USD")
    assert len(after([m], [dict(m, id="n", unit="mlrd USD")])) == 1 and after([m], [dict(m, id="n", unit="milyon dollar")]) == []
    for p1, p2 in (("FY2024", "2024"), ("2025-01", "yanvar 2025")):
        assert after([dict(m, period=p1)], [dict(m, id="n", period=p2)]) == [], (p1, p2)
    assert len(after([dict(m, period="2025-01")], [dict(m, id="n", period="2025-02")])) == 1

# --- 3. yekun sətri
cov = {"found": 3, "partial": 1, "not_found": 1}
st = {"facts": 5, "on_source": 4, "fc_ok": 2, "fc_total": 2, "estimates": 0}
line = S.summary_line(st, cov, [f("w", "X", "1", source_url="https://web.archive.org/web/2025/https://a.az/x")],
                      {"weak": 2, "unjudged": 0}, [("t", ""), ("t2", "səbəb var")], ["s"], {"https://b.az/y": "2026-01-01"})
for part in ("fakt: 4/5", "rəqəm: 2/2", "dəstəkləmədiyi cümlə: 2", "bölmə: 2", "olmayan fakt: 2 (səbəbi yazılmayıb: 1)",
             "iddiası: 1", "oxunan səhifə: 2", "mühakimədir"):
    assert part in line, (part, line)
assert "\n" not in line and "təxmin" not in line and "tutuşdurulmamış" not in line and "problem" not in line, line
clean = S.summary_line({"facts": 1, "on_source": 1}, {"partial": 0, "not_found": 0}, [])
assert clean.count(";") == 0 and "1/1" in clean and "mühakimədir" in clean, clean

# --- yoxlayıcıda: siqnal problemlərə düşmür, marker birinci sətirdə, yekun sonuncu sətirdə qalır
V._fetch_once = lambda url, timeout=25, headers=None: (200, "MySQL CVE-2025-21542 CVSS 8.8, 2025. MySQL CVE-2025-6965 CVSS 9.1, 2025.", "", "")
with tempfile.TemporaryDirectory() as td:
    rep = Path(td) / "reports"
    rep.mkdir()
    fs = [dict(c, source_url="https://nvd.nist.gov/" + c["id"], quote=q, source_tier=1, tier_reason="sınaq mənbəyi", period="2025")
          for c, q in zip(CVES, ("MySQL CVE-2025-21542 CVSS 8.8", "MySQL CVE-2025-6965 CVSS 9.1"))]
    res = []
    for sent in ("CVE balı {{f:x}}-dir.", "Ən yüksək CVE balı {{f:x}}-dir."):
        assert render(rep, "# R\n\n%s\n" % sent, fs) == 0
        if res:   # ikinci dövrədə silinmiş fakt da var
            h = S.read_history(rep / "r")
            S.history_path(rep / "r").write_text(json.dumps({"cited": dict(h, b=B)}, ensure_ascii=False), encoding="utf-8")
        out = io.StringIO()
        rc = V.verify(rep / "r.md", delay=0, out=out)
        q = (rep / "r.quality.md").read_text(encoding="utf-8").split("\n")
        assert q[0].startswith("<!-- verified-research: fail ") and V.report_hash(rep / "r.md") in q[0], q[:3]
        assert q[1].startswith(S.SUMMARY_HEAD) and out.getvalue().rstrip().split("\n")[-1] == q[1], (q[:3], out.getvalue())
        assert "fakt: 2/2" in q[1], (q[1], out.getvalue())
        res.append((rc, list(V.LAST_PROBLEMS), out.getvalue(), "\n".join(q)))
    assert res[0][:2] == res[1][:2], (res[0][1], res[1][1])
    assert "⚠" not in res[0][2] and "İTMİŞ FAKT: Müflis" in res[1][2] and "ÜSTÜNLÜK İDDİASI" in res[1][2], res[1][2]
    assert "SƏBƏB YAZILMAYIB" in res[1][3] and "9.1" in res[1][3]
    assert "⚠" in H.failures_only(res[1][2]) and S.SUMMARY_HEAD in H.failures_only(res[1][2])
print("yekun sətri: OK")
