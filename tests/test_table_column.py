"""Cədvəl sütunu ili (Fable memarlıq rəyi #6, xəbərdarlıq mərhələsi): 2023 sütunundakı rəqəm 2024 kimi yazılırsa,
quality.md-də "insan baxmalıdır" xəbərdarlığı yaranır (hələ rədd deyil: yanlış rədd payı real hesabatlarda ölçülməlidir)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import verify_report as V  # noqa: E402

raw = ("<html><body><table><tr><th>Ölkə</th><th>2023</th><th>2024</th></tr>"
       "<tr><td>Gürcüstan</td><td>11,5</td><td>12,1</td></tr></table></body></html>")
m = V._table_column_year_mismatch
assert m({"value": "11,5"}, raw, raw, ["2024"]) and "2023" in m({"value": "11,5"}, raw, raw, ["2024"])
assert m({"value": "12,1"}, raw, raw, ["2024"]) is None                      # düzgün sütun
assert m({"value": "12,1"}, raw, raw.replace("11,5", "12,1"), ["2023"]) is None   # eyni rəqəm iki sütunda: susur
assert m({"value": "12,1"}, raw, "<p>2023: 12,1</p>", ["2023"]) is None        # cədvəl yoxdur
assert m({"value": "12,1"}, raw, raw.replace("<th>2023</th>", "<th colspan=2>2023</th>"), ["2023"]) is None  # colspan: susur
raw3 = raw.replace("<th>2023</th><th>2024</th>", "<th>Dəyər</th><th>Pay</th>")
assert m({"value": "11,5"}, raw3, raw3, ["2024"]) is None                    # başlıqda il yoxdur
print("cədvəl sütunu ili: OK")
