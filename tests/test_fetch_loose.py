"""fetch_text: hərfi uyğunluq olmayanda rəqəm formatı/diakritika çevik axtarış (yanlış onluq yeri uyğun gəlməməlidir)."""
import re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import fetch_text as F
t = "Qida xidməti (I56) dövriyyəsi 2 325,9 mln. Gürcüstan, 1 369.4 min nəfər; 23 259 tons; 56 880 437,111 USD; 1,234 x; 2,325.9 y"
for g, exp in [("2325.9", ["2 325,9", "2,325.9"]), ("1369.4", ["1\xa0369.4"]), ("gurcustan", ["Gürcüstan"]),
               ("dövriyyəsi 2 325,9", ["dövriyyəsi 2 325,9"]), ("232.59", []), ("23259", ["23 259"]),
               ("56880437.111", ["56 880 437,111"]), ("1234", ["1,234"]), ("I56", ["I56"])]:
    got = [t[m.start():m.end()] for m in re.finditer(F.loose_pattern(g), F.fold(t))]
    assert got == exp, (g, got)
print("fetch_text çevik axtarış: OK")
assert F.merge_spans([(50, 90), (0, 40), (30, 60), (200, 240), (210, 220)]) == [(0, 90), (200, 240)]
print("parçaların birləşməsi: OK")
