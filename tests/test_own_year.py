"""İl yoxlaması: rəqəmin öz mötərizəsindəki il və cədvəlin izah xanası (real hesabatların yanlış rəddləri); yanlış il yenə rədd olunur."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import verify_report as V
F = [{"id": "a", "indicator": "A", "value": "10,5", "unit": "mln", "period": "2012", "quote": "10,5", "type": "fact"},
     {"id": "b", "indicator": "B", "value": "20,7", "unit": "mln", "period": "2024", "quote": "20,7", "type": "fact"}]
class R:
    def __init__(s): s.p = []
    def bad(s, m): s.p.append(m)
def n(src):
    r = R(); V.check_report_years(r, F, "", src=src, token_mode=True); return len(r.p)
good = [
    "Self-estimates correlate {{f:a}} ({{n:Freund & Kasten}}, {{y:2012}}) and {{f:b}} ({{n:Patzl}} et al., {{y:2024}}) with IQ.",
    "Dövriyyə {{fu:a}} ({{y:2012}}) səviyyəsindən {{fu:b}} ({{y:2024}}) səviyyəsinə qalxıb.",
    'Sayı belə idi: "{{f:a}}" ({{y:2012}}) və "{{f:b}}" ({{y:2024}}). {{y:2028}} üçün proqnoz yoxdur.',
    "Openness {{f:a}} ({{n:Anglim}} et al., {{y:2012}}), Intellect {{f:b}} ({{n:Stanek & Ones}}, {{y:2024}}).",
    "| Dunkin | {{fu:b}} | kütləvi, sürətli xidmət | WCP-nin {{y:2023}} sayından fərqli tərif ola bilər |",
    "| {{y:2024}} | {{fu:b}} |",
]
wrong = [
    "Dövriyyə {{fu:b}} ({{y:2023}}) olub.",
    "{{y:2023}}-cü ildə dövriyyə {{fu:b}} olub ({{n:Geostat}}, {{y:2024}}).",
    "{{y:2023}}-cü ildə dövriyyə {{fu:b}} ({{y:2024}}) olub.",
    "In {{y:2023}} turnover reached {{fu:b}} (up from {{y:2024}}).",
    "Dövriyyə {{fu:a}} ({{y:2024}}) səviyyəsindən {{fu:b}} ({{y:2012}}) səviyyəsinə qalxıb.",
    "| {{y:2023}} | {{fu:b}} |",
    "| Dövriyyə | {{fu:b}} | {{y:2023}} |",
    "| Qida və içki xidmətinin illik dövriyyəsi, {{y:2023}} | {{fu:b}} | rəsmi |",
]
bad = [s for s in good if n(s)] + [s for s in wrong if not n(s)]
for s in bad: print("  ✘", "yanlış rədd:" if s in good else "yanlış təsdiq:", s)
print("öz ili: %s" % ("OK" if not bad else "%d UĞURSUZ" % len(bad)))
sys.exit(1 if bad else 0)
