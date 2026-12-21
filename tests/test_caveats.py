"""check_conflicts + {{caveats}} tokeninin vahid sınaqları (render, az/en/ru/tr, partial attribution)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.dont_write_bytecode = True
import verify_report as V  # noqa: E402
import extract_claims as EC  # noqa: E402


class FakeR:
    def __init__(self):
        self.problems, self.lines = [], []

    def bad(self, msg):
        self.problems.append(msg)

    def ok(self, msg):
        self.lines.append(msg)


def F(fid, ind="İxrac", val="12,1", unit="mlrd ABŞ dolları", **kw):
    d = {"id": fid, "indicator": ind, "value": val, "unit": unit, "period": "2024", "country": "AZ",
         "type": "fact", "key": True, "source_url": "http://example.az/%s.html" % fid,
         "quote": "2024-cü ildə ixrac 12,1 milyard ABŞ dolları olub"}
    d.update(kw)
    return d


NOTE = "İkinci mənbə təkrar ixracı da daxil edir və metod fərqlidir"
CORR = [{"source_url": "http://example.org/c.html", "quote": "ixrac 12,1 milyard", "value": "12,1",
         "value_num": 12100000000, "source_tier": 1, "tier_reason": "sınaq"}]

# check_conflicts: qeydsiz >10% rədd, hər ikisində qeydlə keçir, <10% keçir
r = FakeR()
V.check_conflicts(r, [F("a"), F("b", val="14,0")])
assert len(r.problems) == 1 and "ZİDDİYYƏTLİ RƏQƏMLƏR" in r.problems[0], r.problems
r = FakeR()
V.check_conflicts(r, [F("a", discrepancy_note=NOTE), F("b", val="14,0", discrepancy_note=NOTE)])
assert r.problems == [], r.problems
r = FakeR()
V.check_conflicts(r, [F("a"), F("b", val="12,5")])
assert r.problems == [], r.problems
# corroboration cütü azaddır (qeyd yalnız əsas tapıntıda olsa belə)
b = F("b", val="14,0")
a = F("a", discrepancy_note=NOTE, corroboration=[{"source_url": b["source_url"], "quote": b["quote"],
                                                  "value": "14,0", "value_num": 14000000000}])
r = FakeR()
V.check_conflicts(r, [a, b])
assert r.problems == [], r.problems
print("check_conflicts vahid hallari: OK")

# caveats: tək mənbəli əsas rəqəm + izahlı ziddiyyət qrupu (hər iki dəyər) + partial attribution
fs = [F("a", discrepancy_note=NOTE), F("b", val="14,0", discrepancy_note=NOTE),
      F("c", ind="Əhali", val="10 180,8", unit="min nəfər", corroboration=CORR),
      F("d", ind="Təxmin göstərici", val="5", unit="mln manat", type="estimate"),
      F("e", ind="Köhnə ixrac", val="9,9", discrepancy_note=NOTE),
      F("f2", ind="Yeni ixrac", val="10,1", discrepancy_note=NOTE, supersedes="e")]
attr = {"verdicts": [{"cid": "C1", "verdict": "partial", "reason": "Sitatda səbəb göstərilməyib."},
                     {"cid": "C2", "verdict": "supported", "reason": "Dəstəklənir."}]}
az = V.caveats_text(fs, attr, "az")
assert "Tək mənbəyə" in az and "İxrac = 12,1" in az and "14,0" in az, az
assert "Əhali" not in az.split("Mənbələr")[0], az          # corroboration-lı əsas rəqəm sadalanmır
assert "Təxmin göstərici" not in az, az                    # təxmin tək mənbə siyahısına düşmür
assert "12,1" in az and "14,0" in az and NOTE in az, az    # qrupda hər iki dəyər + izah
assert "C1: partial" in az and "C2" not in az, az          # yalnız partial hökmlər
print("caveats az (tek menbe + qrup + partial): OK")

# caveats: heç nə yoxdursa bir sətirlik "qeyd yoxdur" (az/en); ru/tr başlıqları da bilinir
clean = [F("a", corroboration=CORR)]
assert V.caveats_text(clean, None, "az").startswith("Qeyd yoxdur"), V.caveats_text(clean, None, "az")
assert V.caveats_text(clean, None, "en").startswith("No caveats"), V.caveats_text(clean, None, "en")
assert "Оговорок нет" in V.caveats_text(clean, None, "ru")
assert "Uyarı yok" in V.caveats_text(clean, None, "tr")
print("caveats bos hal (az/en/ru/tr): OK")

# render_src: ayrıca sətir məcburi, dil tokeni işləyir, qeyddəki mənbəsiz rəqəm rədd olunur
out, errs = V.render_src("# H\n\n{{caveats:en}}\n", clean, None, None, None)
assert errs == [] and "No caveats" in out, (out, errs)
out, errs = V.render_src("mətn {{caveats}}\n", clean, None, None, None)
assert errs and "AYRICA SƏTİRDƏ" in errs[0], errs
bad_note = [F("a", discrepancy_note="ikinci mənbə 999 milyon vahid də daxil edir ayrıca"),
            F("b", val="14,0", discrepancy_note=NOTE)]
out, errs = V.render_src("{{caveats}}\n", bad_note, None, None, None)
assert any("MƏNBƏSİZ RƏQƏM" in e for e in errs), errs
print("render {{caveats}} (ayrica setir, qeyd reqemi): OK")

# partial attribution renderə sidecar-dan gəlir (supported yox, partial var)
out, errs = V.render_src("{{caveats}}\n", [F("a", corroboration=CORR)], None, None, None, attribution=attr)
assert "C1: partial" in out and errs == [], (out, errs)
print("render {{caveats}} partial attribution: OK")

# extract_claims: direktiv sətri iddia yaratmır
claims = EC.extract_claims("{{caveats}}\n\nİxrac {{f:a}} olub.", [F("a", corroboration=CORR)])
assert len(claims) == 1 and claims[0]["findings"] == ["a"], claims
print("extract_claims caveats direktivi: OK")

# "İxrac" (böyük İ) və "ixrac" eyni göstəricidir: casefold "i̇" + "xrac" verib ziddiyyəti gizlədirdi
assert V._indicator_similar(V._indicator_tokens("İxrac, qəhvə"), V._indicator_tokens("qəhvə ixrac"))
print("İ hərfi ilə göstərici adı: OK")

print("test_caveats: OK")
