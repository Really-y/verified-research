"""Tapıntı sahəsindəki rəqəm: kod/maddə nömrəsi və sitatdakı rəqəm qəbul, mənbəsiz rəqəm rədd."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import verify_report as V
f = {"quote": "1 working day - 200 GeL"}
bad = lambda t: [d for d in V.stray_field_digits(t) if not V.field_digit_ok(d, t, f)]
assert bad("NAPR rüsumu, 1 iş günü") == []
assert bad("Qəhvə idxalı (HS 0901)") == []
assert bad("Mənfəət vergisi (Vergi Məcəlləsi, m. 98)") == []
assert bad("mlrd manat (rəqibdə 31,9 mlrd)") == ["31,9"]
assert bad("ƏDV həddi, 12 ardıcıl ay") == ["12"]
assert bad("200 lari rüsum, 2 iş günü") == ["2"]   # sitatdakı "200" yalnız tam ədəd kimi uyğun gəlir
print("fields: OK")
assert V.sig_digits(3) == V.sig_digits(V.word_number("three")) and V.word_number("Beş") == "5" and V.word_number("Axis Towers") == "Axis Towers"
assert V.unit_scales("mln lari") == [1e6] and V.unit_scales("%") == [] and V.unit_scales("min nəfər") == [1e3]
print("value_num words/scale: OK")

# bot yoxlaması: PMC-nin 200 statuslu reCAPTCHA səhifəsi bloklama sayılır, CAPTCHA sözünü çəkən uzun məqalə yox
assert V.bot_check("Checking your browser - reCAPTCHA  Checking your browser before accessing pmc.ncbi.nlm.nih.gov ...")
assert not V.bot_check("Handwriting legibility study. " * 200 + " captcha")
assert not V.bot_check("Qısa normal səhifə: ÜDM 2025-ci ildə 3,2% artıb.")
print("bot yoxlaması: OK")
